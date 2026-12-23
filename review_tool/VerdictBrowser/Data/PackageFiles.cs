using System.Text;

namespace VerdictBrowser.Data;

public sealed class FileNode
{
    public required string Name { get; init; }
    public required string RelativePath { get; init; }
    public bool IsDirectory { get; init; }
    public List<FileNode> Children { get; init; } = [];
}

public static class PackageFiles
{
    public const int MaxPreviewBytes = 2 * 1024 * 1024;
    public static string ResolvePackage(string root, string id)
    {
        if (id.Length == 0 || id is "." or ".." || id.IndexOfAny(['/', '\\', ':']) >= 0)
            throw new InvalidDataException($"Invalid package_id: {id}");
        return Path.Combine(Path.GetFullPath(root), "packages", id);
    }

    public static string CheckedPath(string packagePath, string relative)
    {
        string root = Path.GetFullPath(packagePath);
        relative = relative.Replace('\\', Path.DirectorySeparatorChar).Replace('/', Path.DirectorySeparatorChar);
        string full = Path.GetFullPath(Path.Combine(root, relative));
        var comparison = OperatingSystem.IsWindows() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal;
        if (!full.StartsWith(root + Path.DirectorySeparatorChar, comparison))
            throw new InvalidDataException("The path is outside the package directory.");
        // Do not follow directory or file links into unrelated locations.
        for (FileSystemInfo? entry = new FileInfo(full); entry != null; entry = entry switch
        {
            FileInfo f => f.Directory, DirectoryInfo d => d.Parent, _ => null
        })
        {
            if (entry.Exists && (entry.Attributes & FileAttributes.ReparsePoint) != 0)
                throw new InvalidDataException("Previewing file or directory links is disabled.");
        }
        return full;
    }

    public static List<FileNode> Tree(string packagePath)
    {
        if (!Directory.Exists(packagePath)) return [];
        CheckedPath(packagePath, "SKILL.md");
        int count = 0;
        return Walk(packagePath, 0);
        List<FileNode> Walk(string dir, int depth)
        {
            if (depth > 32) throw new IOException("The directory tree is too deep to preview.");
            List<FileNode> nodes = [];
            foreach (var entry in new DirectoryInfo(dir).EnumerateFileSystemInfos()
                .OrderByDescending(f => f is DirectoryInfo).ThenBy(f => f.Name, StringComparer.OrdinalIgnoreCase))
            {
                if (++count > 15000) throw new IOException("The package contains too many files to preview.");
                if ((entry.Attributes & FileAttributes.ReparsePoint) != 0) continue;
                bool directory = entry is DirectoryInfo;
                nodes.Add(new FileNode { Name = entry.Name,
                    RelativePath = Path.GetRelativePath(packagePath, entry.FullName), IsDirectory = directory,
                    Children = directory ? Walk(entry.FullName, depth + 1) : [] });
            }
            return nodes;
        }
    }

    public static string ReadText(string packagePath, string relative, bool lineNumbers = true)
    {
        string path = CheckedPath(packagePath, relative);
        // Bound the actual read, not just FileInfo.Length, if a file grows concurrently.
        using var stream = File.OpenRead(path);
        if (stream.Length > MaxPreviewBytes) throw new IOException("The file exceeds the 2 MB preview limit.");
        byte[] bytes = new byte[(int)stream.Length];
        int read = 0, n;
        while (read < bytes.Length && (n = stream.Read(bytes, read, bytes.Length - read)) > 0) read += n;
        if (stream.ReadByte() != -1) throw new IOException("The file changed while reading. Open it again.");
        if (bytes.AsSpan(0, read).Contains((byte)0)) throw new IOException("Binary file. Text preview is unavailable.");
        string text = Encoding.UTF8.GetString(bytes, 0, read).TrimStart('\uFEFF');
        if (!lineNumbers) return text;
        var lines = text.Replace("\r\n", "\n").Replace('\r', '\n').Split('\n');
        int width = lines.Length.ToString().Length;
        return string.Join(Environment.NewLine, lines.Select((line, index) => $"{(index + 1).ToString().PadLeft(width)}  │  {line}"));
    }
}
