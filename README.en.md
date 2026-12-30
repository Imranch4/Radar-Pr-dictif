# Projet Clair, a radar for major projects

[![Tests](https://github.com/Imranch4/Radar-Pr-dictif/actions/workflows/tests.yml/badge.svg)](https://github.com/Imranch4/Radar-Pr-dictif/actions/workflows/tests.yml) · [Version française](README.md) · [**Video (1 min 19, in French)**](docs/video/projet-clair.mp4)

**When a major project announces an end date, how much is that date worth?** Projet Clair combines 14 official annual reports on UK government major projects (2013 to 2026, 699 projects) and shows how the promised dates moved.

The report and the documentation are in French.

![Promised end date in each report](docs/images/machine.png)

*The emergency services radio network: seven reports promise December 2020, the latest one says November 2030.*

## What it shows

- **49 of 138 projects (36%) slipped by at least 6 months in the 2026 report.** This is the highest share since the series began.
- **The official 2026 report contradicts itself on 12 projects.** The commentary says the end date has not changed, but the published date moved back by at least 6 months. For the Protector drone, the date column says June 2030 and the commentary says June 2026. We do not know which one is right: it is a question for the project manager. If the commentaries were right, the share of late projects would be 27%.
- **A realistic date range is possible.** Based on similar past projects, it was right in 502 of 630 cases (80%) in the final test.

## What did not work

The project also tried to name in advance the 10 projects that would slip. **It missed its target.**

| Final test, 4 lists of 10 projects (2022 to 2025) | Real delays found |
|---|---|
| Target set before the test | 24 of 40 |
| **Radar** | **12 of 40** |
| Official government rating | 12.8 of 40 |
| Random choice | 8.9 of 40 |

The radar does no better than the official rating, and it misses 156 of 168 delays. The list stays in the report as a sorting aid, with this result shown next to it. The rules were written before the test, which was run only once: [the evidence](docs/10_preuve.md) (in French).

## The Power BI report

| Page | Question |
|---|---|
| Machine à remonter le temps (time machine) | What was promised each year? |
| Portefeuille (portfolio) | Where are the delays? |
| À vérifier (to check) | Where does the official report contradict itself? |
| Fiche projet (project sheet) | How far could the date slip? |
| Radar | Which projects should be looked at first? |

![Contradictions page](docs/images/a_verifier.png)

<details>
<summary>See the other three pages</summary>

![Portfolio](docs/images/portefeuille.png)
![Project sheet](docs/images/fiche_projet.png)
![Radar](docs/images/radar.png)

</details>

The report is not published online, because publishing requires a paid Power BI licence. The video and screenshots replace it.

## How it works

```mermaid
flowchart LR
  A["Official files<br/>gov.uk"] --> B["Bronze<br/>exact copy"]
  subgraph Databricks
    B --> S["Silver<br/>cleaned, no names<br/>of officials"] --> G["Gold<br/>star schema"]
  end
  G --> P["Power BI<br/>5 pages"]
  G --> X["Excel<br/>cross-check"]
  S --> IA["AI reads the<br/>commentaries"] --> G
```

**Tools:** Databricks Free Edition (PySpark, Delta, SQL), Python, Power BI, Excel (Power Query), Groq (`gpt-oss-120b`), GitHub Actions.

**PySpark is not needed at this volume.** About 2,500 rows fit in Excel. It is used to practise an architecture that would suit much larger data.

## How the figures are checked

- **Power BI and SQL:** 15 of 15 figures match.
- **Excel and Databricks:** delays are recalculated with Power Query, and all 14 reports give the same totals ([workbook](excel/controle.xlsx)).
- **Source files:** separate code reads the official Excel files, while the pipeline reads the CSV files.
- **In Databricks:** 20 checks stop the pipeline if something is wrong.
- **On GitHub:** 92 tests run on every change.

## Limits

- **A later date is not a failure**, and neither is a red rating: it is a warning. A project that leaves the report is not necessarily finished.
- **The radar never gives a certainty**, only a range and the number of projects compared.
- **The AI that reads the commentaries does not influence the radar.** It always quotes the exact sentence, but only 73% of its weak signals were judged correct. Once all 2,080 commentaries had been read, the radar was compared with and without these signals: the gain is too fragile to keep them ([details, in French](docs/09_radar.md)).
- **Some checks were done by an AI assistant, not by a person:** 80 commentaries and 86 pairs of similar project names. The documentation says so.
- **The 2021 report covers 18 months** instead of 12. It is excluded from the radar's calculations.

## Run it

You need Python 3.13 and a Databricks Free Edition account. Copy `.env.example` to `.env` and fill it in: this file never goes to GitHub.

```bash
pip install -r requirements.txt -r requirements-databricks.txt
pytest -q                                            # tests, without Databricks
python src/telecharger_donnees.py                    # official files
python src/executer.py {2013..2026}                    # Bronze, Silver, Gold and checks
python src/executer.py --sans-depot --depuis 06_radar
python src/exporter_power_bi.py                      # data for the report
```

The commands are written for Git Bash. Then open `powerbi/Projet Clair.pbip` in Power BI Desktop.

## Data and notices

Source: [Major projects data](https://www.gov.uk/government/collections/major-projects-data), gov.uk, under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). The project analyses projects, not people: the names of senior officials are removed during cleaning.

Personal project, with **no official link** to the UK government.
