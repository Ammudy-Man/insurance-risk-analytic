"""Reproducible, conservative cleaning for insurance policy-period data."""

from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = ("PolicyID", "TransactionMonth", "TotalPremium", "TotalClaims")
DATE_COLUMNS = (
    "TransactionMonth",
    "Date_start_contract",
    "Date_last_renewal",
    "Date_next_renewal",
    "Date_birth",
    "Date_driving_licence",
    "Date_lapse",
)
NON_NEGATIVE_COLUMNS = ("TotalPremium", "TotalClaims", "ClaimsCount")


def clean_insurance_data(
    data: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, int | list[str]]]:
    """Clean types and exact duplicate rows without imputing missing values.

    Repeated policy IDs are retained because a policy-product can have multiple
    annual observation rows. Missing vehicle fields and lapse dates are also
    preserved for explicit handling during later feature preparation.
    """
    cleaned = data.copy()
    rows_before = len(cleaned)
    missing_before = int(cleaned.isna().sum().sum())

    exact_duplicates_removed = int(cleaned.duplicated().sum())
    if exact_duplicates_removed:
        cleaned = cleaned.drop_duplicates(keep="first").reset_index(drop=True)

    missing_required = [
        column
        for column in REQUIRED_COLUMNS
        if column not in cleaned.columns or cleaned[column].isna().any()
    ]
    if missing_required:
        raise ValueError(
            "Required fields are missing or contain null values: "
            + ", ".join(missing_required)
        )

    parsed_date_columns: list[str] = []
    for column in DATE_COLUMNS:
        if column not in cleaned.columns:
            continue

        original = cleaned[column]
        parsed = pd.to_datetime(
            original,
            errors="coerce",
            dayfirst=True,
            utc=True,
        )
        invalid_dates = original.notna() & parsed.isna()
        if invalid_dates.any():
            raise ValueError(
                f"Found {int(invalid_dates.sum())} invalid values in {column}."
            )

        cleaned[column] = parsed
        parsed_date_columns.append(column)

    for column in NON_NEGATIVE_COLUMNS:
        if column not in cleaned.columns:
            continue

        original = cleaned[column]
        numeric = pd.to_numeric(original, errors="coerce")
        invalid_values = original.notna() & numeric.isna()
        if invalid_values.any():
            raise ValueError(
                f"Found {int(invalid_values.sum())} non-numeric values in {column}."
            )
        if numeric.lt(0).any():
            raise ValueError(
                f"Found negative values in {column}; review before cleaning."
            )

        cleaned[column] = numeric

    report: dict[str, int | list[str]] = {
        "rows_before": int(rows_before),
        "exact_duplicates_removed": exact_duplicates_removed,
        "rows_after": len(cleaned),
        "missing_values_before": missing_before,
        "missing_values_after": int(cleaned.isna().sum().sum()),
        "date_columns_parsed": parsed_date_columns,
    }
    return cleaned, report
