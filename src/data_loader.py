"""Loading and first-pass quality checks for the insurance dataset."""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

CORE_COLUMN_ALIASES = {
    "PolicyID": ("PolicyID", "ID"),
    "TransactionMonth": ("TransactionMonth", "Date_last_renewal"),
    "TotalPremium": ("TotalPremium", "Premium"),
    "TotalClaims": ("TotalClaims", "Cost_claims_year"),
}
OPTIONAL_COLUMN_ALIASES = {"ClaimsCount": ("ClaimsCount", "N_claims_year")}
FINANCIAL_COLUMNS = ("TotalPremium", "TotalClaims")
POSSIBLE_SEPARATORS = (",", "|", "\t", ";")


def detect_separator(path: str | Path) -> str:
    """Detect a common text delimiter from the file's header and sample."""
    file_path = Path(path)
    with file_path.open("r", encoding="utf-8-sig", errors="replace") as stream:
        sample = stream.read(64_000)

    if not sample.strip():
        raise ValueError(f"The data file is empty: {file_path}")

    try:
        return (
            csv.Sniffer()
            .sniff(
                sample,
                delimiters="".join(POSSIBLE_SEPARATORS),
            )
            .delimiter
        )
    except csv.Error:
        # Fall back to the most common delimiter in the first non-empty line.
        first_line = next(line for line in sample.splitlines() if line.strip())
        counts = {
            separator: first_line.count(separator) for separator in POSSIBLE_SEPARATORS
        }
        separator, count = max(counts.items(), key=lambda item: item[1])
        if count == 0:
            raise ValueError("Could not detect a delimiter in the data file.")
        return separator


def load_insurance_data(
    path: str | Path,
    *,
    separator: str | None = None,
) -> pd.DataFrame:
    """Read insurance data and add normalized core columns.

    CSV and text files are supported. Archives should be extracted first.
    The course schema and the public Mendeley motor portfolio schema are
    recognized. Source columns are retained; normalized columns are added
    when the source uses alternate names. No values are imputed or removed.
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Insurance data file not found: {file_path}")

    delimiter = separator or detect_separator(file_path)
    data = pd.read_csv(
        file_path,
        sep=delimiter,
        encoding="utf-8-sig",
        low_memory=False,
    )

    # Trim accidental whitespace from headers before checking the schema.
    data.columns = [str(column).strip() for column in data.columns]
    if data.columns.duplicated().any():
        duplicates = data.columns[data.columns.duplicated()].tolist()
        raise ValueError(f"Duplicate column names after trimming: {duplicates}")

    missing_columns = [
        canonical
        for canonical, aliases in CORE_COLUMN_ALIASES.items()
        if not any(alias in data.columns for alias in aliases)
    ]
    if missing_columns:
        raise ValueError(
            "Dataset is missing required columns (or recognized aliases): "
            + ", ".join(missing_columns)
        )

    for canonical, aliases in CORE_COLUMN_ALIASES.items():
        if canonical not in data.columns:
            source = next(alias for alias in aliases if alias in data.columns)
            data[canonical] = data[source]

    for canonical, aliases in OPTIONAL_COLUMN_ALIASES.items():
        if canonical not in data.columns:
            source = next((alias for alias in aliases if alias in data.columns), None)
            if source is not None:
                data[canonical] = data[source]

    # Parse dates and financial measures without silently filling bad values.
    data["TransactionMonth"] = pd.to_datetime(
        data["TransactionMonth"],
        errors="coerce",
        utc=True,
        dayfirst=True,
    )
    for column in FINANCIAL_COLUMNS:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    if "ClaimsCount" in data.columns:
        data["ClaimsCount"] = pd.to_numeric(data["ClaimsCount"], errors="coerce")

    return data


def summarize_data_quality(data: pd.DataFrame) -> dict[str, object]:
    """Return dataset dimensions, duplicate-row count, and per-column checks."""
    row_count, column_count = data.shape
    quality_by_column = pd.DataFrame(
        {
            "column": data.columns,
            "dtype": [str(dtype) for dtype in data.dtypes],
            "missing_count": data.isna().sum().to_numpy(),
            "missing_percent": (data.isna().mean() * 100).round(2).to_numpy(),
            "unique_count": data.nunique(dropna=True).to_numpy(),
        }
    )

    return {
        "rows": int(row_count),
        "columns": int(column_count),
        "duplicate_rows": int(data.duplicated().sum()),
        "columns_summary": quality_by_column,
    }
