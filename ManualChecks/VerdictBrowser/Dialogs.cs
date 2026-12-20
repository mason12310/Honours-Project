using Avalonia;
using Avalonia.Controls;
using Avalonia.Layout;

namespace VerdictBrowser;

internal static class Dialogs
{
    public static Task<bool> ConfirmDiscard(Window owner) => Show(owner, "Unsaved review",
        "Your review has unsaved changes. Close without saving?", true);
    public static async Task Error(Window owner, string text) => await Show(owner, "Unable to complete the action", text, false);

    private static Task<bool> Show(Window owner, string title, string text, bool confirm)
    {
        var window = new Window { Title = title, Width = 560, SizeToContent = SizeToContent.Height,
            CanResize = false, WindowStartupLocation = WindowStartupLocation.CenterOwner };
        var panel = new StackPanel { Margin = new Thickness(24), Spacing = 20 };
        panel.Children.Add(new TextBlock { Text = text, TextWrapping = Avalonia.Media.TextWrapping.Wrap });
        var buttons = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 10, HorizontalAlignment = HorizontalAlignment.Right };
        if (confirm)
        {
            var cancel = new Button { Content = "Keep editing" };
            cancel.Click += (_, _) => window.Close(false);
            buttons.Children.Add(cancel);
        }
        var ok = new Button { Content = confirm ? "Discard changes" : "OK" };
        ok.Click += (_, _) => window.Close(true);
        buttons.Children.Add(ok);
        panel.Children.Add(buttons);
        window.Content = panel;
        return window.ShowDialog<bool>(owner);
    }
}
