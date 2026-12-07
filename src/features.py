"""Feature engineering for cleaned motor-insurance policy periods."""

from __future__ import annotations

import pandas as pd

DATE_COLUMNS = (
    "Date_last_renewal",
    "Date_birth",
    "Date_driving_licence",
    "Date_start_contract",
)
CLAIM_OUTCOME_COLUMNS = (
    "HasClaim",
    "ClaimsCount",
    "TotalClaims",
    "AverageClaimCostEUR",
    "LossRatio",
)


def engineer_insurance_features(
    data: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Add policyholder, vehicle, and claim outcome features.

    Pass the cleaned in-memory frame from ``clean_insurance_data`` so the
    source dates are already parsed. Negative date intervals are flagged by
    leaving the derived interval missing; source dates remain unchanged.
    Claim-derived fields are outcomes and must not be used as model inputs for
    claim prediction.
    """
    required_columns = (
        *DATE_COLUMNS,
        "Year_matriculation",
        "TotalPremium",
        "TotalClaims",
        "ClaimsCount",
    )
    missing_columns = [column for column in required_columns if column not in data]
    if missing_columns:
        raise ValueError("Missing feature source columns: " + ", ".join(missing_columns))

    unparsed_dates = [
        column
        for column in DATE_COLUMNS
        if not pd.api.types.is_datetime64_any_dtype(data[column].dtype)
    ]
    if unparsed_dates:
        raise TypeError(
            "Run clean_insurance_data before feature engineering; these dates "
            "are not parsed: "
            + ", ".join(unparsed_dates)
        )

    features = data.copy()
    reference_date = features["Date_last_renewal"]

    birth_date = features["Date_birth"]
    before_birthday = (
        (reference_date.dt.month < birth_date.dt.month)
        | (
            (reference_date.dt.month == birth_date.dt.month)
            & (reference_date.dt.day < birth_date.dt.day)
        )
    ).fillna(False)
    features["DriverAgeYears"] = (
        reference_date.dt.year - birth_date.dt.year - before_birthday.astype("int64")
    ).astype("Int64")

    license_days = (
        reference_date - features["Date_driving_licence"]
    ).dt.days
    invalid_license_intervals = license_days < 0
    features["YearsLicensed"] = (license_days / 365.25).where(
        ~invalid_license_intervals
    )

    tenure_days = (reference_date - features["Date_start_contract"]).dt.days
    invalid_tenure_intervals = tenure_days < 0
    features["PolicyTenureYears"] = (tenure_days / 365.25).where(
        ~invalid_tenure_intervals
    )

    model_year = pd.to_numeric(features["Year_matriculation"], errors="coerce")
    vehicle_age = reference_date.dt.year - model_year
    invalid_vehicle_ages = vehicle_age < 0
    features["VehicleAgeYears"] = vehicle_age.where(~invalid_vehicle_ages)
    features["RenewalMonth"] = reference_date.dt.month.astype("Int64")

    claims_count = pd.to_numeric(features["ClaimsCount"], errors="coerce")
    claim_cost = pd.to_numeric(features["TotalClaims"], errors="coerce")
    premium = pd.to_numeric(features["TotalPremium"], errors="coerce")
    features["HasClaim"] = claims_count.gt(0).astype("int8")
    features["AverageClaimCostEUR"] = (claim_cost / claims_count).where(
        claims_count > 0
    )
    features["LossRatio"] = (claim_cost / premium).where(premium > 0)

    feature_report = {
        "rows": int(len(features)),
        "negative_license_intervals": int(invalid_license_intervals.sum()),
        "negative_policy_tenure_intervals": int(invalid_tenure_intervals.sum()),
        "negative_vehicle_ages": int(invalid_vehicle_ages.sum()),
        "drivers_under_18_at_renewal": int((features["DriverAgeYears"] < 18).sum()),
    }
    return features, feature_report
