# End-to-End Insurance Risk Analytics

## Project goal

Build a reproducible educational workflow to explore motor-insurance policy
and claim data, describe historical patterns, and compare baseline claim models.
The results are not validated for pricing or underwriting decisions.

## Data

The project currently uses the public [Dataset of an actual motor vehicle
insurance portfolio](https://doi.org/10.17632/5cxyb5fp4f.2), shared by Josep
Lledó and Jose M. Pavía. It contains 105,555 policy-period rows and 30 columns
from a Spanish insurer. The published description covers November 2015 through
December 2018; the loaded CSV has renewal dates through November 2018. Premium
and claim amounts are in euros. The Mendeley Data record lists a CC BY 4.0
license.

Download the main CSV into `data/raw/motor_vehicle_insurance.csv` from the
[dataset file link](https://data.mendeley.com/public-files/datasets/5cxyb5fp4f/files/e83f1f20-b93e-4971-97a4-5c9a2b7baeef/file_downloaded). Raw and processed data are ignored by Git.

No shared DVC storage remote is configured, so collaborators must download
the CSV separately.

```powershell
New-Item -ItemType Directory -Force data/raw
Invoke-WebRequest -Uri "https://data.mendeley.com/public-files/datasets/5cxyb5fp4f/files/e83f1f20-b93e-4971-97a4-5c9a2b7baeef/file_downloaded" -OutFile "data/raw/motor_vehicle_insurance.csv"
```

This dataset is a substitute, not the South African course dataset. It does
not contain South African province/postcode or gender fields, so findings that
depend on those assignment variables cannot be reproduced with this file.

## Key measures

- **Loss ratio:** `TotalClaims / TotalPremium`
- **Margin:** `TotalPremium - TotalClaims`
- **Claim frequency:** share of policies with at least one claim
- **Claim severity:** average claim amount among policies with a claim

Handle policies with zero premium carefully when calculating loss ratio.

## Project structure

```text
.github/workflows/ci.yml   GitHub Actions checks
src/                       Reusable Python code
tests/                     Automated tests
notebooks/                 Analysis and modeling notebooks
data/                      Local raw and processed files (Git-ignored)
reports/                   Project findings and recommendations
```

## Set up on Windows PowerShell

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt -r requirements-dev.txt
```

## Run quality checks

```powershell
python -m ruff check .
python -m pytest -q
```

## Day 2: load and profile the dataset

Download the linked CSV into `data/raw/`. The loader detects common delimiters
and maps the dataset's `ID`, `Date_last_renewal`, `Premium`, and
`Cost_claims_year` fields to the project's normalized names. It keeps the
original fields and does not impute or remove values.

Open `notebooks/01_eda.ipynb` and run the cells from top to bottom. Do not
add the raw CSV to Git. The current repository has no shared DVC remote;
collaborators should download the source file locally.

## Day 3: clean data conservatively

Run `notebooks/02_data_cleaning.ipynb`. The cleaning function removes only
exact duplicate rows, parses date columns, checks required fields and
non-negative premium/claim measures, and writes a separate CSV under
`data/processed/`. It preserves missing values and the original raw data.
Review `data/README.md` for the cleaning decisions and their reasons.

## Day 4: engineer features

Run `notebooks/03_feature_engineering.ipynb`. It creates age, tenure, renewal
month, claim indicator, average claim cost, and loss-ratio fields. The notebook
reports invalid date intervals and saves a separate feature table under
`data/processed/`. Keep claim-derived outcomes out of a future claim model's
predictor columns; see `data/feature_definitions.md`.

## Day 5: explore portfolio risk patterns

Run `notebooks/04_risk_analysis.ipynb` to compare claim frequency and aggregate
loss ratio by vehicle risk code, area code, fuel code, and driver age band. It
saves four grouped summary tables under `reports/` and documents the initial
findings in `reports/day5_risk_summary.md`. Interpret the results as
descriptive associations and check group sizes, especially for rare categories.

## Day 6: baseline claim model

Run `notebooks/05_baseline_model.ipynb` to compare a majority-class benchmark
with class-weighted logistic regression for `HasClaim`. The grouped holdout
keeps each `PolicyID` in one partition, and preprocessing is fitted on
training data only. Metrics and confusion matrices are saved under `reports/`.
This first baseline does not test performance on future years.

## Day 7: future-period evaluation

Run `notebooks/06_temporal_threshold_evaluation.ipynb` to fit on earlier renewal months, select a score threshold on validation months, and evaluate on the latest months. The notebook saves monthly claim frequency, threshold tradeoffs, and temporal holdout metrics under `reports/`. The late-period claim rate changes sharply; see `reports/day7_temporal_evaluation_notes.md` and the dataset run-off limitation before interpreting results.

## Day 8: compare candidate models

Run `notebooks/07_model_comparison.ipynb` to compare the logistic baseline with a shallow decision tree using chronological training and validation windows. The latest test period is not used for model selection. The notebook saves validation metrics and grouped tree importance under `reports/`; see `reports/day8_model_comparison_notes.md` for results and limitations.

## Day 9: model card and recommendations

Review `reports/day9_model_card.md` for the intended educational use, evidence, limitations, and recommendations. The project does not claim production readiness; the time trend and possible claim run-off need to be addressed before any operational use.

## Final report

Read [`reports/final_project_report.md`](reports/final_project_report.md) for the complete objective, methods, results, interpretation, limitations, and reproduction steps. This project is an educational analysis and does not establish a production-ready pricing model.

## Project status

Day 1: repository setup and continuous integration.
Day 2: alternate insurance dataset loaded and profiled.
Day 3: conservative cleaning workflow completed; see `notebooks/02_data_cleaning.ipynb`.
Day 4: feature engineering completed; see `notebooks/03_feature_engineering.ipynb`.
Day 5: exploratory risk comparisons completed; see `reports/day5_risk_summary.md`.
Day 6: grouped holdout baseline evaluated; see `reports/day6_baseline_notes.md`.
Day 7: temporal split and threshold evaluation completed; see `reports/day7_temporal_evaluation_notes.md`.
Day 8: logistic and shallow-tree validation comparison completed; see `reports/day8_model_comparison_notes.md`.
Day 9: model card and recommendations completed; see `reports/day9_model_card.md`.
Day 10: final project report and handoff completed; see `reports/final_project_report.md`.
