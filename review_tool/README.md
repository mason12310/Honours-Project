# Review tool (Verdict Browser)

Desktop app used for the RQ1 manual review and the second rater's check
(Avalonia, .NET 10; Windows and macOS). For each of the 140 sample skills it
shows every finding from Cisco, SkillSieve and SkillSpector next to the skill's
files, highlights the reported line, and saves the reviewer's answer
(agree yes/no, own verdict, comment) to `reviewer_check.csv`. Skill code is shown
as text and never executed.

![Verdict Browser overview](docs/overview.png)

Selecting a finding shows the scanner's report next to the reported source line
(skill owner and code blurred here):

![Finding details](docs/finding-details.png)

## Data

The skill files and raw scanner findings are not redistributed (third-party code,
possible credentials). To rebuild the dataset, download the 140 skills listed in
`rq1_existing_scanners/sample_ids.txt` from GitSkills, run the three scanners as
described in `rq1_existing_scanners/README.md`, and arrange the output as:

    DataSlice01/
      packages/<package_id>/...              skill files
      full_scanner_results/per_skill_summary.csv
      full_scanner_results/all_findings.csv
      rq1_scanner_comparison/reviewer_check.csv
      rq1_scanner_comparison/rq1_verdicts.csv

## Run

    dotnet run --project VerdictBrowser -- path/to/DataSlice01

Build and test:

    dotnet build VerdictBrowser -c Release
    dotnet test VerdictBrowser/Tests/VerdictBrowser.Tests.csproj

See `VerdictBrowser/README.md` for the review controls and how answers are saved.
The completed sheets are in `rq1_existing_scanners/` (`rq1_verdicts.csv`, `second_rater_check.csv`).
