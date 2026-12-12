# Final Project Report: End-to-End Insurance Risk Analytics

## Executive summary

This project profiles a motor-insurance portfolio, creates a policy-period claim indicator, explores descriptive risk patterns, and compares two baseline classifiers. The dataset is a Spanish public substitute because the South African course dataset was unavailable. The work is suitable for a machine-learning assignment and presentation; the results are not ready for pricing, underwriting, or individual policy decisions.

The portfolio contains 105,555 policy-period rows and 53,502 unique policy-product IDs. The overall observed claim frequency is 18.61%, and the aggregate claims-to-premium ratio is 48.61%. Logistic regression is retained as the simplest ranking reference, but temporal evaluation revealed a major fall in observed claim frequency in the latest months. The dataset authors also report that the newest claims were still developing when the data was extracted. These limits prevent a reliable production conclusion.

## Project objective and data

The objective was to build a reproducible workflow from initial data inspection through model evaluation. Each row represents a policy-period transaction; a policy-product may appear in multiple periods. The target, `HasClaim`, is 1 when the annual claim count is greater than zero and 0 otherwise.

The source is [Dataset of an actual motor vehicle insurance portfolio](https://doi.org/10.17632/5cxyb5fp4f.2), describing a Spanish portfolio. The published dataset description covers November 2015 through December 2018; the loaded CSV's renewal dates run from November 2015 through November 2018. Premium and claim-cost amounts are in euros. The substitute does not provide the South African postcode/province and gender fields needed for some original course questions.

## Methods

1. **Profile:** check dimensions, types, missingness, duplicates, and financial measures.
2. **Clean:** remove exact duplicate rows, parse dates, validate required fields and non-negative financial values, and preserve missing source values.
3. **Engineer features:** derive driver/vehicle age, time licensed, policy tenure, renewal month, `HasClaim`, average claim cost, and loss ratio. Keep IDs and claim outcomes out of claim predictors.
4. **Explore portfolio risk:** compare claim frequency and aggregate loss ratio by source risk, area, and fuel codes, and driver age band. These comparisons are historical associations, not causal findings.
5. **Build a baseline:** compare a majority-class reference with class-weighted logistic regression on a random split grouped by `PolicyID`.
6. **Evaluate over time:** train on earlier months, use a later validation window for the threshold demonstration, and reserve the latest months for a temporal holdout.
7. **Compare candidate models:** compare logistic regression with a shallow class-weighted decision tree using the training and validation windows only.

Imputation, numeric scaling, and categorical encoding are learned from training rows. Identifier, premium, lapse, and current or historical claim-outcome fields are excluded from model predictors to reduce leakage.

## Main portfolio findings

- Total premium is **€33.34 million** and total claim cost is **€16.21 million**, for a historical aggregate loss ratio of **48.61%**.
- Claim frequency varies across recorded vehicle-risk codes: code 1 is **7.57%** (8,502 rows), code 2 **22.81%** (13,212), code 3 **19.26%** (82,990), and code 4 **0.12%** (851 rows, only one claim).
- Claim frequency is **26.41%** for drivers aged 18–24 and **13.29%** for drivers aged 65 or older.
- Area and fuel code differences are documented in `reports/portfolio_risk_summary.md`. Source codes are retained as recorded; small groups and missing values require care.

These patterns describe this sample only. They do not demonstrate that a variable causes claims or should determine a price.

## Model results

| Evaluation | Model | Average precision | ROC-AUC | Selected classification result |
| --- | --- | ---: | ---: | --- |
| Random grouped holdout (Day 6) | Logistic regression | 0.308 | 0.665 | Precision 26.2%, recall 66.4%, F1 0.375 at 0.50 |
| Latest temporal holdout (Day 7) | Logistic regression | 0.097 | 0.673 | Test claim rate 5.08%; precision 7.5%, recall 72.2%, F1 0.137 at 0.50 |
| Temporal validation (Day 8) | Logistic regression | 0.324 | 0.706 | F1 0.366, precision 24.1%, recall 76.0% at 0.50 |
| Temporal validation (Day 8) | Shallow decision tree | 0.302 | 0.687 | F1 0.378, precision 26.1%, recall 68.9% at 0.50 |

Logistic regression has the higher validation average precision and ROC-AUC; the shallow tree has slightly higher F1 and balanced accuracy at the fixed cutoff. The differences are modest and from one validation period, so neither is declared a final winner. The majority classifier's accuracy can be high while its claim recall is zero, which is why accuracy alone is not an appropriate selection measure for this imbalanced target.

## Temporal shift and interpretation

The time split has 66,858 training rows (claim rate **23.43%**), 17,841 validation rows (**16.39%**), and 20,856 latest test rows (**5.08%**). The monthly observed claim rate falls from around 30% in parts of 2015–2016 to **0.38% in November 2018**.

The dataset paper states that it was extracted in 2019, includes claims through 2018, and that the newest claims were still in run-off with pending developments ([dataset article](https://doi.org/10.1007/s13385-024-00398-0)). The falling frequency could reflect immature claim outcomes, portfolio mix changes, or other data effects. It should not be reported as a proven decline in underlying risk. The latest-window precision of 7.5% also means the 0.50 cutoff flags many non-claim rows. The class-weighted model scores have not been calibrated, and the F1-based cutoff is not a business cost rule.

## Conclusion and recommendations

For this assignment, the project demonstrates the full analysis and model-comparison workflow. Keep logistic regression as the simple ranking baseline and the shallow tree as a secondary comparison. Do not use either model for customer-level pricing or underwriting decisions.

Before any operational use, obtain mature claim outcomes, confirm exposure and target timing, repeat rolling time-based evaluation across several windows, assess probability calibration and subgroup errors, and choose any threshold using an agreed cost or review-capacity rule. Review age and other proxy variables with appropriate fairness governance.

## Reproduction guide

1. Download the source CSV to `data/raw/motor_vehicle_insurance.csv` using the instructions in the repository README. Raw and processed data are ignored by Git; the repository does not have a shared DVC storage remote configured.
2. Install the listed dependencies in a virtual environment.
3. Run notebooks in order: `01_exploratory_data_analysis.ipynb`, `02_data_cleaning.ipynb`, `03_feature_engineering.ipynb`, `04_risk_analysis.ipynb`, `05_baseline_model.ipynb`, `06_temporal_threshold_evaluation.ipynb`, then `07_model_comparison.ipynb`.
4. Review the saved tables and notes under `reports/` alongside notebook outputs.

The main project artifacts are linked from the [repository README](../README.md). The model card is in `reports/model_card.md`.
