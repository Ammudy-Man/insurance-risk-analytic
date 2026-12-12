# Day 8: validation comparison of two candidate models

## Evaluation design

The model comparison uses only the chronological training window (2015-11 to 2017-11, 66,858 rows) and validation window (2017-12 to 2018-05, 17,841 rows). The latest test window was not used to fit or select models. Both candidates use the same training-fitted median/mode imputation, numeric scaling, and categorical encoding.

The candidates are a class-weighted logistic regression and a class-weighted decision tree constrained to depth 5 with at least 200 rows per leaf. The majority-class classifier is a reference. All classification metrics in the table use a fixed 0.50 threshold; the tree settings were not searched over.

## Validation results

| Model | Average precision | ROC-AUC | Balanced accuracy | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Majority class | 0.164 | 0.500 | 0.500 | 0.000 | 0.000 | 0.000 |
| Balanced logistic regression | 0.324 | 0.706 | 0.645 | 0.241 | 0.760 | 0.366 |
| Shallow decision tree | 0.302 | 0.687 | 0.653 | 0.261 | 0.689 | 0.378 |

Logistic regression ranks the validation claims somewhat better (higher average precision and ROC-AUC). The shallow tree has slightly higher precision, F1, and balanced accuracy at the fixed threshold, while logistic regression catches more observed claims. The differences are modest and come from one validation window, so retain logistic regression as the ranking baseline rather than declaring a final winner.

The decision tree's grouped impurity importance is concentrated in `PolicyTenureYears`, `Seniority`, and `N_doors`. This is model-specific split behavior, not evidence that these fields cause claims; correlated fields can divide or distort importance.

## Limitations

This validation window is only six months, and the underlying dataset shows a strong time trend in observed claim frequency. The dataset authors note that recent claims were still developing when the data was extracted, so the newest observations may be immature ([dataset article](https://doi.org/10.1007/s13385-024-00398-0)). No latest-test scores were used for this Day 8 model comparison. See `model_validation_comparison.csv` and `decision_tree_feature_importance.csv` for the full outputs.
