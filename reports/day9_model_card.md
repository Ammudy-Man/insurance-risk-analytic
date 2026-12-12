# Day 9: model card and project recommendations

## Project summary

This is an educational motor-insurance claim-occurrence project using the Spanish substitute portfolio dataset. The modeled outcome is `HasClaim`: whether a policy-period row records one or more claims. The source data contains 105,555 policy-period rows and spans November 2015 through November 2018 in the loaded file. The project does not reproduce variables absent from the substitute data, including the South African province/postcode and gender fields from the course context.

## Intended use

- Demonstrate a reproducible data workflow: profiling, conservative cleaning, feature engineering, portfolio summaries, model training, and evaluation.
- Compare simple claim classifiers and discuss how imbalance, temporal validation, label maturity, and threshold choice affect results.
- Support a classroom presentation of methods and limitations.

## Out-of-scope use

Do not use these results for real customer pricing, underwriting, policy acceptance/cancellation, claims handling, or individual decisions. The target rate changes sharply across the short observation period, the newest claim outcomes may be immature, scores are not calibrated, and only one temporal validation window was used.

## Data and target

- Source: [Dataset of an actual motor vehicle insurance portfolio](https://doi.org/10.17632/5cxyb5fp4f.2), a Spanish portfolio shared for research and teaching.
- Observation unit: policy-period transaction; the same policy-product can recur in later periods.
- Target: `HasClaim`, derived from annual claim count (`ClaimsCount` / source equivalent).
- Main exclusions from predictors: `ID`, `PolicyID`, premium and claim-cost fields, annual and historical claim outcomes, `HasClaim`, severity/loss-ratio outcomes, and lapse outcomes.
- Candidate inputs: driver/vehicle age and tenure features, renewal month, policy counts, vehicle specifications, and categorical channel/payment/risk/area/fuel fields.

## Models and evidence

The Day 6 baseline compared a majority classifier with class-weighted logistic regression on a random policy-group split. The Day 7 temporal split trained on earlier renewal months, selected a threshold on a later validation window, and evaluated on the latest months. Day 8 compared logistic regression with a shallow, class-weighted decision tree using training and validation windows only.

| Evaluation | Model | Average precision | ROC-AUC | Additional result |
| --- | --- | ---: | ---: | --- |
| Day 6 random grouped holdout | Logistic regression | 0.308 | 0.665 | Recall 66.4%, precision 26.2% at 0.50 |
| Day 7 latest time window | Logistic regression | 0.097 | 0.673 | Test prevalence 5.08%; precision 7.5%, recall 72.2% at 0.50 |
| Day 8 validation window | Logistic regression | 0.324 | 0.706 | F1 0.366 at 0.50 |
| Day 8 validation window | Shallow decision tree | 0.302 | 0.687 | F1 0.378 at 0.50 |

Logistic regression is retained as the ranking reference because it had the higher validation average precision. The tree had slightly higher precision, F1, and balanced accuracy at the fixed cutoff, while logistic regression had higher recall. The differences are modest; no model is declared a production winner.

## Key limitations

1. **Observed claim-rate drift:** the train window has 23.43% claim frequency, the validation window 16.39%, and the test window 5.08%. Monthly frequency falls to 0.38% in November 2018.
2. **Claim maturity:** the dataset authors report that the data was extracted in 2019 and that the latest claims were still in run-off with pending developments. The newest observed claim frequency may therefore be incomplete, so the decline cannot be treated as a proven reduction in underlying risk. See the [dataset article](https://doi.org/10.1007/s13385-024-00398-0).
3. **Limited temporal validation:** there is one six-month validation window and one six-month test window, from one portfolio and a short time span.
4. **Threshold and calibration:** the 0.50 cutoff is only a teaching reference. The F1-selected validation cutoff did not transfer well to the latest window. Class-weighted model scores have not been calibrated against mature outcomes.
5. **Feature importance:** the tree's impurity importance highlights `PolicyTenureYears`, `Seniority`, and `N_doors`; this is model-specific split behavior, not causal evidence. Correlated fields can change these rankings.
6. **Substitute dataset:** the Spanish data lacks fields needed for some of the original course questions, so those questions should not be answered by inventing proxies.

## Recommendations before any operational use

- Obtain complete, mature claim outcomes and confirm the target's observation/exposure window.
- Repeat rolling-origin evaluation across several non-overlapping time windows after outcomes have matured.
- Assess probability calibration and segment-level errors on a separate validation sample.
- Choose a threshold only after the business defines false-positive and false-negative costs or review capacity.
- Review use of age, area, and other potentially sensitive or proxy variables with the appropriate fairness and governance process.
- Compare against a simple benchmark and document any proposed model change with reproducible validation results.

## Repository evidence

- Day 6 grouped baseline: `notebooks/05_baseline_model.ipynb` and `reports/day6_baseline_notes.md`.
- Day 7 temporal and threshold analysis: `notebooks/06_temporal_threshold_evaluation.ipynb` and `reports/day7_temporal_evaluation_notes.md`.
- Day 8 candidate comparison: `notebooks/07_model_comparison.ipynb` and `reports/day8_model_comparison_notes.md`.
