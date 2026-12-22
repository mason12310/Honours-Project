using System.ComponentModel;
using System.Security.Cryptography;
using System.Text.Json;

namespace VerdictBrowser.Data;

public sealed class PackageReview : INotifyPropertyChanged
{
    private string _agree = "", _yourVerdict = "";
    public event PropertyChangedEventHandler? PropertyChanged;
    public int Number { get; init; }
    public required string Id { get; init; }
    public string Name { get; init; } = "";
    public string Repository { get; init; } = "";
    public required string PackagePath { get; init; }
    public Dictionary<string, string> Scanner { get; init; } = [];
    public Dictionary<string, string> FullSummary { get; init; } = [];
    public List<ScannerFinding> Findings { get; init; } = [];
    public bool HasDetailedResults { get; init; }
    public bool HasReviewRow { get; set; }
    public string OriginalVerdict { get; init; } = "";
    public string OriginalReason { get; init; } = "";
    public string FlaggedBy { get; init; } = "";
    public string Agree
    {
        get => _agree;
        set
        {
            if (_agree == value) return;
            _agree = value;
            Notify(nameof(Agree), nameof(IsReviewed), nameof(IsPending), nameof(ReviewStatus), nameof(YourVerdictDisplay));
        }
    }
    public string YourVerdict
    {
        get => _yourVerdict;
        set
        {
            if (_yourVerdict == value) return;
            _yourVerdict = value;
            Notify(nameof(YourVerdict), nameof(YourVerdictDisplay));
        }
    }
    public string Comment { get; set; } = "";
    public bool IsReviewed => Agree is "yes" or "no";
    public bool IsPending => !IsReviewed;
    public string ReviewStatus => Agree switch
    {
        "yes" => "Agree", "no" => "Disagree", _ => "Pending review"
    };
    public string YourVerdictDisplay => !string.IsNullOrWhiteSpace(YourVerdict) ? YourVerdict
        : Agree == "yes" ? "Agree" : "—";
    private void Notify(params string[] names)
    {
        foreach (var name in names) PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(name));
    }
    public string VerdictDisplay => OriginalVerdict.Equals("not flagged", StringComparison.OrdinalIgnoreCase)
        ? "No manual verdict" : string.IsNullOrWhiteSpace(OriginalVerdict) ? "—" : OriginalVerdict;
    public bool CiscoFlagged => SummaryValue("cisco_flagged", "cisco_unsafe") == "yes";
    public bool SieveFlagged => SummaryValue("skillsieve_flagged", "skillsieve_l1_suspicious") == "yes";
    public bool SpectorFlagged => SummaryValue("skillspector_recommendation") == "DO_NOT_INSTALL";
    public bool IsFlagged => CiscoFlagged || SieveFlagged || SpectorFlagged;
    public string Cisco => CiscoFlagged ? "FLAG" : "—";
    public string Sieve => SieveFlagged ? "FLAG" : "—";
    public string Spector => $"{SummaryValue("skillspector_recommendation")} · {SummaryValue("skillspector_score")}";
    public int FindingCount => Findings.Sum(f => f.Occurrences);
    public string FindingCountDisplay => HasDetailedResults ? FindingCount.ToString() : "—";
    public string MissingEvidence => string.Join("; ", new[]
    {
        CiscoFlagged && Findings.All(f => f.Scanner != "Cisco") ? "Cisco" : null,
        SieveFlagged && Findings.All(f => f.Scanner != "SkillSieve") ? "SkillSieve" : null,
        SpectorFlagged && Findings.All(f => f.Scanner != "SkillSpector") ? "SkillSpector" : null
    }.Where(s => s != null));
    public string DataWarning { get; set; } = "";
    public string ReferenceSource { get; set; } = "reviewer_check.csv";
    public string SummaryValue(string key, string? legacyKey = null) => FullSummary.TryGetValue(key, out var value) ? value : Value(legacyKey ?? key);
    public string Value(string key) => Scanner.GetValueOrDefault(key, "");
    public string SearchText => string.Join(' ', new[] { Id, Name, Repository, OriginalVerdict, VerdictDisplay,
        OriginalReason, FlaggedBy, Agree, YourVerdict, Comment }.Concat(Scanner.Values).Concat(FullSummary.Values).Concat(Findings.Select(f => f.SearchText)));
}

public sealed class ReviewStore
{
    public const string AgreeColumn = "do_you_agree (yes/no)";
    public const string VerdictColumn = "your_verdict (if no)";
    public const string CommentColumn = "your_comment";
    private byte[] _originalBytes = [];
    private CsvDocument _reviewCsv = null!;
    private Dictionary<string, CsvDocument.Record> _reviewRows = [];
    public string Root { get; private init; } = "";
    public string ReviewPath { get; private init; } = "";
    public List<PackageReview> Packages { get; } = [];
    public bool HasDetailedResults { get; private set; }

    public static string? Discover(string? argument = null)
    {
        if (argument != null) return ResolveRoot(argument);
        foreach (string start in new[] { Environment.CurrentDirectory, AppContext.BaseDirectory })
            for (var dir = new DirectoryInfo(start); dir != null; dir = dir.Parent)
                foreach (string candidate in new[] { dir.FullName, Path.Combine(dir.FullName, "DataSlice01"),
                    Path.Combine(dir.FullName, "SkillsCheck", "DataSlice01") })
                    if (ResolveRoot(candidate) is { } root) return root;
        return null;
    }

    private static string? ResolveRoot(string path)
    {
        path = Path.GetFullPath(path);
        if (File.Exists(Path.Combine(path, "rq1_scanner_comparison", "reviewer_check.csv"))) return path;
        if (File.Exists(Path.Combine(path, "reviewer_check.csv"))) return Directory.GetParent(path)?.FullName;
        return null;
    }

    public static ReviewStore Load(string root)
    {
        root = ResolveRoot(root) ?? throw new DirectoryNotFoundException("Choose DataSlice01 containing packages and rq1_scanner_comparison.");
        var store = new ReviewStore { Root = root,
            ReviewPath = Path.Combine(root, "rq1_scanner_comparison", "reviewer_check.csv") };
        store._originalBytes = File.ReadAllBytes(store.ReviewPath);
        store._reviewCsv = CsvDocument.Parse(store._originalBytes);
        var scanner = CsvDocument.Parse(File.ReadAllBytes(Path.Combine(root, "rq1_scanner_comparison", "rq1_verdicts.csv")));
        foreach (var column in new[] { "package_id", "flagged_by", "our_verdict", "our_reason", AgreeColumn, VerdictColumn, CommentColumn })
            store._reviewCsv.Column(column);
        foreach (var column in new[] { "package_id", "our_scanner_label", "cisco_unsafe", "cisco_high_critical_rules",
            "skillsieve_l1_suspicious", "skillsieve_evidence_categories", "skillspector_recommendation",
            "skillspector_score", "skillspector_high_critical_issues", "verdict", "verdict_source", "reason" })
            scanner.Column(column);
        store._reviewRows = Index(store._reviewCsv);
        var scans = Index(scanner);
        CsvDocument? fullSummary = null;
        Dictionary<string, CsvDocument.Record> fullRows = [];
        Dictionary<string, List<ScannerFinding>> findings = [];
        string fullFolder = Path.Combine(root, "full_scanner_results");
        if (Directory.Exists(fullFolder))
        {
            fullSummary = CsvDocument.Parse(File.ReadAllBytes(Path.Combine(fullFolder, "per_skill_summary.csv")));
            foreach (string column in new[] { "package_id", "cisco_flagged", "cisco_findings", "skillsieve_flagged",
                "skillsieve_score", "skillsieve_findings", "skillspector_recommendation", "skillspector_score", "skillspector_findings", "our_verdict" })
                fullSummary.Column(column);
            fullRows = Index(fullSummary);
            findings = ScannerFinding.Load(CsvDocument.Parse(File.ReadAllBytes(Path.Combine(fullFolder, "all_findings.csv"))));
            if (findings.Keys.Any(id => !fullRows.ContainsKey(id)))
                throw new InvalidDataException("all_findings.csv contains a package_id missing from per_skill_summary.csv.");
            store.HasDetailedResults = true;
        }
        var packageIds = (fullSummary != null ? fullRows.Keys : scans.Keys).Union(store._reviewRows.Keys);
        foreach (var id in packageIds.Order(StringComparer.Ordinal))
        {
            var path = PackageFiles.ResolvePackage(root, id);
            string name = id, repository = "";
            try
            {
                var metadata = PackageFiles.ReadText(path, "metadata.json", false);
                using var json = JsonDocument.Parse(metadata);
                if (json.RootElement.TryGetProperty("skill_name", out var n)) name = n.GetString() ?? id;
                if (json.RootElement.TryGetProperty("repository", out var r)) repository = r.GetString() ?? "";
            }
            catch (Exception e) when (e is IOException or UnauthorizedAccessException or JsonException or InvalidDataException) { }
            var review = store._reviewRows.GetValueOrDefault(id);
            var scan = scans.GetValueOrDefault(id);
            string R(string key) => review == null ? "" : store._reviewCsv.Get(review, key);
            string S(string key) => scan == null ? "" : scanner.Get(scan, key);
            var fullRow = fullRows.GetValueOrDefault(id);
            var full = fullRow == null ? new Dictionary<string, string>() : fullSummary!.Headers.Select((h, i) => (h, fullRow.Values[i])).ToDictionary(x => x.h, x => x.Item2);
            string F(string key, string legacyKey) => full.GetValueOrDefault(key, S(legacyKey));
            var flaggedBy = string.Join("; ", new[]
            {
                F("cisco_flagged", "cisco_unsafe") == "yes" ? "Cisco" : null,
                F("skillsieve_flagged", "skillsieve_l1_suspicious") == "yes" ? "SkillSieve" : null,
                F("skillspector_recommendation", "skillspector_recommendation") == "DO_NOT_INSTALL" ? "SkillSpector" : null
            }.Where(s => s != null));
            store.Packages.Add(new PackageReview
            {
                Number = store.Packages.Count + 1,
                Id = id, Name = name, Repository = repository, PackagePath = path, HasReviewRow = review != null,
                OriginalVerdict = review != null ? R("our_verdict") : full.GetValueOrDefault("our_verdict", S("verdict")),
                OriginalReason = review != null ? R("our_reason") : S("reason"),
                FlaggedBy = review != null ? R("flagged_by") : flaggedBy,
                ReferenceSource = review != null ? "reviewer_check.csv" : fullRow != null ? "full_scanner_results/per_skill_summary.csv" : "rq1_scanner_comparison/rq1_verdicts.csv",
                FullSummary = full, Findings = findings.GetValueOrDefault(id, []), HasDetailedResults = fullRow != null,
                Agree = R(AgreeColumn), YourVerdict = R(VerdictColumn), Comment = R(CommentColumn),
                Scanner = scan == null ? [] : scanner.Headers.Select((h, i) => (h, scan.Values[i])).ToDictionary(x => x.h, x => x.Item2)
            });
            var package = store.Packages[^1];
            if (fullRow != null)
            {
                List<string> warnings = [];
                foreach (var (scannerName, countColumn) in new[] { ("Cisco", "cisco_findings"), ("SkillSieve", "skillsieve_findings"), ("SkillSpector", "skillspector_findings") })
                {
                    if (!int.TryParse(full[countColumn], out int expected) || expected < 0)
                        throw new InvalidDataException($"Invalid {countColumn} for {id}.");
                    int actual = package.Findings.Where(f => f.Scanner == scannerName).Sum(f => f.Occurrences);
                    if (actual != expected) warnings.Add($"{scannerName}: summary reports {expected} findings, export contains {actual}.");
                }
                if (package.MissingEvidence.Length > 0) warnings.Add($"Flagged with no finding records: {package.MissingEvidence}. The export does not explain this flag.");
                package.DataWarning = string.Join(" ", warnings);
            }
        }
        return store;
    }

    private static Dictionary<string, CsvDocument.Record> Index(CsvDocument csv)
    {
        Dictionary<string, CsvDocument.Record> result = new(StringComparer.Ordinal);
        foreach (var row in csv.Rows)
        {
            var id = csv.Get(row, "package_id");
            if (string.IsNullOrWhiteSpace(id) || !result.TryAdd(id, row))
                throw new InvalidDataException($"Empty or duplicate package_id: {id}");
        }
        return result;
    }

    public void Save(PackageReview package, string agree, string verdict, string comment)
    {
        if (!Packages.Contains(package)) throw new InvalidOperationException("This package does not belong to the loaded dataset.");
        if (agree is not ("yes" or "no")) throw new InvalidOperationException("Select yes or no.");
        if (agree == "no" && string.IsNullOrWhiteSpace(verdict)) throw new InvalidOperationException("Enter your verdict when selecting no.");
        // Build a separate document so a failed write cannot leave dirty in-memory CSV state.
        var updated = CsvDocument.Parse(_originalBytes);
        var row = updated.Rows.SingleOrDefault(r => updated.Get(r, "package_id") == package.Id)
            ?? updated.Append(new Dictionary<string, string> { ["package_id"] = package.Id, ["flagged_by"] = package.FlaggedBy,
                ["our_verdict"] = package.OriginalVerdict, ["our_reason"] = package.OriginalReason });
        row.Set(updated.Column(AgreeColumn), agree);
        row.Set(updated.Column(VerdictColumn), agree == "no" ? verdict.Trim() : "");
        row.Set(updated.Column(CommentColumn), comment);
        var bytes = updated.ToBytes();
        string temp = ReviewPath + "." + Guid.NewGuid().ToString("N") + ".tmp";
        try
        {
            using (var stream = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                stream.Write(bytes);
                stream.Flush(true);
            }
            // Check immediately before replacing: never silently overwrite an externally edited CSV.
            if (!SHA256.HashData(File.ReadAllBytes(ReviewPath)).SequenceEqual(SHA256.HashData(_originalBytes)))
                throw new IOException("reviewer_check.csv was changed by another application. Copy your unsaved review and click Reload.");
            File.Replace(temp, ReviewPath, ReviewPath + ".bak");
        }
        finally { if (File.Exists(temp)) File.Delete(temp); }
        _originalBytes = bytes;
        _reviewCsv = updated;
        _reviewRows = Index(updated);
        package.HasReviewRow = true;
        package.ReferenceSource = "reviewer_check.csv";
        package.Agree = agree;
        package.YourVerdict = agree == "no" ? verdict.Trim() : "";
        package.Comment = comment;
    }
}
