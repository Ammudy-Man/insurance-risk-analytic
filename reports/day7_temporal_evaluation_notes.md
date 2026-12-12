# Day 7: temporal evaluation and threshold analysis

## Time split

The 37 renewal months are split chronologically, keeping complete months together:

| Window | Months | Rows | Claim frequency |
| --- | --- | ---: | ---: |
| Train | 2015-11 to 2017-11 (25 months) | 66,858 | 23.43% |
| Validation | 2017-12 to 2018-05 (6 months) | 17,841 | 16.39% |
| Test | 2018-06 to 2018-11 (6 months) | 20,856 | 5.08% |

There are 14,436 `PolicyID` values appearing in both train and test, which is expected when testing later renewals of existing policies. `PolicyID` is excluded from predictors. The test months were not used to choose the threshold.

## Frequency shift and model results

Monthly claim frequency declines from about 30% during late 2015 and much of 2016 to 0.38% in November 2018. This is a major change in the observed target rate. The selected validation F1 threshold is 0.50. On the latest test window, balanced logistic regression has ROC-AUC 0.673 and average precision 0.097, compared with 0.500 and 0.051 for the majority-class reference. At 0.50, test precision is 7.54%, recall is 72.17%, and F1 is 0.137. It flags 9,378 no-claim rows as claims while identifying 765 of 1,060 observed claim rows.

The ranking scores are above the majority reference, but the low test precision and large frequency change limit how useful the model is at this cutoff. The validation F1 was 0.366, which did not carry over to the latest test period.

## Important data limitation

The dataset article states that the data was extracted in 2019, contains claims through 2018, and that the most recent claims were still in run-off with pending developments. This may contribute to the falling late-period claim frequency, so it should not be interpreted as a proven real-world reduction in risk. See the [dataset article](https://doi.org/10.1007/s13385-024-00398-0).

This is a single chronological split of the Spanish substitute dataset. The class-weighted model's output scores have not been shown to be calibrated probabilities. Do not present the selected threshold as business-optimal; claim maturity, calibration, repeated temporal validation, and the financial costs of false positives and false negatives need review first.

See `day7_monthly_claim_frequency.csv`, `day7_validation_thresholds.csv`, and `day7_temporal_test_metrics.csv` for the underlying tables.
