using Avalonia;

namespace VerdictBrowser;

internal static class Program
{
    public static string? DatasetArgument { get; private set; }

    [STAThread]
    public static void Main(string[] args)
    {
        DatasetArgument = args.FirstOrDefault();
        BuildAvaloniaApp().StartWithClassicDesktopLifetime(args);
    }

    public static AppBuilder BuildAvaloniaApp() =>
        AppBuilder.Configure<App>().UsePlatformDetect().WithInterFont().LogToTrace();
}
