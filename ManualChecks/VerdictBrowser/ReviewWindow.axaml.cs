using Avalonia;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Interactivity;
using Avalonia.Media;
using Avalonia.Threading;
using Avalonia.VisualTree;
using VerdictBrowser.Data;

namespace VerdictBrowser;

public partial class ReviewWindow : Window
{
    private readonly ReviewStore _store = null!;
    private readonly PackageReview _package = null!;
    private bool _ready, _allowClose, _confirming;
    private string _baseline = "";
    public bool IsDirty => _ready && Snapshot() != _baseline;

    public ReviewWindow() => InitializeComponent();

    public ReviewWindow(ReviewStore store, PackageReview package, int position = 1, int count = 1) : this()
    {
        _store = store;
        _package = package;
        Title = $"{package.Name} · Verdict Browser";
        NameLabel.Text = package.Name;
        IdLabel.Text = package.Id;
        RepositoryLabel.Text = package.Repository;
        PositionLabel.Text = $"{position} / {count}";
        OriginalVerdictLabel.Text = package.VerdictDisplay;
        OriginalReasonLabel.Text = package.OriginalReason;
        ManualSourceLabel.Text = $"Source: {package.ReferenceSource}\nflagged_by: {Display(package.FlaggedBy)}";
        ThresholdNote.IsVisible = package.OriginalVerdict.Equals("not flagged", StringComparison.OrdinalIgnoreCase);
        NoReviewLabel.IsVisible = !package.HasReviewRow;
        AgreeBox.SelectedIndex = package.Agree switch { "yes" => 1, "no" => 2, _ => 0 };
        VerdictBox.Text = package.YourVerdict;
        VerdictBox.IsEnabled = package.Agree == "no";
        CommentBox.Text = package.Comment;
        OurScannerLabel.Text = "our_scanner_label: " + Display(package.Value("our_scanner_label"));
        SetStatus(CiscoStatus, $"Flagged: {(package.CiscoFlagged ? "yes" : "no")} · findings: {Display(package.SummaryValue("cisco_findings"))}", package.CiscoFlagged);
        CiscoRules.Text = Findings(package.Value("cisco_high_critical_rules"));
        SetStatus(SieveStatus, $"Flagged: {(package.SieveFlagged ? "yes" : "no")} · score: {Display(package.SummaryValue("skillsieve_score"))} · findings: {Display(package.SummaryValue("skillsieve_findings"))}", package.SieveFlagged);
        SieveRules.Text = Findings(package.Value("skillsieve_evidence_categories"));
        SetStatus(SpectorStatus, $"{Display(package.SummaryValue("skillspector_recommendation"))} · score: {Display(package.SummaryValue("skillspector_score"))} · findings: {Display(package.SummaryValue("skillspector_findings"))}", package.SpectorFlagged);
        SpectorRules.Text = Findings(package.Value("skillspector_high_critical_issues"));
        ScannerSummary.Text = $"Flag decisions and scores: {(package.HasDetailedResults ? "full_scanner_results/per_skill_summary.csv" : "rq1_scanner_comparison/rq1_verdicts.csv")}\n\nrq1_verdicts.csv verdict: {Display(package.Value("verdict"))}\nsource: {Display(package.Value("verdict_source"))}\n\n{Display(package.Value("reason"))}";
        try
        {
            FilesTree.ItemsSource = PackageFiles.Tree(package.PackagePath);
            var skill = FindSkill();
            if (skill != null) { FilesTree.SelectedItem = skill; ShowFile(skill.RelativePath); }
            else { FilePathLabel.Text = "SKILL.md not found"; FileContent.Text = "Select a file in the tree on the left."; }
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException)
        { FileContent.Text = ex.Message; }
        _ready = true;
        _baseline = Snapshot();
        UpdateStatus();
        EvidenceWarningLabel.Text = package.DataWarning;
        EvidenceWarningLabel.IsVisible = package.DataWarning.Length > 0;
        RefreshFindings();
        Closing += OnClosing;
        KeyDown += async (_, e) =>
        {
            if (e.Key == Key.S && (e.KeyModifiers.HasFlag(KeyModifiers.Control) || e.KeyModifiers.HasFlag(KeyModifiers.Meta)))
            { e.Handled = true; await Save(); }
            else if (e.Key == Key.Escape) { e.Handled = true; await CloseSafely(); }
        };
    }

    private static string Display(string text) => string.IsNullOrEmpty(text) ? "—" : text;
    private static string Findings(string text) => string.IsNullOrWhiteSpace(text) ? "No findings recorded in the CSV." : text.Replace("; ", ";\n");
    private static void SetStatus(TextBlock target, string text, bool flagged)
    { target.Text = text; target.Foreground = Brush.Parse(flagged ? "#AD6D12" : "#218062"); }

    private static IEnumerable<FileNode> Flatten(IEnumerable<FileNode> nodes)
    {
        foreach (var node in nodes)
        {
            yield return node;
            foreach (var child in Flatten(node.Children)) yield return child;
        }
    }

    private string Agreement => AgreeBox.SelectedIndex switch { 1 => "yes", 2 => "no", _ => "" };
    private string Snapshot() => System.Text.Json.JsonSerializer.Serialize(new[] { Agreement, VerdictBox.Text ?? "", CommentBox.Text ?? "" });
    private void AnswerChanged(object? sender, RoutedEventArgs e)
    {
        if (!_ready) return;
        VerdictBox.IsEnabled = Agreement == "no";
        UpdateStatus();
    }
    private void UpdateStatus() => SaveStatusLabel.Text = IsDirty ? "Unsaved changes" : "Save your review · Ctrl / ⌘ + S";

    private async Task<bool> Save()
    {
        try
        {
            _store.Save(_package, Agreement, VerdictBox.Text ?? "", CommentBox.Text ?? "");
            VerdictBox.Text = _package.YourVerdict;
            _baseline = Snapshot();
            NoReviewLabel.IsVisible = false;
            ManualSourceLabel.Text = $"reviewer_check.csv · flagged_by: {Display(_package.FlaggedBy)}";
            SaveStatusLabel.Text = "Saved · previous version: reviewer_check.csv.bak";
            return true;
        }
        catch (Exception ex) { await Dialogs.Error(this, ex.Message); return false; }
    }

    private async void SaveClick(object? sender, RoutedEventArgs e) => await Save();
    private async void NextClick(object? sender, RoutedEventArgs e)
    {
        if (await Save()) { _allowClose = true; Close("next"); }
    }
    private async void BackClick(object? sender, RoutedEventArgs e) => await CloseSafely();
    private async Task CloseSafely()
    {
        if (_confirming) return;
        _confirming = true;
        try
        {
            if (!IsDirty || await Dialogs.ConfirmDiscard(this)) { _allowClose = true; Close(); }
        }
        finally { _confirming = false; }
    }
    private async void OnClosing(object? sender, WindowClosingEventArgs e)
    {
        if (_allowClose || !IsDirty) return;
        e.Cancel = true;
        await CloseSafely();
    }

    private void ShowSkillClick(object? sender, RoutedEventArgs e)
    {
        EvidenceTabs.SelectedIndex = 2;
        var skill = FindSkill();
        if (skill != null) { FilesTree.SelectedItem = skill; ShowFile(skill.RelativePath); }
    }
    private FileNode? FindSkill() => Flatten(FilesTree.ItemsSource as IEnumerable<FileNode> ?? [])
        .Where(n => !n.IsDirectory && Path.GetFileName(n.RelativePath).Equals("SKILL.md", StringComparison.OrdinalIgnoreCase))
        .OrderBy(n => n.RelativePath.Equals("SKILL.md", StringComparison.OrdinalIgnoreCase) ? 0 : 1)
        .ThenBy(n => n.RelativePath.Length).FirstOrDefault();
    private void FileSelected(object? sender, SelectionChangedEventArgs e)
    {
        if (FilesTree.SelectedItem is FileNode { IsDirectory: false } node) ShowFile(node.RelativePath);
    }
    private void ShowFile(string relative, int? line = null)
    {
        FilePathLabel.Text = relative;
        try { FileContent.Text = PackageFiles.ReadText(_package.PackagePath, relative); }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException)
        { FileContent.Text = ex.Message; }
        FileContent.CaretIndex = 0;
        if (line.HasValue) SelectSourceLine(FileContent, line.Value);
    }
    private void FindClick(object? sender, RoutedEventArgs e) => FindNext();
    private void FindKeyDown(object? sender, KeyEventArgs e)
    { if (e.Key == Key.Enter) { FindNext(); e.Handled = true; } }
    private void FindNext()
    {
        var query = FindBox.Text;
        var text = FileContent.Text ?? "";
        if (string.IsNullOrEmpty(query)) return;
        int start = Math.Min(Math.Max(FileContent.SelectionStart, FileContent.SelectionEnd), text.Length);
        int found = text.IndexOf(query, start, StringComparison.OrdinalIgnoreCase);
        if (found < 0) found = text.IndexOf(query, StringComparison.OrdinalIgnoreCase);
        if (found < 0) { SaveStatusLabel.Text = "Text not found in the current file."; return; }
        FileContent.Focus();
        FileContent.CaretIndex = found + query.Length;
        FileContent.SelectionStart = found;
        FileContent.SelectionEnd = found + query.Length;
    }

    private void FindingFilterChanged(object? sender, RoutedEventArgs e)
    { if (_ready) RefreshFindings(); }

    private void RefreshFindings()
    {
        var selected = FindingsGrid.SelectedItem as ScannerFinding;
        string? scanner = FindingScannerFilter.SelectedIndex > 0 ? (FindingScannerFilter.SelectedItem as ComboBoxItem)?.Content?.ToString() : null;
        string? severity = FindingSeverityFilter.SelectedIndex > 0 ? (FindingSeverityFilter.SelectedItem as ComboBoxItem)?.Content?.ToString() : null;
        var words = (FindingSearchBox.Text ?? "").Split(' ', StringSplitOptions.RemoveEmptyEntries);
        var rows = _package.Findings.Where(f => scanner == null || f.Scanner == scanner)
            .Where(f => severity == null || f.SeverityDisplay == severity)
            .Where(f => words.All(w => f.SearchText.Contains(w, StringComparison.OrdinalIgnoreCase))).ToList();
        FindingsGrid.ItemsSource = rows;
        NoFindingsLabel.IsVisible = rows.Count == 0;
        NoFindingsLabel.Text = _package.HasDetailedResults ? "No findings match these filters." : "Detailed export not loaded. See Scanner summary.";
        FindingCountLabel.Text = _package.HasDetailedResults
            ? $"{rows.Count} of {_package.Findings.Count} unique findings · {rows.Sum(f => f.Occurrences)} of {_package.FindingCount} report rows · source: all_findings.csv"
            : "Detailed results unavailable: add full_scanner_results/per_skill_summary.csv and all_findings.csv.";
        FindingsGrid.SelectedItem = selected != null && rows.Contains(selected) ? selected : rows.FirstOrDefault();
        if (FindingsGrid.SelectedItem == null)
        {
            FindingHeading.Text = "No finding selected";
            FindingRuleLabel.Text = FindingDescription.Text = FindingSnippet.Text = FindingProvenance.Text = "";
            FindingLocation.Text = FindingLocationNote.Text = "";
            FindingCode.Text = "Select a finding, or open Skill files to inspect the package.";
            BrowseFindingButton.IsEnabled = false;
        }
    }

    private void FindingSelected(object? sender, SelectionChangedEventArgs e)
    {
        if (FindingsGrid.SelectedItem is not ScannerFinding finding) return;
        FindingHeading.Text = $"{finding.Scanner} · {finding.SeverityDisplay}";
        FindingHeading.Foreground = finding.SeverityBrush;
        FindingRuleLabel.Text = $"Rule: {Display(finding.Rule)}\nCategory: {Display(finding.Category)}";
        FindingDescription.Text = string.IsNullOrWhiteSpace(finding.Explanation) ? "No description provided by the scanner export. Use the category, snippet and source context." : finding.Explanation;
        FindingSnippet.Text = string.IsNullOrWhiteSpace(finding.Snippet) ? "No snippet provided by the scanner export." : finding.SnippetDisplay;
        FindingProvenance.Text = finding.SourceReference + (finding.Occurrences > 1 ? $"\nReported {finding.Occurrences} times; identical rows grouped." : "");
        FindingLocation.Text = finding.File + (finding.Line.HasValue ? $" · line {finding.Line}" : " · no line reported");
        BrowseFindingButton.IsEnabled = false;
        try
        {
            FindingCode.Text = PackageFiles.ReadText(_package.PackagePath, finding.File);
            FindingCode.CaretIndex = FindingCode.SelectionStart = FindingCode.SelectionEnd = 0;
            BrowseFindingButton.IsEnabled = true;
            if (!finding.Line.HasValue)
                FindingLocationNote.Text = "The scanner did not provide a line number. File opened at the beginning.";
            else if (!SelectSourceLine(FindingCode, finding.Line.Value))
                FindingLocationNote.Text = "Reported line is outside the current file. The local source may differ from the scanned version.";
            else
                FindingLocationNote.Text = finding.Scanner == "SkillSieve"
                    ? "Scanner-reported line highlighted. SkillSieve lines can be offset; compare the snippet with the surrounding code."
                    : "Scanner-reported line highlighted in the local source. Check the surrounding code.";
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidDataException or ArgumentException)
        {
            FindingCode.Text = ex.Message;
            FindingLocationNote.Text = "Source preview unavailable. The exported finding is still shown on the left.";
        }
    }

    private void BrowseFindingClick(object? sender, RoutedEventArgs e)
    {
        if (FindingsGrid.SelectedItem is not ScannerFinding finding) return;
        EvidenceTabs.SelectedIndex = 2;
        var node = Flatten(FilesTree.ItemsSource as IEnumerable<FileNode> ?? [])
            .FirstOrDefault(n => !n.IsDirectory && n.RelativePath.Replace('\\', '/') == finding.File.Replace('\\', '/'));
        if (node != null) FilesTree.SelectedItem = node;
        ShowFile(finding.File, finding.Line);
    }

    private static bool SelectSourceLine(TextBox box, int line)
    {
        var text = box.Text ?? "";
        if (line < 1) return false;
        int start = 0;
        for (int i = 1; i < line; i++)
        {
            int newline = text.IndexOf('\n', start);
            if (newline < 0) return false;
            start = newline + 1;
        }
        int end = text.IndexOf('\n', start);
        if (end < 0) end = text.Length;
        if (end > start && text[end - 1] == '\r') end--;
        box.CaretIndex = end;
        box.SelectionStart = start;
        box.SelectionEnd = end;
        Dispatcher.UIThread.Post(() =>
        {
            if (box.Text != text || !box.IsEffectivelyVisible) return;
            box.UpdateLayout();
            if (line - 1 >= box.GetLineCount()) return;
            box.ScrollToLine(line - 1);
            var scroll = box.GetVisualDescendants().OfType<ScrollViewer>().FirstOrDefault();
            if (scroll != null)
            {
                double target = (line - 1) * box.LineHeight - scroll.Viewport.Height / 3;
                double maximum = Math.Max(0, scroll.Extent.Height - scroll.Viewport.Height);
                scroll.Offset = new Vector(0, Math.Clamp(target, 0, maximum));
            }
        }, DispatcherPriority.Loaded);
        return true;
    }
}
