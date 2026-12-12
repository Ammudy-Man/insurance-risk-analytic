"""Leakage-aware baseline models for claim occurrence prediction."""

from __future__ import annotations

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit

TARGET_COLUMN = "HasClaim"
GROUP_COLUMN = "PolicyID"

# Candidate fields are available by policy renewal and are not claim outcomes.
NUMERIC_FEATURES = (
    "DriverAgeYears",
    "VehicleAgeYears",
    "YearsLicensed",
    "PolicyTenureYears",
    "RenewalMonth",
    "Seniority",
    "Policies_in_force",
    "Max_policies",
    "Max_products",
    "Power",
    "Cylinder_capacity",
    "Value_vehicle",
    "N_doors",
    "Length",
    "Weight",
)
CATEGORICAL_FEATURES = (
    "Distribution_channel",
    "Payment",
    "Type_risk",
    "Area",
    "Second_driver",
    "Type_fuel",
)


def split_by_policy_group(
    data: pd.DataFrame,
    *,
    test_size: float = 0.2,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.Series, pd.Series]:
    """Split policy-periods while keeping each PolicyID in one partition.

    Returns train/test predictors, train/test targets, and the corresponding
    group IDs so callers can verify that no policy crosses the split.
    """
    predictors = [*NUMERIC_FEATURES, *CATEGORICAL_FEATURES]
    required = [*predictors, TARGET_COLUMN, GROUP_COLUMN]
    missing = [column for column in required if column not in data.columns]
    if missing:
        raise ValueError("Missing modeling columns: " + ", ".join(missing))
    if data[TARGET_COLUMN].isna().any() or data[GROUP_COLUMN].isna().any():
        raise ValueError(
            "Target and policy group columns must not contain missing values."
        )

    X = data[predictors].copy()
    for column in NUMERIC_FEATURES:
        X[column] = pd.to_numeric(X[column], errors="coerce").astype("float64")
    y = pd.to_numeric(data[TARGET_COLUMN], errors="raise").astype("int8")
    groups = data[GROUP_COLUMN].copy()

    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=test_size,
        random_state=random_state,
    )
    train_index, test_index = next(splitter.split(X, y, groups))
    return (
        X.iloc[train_index].copy(),
        X.iloc[test_index].copy(),
        y.iloc[train_index].copy(),
        y.iloc[test_index].copy(),
        groups.iloc[train_index].copy(),
        groups.iloc[test_index].copy(),
    )


def split_by_time(
    data: pd.DataFrame,
    *,
    date_column: str = "TransactionMonth",
    train_fraction: float = 0.70,
    validation_fraction: float = 0.15,
) -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.Series,
    pd.Series,
    pd.Series,
    dict[str, object],
]:
    """Split complete calendar months into train, validation, and test periods.

    Earlier months train the model, the next months select a probability
    threshold, and the latest months are reserved for a final future-period
    evaluation. Policy IDs may repeat across time, but are never predictors.
    """
    predictors = [*NUMERIC_FEATURES, *CATEGORICAL_FEATURES]
    required = [*predictors, TARGET_COLUMN, date_column]
    missing = [column for column in required if column not in data.columns]
    if missing:
        raise ValueError("Missing modeling columns: " + ", ".join(missing))
    if data[TARGET_COLUMN].isna().any():
        raise ValueError("Target column must not contain missing values.")
    if not 0 < train_fraction < 1 or not 0 < validation_fraction < 1:
        raise ValueError("Train and validation fractions must each be between 0 and 1.")
    if train_fraction + validation_fraction >= 1:
        raise ValueError("Train and validation fractions must sum to less than 1.")

    dates = pd.to_datetime(data[date_column], errors="coerce", utc=True)
    if dates.isna().any():
        raise ValueError(f"Date column {date_column!r} has missing or invalid values.")
    months = dates.dt.strftime("%Y-%m")
    ordered_months = sorted(months.unique())
    if len(ordered_months) < 3:
        raise ValueError("At least three distinct months are needed for a time split.")

    train_end = int(len(ordered_months) * train_fraction)
    validation_end = int(len(ordered_months) * (train_fraction + validation_fraction))
    if (
        train_end < 1
        or validation_end <= train_end
        or validation_end >= len(ordered_months)
    ):
        raise ValueError("Fractions do not leave at least one month in each split.")
    train_months = ordered_months[:train_end]
    validation_months = ordered_months[train_end:validation_end]
    test_months = ordered_months[validation_end:]

    X = data[predictors].copy()
    for column in NUMERIC_FEATURES:
        X[column] = pd.to_numeric(X[column], errors="coerce").astype("float64")
    y = pd.to_numeric(data[TARGET_COLUMN], errors="raise").astype("int8")

    train_mask = months.isin(train_months)
    validation_mask = months.isin(validation_months)
    test_mask = months.isin(test_months)
    split_info = {
        "train_months": (train_months[0], train_months[-1]),
        "validation_months": (validation_months[0], validation_months[-1]),
        "test_months": (test_months[0], test_months[-1]),
        "train_month_count": len(train_months),
        "validation_month_count": len(validation_months),
        "test_month_count": len(test_months),
    }
    return (
        X.loc[train_mask].copy(),
        X.loc[validation_mask].copy(),
        X.loc[test_mask].copy(),
        y.loc[train_mask].copy(),
        y.loc[validation_mask].copy(),
        y.loc[test_mask].copy(),
        split_info,
    )


class BalancedLogisticBaseline:
    """Pandas preprocessing plus scikit-learn logistic regression.

    Median/mode imputation, numeric standardization, and one-hot category
    columns are learned from the training frame at ``fit`` time. This keeps
    test data out of preprocessing and keeps each learned transformation
    explicit.
    """

    def __init__(self) -> None:
        self.classifier = LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            random_state=42,
            solver="liblinear",
        )
        self.numeric_medians: pd.Series | None = None
        self.numeric_means: pd.Series | None = None
        self.numeric_scales: pd.Series | None = None
        self.categorical_modes: dict[str, str] = {}
        self.encoded_columns: pd.Index | None = None

    def _encode(self, data: pd.DataFrame, *, fit: bool) -> pd.DataFrame:
        numeric = data.loc[:, NUMERIC_FEATURES].apply(pd.to_numeric, errors="coerce")
        if fit:
            self.numeric_medians = numeric.median().fillna(0.0)
            imputed_numeric = numeric.fillna(self.numeric_medians)
            self.numeric_means = imputed_numeric.mean()
            self.numeric_scales = (
                imputed_numeric.std(ddof=0).replace(0, 1.0).fillna(1.0)
            )
        if (
            self.numeric_medians is None
            or self.numeric_means is None
            or self.numeric_scales is None
        ):
            raise RuntimeError("Fit the model before encoding prediction data.")

        imputed_numeric = numeric.fillna(self.numeric_medians)
        scaled_numeric = (imputed_numeric - self.numeric_means) / self.numeric_scales

        categorical = pd.DataFrame(index=data.index)
        for column in CATEGORICAL_FEATURES:
            values = data[column].astype("string")
            if fit:
                mode = values.dropna().mode()
                self.categorical_modes[column] = (
                    str(mode.iloc[0]) if not mode.empty else "Missing"
                )
            categorical[column] = values.fillna(self.categorical_modes[column]).astype(
                str
            )
        encoded_categorical = pd.get_dummies(
            categorical,
            columns=list(CATEGORICAL_FEATURES),
            dtype="float64",
        )
        encoded = pd.concat([scaled_numeric, encoded_categorical], axis=1)

        if fit:
            self.encoded_columns = encoded.columns
        if self.encoded_columns is None:
            raise RuntimeError("Fit the model before encoding prediction data.")
        return encoded.reindex(columns=self.encoded_columns, fill_value=0.0)

    def fit(self, X: pd.DataFrame, y: pd.Series) -> BalancedLogisticBaseline:
        """Learn preprocessing and fit the class-weighted logistic model."""
        encoded = self._encode(X, fit=True)
        self.classifier.fit(encoded, y)
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """Apply preprocessing learned from the training frame."""
        return self._encode(X, fit=False)

    def predict(self, X: pd.DataFrame) -> pd.Series:
        """Predict claim classes at a 0.5 threshold."""
        encoded = self._encode(X, fit=False)
        return pd.Series(self.classifier.predict(encoded), index=X.index)

    def predict_proba(self, X: pd.DataFrame) -> pd.DataFrame:
        """Return probabilities for no-claim and claim classes."""
        encoded = self._encode(X, fit=False)
        return pd.DataFrame(
            self.classifier.predict_proba(encoded),
            index=X.index,
            columns=[0, 1],
        )


def build_baseline_models() -> dict[str, object]:
    """Build a majority-class benchmark and a class-weighted logistic model."""
    return {
        "majority_class": DummyClassifier(strategy="most_frequent"),
        "balanced_logistic_regression": BalancedLogisticBaseline(),
    }


def evaluate_at_threshold(
    y: pd.Series,
    probabilities: pd.Series,
    threshold: float,
) -> dict[str, float | int]:
    """Calculate classification metrics at an explicit probability threshold."""
    predicted = (probabilities >= threshold).astype("int8")
    matrix = confusion_matrix(y, predicted, labels=[0, 1]).astype(int)
    return {
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(y, predicted)),
        "balanced_accuracy": float(balanced_accuracy_score(y, predicted)),
        "precision": float(precision_score(y, predicted, zero_division=0)),
        "recall": float(recall_score(y, predicted, zero_division=0)),
        "f1": float(f1_score(y, predicted, zero_division=0)),
        "true_negative": int(matrix[0, 0]),
        "false_positive": int(matrix[0, 1]),
        "false_negative": int(matrix[1, 0]),
        "true_positive": int(matrix[1, 1]),
    }


def evaluate_binary_classifier(
    model: object,
    X: pd.DataFrame,
    y: pd.Series,
) -> tuple[dict[str, float], list[list[int]]]:
    """Evaluate positive-class predictions at the model's default 0.5 cutoff."""
    predicted = model.predict(X)
    probability_output = model.predict_proba(X)
    probabilities = (
        probability_output[1]
        if isinstance(probability_output, pd.DataFrame)
        else probability_output[:, 1]
    )
    matrix = confusion_matrix(y, predicted, labels=[0, 1]).astype(int).tolist()
    metrics = {
        "roc_auc": float(roc_auc_score(y, probabilities))
        if y.nunique() == 2
        else float("nan"),
        "average_precision": float(average_precision_score(y, probabilities)),
        "accuracy": float(accuracy_score(y, predicted)),
        "balanced_accuracy": float(balanced_accuracy_score(y, predicted)),
        "precision": float(precision_score(y, predicted, zero_division=0)),
        "recall": float(recall_score(y, predicted, zero_division=0)),
        "f1": float(f1_score(y, predicted, zero_division=0)),
    }
    return metrics, matrix
