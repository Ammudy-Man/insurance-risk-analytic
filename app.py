"""Interactive Streamlit dashboard for the insurance portfolio project."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.ticker import PercentFormatter

from src.data_loader import load_insurance_data

PROJECT_ROOT = Path(__file__).resolve().parent
LOCAL_DATA_PATHS = (
    PROJECT_ROOT / "data" / "raw" / "motor_vehicle_insurance.csv",
    PROJECT_ROOT / "data" / "processed" / "motor_vehicle_insurance_clean.csv",
    PROJECT_ROOT / "data" / "processed" / "motor_vehicle_insurance_features.csv",
)

st.set_page_config(
    page_title="Insurance Risk Analytics",
    page_icon="📊",
    layout="wide",
)


def add_dashboard_fields(data: pd.DataFrame) -> pd.DataFrame:
    """Add dashboard outcome measures without changing source rows."""
    dashboard_data = data.copy()
    dashboard_data["TotalPremium"] = pd.to_numeric(
        dashboard_data["TotalPremium"], errors="coerce"
    )
    dashboard_data["TotalClaims"] = pd.to_numeric(
        dashboard_data["TotalClaims"], errors="coerce"
    )

    if "ClaimsCount" in dashboard_data:
        claim_measure = pd.to_numeric(dashboard_data["ClaimsCount"], errors="coerce")
    else:
        claim_measure = dashboard_data["TotalClaims"]
    dashboard_data["HasClaim"] = claim_measure.gt(0).astype("Int8")
    dashboard_data.loc[claim_measure.isna(), "HasClaim"] = pd.NA
    dashboard_data["LossRatio"] = dashboard_data["TotalClaims"].div(
        dashboard_data["TotalPremium"].where(dashboard_data["TotalPremium"].gt(0))
    )
    dashboard_data["TransactionMonth"] = pd.to_datetime(
        dashboard_data["TransactionMonth"], errors="coerce", utc=True, dayfirst=True
    )

    if {"Date_birth", "TransactionMonth"}.issubset(dashboard_data.columns):
        birth_date = pd.to_datetime(
            dashboard_data["Date_birth"], errors="coerce", utc=True, dayfirst=True
        )
        renewal_date = dashboard_data["TransactionMonth"]
        birthday_not_reached = (
            (renewal_date.dt.month < birth_date.dt.month)
            | (
                (renewal_date.dt.month == birth_date.dt.month)
                & (renewal_date.dt.day < birth_date.dt.day)
            )
        ).fillna(False)
        driver_age = renewal_date.dt.year - birth_date.dt.year - birthday_not_reached
        dashboard_data["DriverAgeYears"] = driver_age.where(
            renewal_date.notna() & birth_date.notna()
        )

    if "DriverAgeYears" in dashboard_data:
        age = pd.to_numeric(dashboard_data["DriverAgeYears"], errors="coerce")
        dashboard_data["DriverAgeBand"] = pd.cut(
            age,
            bins=[-float("inf"), 18, 25, 35, 45, 55, 65, float("inf")],
            labels=["Under 18", "18–24", "25–34", "35–44", "45–54", "55–64", "65+"],
            right=False,
        ).astype("string")

    return dashboard_data


def prepare_dataset(path: str | Path) -> pd.DataFrame:
    """Load a CSV through the project schema normalizer and add display fields."""
    return add_dashboard_fields(load_insurance_data(path))


@st.cache_data(show_spinner="Loading the insurance dataset…")
def load_local_dataset(path: str, modified_ns: int) -> pd.DataFrame:
    """Cache a local dataset and refresh the cache when its file changes."""
    del modified_ns  # Included in Streamlit's cache key to detect file changes.
    return prepare_dataset(path)


@st.cache_data(show_spinner="Reading the uploaded CSV…")
def load_uploaded_dataset(file_bytes: bytes, file_name: str) -> pd.DataFrame:
    """Read an uploaded CSV via a temporary file that is removed after loading."""
    safe_name = Path(file_name).name
    with TemporaryDirectory(prefix="insurance-dashboard-") as temporary_directory:
        csv_path = Path(temporary_directory) / safe_name
        csv_path.write_bytes(file_bytes)
        return prepare_dataset(csv_path)


def filter_category(
    data: pd.DataFrame,
    column: str,
    label: str,
) -> pd.DataFrame:
    """Show one category filter and return the matching policy periods."""
    if column not in data.columns:
        return data

    values = data[column].astype("string").fillna("(missing)")
    options = sorted(values.unique().tolist())
    selected = st.sidebar.selectbox(label, ["All"] + options)
    if selected == "All":
        return data
    return data.loc[values.eq(selected)]


def euro_amount(value: float) -> str:
    """Format a euro value for a compact KPI card."""
    if pd.isna(value):
        return "Not available"
    return f"€{value:,.2f}"


st.title("Insurance Risk Analytics Dashboard")
st.caption(
    "Explore historical policy-period patterns and saved validation results. "
    "This educational dashboard is not for pricing or underwriting decisions."
)

st.sidebar.header("Data and filters")
uploaded_file = st.sidebar.file_uploader("Upload an insurance CSV", type=["csv", "txt"])

try:
    if uploaded_file is not None:
        data = load_uploaded_dataset(uploaded_file.getvalue(), uploaded_file.name)
        data_source = f"Uploaded file: {Path(uploaded_file.name).name}"
    else:
        local_data_path = next(
            (path for path in LOCAL_DATA_PATHS if path.is_file()), None
        )
        if local_data_path is None:
            st.info(
                "No local CSV was found. Download the dataset into "
                "data/raw/motor_vehicle_insurance.csv or upload a compatible CSV "
                "using the control in the sidebar."
            )
            st.stop()
        data = load_local_dataset(
            str(local_data_path), local_data_path.stat().st_mtime_ns
        )
        data_source = str(local_data_path.relative_to(PROJECT_ROOT))
except (OSError, ValueError, KeyError) as error:
    st.error(f"Could not load the dataset: {error}")
    st.stop()

st.sidebar.caption(f"Source: {data_source}")

if data["TransactionMonth"].notna().any():
    available_dates = data["TransactionMonth"].dropna()
    first_date = available_dates.min().date()
    last_date = available_dates.max().date()
    chosen_dates = st.sidebar.date_input(
        "Renewal date range",
        value=(first_date, last_date),
        min_value=first_date,
        max_value=last_date,
    )
    if isinstance(chosen_dates, tuple) and len(chosen_dates) == 2:
        start_date, end_date = chosen_dates
        end_exclusive = pd.Timestamp(end_date, tz="UTC") + pd.Timedelta(days=1)
        filtered_data = data.loc[
            data["TransactionMonth"].ge(pd.Timestamp(start_date, tz="UTC"))
            & data["TransactionMonth"].lt(end_exclusive)
        ]
    else:
        filtered_data = data
else:
    filtered_data = data

filtered_data = filter_category(filtered_data, "Area", "Area code")
filtered_data = filter_category(filtered_data, "Type_fuel", "Fuel code")
filtered_data = filter_category(filtered_data, "Type_risk", "Vehicle risk code")

if filtered_data.empty:
    st.warning("No policy periods match these filters. Change the sidebar selections.")
    st.stop()

claim_frequency = filtered_data["HasClaim"].mean()
premium_total = filtered_data["TotalPremium"].sum(min_count=1)
claims_total = filtered_data["TotalClaims"].sum(min_count=1)
aggregate_loss_ratio = (
    claims_total / premium_total
    if pd.notna(premium_total) and premium_total > 0
    else pd.NA
)
policy_id_column = "PolicyID" if "PolicyID" in filtered_data else "ID"
unique_policies = filtered_data[policy_id_column].nunique(dropna=True)

overview_tab, segments_tab, models_tab = st.tabs(
    ["Portfolio overview", "Risk segments", "Model evaluation"]
)

with overview_tab:
    first_row = st.columns(4)
    first_row[0].metric("Policy periods", f"{len(filtered_data):,}")
    first_row[1].metric("Unique policy IDs", f"{unique_policies:,}")
    first_row[2].metric(
        "Claim frequency",
        f"{claim_frequency:.2%}" if pd.notna(claim_frequency) else "Not available",
    )
    first_row[3].metric(
        "Aggregate loss ratio",
        f"{aggregate_loss_ratio:.2%}"
        if pd.notna(aggregate_loss_ratio)
        else "Not available",
    )

    second_row = st.columns(2)
    second_row[0].metric("Total premium", euro_amount(premium_total))
    second_row[1].metric("Total claims", euro_amount(claims_total))

    st.subheader("Monthly claim frequency")
    dated_data = filtered_data.dropna(subset=["TransactionMonth"]).copy()
    if dated_data.empty:
        st.info("There are no valid renewal dates in the selected rows.")
    else:
        dated_data["Month"] = (
            dated_data["TransactionMonth"]
            .dt.tz_convert(None)
            .dt.to_period("M")
            .astype(str)
        )
        monthly_frequency = (
            dated_data.groupby("Month", as_index=True)["HasClaim"]
            .mean()
            .mul(100)
            .rename("Claim frequency (%)")
        )
        st.line_chart(monthly_frequency)
        st.caption(
            "The newest observed periods may have incomplete claim run-off; "
            "a change in observed claims is not proof of a change in underlying risk."
        )

with segments_tab:
    segment_options = {
        "Driver age band": "DriverAgeBand",
        "Vehicle risk code": "Type_risk",
        "Area code": "Area",
        "Fuel code": "Type_fuel",
    }
    segment_options = {
        label: column
        for label, column in segment_options.items()
        if column in filtered_data.columns
    }
    if not segment_options:
        st.info("This CSV does not include a supported risk-segment field.")
    else:
        selected_segment = st.selectbox("Compare groups by", list(segment_options))
        segment_column = segment_options[selected_segment]
        segment_data = filtered_data.copy()
        segment_data["Segment"] = (
            segment_data[segment_column].astype("string").fillna("(missing)")
        )
        segment_summary = (
            segment_data.groupby("Segment", dropna=False)
            .agg(
                policy_periods=("HasClaim", "size"),
                claim_frequency=("HasClaim", "mean"),
                total_premium=("TotalPremium", "sum"),
                total_claims=("TotalClaims", "sum"),
            )
            .reset_index()
        )
        segment_summary["aggregate_loss_ratio"] = segment_summary["total_claims"].div(
            segment_summary["total_premium"].where(
                segment_summary["total_premium"].gt(0)
            )
        )
        plot_data = segment_summary.dropna(subset=["claim_frequency"]).sort_values(
            "claim_frequency"
        )
        if plot_data.empty:
            st.info("Claim outcomes are missing for the selected groups.")
        else:
            figure, axis = plt.subplots(figsize=(10, max(3, 0.55 * len(plot_data))))
            figure.patch.set_facecolor("#0e1117")
            axis.set_facecolor("#0e1117")
            bars = axis.barh(
                plot_data["Segment"],
                plot_data["claim_frequency"],
                color="#4c9f8f",
            )
            axis.xaxis.set_major_formatter(PercentFormatter(xmax=1))
            axis.set_xlabel("Claim frequency", color="#e6e6e6")
            axis.set_ylabel(selected_segment, color="#e6e6e6")
            axis.tick_params(colors="#d0d0d0")
            axis.grid(axis="x", linestyle="--", alpha=0.25, color="#b0b0b0")
            axis.set_axisbelow(True)
            axis.set_xlim(
                left=0,
                right=max(0.05, float(plot_data["claim_frequency"].max()) * 1.2),
            )
            for bar, frequency in zip(bars, plot_data["claim_frequency"], strict=True):
                axis.text(
                    bar.get_width(),
                    bar.get_y() + bar.get_height() / 2,
                    f" {frequency:.1%}",
                    va="center",
                    color="#e6e6e6",
                )
            for spine in axis.spines.values():
                spine.set_color("#606060")
            figure.tight_layout()
            st.pyplot(figure)
            plt.close(figure)

        display_summary = segment_summary.sort_values(
            "claim_frequency", ascending=False
        ).rename(
            columns={
                "policy_periods": "Policy periods",
                "claim_frequency": "Claim frequency",
                "total_premium": "Total premium (€)",
                "total_claims": "Total claims (€)",
                "aggregate_loss_ratio": "Aggregate loss ratio",
            }
        )
        display_summary["Claim frequency"] = display_summary["Claim frequency"].map(
            lambda value: f"{value:.1%}" if pd.notna(value) else "Not available"
        )
        display_summary["Aggregate loss ratio"] = display_summary[
            "Aggregate loss ratio"
        ].map(lambda value: f"{value:.1%}" if pd.notna(value) else "Not available")
        st.dataframe(
            display_summary[
                [
                    "Segment",
                    "Policy periods",
                    "Claim frequency",
                    "Aggregate loss ratio",
                    "Total premium (€)",
                    "Total claims (€)",
                ]
            ],
            hide_index=True,
            width="stretch",
        )
        st.caption(
            "Compare group sizes as well as rates. These are descriptive historical "
            "associations, not causal effects."
        )

with models_tab:
    model_metrics_path = PROJECT_ROOT / "reports" / "model_validation_comparison.csv"
    if not model_metrics_path.is_file():
        st.info("The saved model comparison table is not available in this checkout.")
    else:
        model_metrics = pd.read_csv(model_metrics_path)
        validation_metrics = model_metrics.loc[
            model_metrics["partition"].eq("validation")
        ].copy()
        st.subheader("Saved temporal validation results")
        st.dataframe(
            validation_metrics[
                ["model", "roc_auc", "average_precision", "precision", "recall", "f1"]
            ]
            .rename(
                columns={
                    "model": "Model",
                    "roc_auc": "ROC-AUC",
                    "average_precision": "Average precision",
                    "precision": "Precision",
                    "recall": "Recall",
                    "f1": "F1 score",
                }
            )
            .round(3),
            hide_index=True,
            width="stretch",
        )
        st.bar_chart(
            validation_metrics.set_index("model")[
                ["roc_auc", "average_precision", "f1"]
            ]
        )
        st.caption(
            "These are saved validation metrics, not predictions for the filtered "
            "rows. See the model card and final report for run-off and model-use "
            "limitations."
        )

st.divider()
st.caption(
    "Source data: Lledó and Pavía, Dataset of an actual motor vehicle insurance "
    "portfolio (Mendeley Data, DOI 10.17632/5cxyb5fp4f.2)."
)
