# Day 6: claim-occurrence baseline model

The target is `HasClaim`: whether a policy period has at least one claim. The notebook compares a majority-class benchmark with class-weighted logistic regression. It is a learning baseline, not a production pricing model.

## Split and predictors

The grouped holdout contains 21,170 rows; its 18.77% claim prevalence is close to the 18.61% full-data rate. `PolicyID` values are kept entirely in train or test, so no policy ID overlaps the split. The split is random and group-based, not time-based.

Predictors exclude IDs, premium fields, current or historical claim outcome fields, lapse outcome, and claim-derived measures. Median/mode imputation, numeric scaling, and one-hot encoding are learned from training data only.

## Holdout results

| Model | ROC-AUC | Average precision | Balanced accuracy | Precision | Recall | F1 | Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Majority class | 0.500 | 0.188 | 0.500 | 0.000 | 0.000 | 0.000 | 0.812 |
| Balanced logistic regression | 0.665 | 0.308 | 0.616 | 0.262 | 0.664 | 0.375 | 0.585 |

The logistic model ranks claim rows better than the majority benchmark on this holdout. At the default 0.5 cutoff it catches 2,640 of 3,973 claim rows (recall 66.4%) and flags 7,453 non-claim rows as claims. Its accuracy is lower than the majority benchmark, showing why accuracy alone is misleading for this imbalanced target. The confusion matrices are in `baseline_confusion_matrices.csv`; full metrics are in `baseline_model_metrics.csv`.

## Limitations

This is one random grouped holdout on the Spanish substitute dataset. It does not establish future-year performance, a business-optimal alert threshold, causation, or production readiness. Day 7 should investigate evaluation across time and threshold tradeoffs before trying a more complex model.
