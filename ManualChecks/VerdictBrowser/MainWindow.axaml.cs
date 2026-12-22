using System.Collections.ObjectModel;
using Avalonia.Controls;
using Avalonia.Interactivity;
using Avalonia.Platform.Storage;
using Avalonia.VisualTree;
using VerdictBrowser.Data;

namespace VerdictBrowser;

public partial class MainWindow : Window
{
    private ReviewStore? _store;
    private readonly ObservableCollection<PackageReview> _visibleRows = [];
    private string? _lastOpenedId, _highlightedId;
    private bool _ready, _opening;

    public MainWindow()
    {
        InitializeComponent();
        PackagesGrid.ItemsSource = _visibleRows;
        PackagesGrid.LoadingRow += (_, e) => HighlightRow(e.Row);
        PackagesGrid.CollectionView!.CollectionChanged += (_, _) => UpdateHighlight();
        _ready = true;
        Opened += async (_, _) =>
        {
            try
            {
                var root = ReviewStore.Discover(Program.DatasetArgument);
                if (root != null) Load(root);
                else StatusLabel.Text = "CSV files not found. Click Open dataset and choose DataSlice01.";
            }
            catch (Exception ex) { await Dialogs.Error(this, ex.Message); }
        };
    }

    public void Load(string root)
    {
        // Do not discard the currently loaded dataset unless the replacement loaded successfully.
        var next = ReviewStore.Load(root);
        if (_store?.Root != next.Root) _lastOpenedId = null;
        _store = next;
        DatasetLabel.Text = next.Root;
        Refresh();
    }

    private void Refresh()
    {
        if (!_ready || _store == null) return;
        TotalLabel.Text = _store.Packages.Count.ToString();
        int done = _store.Packages.Count(p => p.IsReviewed);
        FindingsLabel.Text = _store.HasDetailedResults ? _store.Packages.Sum(p => p.FindingCount).ToString() : "—";
        PendingLabel.Text = _store.Packages.Count(p => p.IsPending).ToString();
        ReviewedLabel.Text = done.ToString();
        var query = (SearchBox.Text ?? "").Trim();
        var words = query.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        var rows = _store.Packages.Where(p => words.All(w => p.SearchText.Contains(w, StringComparison.OrdinalIgnoreCase)))
            .Where(p => StatusFilter.SelectedIndex switch
            {
                1 => p.IsPending, 2 => p.IsReviewed, 3 => p.Agree == "yes", 4 => p.Agree == "no",
                5 => p.IsFlagged, 6 => !p.IsFlagged, _ => true
            })
            .Where(p => VerdictFilter.SelectedIndex <= 0 || p.VerdictDisplay == (VerdictFilter.SelectedItem as ComboBoxItem)?.Content?.ToString())
            .Where(p => ScannerFilter.SelectedIndex switch
            {
                1 => p.CiscoFlagged, 2 => p.SieveFlagged, 3 => p.SpectorFlagged, _ => true
            }).ToList();
        // Keep the collection and its sorted view alive when returning from a review.
        // Resetting ItemsSource also resets the grid's scroll position.
        for (int i = _visibleRows.Count - 1; i >= 0; i--)
            if (!rows.Contains(_visibleRows[i])) _visibleRows.RemoveAt(i);
        for (int i = 0; i < rows.Count; i++)
            if (i >= _visibleRows.Count || _visibleRows[i] != rows[i]) _visibleRows.Insert(i, rows[i]);
        EmptyLabel.IsVisible = rows.Count == 0;
        UpdateHighlight();
        StatusLabel.Text = $"Showing {rows.Count} of {_store.Packages.Count} · " + (_store.HasDetailedResults
            ? "Sources: per_skill_summary.csv + all_findings.csv · Answers: reviewer_check.csv"
            : "Detailed export not loaded · Answers: reviewer_check.csv");
    }

    private void FilterChanged(object? sender, RoutedEventArgs e) => Refresh();

    private void UpdateHighlight()
    {
        var rows = PackagesGrid.CollectionView?.Cast<PackageReview>().ToList();
        _highlightedId = (rows?.FirstOrDefault(p => p.Id == _lastOpenedId) ?? rows?.FirstOrDefault())?.Id;
        foreach (var row in PackagesGrid.GetVisualDescendants().OfType<DataGridRow>()) HighlightRow(row);
    }

    private void HighlightRow(DataGridRow row)
    {
        var package = row.DataContext as PackageReview;
        row.Classes.Set("lastViewed", package != null && package.Id == _highlightedId);
        row.Classes.Set("disagreed", package?.Agree == "no");
    }

    private async void RowSelected(object? sender, SelectionChangedEventArgs e)
    {
        if (_opening || _store == null || PackagesGrid.SelectedItem is not PackageReview package) return;
        _opening = true;
        try
        {
            // Capture the filtered/sorted queue so Save & next follows exactly the visible rows.
            var queue = PackagesGrid.CollectionView?.Cast<PackageReview>().ToList()
                ?? ((IEnumerable<PackageReview>)PackagesGrid.ItemsSource!).ToList();
            int index = queue.IndexOf(package);
            while (index >= 0 && index < queue.Count)
            {
                _lastOpenedId = queue[index].Id;
                UpdateHighlight();
                var detail = new ReviewWindow(_store, queue[index], index + 1, queue.Count);
                var action = await detail.ShowDialog<string?>(this);
                if (action != "next") break;
                index++;
            }
        }
        catch (Exception ex) { await Dialogs.Error(this, ex.Message); }
        finally
        {
            PackagesGrid.SelectedItem = null;
            Refresh();
            _opening = false;
        }
    }

    private async void OpenFolderClick(object? sender, RoutedEventArgs e)
    {
        var folders = await StorageProvider.OpenFolderPickerAsync(new FolderPickerOpenOptions
        { Title = "Choose DataSlice01", AllowMultiple = false });
        var path = folders.FirstOrDefault()?.TryGetLocalPath();
        if (path == null) return;
        try { Load(path); }
        catch (Exception ex) { await Dialogs.Error(this, ex.Message); }
    }

    private async void ReloadClick(object? sender, RoutedEventArgs e)
    {
        if (_store == null) return;
        try { Load(_store.Root); }
        catch (Exception ex) { await Dialogs.Error(this, ex.Message); }
    }
}
