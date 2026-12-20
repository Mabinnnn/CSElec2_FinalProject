"""Dataset cleaning operations and the leakage-free model preprocessing pipeline.

Two kinds of steps exist:
  * Cleaning steps (this file, top) are row-wise or structural. They learn nothing from the data
    (remove duplicates, drop columns, convert types ...), so applying them before the split cannot leak.
  * Fitted steps (imputer, scaler, encoder) are built by `build_preprocessor` and are only ever fitted on
    the TRAINING rows inside a scikit-learn Pipeline, after the train/test split.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd
from pandas.api import types as pdt
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, OneHotEncoder, OrdinalEncoder, RobustScaler, StandardScaler

from .data_loader import column_kind
from .errors import ValidationError

NUM_IMPUTE_OPTIONS = {"Median": "median", "Mean": "mean", "Most frequent value": "most_frequent", "Constant 0": "zero"}
CAT_IMPUTE_OPTIONS = {"Most frequent value": "most_frequent", "Label 'Missing'": "missing_label"}
SCALING_OPTIONS = {"Standardize (mean 0, std 1)": "standard", "Min-max (0 to 1)": "minmax",
                   "Robust (median / IQR)": "robust", "None": "none"}
ENCODING_OPTIONS = {"One-hot (one column per category)": "onehot", "Ordinal (integer codes)": "ordinal"}
MISSING_ROWS_OPTIONS = {"Fill missing values (imputation)": "impute", "Drop rows that have missing values": "drop_rows"}
SCALERS = {"standard": StandardScaler, "minmax": MinMaxScaler, "robust": RobustScaler}


@dataclass
class PrepSettings:
    """Settings for the steps that are FITTED on training data only."""
    num_impute: str = "median"
    cat_impute: str = "most_frequent"
    scaling: str = "standard"
    encoding: str = "onehot"
    missing_rows: str = "impute"

    def describe(self) -> str:
        inv = lambda d, v: next(k for k, x in d.items() if x == v)  # noqa: E731
        return (f"missing values: {inv(MISSING_ROWS_OPTIONS, self.missing_rows)}; numeric fill: "
                f"{inv(NUM_IMPUTE_OPTIONS, self.num_impute)}; category fill: {inv(CAT_IMPUTE_OPTIONS, self.cat_impute)}; "
                f"scaling: {inv(SCALING_OPTIONS, self.scaling)}; encoding: {inv(ENCODING_OPTIONS, self.encoding)}")


def make_imputer(strategy: str, numeric: bool) -> SimpleImputer:
    if numeric:
        return SimpleImputer(strategy="constant", fill_value=0) if strategy == "zero" else SimpleImputer(strategy=strategy)
    if strategy == "missing_label":
        return SimpleImputer(strategy="constant", fill_value="Missing")
    return SimpleImputer(strategy="most_frequent")


def split_columns(X: pd.DataFrame) -> tuple[list[str], list[str]]:
    num, cat = [], []
    for c in X.columns:
        (num if column_kind(X[c]) == "numeric" else cat).append(c)
    return num, cat


def normalize_X(X: pd.DataFrame) -> pd.DataFrame:
    """Row-wise tidy-up (no learning): booleans/categories become plain strings, NaN stays NaN."""
    X = X.copy()
    for c in X.columns:
        if column_kind(X[c]) != "numeric":
            s = X[c]
            X[c] = pd.Series(np.where(s.isna(), np.nan, s.astype(str)), index=X.index, dtype=object)
        else:
            X[c] = pd.to_numeric(X[c], errors="coerce").astype(float)
    return X


def build_preprocessor(numeric_cols, categorical_cols, settings: PrepSettings, scale: bool = True) -> ColumnTransformer:
    parts = []
    if numeric_cols:
        steps = [("impute", make_imputer(settings.num_impute, True))]
        if scale and settings.scaling != "none":
            steps.append(("scale", SCALERS[settings.scaling]()))
        parts.append(("num", Pipeline(steps), list(numeric_cols)))
    if categorical_cols:
        if settings.encoding == "ordinal":
            enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
        else:
            enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
        parts.append(("cat", Pipeline([("impute", make_imputer(settings.cat_impute, False)), ("encode", enc)]),
                      list(categorical_cols)))
    return ColumnTransformer(parts, remainder="drop", verbose_feature_names_out=False)


# ------------------------------------------------------------------------------------ cleaning ops
@dataclass
class OpResult:
    df: pd.DataFrame
    message: str
    affected: int = 0


def count_duplicates(df: pd.DataFrame) -> int:
    return int(df.duplicated().sum())


def remove_duplicates(df: pd.DataFrame) -> OpResult:
    n = count_duplicates(df)
    if n == 0:
        return OpResult(df, "No duplicate rows were found; nothing removed.", 0)
    out = df.drop_duplicates().reset_index(drop=True)
    return OpResult(out, f"Removed {n:,} duplicate row(s) (first occurrence kept). Rows: {len(df):,} → {len(out):,}.", n)


def replace_placeholders(df: pd.DataFrame, tokens: list[str]) -> OpResult:
    toks = {t.strip().lower() for t in tokens if t.strip()}
    if not toks:
        raise ValidationError("Enter at least one placeholder value, e.g. ?, N/A, -")
    out = df.copy()
    total, notes, to_numeric = 0, [], []
    for c in out.columns:
        if column_kind(out[c]) in ("numeric", "boolean", "datetime"):
            continue
        s = out[c]
        hit = s.notna() & s.astype(str).str.strip().str.lower().isin(toks)
        n = int(hit.sum())
        if n:
            out[c] = s.mask(hit, np.nan)
            total += n
            notes.append(f"{c} ({n})")
            conv = pd.to_numeric(out[c], errors="coerce")
            if conv.notna().sum() == out[c].notna().sum() and conv.notna().any():
                out[c] = conv
                to_numeric.append(c)
    if total == 0:
        return OpResult(df, "None of those placeholder values were found; nothing changed.", 0)
    msg = f"Replaced {total:,} placeholder value(s) with missing (NaN) in: " + ", ".join(notes) + "."
    if to_numeric:
        msg += " Columns now numeric: " + ", ".join(to_numeric) + "."
    return OpResult(out, msg, total)


def drop_missing_rows(df: pd.DataFrame, column: str | None = None) -> OpResult:
    sub = [column] if column else list(df.columns)
    mask = df[sub].isna().any(axis=1)
    n = int(mask.sum())
    if n == 0:
        return OpResult(df, "No rows with missing values in the chosen scope; nothing removed.", 0)
    out = df[~mask].reset_index(drop=True)
    scope = f"column '{column}'" if column else "any column"
    return OpResult(out, f"Dropped {n:,} row(s) with a missing value in {scope}. Rows: {len(df):,} → {len(out):,}.", n)


def drop_columns(df: pd.DataFrame, cols: list[str]) -> OpResult:
    if not cols:
        raise ValidationError("Tick at least one column to drop.")
    if len(cols) >= df.shape[1]:
        raise ValidationError("You cannot drop every column.")
    return OpResult(df.drop(columns=cols), f"Dropped {len(cols)} column(s): {', '.join(cols)}.", len(cols))


def drop_sparse_columns(df: pd.DataFrame, threshold_pct: float) -> OpResult:
    pct = df.isna().mean() * 100
    cols = [c for c in df.columns if pct[c] > threshold_pct]
    if not cols:
        return OpResult(df, f"No column has more than {threshold_pct:g}% missing values.", 0)
    return drop_columns(df, cols)


def convert_column(df: pd.DataFrame, col: str, to: str) -> OpResult:
    s = df[col]
    out = df.copy()
    before = int(s.isna().sum())
    if to == "numeric":
        new = pd.to_numeric(s.astype(str).str.replace(",", "", regex=False).where(s.notna()), errors="coerce")
    elif to == "datetime":
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            new = pd.to_datetime(s, errors="coerce")
    else:  # category / text
        new = pd.Series(np.where(s.isna(), np.nan, s.astype(str)), index=s.index, dtype=object)
    lost = int(new.isna().sum()) - before
    if to != "text" and new.notna().sum() == 0:
        raise ValidationError(f"None of the values in '{col}' could be converted to {to}.")
    out[col] = new
    msg = f"Converted '{col}' to {to}."
    if lost > 0:
        msg += f" {lost:,} value(s) could not be converted and became missing."
    return OpResult(out, msg, max(lost, 0))


def normalize_text(df: pd.DataFrame, column: str | None, lowercase: bool) -> OpResult:
    cols = [column] if column else [c for c in df.columns if column_kind(df[c]) in ("categorical", "text")]
    if not cols:
        raise ValidationError("There are no text columns to clean.")
    out = df.copy()
    changed = 0
    for c in cols:
        s = out[c]
        if column_kind(s) not in ("categorical", "text"):
            raise ValidationError(f"'{c}' is not a text column.")
        txt = s.astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
        if lowercase:
            txt = txt.str.lower()
        new = pd.Series(np.where(s.isna(), np.nan, txt), index=s.index, dtype=object)
        changed += int((s.notna() & (new != s.astype(object))).sum())
        out[c] = new
    return OpResult(out, f"Trimmed spaces{' and lower-cased' if lowercase else ''} in {len(cols)} column(s); "
                         f"{changed:,} value(s) changed.", changed)
