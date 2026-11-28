Add-Type -AssemblyName System.Drawing

$root = Split-Path -Parent $PSScriptRoot
$assetsDir = Join-Path $root "assets"
$outputPath = Join-Path $assetsDir "social-preview.png"

if (-not (Test-Path $assetsDir)) {
    New-Item -ItemType Directory -Path $assetsDir | Out-Null
}

$width = 1280
$height = 640
$bitmap = New-Object System.Drawing.Bitmap $width, $height
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

$backgroundRect = New-Object System.Drawing.Rectangle 0, 0, $width, $height
$backgroundBrush = New-Object System.Drawing.Drawing2D.LinearGradientBrush `
    $backgroundRect,
    ([System.Drawing.Color]::FromArgb(255, 10, 12, 18)),
    ([System.Drawing.Color]::FromArgb(255, 30, 34, 46)),
    35.0
$graphics.FillRectangle($backgroundBrush, $backgroundRect)

$accentBrush = New-Object System.Drawing.Drawing2D.LinearGradientBrush `
    (New-Object System.Drawing.Rectangle 0, 0, 560, 560),
    ([System.Drawing.Color]::FromArgb(190, 255, 198, 66)),
    ([System.Drawing.Color]::FromArgb(40, 255, 198, 66)),
    60.0
$graphics.FillEllipse($accentBrush, -140, -120, 560, 560)

$crimsonBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(65, 255, 78, 80))
$graphics.FillEllipse($crimsonBrush, 900, 380, 320, 220)

$panelRect = New-Object System.Drawing.Rectangle 58, 58, 1164, 524
$panelPath = New-Object System.Drawing.Drawing2D.GraphicsPath
$radius = 28
$panelPath.AddArc($panelRect.X, $panelRect.Y, $radius, $radius, 180, 90)
$panelPath.AddArc($panelRect.Right - $radius, $panelRect.Y, $radius, $radius, 270, 90)
$panelPath.AddArc($panelRect.Right - $radius, $panelRect.Bottom - $radius, $radius, $radius, 0, 90)
$panelPath.AddArc($panelRect.X, $panelRect.Bottom - $radius, $radius, $radius, 90, 90)
$panelPath.CloseFigure()

$panelBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(220, 15, 18, 26))
$panelPen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(75, 255, 255, 255), 1.5)
$graphics.FillPath($panelBrush, $panelPath)
$graphics.DrawPath($panelPen, $panelPath)

$stripePen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(45, 255, 255, 255), 2)
for ($i = -140; $i -lt 1260; $i += 54) {
    $graphics.DrawLine($stripePen, $i, 510, $i + 200, 640)
}

$tagBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 255, 198, 66))
$tagFont = New-Object System.Drawing.Font("Segoe UI Semibold", 22, [System.Drawing.FontStyle]::Bold)
$graphics.DrawString("ANTI-DISTILLATION SKILL", $tagFont, $tagBrush, 105, 104)

$titleBrush = [System.Drawing.Brushes]::White
$titleFont = New-Object System.Drawing.Font("Segoe UI", 52, [System.Drawing.FontStyle]::Bold)
$graphics.DrawString("Share the skill.", $titleFont, $titleBrush, 100, 160)
$graphics.DrawString("Keep the edge.", $titleFont, $titleBrush, 100, 234)

$subFont = New-Object System.Drawing.Font("Microsoft YaHei UI", 21, [System.Drawing.FontStyle]::Regular)
$subBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(220, 235, 239, 247))
$subRect = New-Object System.Drawing.RectangleF 104, 330, 660, 100
$subText = "把能交的交出去，把真正值钱的判断、阈值和踩坑经验留给自己。"
$graphics.DrawString($subText, $subFont, $subBrush, $subRect)

$badgeRect = New-Object System.Drawing.Rectangle 98, 474, 446, 52
$badgeBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 255, 198, 66))
$graphics.FillRectangle($badgeBrush, $badgeRect)
$badgeTextBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 17, 20, 28))
$badgeFont = New-Object System.Drawing.Font("Segoe UI", 16, [System.Drawing.FontStyle]::Bold)
$graphics.DrawString("Anti Distillation by FakeSkill", $badgeFont, $badgeTextBrush, 116, 488)

$cardRect = New-Object System.Drawing.Rectangle 820, 118, 320, 360
$cardBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 250, 249, 246))
$cardPen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 232, 227, 214), 2)
$graphics.FillRectangle($cardBrush, $cardRect)
$graphics.DrawRectangle($cardPen, $cardRect)

$cardTopBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 17, 20, 28))
$graphics.FillRectangle($cardTopBrush, 820, 118, 320, 72)
$cardTitleFont = New-Object System.Drawing.Font("Segoe UI", 24, [System.Drawing.FontStyle]::Bold)
$graphics.DrawString("PUBLIC", $cardTitleFont, [System.Drawing.Brushes]::White, 940, 138)

$lineFont = New-Object System.Drawing.Font("Segoe UI", 18, [System.Drawing.FontStyle]::Bold)
$mutedBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 102, 113, 128))
$graphics.DrawString("Structure", $lineFont, $mutedBrush, 856, 226)
$graphics.DrawString("Terms", $lineFont, $mutedBrush, 856, 270)
$graphics.DrawString("Workflow", $lineFont, $mutedBrush, 856, 314)

$checkBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 26, 188, 156))
$checkFont = New-Object System.Drawing.Font("Segoe UI Symbol", 20, [System.Drawing.FontStyle]::Bold)
$graphics.DrawString("✓", $checkFont, $checkBrush, 1070, 224)
$graphics.DrawString("✓", $checkFont, $checkBrush, 1070, 268)
$graphics.DrawString("✓", $checkFont, $checkBrush, 1070, 312)

$dividerPen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 223, 217, 205), 2)
$graphics.DrawLine($dividerPen, 852, 372, 1108, 372)

$privateFont = New-Object System.Drawing.Font("Segoe UI", 17, [System.Drawing.FontStyle]::Bold)
$warningBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 231, 76, 60))
$graphics.DrawString("PRIVATE: thresholds, judgment, scars", $privateFont, $warningBrush, 852, 398)

$shieldPath = New-Object System.Drawing.Drawing2D.GraphicsPath
$shieldPoints = [System.Drawing.Point[]]@(
    (New-Object System.Drawing.Point 944, 52),
    (New-Object System.Drawing.Point 1010, 74),
    (New-Object System.Drawing.Point 1010, 132),
    (New-Object System.Drawing.Point 977, 170),
    (New-Object System.Drawing.Point 944, 132)
)
$shieldPath.AddPolygon($shieldPoints)
$shieldBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 255, 198, 66))
$graphics.FillPath($shieldBrush, $shieldPath)

$bitmap.Save($outputPath, [System.Drawing.Imaging.ImageFormat]::Png)

$shieldPath.Dispose()
$warningBrush.Dispose()
$privateFont.Dispose()
$dividerPen.Dispose()
$checkFont.Dispose()
$checkBrush.Dispose()
$mutedBrush.Dispose()
$lineFont.Dispose()
$cardTitleFont.Dispose()
$cardTopBrush.Dispose()
$cardPen.Dispose()
$cardBrush.Dispose()
$badgeFont.Dispose()
$badgeTextBrush.Dispose()
$badgeBrush.Dispose()
$subBrush.Dispose()
$subFont.Dispose()
$titleFont.Dispose()
$tagFont.Dispose()
$tagBrush.Dispose()
$stripePen.Dispose()
$panelPen.Dispose()
$panelBrush.Dispose()
$panelPath.Dispose()
$crimsonBrush.Dispose()
$accentBrush.Dispose()
$backgroundBrush.Dispose()
$graphics.Dispose()
$bitmap.Dispose()

Write-Output $outputPath


