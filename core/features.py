"""Feature engineering and validation of the user's column selections."""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import MAX_CLASSES, MIN_ROWS_SUPERVISED, SMALL_SAMPLE
from .data_loader import column_kind, identifier_candidates, is_integer_like
from .errors import ValidationError

# ------------------------------------------------------------------ feature engineering
DATE_PARTS = ["year", "month", "day", "day of week (0=Mon)", "quarter", "day of year", "week of year", "hour"]
FEATURE_TYPES = {
    "Date part": "Extracts one component (year, month, day of week …) from a date column. Each row is computed on "
                 "its own, so nothing is learned from the data.",
    "Days since a date": "Number of days between each row's date and a reference date you type (YYYY-MM-DD).",
    "Log (log1p)": "log(1 + x) of a numeric column. Reduces right-skew; needs values ≥ 0.",
    "Square root": "√x of a numeric column. Mild skew reduction; needs values ≥ 0.",
    "Square": "x² of a numeric column. Lets linear models capture curvature.",
    "Ratio A / B": "A divided by B (e.g. price per area). Rows where B is 0 become missing.",
    "Sum A + B": "Adds two numeric columns.",
    "Difference A − B": "Subtracts column B from column A.",
    "Product A × B": "Multiplies two numeric columns (an interaction between them).",
}
BINARY = {"Ratio A / B", "Sum A + B", "Difference A − B", "Product A × B"}
UNARY_NUMERIC = {"Log (log1p)", "Square root", "Square"}


def default_feature_name(kind: str, a: str, b: str | None, option: str | None) -> str:
    if kind == "Date part":
        return f"{a}_{(option or 'part').split(' (')[0].replace(' ', '_')}"
    return {
        "Days since a date": f"days_since_{option or 'ref'}_{a}".replace("-", ""),
        "Log (log1p)": f"log1p_{a}", "Square root": f"sqrt_{a}", "Square": f"{a}_squared",
        "Ratio A / B": f"{a}_per_{b}", "Sum A + B": f"{a}_plus_{b}",
        "Difference A − B": f"{a}_minus_{b}", "Product A × B": f"{a}_x_{b}",
    }[kind]


def engineer_feature(df: pd.DataFrame, kind: str, a: str, b: str | None = None,
                     option: str | None = None, new_name: str | None = None):
    """Create one engineered column. Returns (new_df, message). Raises ValidationError on invalid input."""
    if kind not in FEATURE_TYPES:
        raise ValidationError(f"Unknown feature type '{kind}'.")
    if a not in df.columns:
        raise ValidationError("Choose a column.")
    name = (new_name or "").strip() or default_feature_name(kind, a, b, option)
    if name in df.columns:
        raise ValidationError(f"A column named '{name}' already exists. Choose a different new name.")
    sa = df[a]

    def need_numeric(col):
        if column_kind(df[col]) != "numeric":
            raise ValidationError(f"'{col}' is not numeric, so '{kind}' cannot be applied to it.")

    if kind in ("Date part", "Days since a date"):
        s = sa
        if column_kind(s) in ("numeric", "boolean"):
            raise ValidationError(f"'{a}' is a number, not a date. Choose a date column "
                                  "(or use 'Convert column type → date-time' first).")
        if column_kind(s) != "datetime":
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                parsed = pd.to_datetime(s, errors="coerce")
            if parsed.notna().sum() < 0.95 * max(s.notna().sum(), 1) or s.notna().sum() == 0:
                raise ValidationError(f"'{a}' does not contain dates. Use 'Convert column type → date-time' first.")
            s = parsed
        if kind == "Date part":
            part = option or "year"
            dt = s.dt
            vals = {"year": dt.year, "month": dt.month, "day": dt.day, "day of week (0=Mon)": dt.dayofweek,
                    "quarter": dt.quarter, "day of year": dt.dayofyear, "hour": dt.hour,
                    "week of year": dt.isocalendar().week}.get(part)
            if vals is None:
                raise ValidationError(f"Unknown date part '{part}'.")
            new = pd.to_numeric(vals, errors="coerce").astype(float)
            desc = f"the {part} of '{a}'"
        else:
            try:
                ref = pd.Timestamp(option)
            except Exception:  # noqa: BLE001
                raise ValidationError("Type the reference date as YYYY-MM-DD, e.g. 2024-01-01.")
            new = (s - ref).dt.days.astype(float)
            desc = f"days from {ref.date()} to '{a}'"
    elif kind in UNARY_NUMERIC:
        need_numeric(a)
        x = pd.to_numeric(sa, errors="coerce").astype(float)
        if kind != "Square" and (x < 0).any():
            raise ValidationError(f"'{a}' has {(x < 0).sum():,} negative value(s); {kind} needs values ≥ 0. "
                                  "Remove or fix those rows first.")
        new = {"Log (log1p)": np.log1p, "Square root": np.sqrt, "Square": np.square}[kind](x)
        desc = {"Log (log1p)": f"log(1 + {a})", "Square root": f"√{a}", "Square": f"{a}²"}[kind]
    else:
        if not b or b not in df.columns:
            raise ValidationError("Choose a second column (B).")
        need_numeric(a)
        need_numeric(b)
        x, y = (pd.to_numeric(df[c], errors="coerce").astype(float) for c in (a, b))
        if kind == "Ratio A / B":
            with np.errstate(divide="ignore", invalid="ignore"):
                new = x / y
            new = new.replace([np.inf, -np.inf], np.nan)
            desc = f"{a} ÷ {b}"
        elif kind == "Sum A + B":
            new, desc = x + y, f"{a} + {b}"
        elif kind == "Difference A − B":
            new, desc = x - y, f"{a} − {b}"
        else:
            new, desc = x * y, f"{a} × {b}"
    out = df.copy()
    out[name] = new
    extra = int(new.isna().sum() - sa.isna().sum())
    msg = f"Created feature '{name}' = {desc}. It has {int(new.isna().sum()):,} missing value(s)"
    msg += f" ({extra:,} new ones caused by invalid maths such as ÷0)." if extra > 0 else "."
    return out, msg


# ------------------------------------------------------------------ validation
@dataclass
class Validation:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def check_split(n_rows: int, test_size: float, n_classes: int | None = None) -> list[str]:
    """Problems that make a train/test split unusable (empty list = fine)."""
    n_test = int(np.ceil(test_size * n_rows))
    n_train = n_rows - n_test
    probs = []
    if n_test < 2 or n_train < 2:
        probs.append(f"With {n_rows} usable rows a {test_size:.0%} test split leaves {n_train} training and "
                     f"{n_test} test row(s) – too few. Add data or change the test size.")
    elif n_classes and (n_test < n_classes or n_train < n_classes):
        probs.append(f"The split gives {n_train} training and {n_test} test rows but the target has {n_classes} "
                     "classes, so every class cannot appear in both sets. Raise the test size or reduce the classes.")
    return probs


def validate_supervised(df, target, predictors, task, test_size=0.2, missing_rows="impute") -> Validation:
    v = Validation()
    if df is None or len(df) == 0:
        v.errors.append("Load a dataset first (Data tab).")
        return v
    if not target or target not in df.columns:
        v.errors.append("Choose a target column.")
    if not predictors:
        v.errors.append("Select at least one predictor column.")
    elif any(p not in df.columns for p in predictors):
        v.errors.append("Some selected predictors no longer exist in the dataset.")
    if target in (predictors or []):
        v.errors.append(f"The target '{target}' is also ticked as a predictor, which would give the model the answer. "
                        "Untick it.")
    if v.errors:
        return v

    t = df[target]
    tkind = column_kind(t)
    n_ok = int(t.notna().sum())
    if n_ok == 0:
        v.errors.append(f"The target '{target}' has no values.")
        return v
    if n_ok < len(df):
        v.warnings.append(f"{len(df) - n_ok:,} row(s) have a missing target and will be set aside (reported in the results).")

    n_classes = None
    if task == "regression":
        if tkind != "numeric":
            v.errors.append(f"Regression needs a numeric target, but '{target}' is {tkind}. "
                            "Choose a numeric column, or use the Classification tab for categories.")
        else:
            nun = t.nunique(dropna=True)
            if nun == 1:
                v.errors.append(f"The target '{target}' is constant, so there is nothing to predict.")
            elif nun < 10:
                v.warnings.append(f"'{target}' has only {nun} distinct values; it may be a category – consider Classification.")
    else:
        ok_type = tkind in ("categorical", "boolean") or (tkind == "numeric" and is_integer_like(t)
                                                          and t.nunique(dropna=True) <= MAX_CLASSES)
        if not ok_type:
            why = {"numeric": f"looks continuous ({t.nunique():,} distinct numbers)", "datetime": "is a date",
                   "text": "has too many different text values"}.get(tkind, "is unsuitable")
            v.errors.append(f"Classification needs a categorical target, but '{target}' {why}. "
                            "Choose a column with a few classes, or use the Regression tab for numbers.")
        else:
            counts = t.dropna().astype(str).value_counts()
            n_classes = len(counts)
            if n_classes < 2:
                v.errors.append(f"The target '{target}' has only one class, so it cannot be classified.")
            elif n_classes > MAX_CLASSES:
                v.errors.append(f"The target has {n_classes} classes (limit {MAX_CLASSES}).")
            else:
                tiny = counts[counts < 2]
                if len(tiny):
                    v.errors.append("These classes have only 1 example, so they cannot appear in both the training and test "
                                    f"sets: {', '.join(map(str, tiny.index))}. Remove those rows or choose another target.")
                elif counts.min() < 5:
                    v.warnings.append(f"The smallest class '{counts.idxmin()}' has only {counts.min()} examples; "
                                      "its results will be unreliable.")
                if counts.min() >= 2 and counts.max() / counts.min() >= 5:
                    v.warnings.append(f"Classes are imbalanced ({counts.idxmax()}: {counts.max()} vs "
                                      f"{counts.idxmin()}: {counts.min()}). Accuracy alone can mislead – read the confusion "
                                      "matrix and per-class scores; consider class weight 'balanced'.")

    ids = identifier_candidates(df)
    for p in predictors:
        s = df[p]
        k = column_kind(s)
        if k == "datetime":
            v.errors.append(f"'{p}' is a date and cannot be used directly. Create date parts (Preparation → Feature engineering).")
        elif k == "text":
            v.errors.append(f"'{p}' has too many different text values ({s.nunique():,}) to encode. Untick it or drop it.")
        elif s.isna().all():
            v.errors.append(f"'{p}' has no values.")
        elif p in ids and ids[p] == "strong":
            v.errors.append(f"'{p}' looks like an identifier (unique per row) and would not generalise. Untick it.")
        else:
            if p in ids:
                v.warnings.append(f"'{p}' has a different value in every row and may be an identifier. Consider unticking it.")
            if s.nunique(dropna=True) <= 1:
                v.warnings.append(f"'{p}' is constant and carries no information.")
    if task == "regression" and column_kind(t) == "numeric":
        for p in predictors:
            if column_kind(df[p]) == "numeric":
                r = df[p].corr(t)
                if pd.notna(r) and abs(r) >= 0.999:
                    v.warnings.append(f"'{p}' is almost perfectly correlated with the target (r={r:.3f}); it may be a copy "
                                      "or derived from it (leakage).")
    if not v.errors:
        n = n_ok if missing_rows == "impute" else int(df[[target] + list(predictors)].dropna().shape[0])
        if n < MIN_ROWS_SUPERVISED:
            v.errors.append(f"Only {n} usable rows – at least {MIN_ROWS_SUPERVISED} are needed.")
        else:
            if n < SMALL_SAMPLE:
                v.warnings.append(f"Small sample ({n} rows): metrics will vary a lot between splits.")
            v.errors.extend(check_split(n, test_size, n_classes))
    return v


def validate_clustering(df, features, missing_rows="impute") -> Validation:
    v = Validation()
    if df is None or len(df) == 0:
        v.errors.append("Load a dataset first (Data tab).")
        return v
    if len(features) < 2:
        v.errors.append("Select at least two numeric feature columns to cluster on.")
        return v
    ids = identifier_candidates(df)
    for f in features:
        if f not in df.columns:
            v.errors.append(f"'{f}' no longer exists.")
            continue
        k = column_kind(df[f])
        if k != "numeric":
            v.errors.append(f"'{f}' is {k}; clustering here uses numeric columns only.")
        elif df[f].isna().all():
            v.errors.append(f"'{f}' has no values.")
        elif f in ids and ids[f] == "strong":
            v.errors.append(f"'{f}' looks like an identifier and would distort the groups. Untick it.")
        else:
            if f in ids:
                v.warnings.append(f"'{f}' may be an identifier (all values differ).")
            if df[f].nunique(dropna=True) <= 1:
                v.warnings.append(f"'{f}' is constant and adds nothing.")
    if not v.errors:
        n = len(df) if missing_rows == "impute" else int(df[list(features)].dropna().shape[0])
        if n < 10:
            v.errors.append(f"Only {n} usable rows – at least 10 are needed for clustering.")
        elif n < SMALL_SAMPLE:
            v.warnings.append(f"Small sample ({n} rows): groups may not be stable.")
    return v
