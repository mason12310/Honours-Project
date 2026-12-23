using System.Text;

namespace VerdictBrowser.Data;

// Keep the original spelling/quoting of every field, including fields we do not edit.
public sealed class CsvDocument
{
    public sealed class Record(List<string> rawFields, List<string> values, string ending)
    {
        public List<string> RawFields { get; } = rawFields;
        public List<string> Values { get; } = values;
        public string Ending { get; set; } = ending;
        public void Set(int index, string value)
        {
            if (Values[index] == value) return;
            Values[index] = value;
            RawFields[index] = Escape(value);
        }
        public string Render() => string.Join(',', RawFields) + Ending;
    }

    public List<Record> Records { get; } = [];
    public IReadOnlyList<string> Headers => Records[0].Values;
    public IEnumerable<Record> Rows => Records.Skip(1).Where(r => r.Values.Any(v => v.Length > 0));
    public bool HasBom { get; private set; }
    public static readonly UTF8Encoding Utf8 = new(false, true);

    public static CsvDocument Parse(byte[] bytes)
    {
        var doc = new CsvDocument { HasBom = bytes.AsSpan().StartsWith(new byte[] { 239, 187, 191 }) };
        var text = Utf8.GetString(bytes, doc.HasBom ? 3 : 0, bytes.Length - (doc.HasBom ? 3 : 0));
        int i = 0;
        while (i < text.Length)
        {
            List<string> raw = [], values = [];
            string ending = "";
            while (true)
            {
                int start = i;
                var value = new StringBuilder();
                if (i < text.Length && text[i] == '"')
                {
                    i++;
                    bool closed = false;
                    while (i < text.Length)
                    {
                        char c = text[i++];
                        if (c != '"') { value.Append(c); continue; }
                        if (i < text.Length && text[i] == '"') { value.Append('"'); i++; }
                        else { closed = true; break; }
                    }
                    if (!closed) throw new InvalidDataException("CSV: unterminated quoted field.");
                    if (i < text.Length && text[i] is not (',' or '\r' or '\n'))
                        throw new InvalidDataException("CSV: unexpected character after a closing quote.");
                }
                else
                {
                    while (i < text.Length && text[i] is not (',' or '\r' or '\n'))
                    {
                        if (text[i] == '"') throw new InvalidDataException("CSV: quote inside an unquoted field.");
                        value.Append(text[i++]);
                    }
                }
                raw.Add(text[start..i]);
                values.Add(value.ToString());
                if (i == text.Length) break;
                if (text[i] == ',') { i++; continue; }
                int eol = i++;
                if (text[eol] == '\r' && i < text.Length && text[i] == '\n') i++;
                ending = text[eol..i];
                break;
            }
            doc.Records.Add(new Record(raw, values, ending));
        }
        if (doc.Records.Count == 0) throw new InvalidDataException("The CSV file is empty.");
        if (doc.Headers.Distinct(StringComparer.Ordinal).Count() != doc.Headers.Count)
            throw new InvalidDataException("The CSV contains duplicate column names.");
        foreach (var row in doc.Rows)
            if (row.Values.Count != doc.Headers.Count)
                throw new InvalidDataException($"CSV: expected {doc.Headers.Count} fields, found {row.Values.Count}.");
        return doc;
    }

    public int Column(string name)
    {
        for (int i = 0; i < Headers.Count; i++) if (Headers[i] == name) return i;
        throw new InvalidDataException($"CSV column not found: '{name}'.");
    }

    public string Get(Record row, string column) => row.Values[Column(column)];
    public Record Append(IReadOnlyDictionary<string, string> fields)
    {
        string ending = Records.Select(r => r.Ending).FirstOrDefault(e => e.Length > 0) ?? Environment.NewLine;
        bool trailingNewline = Records[^1].Ending.Length > 0;
        if (!trailingNewline) Records[^1].Ending = ending;
        var values = Headers.Select(h => fields.GetValueOrDefault(h, "")).ToList();
        var row = new Record(values.Select(Escape).ToList(), values, trailingNewline ? ending : "");
        Records.Add(row);
        return row;
    }

    public byte[] ToBytes()
    {
        var content = Utf8.GetBytes(string.Concat(Records.Select(r => r.Render())));
        return HasBom ? new byte[] { 239, 187, 191 }.Concat(content).ToArray() : content;
    }

    private static string Escape(string value) => value.IndexOfAny([',', '"', '\r', '\n']) >= 0
        ? "\"" + value.Replace("\"", "\"\"") + "\"" : value;
}
