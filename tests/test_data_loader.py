"""Tests for loading and profiling the insurance dataset."""

import pandas as pd
import pytest

from src.data_loader import load_insurance_data, summarize_data_quality


def test_load_insurance_data_reads_csv_and_normalizes_core_types(tmp_path):
    data_path = tmp_path / "insurance.csv"
    pd.DataFrame(
        {
            " PolicyID ": ["P1", "P2"],
            "TransactionMonth": ["2015-02-01", "2015-03-01"],
            "TotalPremium": ["100.50", "200"],
            "TotalClaims": ["0", "25.75"],
        }
    ).to_csv(data_path, index=False)

    data = load_insurance_data(data_path)

    assert list(data.columns) == [
        "PolicyID",
        "TransactionMonth",
        "TotalPremium",
        "TotalClaims",
    ]
    assert str(data["TransactionMonth"].dtype).startswith("datetime64")
    assert data["TotalPremium"].tolist() == [100.5, 200.0]
    assert data["TotalClaims"].tolist() == [0, 25.75]


def test_load_insurance_data_detects_pipe_delimiter(tmp_path):
    data_path = tmp_path / "insurance.txt"
    data_path.write_text(
        "PolicyID|TransactionMonth|TotalPremium|TotalClaims\n"
        "P1|2015-02-01|100|0\n",
        encoding="utf-8",
    )

    data = load_insurance_data(data_path)

    assert data.shape == (1, 4)
    assert data.loc[0, "PolicyID"] == "P1"


def test_load_insurance_data_reports_missing_required_columns(tmp_path):
    data_path = tmp_path / "incomplete.csv"
    pd.DataFrame({"PolicyID": ["P1"], "TotalPremium": [100]}).to_csv(
        data_path,
        index=False,
    )

    with pytest.raises(ValueError, match="TotalClaims"):
        load_insurance_data(data_path)


def test_summarize_data_quality_reports_missing_and_duplicate_rows():
    data = pd.DataFrame({"Province": ["Gauteng", "Gauteng", None]})

    summary = summarize_data_quality(data)

    assert summary["rows"] == 3
    assert summary["columns"] == 1
    assert summary["duplicate_rows"] == 1
    assert summary["columns_summary"].loc[0, "missing_count"] == 1
