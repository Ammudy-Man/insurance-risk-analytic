# Day 4 feature definitions

The feature notebook starts from the cleaned in-memory data and adds:

| Feature | Definition | Use |
| --- | --- | --- |
| `DriverAgeYears` | Completed age on the last renewal date | Candidate predictor |
| `VehicleAgeYears` | Renewal year minus vehicle registration year | Candidate predictor |
| `YearsLicensed` | Days from license date to renewal divided by 365.25 | Candidate predictor; invalid negative intervals are missing |
| `PolicyTenureYears` | Days from contract start to renewal divided by 365.25 | Candidate predictor; invalid negative intervals are missing |
| `RenewalMonth` | Calendar month of last renewal | Candidate predictor |
| `HasClaim` | 1 when annual claim count is positive, otherwise 0 | Claim outcome; never a predictor for claim occurrence |
| `AverageClaimCostEUR` | Annual claim cost divided by annual claim count for rows with claims | Severity outcome; not a predictor |
| `LossRatio` | Annual claim cost divided by premium when premium is positive | Business outcome; not a predictor |

`ID` and `PolicyID` are identifiers, not model features. `ClaimsCount`,
`TotalClaims`, `HasClaim`, `AverageClaimCostEUR`, `LossRatio`, and source
equivalents are outcomes for a claim model. Keep them out of its predictor
matrix to prevent target leakage. The notebook leaves original columns in the
feature table so later modeling can select predictors deliberately.

Date intervals that imply a license or policy start after the renewal are
flagged in the report and left missing in the derived feature. The source dates
are not edited. Missing driver ages and vehicle measurements are retained.
Claim costs are not capped; their long tail is part of insurance risk.
