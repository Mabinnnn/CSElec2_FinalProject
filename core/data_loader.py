"""CSV import, type inference and dataset inspection (no GUI code)."""
from __future__ import annotations

import re
import warnings
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
from pandas.api import types as pdt

from .config import MAX_CATEGORIES, MAX_FILE_MB
from .errors import DataLoadError

ENCODINGS = ("utf-8-sig", "utf-8", "cp1252", "latin-1")
SUPPORTED = {".csv", ".tsv", ".txt"}
_DATE_RE = re.compile(r"^\s*\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}([ T]\d{1,2}:\d{2}(:\d{2})?)?\s*$")


@dataclass
class LoadResult:
    df: pd.DataFrame
    path: str
    encoding: str
    delimiter: str
    messages: list[str] = field(default_factory=list)


def _guess_delimiter(path: Path, enc: str) -> str:
    with open(path, "r", encoding=enc, errors="replace") as fh:
        head = fh.readline()
    counts = {s: head.count(s) for s in (",", ";", "\t", "|")}
    best = max(counts, key=counts.get)
    return best if counts[best] > 0 else ","


def infer_datetime_columns(df: pd.DataFrame) -> list[str]:
    """Convert text columns that clearly hold dates to datetime (in place). Returns converted names."""
    converted = []
    for col in df.columns:
        s = df[col]
        if pdt.is_numeric_dtype(s) or pdt.is_bool_dtype(s) or pdt.is_datetime64_any_dtype(s):
            continue
        non_null = s.dropna()
        if non_null.empty:
            continue
        sample = non_null.astype(str).head(200)
        if not sample.map(lambda v: bool(_DATE_RE.match(v))).all():
            continue
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            parsed = pd.to_datetime(s, errors="coerce")
        if parsed.notna().sum() >= 0.95 * s.notna().sum():
            df[col] = parsed
            converted.append(str(col))
    return converted


def load_csv(path) -> LoadResult:
    """Read a CSV (or delimited text) file. Raises DataLoadError with a clear message on failure."""
    p = Path(path)
    if not p.is_file():
        raise DataLoadError(f"File not found:\n{p}")
    if p.suffix.lower() not in SUPPORTED:
        raise DataLoadError(f"'{p.suffix or p.name}' is not a supported file type.\n"
                            "Please choose a .csv file (.tsv or .txt with delimited text also work).")
    size = p.stat().st_size
    if size == 0:
        raise DataLoadError("The file is empty (0 bytes).")
    if size > MAX_FILE_MB * 1024 * 1024:
        raise DataLoadError(f"The file is {size / 1e6:.0f} MB. The limit is {MAX_FILE_MB} MB "
                            "so that the application stays responsive.")

    df, used_enc, sep, last_err = None, "", ",", None
    for enc in ENCODINGS:
        try:
            sep = _guess_delimiter(p, enc)
            df = pd.read_csv(p, sep=sep, encoding=enc)
            used_enc = enc
            break
        except UnicodeDecodeError as exc:
            last_err = exc
        except pd.errors.EmptyDataError:
            raise DataLoadError("The file contains no readable data (it is empty or has no header row).")
        except pd.errors.ParserError as exc:
            raise DataLoadError("The file could not be read as a table. Some rows have a different number "
                                f"of fields than the header.\nDetails: {exc}")
        except Exception as exc:  # noqa: BLE001 - report anything unexpected clearly
            raise DataLoadError(f"The file could not be read: {exc}")
    if df is None:
        raise DataLoadError(f"The text encoding of the file could not be determined ({last_err}).")

    df.columns = [str(c).strip() for c in df.columns]
    if df.shape[1] == 0 or df.shape[0] == 0:
        raise DataLoadError("The file has a header but no data rows." if df.shape[1] else "No columns found.")
    unnamed = [c for c in df.columns if c.startswith("Unnamed:")]
    if len(unnamed) == df.shape[1]:
        raise DataLoadError("No column names were found. The first row of the file must contain column names.")

    msgs = [f"Loaded {df.shape[0]:,} rows × {df.shape[1]} columns "
            f"(delimiter {'TAB' if sep == chr(9) else repr(sep)}, encoding {used_enc})."]
    if unnamed:
        msgs.append(f"{len(unnamed)} column(s) have no name in the header (shown as 'Unnamed: …').")
    if df.shape[1] == 1:
        msgs.append("Only one column was detected. If the file should have several columns, check its delimiter.")
    names = set(df.columns)
    mangled = [c for c in df.columns if re.fullmatch(r".+\.\d+", c) and c.rsplit(".", 1)[0] in names]
    if mangled:
        msgs.append("Duplicate column names were renamed automatically: " + ", ".join(mangled) + ".")
    empty_cols = [c for c in df.columns if df[c].isna().all()]
    if empty_cols:
        msgs.append("Columns with no values at all: " + ", ".join(empty_cols) + ".")
    dates = infer_datetime_columns(df)
    if dates:
        msgs.append("Detected date columns and converted them to dates: " + ", ".join(dates)
                    + ". (Day/month order is read as month-first unless the year comes first; ISO format "
                      "YYYY-MM-DD is safest.)")
    return LoadResult(df, str(p), used_enc, sep, msgs)


# ----------------------------------------------------------------------------- type inference
def column_kind(s: pd.Series) -> str:
    """numeric | boolean | datetime | categorical | text"""
    if pdt.is_bool_dtype(s):
        return "boolean"
    if pdt.is_datetime64_any_dtype(s):
        return "datetime"
    if pdt.is_numeric_dtype(s):
        return "numeric"
    return "categorical" if s.nunique(dropna=True) <= MAX_CATEGORIES else "text"


def is_integer_like(s: pd.Series) -> bool:
    if not pdt.is_numeric_dtype(s) or pdt.is_bool_dtype(s):
        return False
    v = s.dropna()
    return len(v) > 0 and bool((v % 1 == 0).all())


_ID_NAME = re.compile(r"(?:^|[_\s\-.])(?i:id)$|[a-z](?:ID|Id)$|^(?i:uuid|guid|index|idx|rowid|key)$")


def identifier_candidates(df: pd.DataFrame) -> dict[str, str]:
    """Columns that look like row identifiers. 'strong' = name and uniqueness agree; 'weak' = only uniqueness."""
    out: dict[str, str] = {}
    n = len(df)
    for col in df.columns:
        s = df[col]
        kind = column_kind(s)
        if kind in ("datetime", "boolean"):
            continue
        nn = s.notna().sum()
        if nn == 0:
            continue
        ratio = s.nunique(dropna=True) / nn
        if _ID_NAME.search(str(col)) and ratio >= 0.9:
            out[col] = "strong"
        elif ratio == 1.0 and n > 20 and (kind in ("text", "categorical") or is_integer_like(s)):
            out[col] = "weak"
    return out


def describe_columns(df: pd.DataFrame) -> pd.DataFrame:
    n = len(df)
    rows = []
    for col in df.columns:
        s = df[col]
        miss = int(s.isna().sum())
        ex = s.dropna()
        rows.append({
            "Column": col,
            "Inferred type": column_kind(s),
            "Stored as": str(s.dtype),
            "Non-missing": n - miss,
            "Missing": miss,
            "Missing %": round(100 * miss / n, 2) if n else 0.0,
            "Unique values": int(s.nunique(dropna=True)),
            "Example": str(ex.iloc[0])[:30] if len(ex) else "",
        })
    return pd.DataFrame(rows)


def missing_summary(df: pd.DataFrame) -> pd.DataFrame:
    d = describe_columns(df)[["Column", "Missing", "Missing %"]]
    return d[d["Missing"] > 0].sort_values("Missing", ascending=False).reset_index(drop=True)


def dataset_summary(df: pd.DataFrame) -> dict:
    return {
        "rows": len(df),
        "columns": df.shape[1],
        "missing_values": int(df.isna().sum().sum()),
        "columns_with_missing": int((df.isna().sum() > 0).sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "memory_mb": df.memory_usage(deep=True).sum() / 1e6,
        "numeric_columns": sum(column_kind(df[c]) == "numeric" for c in df.columns),
    }
