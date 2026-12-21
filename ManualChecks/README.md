# MSR2027 Verdict Browser

Cross-platform Avalonia desktop app for reviewing skill scanner verdicts. The interface is in English; Windows and macOS are supported with the .NET 10 SDK.

![Verdict Browser showing all 140 packages, finding counts and review status](docs/images/overview.png)

Select a finding to see its scanner report and the reported source line together.

![Finding details with scanner provenance, matched snippet and highlighted source line](docs/images/finding-details.png)

## Run

On Windows, double-click [Start-Windows.cmd](VerdictBrowser/Start-Windows.cmd), or run from this repository root:

    dotnet run --project VerdictBrowser -- DataSlice01

On macOS:

    bash VerdictBrowser/Start-Mac.command

## Repository layout

- VerdictBrowser/ contains the app, launchers and tests.
- DataSlice01/rq1_scanner_comparison/ contains reviewer_check.csv and rq1_verdicts.csv.
- DataSlice01/full_scanner_results/ contains per_skill_summary.csv (the 140-package list) and all_findings.csv (detailed scanner findings).
- DataSlice01/packages/ contains the skill files, linked by package_id.

All 140 packages are available for review, including those below the scanners' flag thresholds. The Findings tab shows the scanner, severity, rule, description, snippet and original source file together; selecting a finding highlights its reported line. Filter by scanner or severity and search within the findings. Repeated rows are grouped with their original counts and CSV record references.

Answers are saved to reviewer_check.csv, with a .bak backup. An existing row changes only in its three answer fields; a package without a row is appended on its first save. Skill code is displayed as text and never executed by the app.

## Validate

    dotnet build VerdictBrowser -c Release
    dotnet test VerdictBrowser/Tests/VerdictBrowser.Tests.csproj

See [the detailed app guide](VerdictBrowser/README.md) for review controls, CSV preservation and publishing for Windows or macOS.
