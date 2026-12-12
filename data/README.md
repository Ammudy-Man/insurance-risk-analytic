# Dataset

The project currently uses the public **Dataset of an actual motor vehicle
insurance portfolio**, shared by Josep Lledó and Jose M. Pavía through
Mendeley Data. It contains 105,555 policy-period rows and 30 columns from a
Spanish insurer (November 2015–December 2018). Premiums and claim costs are
in euros.

- Dataset page and citation: <https://doi.org/10.17632/5cxyb5fp4f.2>
- Main CSV download: <https://data.mendeley.com/public-files/datasets/5cxyb5fp4f/files/e83f1f20-b93e-4971-97a4-5c9a2b7baeef/file_downloaded>
- License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Download the main CSV into `data/raw/motor_vehicle_insurance.csv`. The raw
folder is ignored by Git; add it to DVC later if the team needs to version the
data. Give credit to the dataset authors and DOI when sharing results.

This substitute does not include South African provinces/postcodes or gender.
It can support claim-frequency, claim-cost, premium, vehicle-risk, and
policyholder-age analysis, but it cannot answer assignment questions that
require those missing fields.

## Day 3 cleaning policy

- Keep the raw CSV unchanged; cleaning writes a separate file under
  `data/processed/`.
- Remove only exact duplicate rows. Repeated `ID` values are kept because an
  ID can occur in multiple policy periods.
- Parse date columns and validate the required ID, period, premium, and claim
  fields. Stop and review invalid required values instead of silently filling
  or deleting them.
- Preserve missing `Length`, `Type_fuel`, and `Date_lapse` values. Do not infer
  a no-lapse status from a missing lapse date or recode `Lapse` as binary.
- Keep large claim costs until they are checked against policy context; do not
  cap outliers during this cleaning pass.

Run `notebooks/02_data_cleaning.ipynb` to apply these rules and save the
cleaned local CSV. The processed data folder is ignored by Git.
