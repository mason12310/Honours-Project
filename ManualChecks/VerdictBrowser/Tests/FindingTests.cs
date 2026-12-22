using System.Text;
using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.Interactivity;
using Avalonia.Threading;
using Avalonia.VisualTree;
using NUnit.Framework;
using VerdictBrowser.Data;

namespace VerdictBrowser.Tests;

[TestFixture]
public class FindingTests
{
    [Test]
    public void LoadsDetailedResultsWithCountsAndDuplicateProvenance()
    {
        var store = ReviewStore.Load(ReviewStore.Discover()!);
        Assert.That(store.HasDetailedResults, Is.True);
        Assert.That(store.Packages, Has.Count.EqualTo(140));
        var findings = store.Packages.SelectMany(p => p.Findings).ToList();
        Assert.That(findings.Sum(f => f.Occurrences), Is.EqualTo(2113));
        Assert.That(findings, Has.Count.EqualTo(2089));
        foreach (var (scanner, expected) in new[] { ("Cisco", 637), ("SkillSieve", 152), ("SkillSpector", 1324) })
            Assert.That(findings.Where(f => f.Scanner == scanner).Sum(f => f.Occurrences), Is.EqualTo(expected));
        Assert.That(findings.SelectMany(f => f.SourceRecords).Distinct().Count(), Is.EqualTo(2113));
        Assert.That(findings.Any(f => f.Line == null), Is.True);
        Assert.That(findings.Where(f => f.Scanner == "SkillSieve").All(f => f.SeverityDisplay == "Unspecified"), Is.True);
        var missing = store.Packages.Single(p => p.Id == "739cc3d6ce56b50e2e78c5d2");
        Assert.That(missing.DataWarning, Does.Contain("SkillSieve"));
        Assert.That(missing.DataWarning, Does.Contain("no finding records"));
        Assert.That(store.Packages.Where(p => p.FullSummary["our_verdict"] == "not flagged").Sum(p => p.FindingCount), Is.EqualTo(239));
    }

    [TestCase("0")]
    [TestCase("-1")]
    [TestCase("abc")]
    public void RejectsInvalidFindingLines(string line)
    {
        string csv = "package_id,scanner,severity,rule,category,title_or_explanation,file,line,snippet\na,Cisco,HIGH,r,c,d,SKILL.md," + line + ",s";
        Assert.Throws<InvalidDataException>(() => ScannerFinding.Load(CsvDocument.Parse(Encoding.UTF8.GetBytes(csv))));
    }

    [AvaloniaTest]
    public void SelectingFindingHighlightsReportedLineAndFiltersDoNotHideUnspecified()
    {
        var store = ReviewStore.Load(ReviewStore.Discover()!);
        var package = store.Packages.Single(p => p.Id == "024d4348384357791ccfcaac");
        var window = new ReviewWindow(store, package);
        window.Show();
        var grid = window.FindControl<DataGrid>("FindingsGrid")!;
        var finding = package.Findings.First(f => f.Scanner == "Cisco" && f.Rule == "DATA_EXFIL_HTTP_POST" && f.Line.HasValue);
        grid.SelectedItem = finding;
        Dispatcher.UIThread.RunJobs();
        var code = window.FindControl<TextBox>("FindingCode")!;
        Assert.That(code.SelectedText.TrimStart(), Does.StartWith(finding.Line + "  │"));
        var scroll = code.GetVisualDescendants().OfType<ScrollViewer>().First();
        Assert.That(scroll.Offset.Y + scroll.Viewport.Height, Is.GreaterThan((finding.Line!.Value + 2) * code.LineHeight),
            "The reviewer should see context after the highlighted line as well as before it.");
        Assert.That(window.FindControl<SelectableTextBlock>("FindingLocation")!.Text, Does.Contain(finding.File));
        Assert.That(window.FindControl<TextBlock>("FindingProvenance")!.Text, Does.Contain("all_findings.csv"));
        window.FindControl<Button>("BrowseFindingButton")!.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        Dispatcher.UIThread.RunJobs();
        Assert.That(window.FindControl<TabControl>("EvidenceTabs")!.SelectedIndex, Is.EqualTo(2));
        Assert.That(window.FindControl<TextBlock>("FilePathLabel")!.Text, Is.EqualTo(finding.File));
        Assert.That(window.FindControl<TextBox>("FileContent")!.SelectedText.TrimStart(), Does.StartWith(finding.Line + "  │"));
        window.FindControl<ComboBox>("FindingScannerFilter")!.SelectedIndex = 2;
        Assert.That(grid.ItemsSource.Cast<ScannerFinding>().All(f => f.Scanner == "SkillSieve"), Is.True);
        window.FindControl<ComboBox>("FindingSeverityFilter")!.SelectedIndex = 6;
        Assert.That(grid.ItemsSource.Cast<ScannerFinding>().Any(), Is.True);
        window.FindControl<ComboBox>("FindingSeverityFilter")!.SelectedIndex = 1;
        Assert.That(grid.ItemsSource.Cast<ScannerFinding>(), Is.Empty);
        Assert.That(code.Text, Does.Contain("Select a finding"));
        window.Close();
    }

    [AvaloniaTest]
    public void FindingWithoutLineDoesNotSelectAnInventedLocation()
    {
        var store = ReviewStore.Load(ReviewStore.Discover()!);
        var package = store.Packages.First(p => p.Findings.Any(f => f.Line == null));
        var window = new ReviewWindow(store, package);
        window.Show();
        window.FindControl<DataGrid>("FindingsGrid")!.SelectedItem = package.Findings.First(f => f.Line == null);
        Dispatcher.UIThread.RunJobs();
        var code = window.FindControl<TextBox>("FindingCode")!;
        Assert.That(code.SelectionStart, Is.EqualTo(code.SelectionEnd));
        Assert.That(window.FindControl<TextBlock>("FindingLocationNote")!.Text, Does.Contain("did not provide a line"));
        window.Close();
    }
}
