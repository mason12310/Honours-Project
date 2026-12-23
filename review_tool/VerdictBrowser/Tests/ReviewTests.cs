using System.ComponentModel;
using System.Text;
using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Headless;
using Avalonia.Headless.NUnit;
using Avalonia.Interactivity;
using Avalonia.Layout;
using Avalonia.Media;
using Avalonia.Threading;
using Avalonia.VisualTree;
using NUnit.Framework;
using VerdictBrowser.Data;

[assembly: AvaloniaTestApplication(typeof(VerdictBrowser.Tests.TestApp))]

namespace VerdictBrowser.Tests;

public static class TestApp
{
    public static AppBuilder BuildAvaloniaApp() => AppBuilder.Configure<App>()
        .UseSkia().UseHeadless(new AvaloniaHeadlessPlatformOptions { UseHeadlessDrawing = false });
}

[TestFixture]
public class ReviewTests
{
    private string _temp = "";
    private string _data = "";
    private string _csv = "";
    private byte[] _before = [];

    [SetUp]
    public void Setup()
    {
        var root = ReviewStore.Discover() ?? throw new Exception("DataSlice01 not found");
        _temp = Path.Combine(Path.GetTempPath(), "VerdictBrowser.Tests." + Guid.NewGuid().ToString("N"));
        _data = Path.Combine(_temp, "DataSlice01");
        Directory.CreateDirectory(Path.Combine(_data, "rq1_scanner_comparison"));
        foreach (var name in new[] { "reviewer_check.csv", "rq1_verdicts.csv" })
            File.Copy(Path.Combine(root, "rq1_scanner_comparison", name), Path.Combine(_data, "rq1_scanner_comparison", name));
        Directory.CreateDirectory(Path.Combine(_data, "full_scanner_results"));
        foreach (var name in new[] { "per_skill_summary.csv", "all_findings.csv" })
            File.Copy(Path.Combine(root, "full_scanner_results", name), Path.Combine(_data, "full_scanner_results", name));
        // Recreate the original review subset from the summary in the isolated copy.
        // The working review CSV can grow to all 140 rows and its reference verdicts can change.
        _csv = Path.Combine(_data, "rq1_scanner_comparison", "reviewer_check.csv");
        var clean = CsvDocument.Parse(File.ReadAllBytes(_csv));
        var summary = CsvDocument.Parse(File.ReadAllBytes(Path.Combine(_data, "full_scanner_results", "per_skill_summary.csv")));
        var originals = summary.Rows.ToDictionary(r => summary.Get(r, "package_id"), r => summary.Get(r, "our_verdict"));
        foreach (var row in clean.Rows.ToList())
        {
            string verdict = originals[clean.Get(row, "package_id")];
            if (verdict == "not flagged") clean.Records.Remove(row);
            else row.Set(clean.Column("our_verdict"), verdict);
        }
        foreach (var row in clean.Rows)
            foreach (var field in new[] { ReviewStore.AgreeColumn, ReviewStore.VerdictColumn, ReviewStore.CommentColumn })
                row.Set(clean.Column(field), "");
        File.WriteAllBytes(_csv, clean.ToBytes());
        _before = File.ReadAllBytes(_csv);
    }

    [TearDown]
    public void Cleanup()
    {
        if (Directory.Exists(_temp)) Directory.Delete(_temp, true);
    }

    [Test]
    public void LoadsAllPackagesAndPreservesOriginalBytes()
    {
        var store = ReviewStore.Load(_data);
        Assert.That(store.Packages, Has.Count.EqualTo(140));
        Assert.That(store.Packages.Count(p => p.HasReviewRow), Is.EqualTo(86));
        Assert.That(store.Packages.Count(p => p.IsPending), Is.EqualTo(140));
        Assert.That(store.Packages.Where(p => !p.HasReviewRow).All(p => p.OriginalVerdict == "not flagged"), Is.True);
        Assert.That(CsvDocument.Parse(_before).ToBytes(), Is.EqualTo(_before));
        Assert.That(store.Packages.Select(p => p.Id).Distinct().Count(), Is.EqualTo(140));
        Assert.That(store.Packages.Select(p => p.Number), Is.EqualTo(Enumerable.Range(1, 140)));
    }

    [TestCase(false, "\n")]
    [TestCase(true, "\r\n")]
    public void CsvRoundTripsQuotedMultilineUnicodeAndTrailingEmptyFields(bool bom, string eol)
    {
        var content = "id,reason,comment" + eol + "a,\"Запятая, кавычка \"\" и строка" + eol + "ещё\","
            + eol + "b,plain,";
        var bytes = (bom ? new byte[] { 239, 187, 191 } : []).Concat(Encoding.UTF8.GetBytes(content)).ToArray();
        var doc = CsvDocument.Parse(bytes);
        Assert.That(doc.ToBytes(), Is.EqualTo(bytes));
        Assert.That(doc.Rows.First().Values[1], Does.Contain("кавычка \""));
        Assert.That(doc.Rows.Count(), Is.EqualTo(2));
        Assert.That(doc.Rows.Last().Values[2], Is.Empty);
    }

    [Test]
    public void SaveChangesOnlyThreeFieldsAndBackupIsExact()
    {
        var store = ReviewStore.Load(_data);
        var package = store.Packages.First(p => p.HasReviewRow);
        const string comment = "Проверка, \"цитата\"\r\nВторая строка ✓";
        store.Save(package, "no", "dual-use", comment);
        Assert.That(File.ReadAllBytes(_csv + ".bak"), Is.EqualTo(_before));
        var oldDoc = CsvDocument.Parse(_before);
        var newDoc = CsvDocument.Parse(File.ReadAllBytes(_csv));
        var oldRows = oldDoc.Rows.ToList();
        var newRows = newDoc.Rows.ToList();
        Assert.That(newDoc.Headers, Is.EqualTo(oldDoc.Headers));
        for (int i = 0; i < oldRows.Count; i++)
        {
            bool changed = oldDoc.Get(oldRows[i], "package_id") == package.Id;
            for (int col = 0; col < oldDoc.Headers.Count; col++)
                if (!changed || !new[] { ReviewStore.AgreeColumn, ReviewStore.VerdictColumn, ReviewStore.CommentColumn }.Contains(oldDoc.Headers[col]))
                    Assert.That(newRows[i].RawFields[col], Is.EqualTo(oldRows[i].RawFields[col]));
        }
        var reloaded = ReviewStore.Load(_data).Packages.Single(p => p.Id == package.Id);
        Assert.That(reloaded.Agree, Is.EqualTo("no"));
        Assert.That(reloaded.YourVerdict, Is.EqualTo("dual-use"));
        Assert.That(reloaded.Comment, Is.EqualTo(comment));
        var afterNo = File.ReadAllBytes(_csv);
        store.Save(package, "yes", "risky", comment);
        Assert.That(File.ReadAllBytes(_csv + ".bak"), Is.EqualTo(afterNo));
        Assert.That(ReviewStore.Load(_data).Packages.Single(p => p.Id == package.Id).YourVerdict, Is.Empty);
    }

    [Test]
    public void RefusesInvalidAnswersAndExternalEdits()
    {
        var store = ReviewStore.Load(_data);
        var package = store.Packages.First(p => p.HasReviewRow);
        Assert.Throws<InvalidOperationException>(() => store.Save(package, "", "", ""));
        Assert.Throws<InvalidOperationException>(() => store.Save(package, "no", " ", ""));
        Assert.Throws<InvalidOperationException>(() => store.Save(store.Packages.First(p => !p.HasReviewRow), "no", "", ""));
        Assert.That(File.ReadAllBytes(_csv), Is.EqualTo(_before));
        File.AppendAllText(_csv, "\n");
        var external = File.ReadAllBytes(_csv);
        Assert.Throws<IOException>(() => store.Save(package, "yes", "", ""));
        Assert.That(File.ReadAllBytes(_csv), Is.EqualTo(external));
        Assert.That(package.Agree, Is.Empty);
        Assert.That(Directory.GetFiles(Path.GetDirectoryName(_csv)!, "*.tmp"), Is.Empty);
    }

    [Test]
    public void MissingDetailedFileIsReportedInsteadOfBeingShownAsZeroFindings()
    {
        File.Delete(Path.Combine(_data, "full_scanner_results", "all_findings.csv"));
        Assert.Throws<FileNotFoundException>(() => ReviewStore.Load(_data));
    }

    [Test]
    public void OlderDatasetWithoutDetailedFolderStillLoadsWithExplicitMissingData()
    {
        Directory.Delete(Path.Combine(_data, "full_scanner_results"), true);
        var store = ReviewStore.Load(_data);
        Assert.That(store.HasDetailedResults, Is.False);
        Assert.That(store.Packages, Has.Count.EqualTo(140));
        Assert.That(store.Packages.All(p => p.FindingCountDisplay == "—"), Is.True);
    }

    [Test]
    public void DetailedCountMismatchIsVisibleAndUnknownPackageIdsAreRejected()
    {
        string summaryPath = Path.Combine(_data, "full_scanner_results", "per_skill_summary.csv");
        var summary = CsvDocument.Parse(File.ReadAllBytes(summaryPath));
        var row = summary.Rows.First();
        string id = summary.Get(row, "package_id");
        row.Set(summary.Column("cisco_findings"), "999");
        File.WriteAllBytes(summaryPath, summary.ToBytes());
        Assert.That(ReviewStore.Load(_data).Packages.Single(p => p.Id == id).DataWarning, Does.Contain("summary reports 999"));
        string findingsPath = Path.Combine(_data, "full_scanner_results", "all_findings.csv");
        var findings = CsvDocument.Parse(File.ReadAllBytes(findingsPath));
        findings.Rows.First().Set(findings.Column("package_id"), "unknown-id");
        File.WriteAllBytes(findingsPath, findings.ToBytes());
        Assert.Throws<InvalidDataException>(() => ReviewStore.Load(_data));
    }

    [Test]
    public void NewReviewRowPreservesExistingCsvAndIsNotDuplicated()
    {
        var store = ReviewStore.Load(_data);
        var package = store.Packages.First(p => !p.HasReviewRow);
        store.Save(package, "no", "risky", "New review,\nwith context");
        Assert.That(package.ReferenceSource, Is.EqualTo("reviewer_check.csv"));
        Assert.That(File.ReadAllBytes(_csv).Take(_before.Length), Is.EqualTo(_before));
        Assert.That(File.ReadAllBytes(_csv + ".bak"), Is.EqualTo(_before));
        var doc = CsvDocument.Parse(File.ReadAllBytes(_csv));
        var row = doc.Rows.Single(r => doc.Get(r, "package_id") == package.Id);
        Assert.That(doc.Get(row, "our_verdict"), Is.EqualTo("not flagged"));
        Assert.That(doc.Get(row, ReviewStore.CommentColumn), Is.EqualTo("New review,\nwith context"));
        store.Save(package, "yes", "", "Updated");
        Assert.That(CsvDocument.Parse(File.ReadAllBytes(_csv)).Rows.Count(), Is.EqualTo(87));
        Assert.That(ReviewStore.Load(_data).Packages.Single(p => p.Id == package.Id).HasReviewRow, Is.True);
    }

    [Test]
    public void EverySummaryPackageCanReceiveAnAnswer()
    {
        var store = ReviewStore.Load(_data);
        foreach (var package in store.Packages) store.Save(package, "yes", "", "");
        var reloaded = ReviewStore.Load(_data);
        Assert.That(reloaded.Packages.Count(p => p.IsReviewed), Is.EqualTo(140));
        Assert.That(CsvDocument.Parse(File.ReadAllBytes(_csv)).Rows.Count(), Is.EqualTo(140));
    }

    [TestCase(false, "\n")]
    [TestCase(true, "\r\n")]
    public void AppendingReviewPreservesBomAndMissingFinalNewline(bool bom, string ending)
    {
        string original = "id,extra,comment" + ending + "a,\"original\",";
        byte[] bytes = (bom ? new byte[] { 239, 187, 191 } : []).Concat(Encoding.UTF8.GetBytes(original)).ToArray();
        var doc = CsvDocument.Parse(bytes);
        doc.Append(new Dictionary<string, string> { ["id"] = "b", ["comment"] = "comma, \"quote\"\nline" });
        var rendered = doc.ToBytes();
        Assert.That(rendered.Take(bytes.Length), Is.EqualTo(bytes));
        var reloaded = CsvDocument.Parse(rendered);
        Assert.That(reloaded.Rows.Last().Values, Is.EqualTo(new[] { "b", "", "comma, \"quote\"\nline" }));
        Assert.That(reloaded.Records.Last().Ending, Is.Empty);
        Assert.That(reloaded.Records[1].Ending, Is.EqualTo(ending));
    }

    [Test]
    public void RejectsDuplicateIdsAndMalformedCsv()
    {
        Assert.Throws<InvalidDataException>(() => CsvDocument.Parse(Encoding.UTF8.GetBytes("a,b\n\"unterminated,b")));
        Assert.Throws<InvalidDataException>(() => CsvDocument.Parse(Encoding.UTF8.GetBytes("a,b\nonly-one")));
        File.AppendAllText(_csv, CsvDocument.Parse(_before).Rows.First().Render());
        Assert.Throws<InvalidDataException>(() => ReviewStore.Load(_data));
    }

    [Test]
    public void PreviewIsBoundedAndCannotEscapePackage()
    {
        var package = Path.Combine(_data, "packages", "test");
        Directory.CreateDirectory(package);
        File.WriteAllText(Path.Combine(package, "SKILL.md"), "# Skill\nhello");
        Assert.That(PackageFiles.ReadText(package, "SKILL.md"), Does.Contain("2  │  hello"));
        Assert.Throws<InvalidDataException>(() => PackageFiles.ReadText(package, "../other.txt"));
        Assert.Throws<InvalidDataException>(() => PackageFiles.ResolvePackage(_data, "../bad"));
        File.WriteAllBytes(Path.Combine(package, "binary"), [0, 1, 2]);
        Assert.Throws<IOException>(() => PackageFiles.ReadText(package, "binary"));
        File.WriteAllBytes(Path.Combine(package, "large"), new byte[PackageFiles.MaxPreviewBytes + 1]);
        Assert.Throws<IOException>(() => PackageFiles.ReadText(package, "large"));
        Assert.That(PackageFiles.Tree(package), Has.Count.EqualTo(3));
    }

    [AvaloniaTest]
    public void SummaryKeepsAllPackagesWhenReviewSheetHasOnlyTwoRows()
    {
        var csv = CsvDocument.Parse(_before);
        csv.Records.RemoveRange(3, csv.Records.Count - 3);
        foreach (var row in csv.Rows) row.Set(csv.Column(ReviewStore.AgreeColumn), "");
        csv.Rows.First().Set(csv.Column(ReviewStore.AgreeColumn), "yes");
        File.WriteAllBytes(_csv, csv.ToBytes());
        var store = ReviewStore.Load(_data);
        Assert.That(store.Packages.Count(p => p.HasReviewRow), Is.EqualTo(2));
        Assert.That(store.Packages.Count(p => p.IsPending), Is.EqualTo(139));
        Assert.That(store.Packages.Count(p => p.IsReviewed), Is.EqualTo(1));
        var excluded = store.Packages.First(p => !p.HasReviewRow);
        Assert.That(excluded.ReviewStatus, Is.EqualTo("Pending review"));
        var main = new MainWindow();
        main.Show();
        main.Load(_data);
        Assert.That(main.FindControl<TextBlock>("FindingsLabel")!.Text, Is.EqualTo("2113"));
        Assert.That(main.FindControl<TextBlock>("PendingLabel")!.Text, Is.EqualTo("139"));
        Assert.That(main.FindControl<TextBlock>("ReviewedLabel")!.Text, Is.EqualTo("1"));
        Assert.That(main.FindControl<DataGrid>("PackagesGrid")!.ItemsSource.Cast<PackageReview>().Count(), Is.EqualTo(140));
        main.Close();
    }

    [AvaloniaTest]
    public void MainWindowLoadsRealDataFiltersAndOpensDetail()
    {
        var main = new MainWindow();
        main.Show();
        main.Load(_data);
        Assert.That(main.FindControl<TextBlock>("TotalLabel")!.Text, Is.EqualTo("140"));
        Assert.That(main.FindControl<TextBlock>("PendingLabel")!.Text, Is.EqualTo("140"));
        Assert.That(main.FindControl<TextBlock>("ReviewedLabel")!.Text, Is.EqualTo("0"));
        var grid = main.FindControl<DataGrid>("PackagesGrid")!;
        Assert.That(grid.ItemsSource.Cast<PackageReview>().Count(), Is.EqualTo(140));
        main.FindControl<ComboBox>("StatusFilter")!.SelectedIndex = 1;
        Assert.That(grid.ItemsSource.Cast<PackageReview>().Count(), Is.EqualTo(140));
        main.FindControl<ComboBox>("StatusFilter")!.SelectedIndex = 2;
        Assert.That(grid.ItemsSource.Cast<PackageReview>().Count(), Is.Zero);
        main.FindControl<ComboBox>("StatusFilter")!.SelectedIndex = 0;
        Assert.That(grid.ItemsSource.Cast<PackageReview>().Count(), Is.EqualTo(140));
        main.FindControl<TextBox>("SearchBox")!.Text = "024d4348384357791ccfcaac";
        Dispatcher.UIThread.RunJobs();
        Assert.That(grid.ItemsSource.Cast<PackageReview>().Count(), Is.EqualTo(1));
        grid.SelectedItem = grid.ItemsSource.Cast<PackageReview>().Single();
        Dispatcher.UIThread.RunJobs();
        Assert.That(main.OwnedWindows.OfType<ReviewWindow>().Count(), Is.EqualTo(1));
        main.OwnedWindows.OfType<ReviewWindow>().Single().Close();
        Dispatcher.UIThread.RunJobs();
        main.Close();
    }

    [AvaloniaTest]
    public void ReturningFromReviewKeepsScrollSortingAndUpdatesVerdictCells()
    {
        var main = new MainWindow();
        main.Show();
        main.Load(_data);
        var grid = main.FindControl<DataGrid>("PackagesGrid")!;
        grid.Columns.Single(c => c.Header?.ToString() == "SKILL").Sort(ListSortDirection.Descending);
        RenderGrid();
        var source = grid.ItemsSource;
        var view = grid.CollectionView;
        var order = view!.Cast<PackageReview>().Select(p => p.Id).ToArray();
        var package = view.Cast<PackageReview>().ElementAt(100);
        Assert.That(package.YourVerdictDisplay, Is.EqualTo("—"));
        grid.ScrollIntoView(package, null);
        RenderGrid();
        var vertical = grid.GetVisualDescendants().OfType<ScrollBar>().Single(b => b.Orientation == Orientation.Vertical);
        double y = vertical.Value;
        Assert.That(y, Is.GreaterThan(1000), "Exercise a row far below the first screen.");

        // Cover closing without edits as well as saving both kinds of answer.
        foreach (int answer in new[] { 0, 2, 1 })
        {
            grid.SelectedItem = package;
            RenderGrid();
            var detail = main.OwnedWindows.OfType<ReviewWindow>().Single();
            if (answer != 0)
            {
                detail.FindControl<ComboBox>("AgreeBox")!.SelectedIndex = answer;
                if (answer == 2) detail.FindControl<TextBox>("VerdictBox")!.Text = "risky";
                detail.FindControl<Button>("SaveButton")!.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
            }
            detail.Close();
            RenderGrid();
            Assert.That(grid.ItemsSource, Is.SameAs(source));
            Assert.That(grid.CollectionView, Is.SameAs(view));
            Assert.That(view.Cast<PackageReview>().Select(p => p.Id), Is.EqualTo(order));
            Assert.That(vertical.Value, Is.EqualTo(y).Within(0.5));
            Assert.That(grid.SelectedItem, Is.Null);
            Assert.That(grid.GetVisualDescendants().OfType<DataGridRow>()
                .Single(r => r.DataContext == package).Classes.Contains("lastViewed"), Is.True);
            if (answer != 0)
            {
                var row = grid.GetVisualDescendants().OfType<DataGridRow>().Single(r => r.DataContext == package);
                Assert.That(row.Classes.Contains("disagreed"), Is.EqualTo(answer == 2));
                Assert.That(((ISolidColorBrush)row.Background!).Color,
                    Is.EqualTo(Color.Parse(answer == 2 ? "#FFF0F0" : "#E4EAFF")));
                var marker = row.GetVisualDescendants().OfType<Border>().Single(b => b.Classes.Contains("rowMarker"));
                Assert.That(((ISolidColorBrush)marker.BorderBrush!).Color, Is.EqualTo(Color.Parse("#4357CB")));
                var reviewCell = (TextBlock)grid.Columns.Single(c => c.Header?.ToString() == "YOUR REVIEW").GetCellContent(package)!;
                var verdictCell = (TextBlock)grid.Columns.Last().GetCellContent(package)!;
                Assert.That(reviewCell.Text, Is.EqualTo(answer == 1 ? "Agree" : "Disagree"));
                Assert.That(verdictCell.Text, Is.EqualTo(answer == 1 ? "Agree" : "risky"));
            }
        }
        Assert.That(ReviewStore.Load(_data).Packages.Single(p => p.Id == package.Id).YourVerdict, Is.Empty);
        main.Close();
    }

    [AvaloniaTest]
    public void LastOpenedHighlightFollowsNavigationFiltersSortingAndRecycledRows()
    {
        var main = new MainWindow();
        main.Show();
        main.Load(_data);
        var grid = main.FindControl<DataGrid>("PackagesGrid")!;
        RenderGrid();
        var first = grid.CollectionView!.Cast<PackageReview>().First();
        Assert.That(HighlightedRow().DataContext, Is.SameAs(first));
        Assert.That(((ISolidColorBrush)HighlightedRow().Background!).Color, Is.EqualTo(Color.Parse("#E4EAFF")));
        Assert.That(main.OwnedWindows, Is.Empty, "The initial highlight must not open a review.");

        grid.Columns.Single(c => c.Header?.ToString() == "SKILL").Sort(ListSortDirection.Descending);
        RenderGrid();
        var sorted = grid.CollectionView.Cast<PackageReview>().ToList();
        first = sorted[0];
        var next = sorted[1];
        Assert.That(HighlightedRow().DataContext, Is.SameAs(first));
        grid.SelectedItem = first;
        RenderGrid();
        var detail = main.OwnedWindows.OfType<ReviewWindow>().Single();
        detail.FindControl<ComboBox>("AgreeBox")!.SelectedIndex = 1;
        detail.FindControl<Button>("NextButton")!.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        RenderGrid();
        var nextDetail = main.OwnedWindows.OfType<ReviewWindow>().Single();
        Assert.That(nextDetail.FindControl<SelectableTextBlock>("IdLabel")!.Text, Is.EqualTo(next.Id));
        nextDetail.Close();
        RenderGrid();
        Assert.That(HighlightedRow().DataContext, Is.SameAs(next));

        main.FindControl<TextBox>("SearchBox")!.Text = first.Id;
        RenderGrid();
        Assert.That(HighlightedRow().DataContext, Is.SameAs(first));
        main.FindControl<TextBox>("SearchBox")!.Text = "";
        RenderGrid();
        Assert.That(HighlightedRow().DataContext, Is.SameAs(next));
        Assert.That(main.OwnedWindows, Is.Empty);

        grid.ScrollIntoView(sorted[100], null);
        RenderGrid();
        Assert.That(grid.GetVisualDescendants().OfType<DataGridRow>()
            .Any(r => r.Classes.Contains("lastViewed")), Is.False, "Recycled rows must not keep another package's highlight.");
        grid.ScrollIntoView(next, null);
        RenderGrid();
        Assert.That(HighlightedRow().DataContext, Is.SameAs(next));
        main.Close();

        DataGridRow HighlightedRow() => grid.GetVisualDescendants().OfType<DataGridRow>()
            .Single(r => r.Classes.Contains("lastViewed"));
    }

    [AvaloniaTest]
    public void SavingPendingReviewRemovesOnlyThatRowWithoutJumpingToTop()
    {
        var main = new MainWindow();
        main.Show();
        main.Load(_data);
        main.FindControl<ComboBox>("StatusFilter")!.SelectedIndex = 1;
        var grid = main.FindControl<DataGrid>("PackagesGrid")!;
        grid.Columns.Single(c => c.Header?.ToString() == "SKILL").Sort(ListSortDirection.Descending);
        RenderGrid();
        var view = grid.CollectionView!;
        var package = view.Cast<PackageReview>().ElementAt(100);
        grid.ScrollIntoView(package, null);
        RenderGrid();
        var vertical = grid.GetVisualDescendants().OfType<ScrollBar>().Single(b => b.Orientation == Orientation.Vertical);
        double y = vertical.Value;
        grid.SelectedItem = package;
        RenderGrid();
        var detail = main.OwnedWindows.OfType<ReviewWindow>().Single();
        detail.FindControl<ComboBox>("AgreeBox")!.SelectedIndex = 1;
        detail.FindControl<Button>("SaveButton")!.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        detail.Close();
        RenderGrid();
        Assert.That(grid.CollectionView, Is.SameAs(view));
        Assert.That(view.Cast<PackageReview>().Count(), Is.EqualTo(139));
        Assert.That(view.Cast<PackageReview>(), Does.Not.Contain(package));
        Assert.That(vertical.Value, Is.EqualTo(y).Within(0.5));
        Assert.That(main.FindControl<TextBlock>("PendingLabel")!.Text, Is.EqualTo("139"));
        main.Close();
    }

    private static void RenderGrid()
    {
        Dispatcher.UIThread.RunJobs();
        AvaloniaHeadlessPlatform.ForceRenderTimerTick();
        Dispatcher.UIThread.RunJobs();
    }

    [AvaloniaTest]
    public void DetailEditsSavesAndReloadsCopiedCsv()
    {
        var store = ReviewStore.Load(_data);
        foreach (var package in new[] { store.Packages.First(p => p.HasReviewRow), store.Packages.First(p => !p.HasReviewRow) })
        {
            var window = new ReviewWindow(store, package);
            window.Show();
            Assert.That(window.IsDirty, Is.False);
            window.FindControl<ComboBox>("AgreeBox")!.SelectedIndex = 2;
            Assert.That(window.FindControl<TextBox>("VerdictBox")!.IsEnabled, Is.True);
            window.FindControl<TextBox>("VerdictBox")!.Text = "risky";
            window.FindControl<TextBox>("CommentBox")!.Text = "UI test,\nкомментарий";
            Dispatcher.UIThread.RunJobs();
            Assert.That(window.IsDirty, Is.True);
            window.FindControl<Button>("SaveButton")!.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
            Assert.That(window.IsDirty, Is.False);
            Assert.That(window.FindControl<TextBlock>("NoReviewLabel")!.IsVisible, Is.False);
            var saved = ReviewStore.Load(_data).Packages.Single(p => p.Id == package.Id);
            Assert.That(saved.HasReviewRow, Is.True);
            Assert.That(saved.Agree, Is.EqualTo("no"));
            Assert.That(saved.YourVerdict, Is.EqualTo("risky"));
            Assert.That(saved.Comment, Is.EqualTo("UI test,\nкомментарий"));
            window.Close();
        }
    }

    [AvaloniaTest]
    public void DetailShowsRealSkillAndEnablesEditorForPackageWithoutReviewRow()
    {
        var store = ReviewStore.Load(_data);
        var package = store.Packages.First(p => !p.HasReviewRow);
        CopySkillFile(package);
        var window = new ReviewWindow(store, package);
        window.Show();
        Assert.That(window.FindControl<StackPanel>("EditorPanel")!.IsEnabled, Is.True);
        Assert.That(window.FindControl<Button>("SaveButton")!.IsEnabled, Is.True);
        Assert.That(window.FindControl<SelectableTextBlock>("OriginalVerdictLabel")!.Text, Is.EqualTo("No manual verdict"));
        Assert.That(window.FindControl<TextBox>("FileContent")!.Text, Does.Contain("│"));
        Assert.That(window.FindControl<TextBlock>("FilePathLabel")!.Text, Is.EqualTo("SKILL.md"));
        window.Close();
    }

    [AvaloniaTest]
    public void RenderMainAndDetailForVisualInspection()
    {
        var folder = Path.Combine(TestContext.CurrentContext.TestDirectory, "Screenshots");
        Directory.CreateDirectory(folder);
        var root = ReviewStore.Discover()!;
        var main = new MainWindow();
        main.Show();
        main.Load(root);
        Capture(main, Path.Combine(folder, "table.png"));
        var store = ReviewStore.Load(root);
        var detail = new ReviewWindow(store, store.Packages.First(p => p.HasReviewRow), 1, 140);
        detail.Show();
        Capture(detail, Path.Combine(folder, "scanners.png"));
        detail.FindControl<TabControl>("EvidenceTabs")!.SelectedIndex = 1;
        Capture(detail, Path.Combine(folder, "scanner-summary.png"));
        detail.FindControl<TabControl>("EvidenceTabs")!.SelectedIndex = 2;
        Capture(detail, Path.Combine(folder, "skill.png"));
        detail.Close();
        var unreviewedStore = ReviewStore.Load(_data);
        var unreviewedPackage = unreviewedStore.Packages.First(p => !p.HasReviewRow);
        CopySkillFile(unreviewedPackage);
        var unflagged = new ReviewWindow(unreviewedStore, unreviewedPackage, 1, 140);
        unflagged.Show();
        Capture(unflagged, Path.Combine(folder, "unflagged.png"));
        unflagged.Close();
        main.Close();

        static void Capture(Window window, string path)
        {
            Dispatcher.UIThread.RunJobs();
            AvaloniaHeadlessPlatform.ForceRenderTimerTick();
            foreach (var bar in window.GetVisualDescendants().OfType<ScrollBar>()
                .Where(b => b.Orientation == Orientation.Vertical && b.IsEffectivelyVisible))
            {
                Assert.That(bar.AllowAutoHide, Is.False, $"{bar.Name} must remain visible without pointer hover.");
                Assert.That(bar.IsExpanded, Is.True, $"{bar.Name} must use the expanded thumb.");
                Assert.That(bar.Bounds.Width, Is.GreaterThanOrEqualTo(16), $"{bar.Name} must be full width.");
            }
            using var image = window.CaptureRenderedFrame();
            Assert.That(image, Is.Not.Null);
            image!.Save(path);
        }
    }

    private static void CopySkillFile(PackageReview package)
    {
        Directory.CreateDirectory(package.PackagePath);
        File.Copy(Path.Combine(ReviewStore.Discover()!, "packages", package.Id, "SKILL.md"),
            Path.Combine(package.PackagePath, "SKILL.md"));
    }
}
