using System.Globalization;
using Avalonia.Media;

namespace VerdictBrowser.Data;

public sealed class ScannerFinding
{
    public required string PackageId { get; init; }
    public required string Scanner { get; init; }
    public string Severity { get; init; } = "";
    public string Rule { get; init; } = "";
    public string Category { get; init; } = "";
    public string Explanation { get; init; } = "";
    public string File { get; init; } = "";
    public int? Line { get; init; }
    public string Snippet { get; init; } = "";
    public List<int> SourceRecords { get; } = [];
    public int Occurrences => SourceRecords.Count;
    public string Repeats => Occurrences > 1 ? $"×{Occurrences}" : "";
    public string SeverityDisplay => string.IsNullOrEmpty(Severity) ? "Unspecified" : Severity;
    public int SeverityRank => Severity.ToUpperInvariant() switch
    { "CRITICAL" => 0, "HIGH" => 1, "MEDIUM" => 2, "LOW" => 3, "INFO" => 4, _ => 5 };
    public IBrush SeverityBrush => Brush.Parse(SeverityRank switch
    { 0 => "#B4233A", 1 => "#B45309", 2 => "#8A640B", _ => "#475569" });
    public string RuleDisplay => string.IsNullOrWhiteSpace(Rule) ? Category : Rule;
    public string LineDisplay => Line?.ToString(CultureInfo.InvariantCulture) ?? "—";
    public string SnippetDisplay => Snippet.Replace("⏎", Environment.NewLine);
    public string SourceReference => "full_scanner_results/all_findings.csv · CSV record(s): " + string.Join(", ", SourceRecords);
    public string SearchText => string.Join(' ', Scanner, Severity, Rule, Category, Explanation, File, LineDisplay, Snippet);

    public static Dictionary<string, List<ScannerFinding>> Load(CsvDocument csv)
    {
        string[] fields = ["package_id", "scanner", "severity", "rule", "category", "title_or_explanation", "file", "line", "snippet"];
        foreach (string field in fields) csv.Column(field);
        Dictionary<string, ScannerFinding> unique = new(StringComparer.Ordinal);
        int recordNumber = 1;
        foreach (var row in csv.Rows)
        {
            recordNumber++;
            string Get(string field) => csv.Get(row, field);
            string id = Get("package_id"), scanner = Get("scanner");
            if (string.IsNullOrWhiteSpace(id) || string.IsNullOrWhiteSpace(scanner))
                throw new InvalidDataException($"all_findings.csv record {recordNumber}: package_id and scanner are required.");
            int? line = null;
            if (!string.IsNullOrWhiteSpace(Get("line")))
            {
                if (!int.TryParse(Get("line"), NumberStyles.None, CultureInfo.InvariantCulture, out int parsed) || parsed <= 0)
                    throw new InvalidDataException($"all_findings.csv record {recordNumber}: invalid line number.");
                line = parsed;
            }
            // Group identical exported fields without losing reported counts or provenance.
            string key = System.Text.Json.JsonSerializer.Serialize(fields.Select(Get));
            if (!unique.TryGetValue(key, out var finding))
            {
                finding = new ScannerFinding { PackageId = id, Scanner = scanner, Severity = Get("severity"),
                    Rule = Get("rule"), Category = Get("category"), Explanation = Get("title_or_explanation"),
                    File = Get("file"), Line = line, Snippet = Get("snippet") };
                unique.Add(key, finding);
            }
            finding.SourceRecords.Add(recordNumber);
        }
        return unique.Values.GroupBy(f => f.PackageId).ToDictionary(g => g.Key,
            g => g.OrderBy(f => f.SeverityRank).ThenBy(f => f.Scanner).ThenBy(f => f.File).ThenBy(f => f.Line).ToList());
    }
}
