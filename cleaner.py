"""Pandas cleaning engine.

`clean_dataframe` applies the requested rules and returns the cleaned
frame plus a report: KPI counts, a 0-100 quality score before/after,
and per-column change counts the UI renders as a diff table.
"""

import re

import pandas as pd

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SNAKE_RE = re.compile(r"^[a-z][a-z0-9_]*$")
DATE_HINTS = ("date", "dob", "joined", "created", "updated", "birth")


def _is_blank(v) -> bool:
    return pd.isna(v) or (isinstance(v, str) and v.strip() == "")


def _quality_score(df: pd.DataFrame) -> int:
    if df.empty or df.size == 0:
        return 100
    total = df.size
    missing = df.isna().sum().sum() + sum(
        1 for v in df.to_numpy().flat if isinstance(v, str) and v.strip() == ""
    )
    dup_ratio = df.duplicated(keep=False).mean()
    strings = [v for v in df.to_numpy().flat if isinstance(v, str)]
    ws_bad = sum(1 for v in strings if v != v.strip() or "  " in v)
    ws_ratio = ws_bad / len(strings) if strings else 0.0
    headers = [str(c) for c in df.columns]
    header_bad = sum(1 for h in headers if not SNAKE_RE.match(h)) / max(len(headers), 1)
    emails = [v for v in strings if "@" in v]
    email_bad = (
        sum(1 for v in emails if v != v.strip().lower()) / len(emails) if emails else 0.0
    )
    penalty = (
        (missing / total) * 45
        + dup_ratio * 20
        + ws_ratio * 20
        + header_bad * 7
        + email_bad * 8
    )
    return max(0, min(100, round(100 - penalty)))


def _to_snake(name) -> str:
    s = re.sub(r"[^0-9a-zA-Z]+", "_", str(name).strip()).strip("_").lower()
    s = re.sub(r"_+", "_", s)
    if s and s[0].isdigit():
        s = f"col_{s}"
    return s or "column"


def _to_title(name) -> str:
    s = re.sub(r"_+", " ", str(name).strip())
    s = re.sub(r"\s+", " ", s)
    return s.title() if s else "Column"


def _preview(df: pd.DataFrame, n: int = 15) -> dict:
    head = df.head(n).copy()
    rows = []
    for row in head.itertuples(index=False, name=None):
        out = []
        for v in row:
            if _is_blank(v):
                out.append("")
            elif isinstance(v, float) and v.is_integer():
                out.append(str(int(v)))
            else:
                out.append(str(v))
        rows.append(out)
    return {"columns": [str(c) for c in df.columns], "rows": rows, "total_rows": len(df)}


def _looks_like_date_column(s: pd.Series, header: str) -> bool:
    if pd.api.types.is_numeric_dtype(s):
        return False
    vals = [v for v in s.dropna().tolist() if str(v).strip() != ""][:20]
    if not vals:
        return False
    if not any(h in header.lower() for h in DATE_HINTS):
        # Without a date-ish header, require a separator or month name so
        # plain numbers/IDs are never mistaken for dates.
        if not any(re.search(r"[-/]|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec", str(v), re.I) for v in vals):
            return False
    parsed = pd.to_datetime(pd.Series(vals), errors="coerce", format="mixed")
    return parsed.notna().mean() >= 0.6


def clean_dataframe(df: pd.DataFrame, rules: dict) -> tuple[pd.DataFrame, dict]:
    """Clean `df` per `rules`; return (cleaned_frame, report_dict)."""
    rules = rules or {}
    before = df.copy()
    # Positional tracking survives header renames and column drops.
    per_col = [
        {
            "original": str(c),
            "cleaned": str(c),
            "whitespace_fixed": 0,
            "emails_normalized": 0,
            "dates_normalized": 0,
            "missing_handled": 0,
        }
        for c in df.columns
    ]
    counts = {
        "duplicates_dropped": 0,
        "whitespace_fixed": 0,
        "missing_handled": 0,
        "empty_rows_dropped": 0,
        "empty_columns_dropped": 0,
    }

    work = df.copy()
    work.columns = [str(c) for c in work.columns]

    if rules.get("drop_empty_columns", True):
        keep_pos = []
        for i, c in enumerate(work.columns):
            col = work.iloc[:, i]
            if (str(c).strip() == "" or str(c).startswith("Unnamed")) or col.isna().all() or (
                col.astype(str).str.strip().isin(["", "nan"]).all()
            ):
                counts["empty_columns_dropped"] += 1
            else:
                keep_pos.append(i)
        if keep_pos:
            work = work.iloc[:, keep_pos].reset_index(drop=True)
            per_col = [per_col[i] for i in keep_pos]

    if rules.get("drop_empty_rows", True):
        mask_blank = work.apply(
            lambda r: all(_is_blank(v) for v in r), axis=1
        ) if len(work) else pd.Series(dtype=bool)
        counts["empty_rows_dropped"] = int(mask_blank.sum())
        work = work[~mask_blank].reset_index(drop=True)

    if rules.get("trim_whitespace", True):
        for i in range(work.shape[1]):
            col = work.iloc[:, i]
            fixed = 0
            new_vals = []
            for v in col:
                if isinstance(v, str):
                    nv = re.sub(r"\s+", " ", v).strip()
                    if nv != v:
                        fixed += 1
                    new_vals.append(nv)
                else:
                    new_vals.append(v)
            if fixed:
                work.iloc[:, i] = new_vals
            per_col[i]["whitespace_fixed"] += fixed
            counts["whitespace_fixed"] += fixed

    # Blank strings count as missing from here on.
    work = work.replace(r"^\s*$", pd.NA, regex=True)

    if rules.get("normalize_emails", True):
        for i in range(work.shape[1]):
            col = work.iloc[:, i]
            fixed = 0
            new_vals = []
            for v in col:
                if isinstance(v, str) and EMAIL_RE.match(v.strip()):
                    nv = v.strip().lower()
                    if nv != v:
                        fixed += 1
                    new_vals.append(nv)
                else:
                    new_vals.append(v)
            if fixed:
                work.iloc[:, i] = new_vals
            per_col[i]["emails_normalized"] += fixed

    if rules.get("standardize_dates", True):
        for i, c in enumerate(work.columns):
            col = work.iloc[:, i]
            if not _looks_like_date_column(col, str(c)):
                continue
            parsed = pd.to_datetime(col, errors="coerce", format="mixed")
            formatted = parsed.dt.strftime("%Y-%m-%d")
            changed = int(
                ((parsed.notna()) & (col.astype(str) != formatted.fillna("")))
                .sum()
            )
            # Only replace when parsing actually worked for most values.
            if parsed.notna().any():
                work.iloc[:, i] = formatted.astype(object).where(parsed.notna(), col)
                per_col[i]["dates_normalized"] += changed

    header_style = rules.get("header_style", "snake_case")
    if header_style == "snake_case":
        conv = _to_snake
    elif header_style == "title_case":
        conv = _to_title
    else:
        conv = lambda x: str(x).strip()  # noqa: E731
    new_headers = []
    seen = {}
    for c in work.columns:
        base = conv(c)
        if base in seen:
            seen[base] += 1
            base = f"{base}_{seen[base]}"
        else:
            seen[base] = 1
        new_headers.append(base)
    work.columns = new_headers
    for i, h in enumerate(new_headers):
        per_col[i]["cleaned"] = h

    if rules.get("drop_duplicates", True):
        before_n = len(work)
        # Blank-aware: treat NA/blank as equal for duplicate detection.
        work = work.drop_duplicates(keep="first").reset_index(drop=True)
        counts["duplicates_dropped"] = before_n - len(work)

    missing_mode = rules.get("missing_mode", "fill")  # fill | drop | keep
    if missing_mode == "drop":
        na_counts = work.isna().sum()
        counts["missing_handled"] = int(na_counts.sum())
        work = work.dropna().reset_index(drop=True)
        for i, c in enumerate(work.columns):
            per_col[i]["missing_handled"] += int(na_counts.iloc[i]) if i < len(na_counts) else 0
    elif missing_mode == "fill":
        for i in range(work.shape[1]):
            col = work.iloc[:, i]
            n_na = int(col.isna().sum())
            if n_na:
                if pd.api.types.is_numeric_dtype(col):
                    filled = col.fillna(0)
                    if (filled % 1 == 0).all():
                        filled = filled.astype("Int64")
                    # pop/insert bypasses float64 column-setitem quirks for Int64.
                    work.pop(work.columns[i])
                    work.insert(i, new_headers[i], filled.values if hasattr(filled, "values") else filled)
                else:
                    # Keep existing values; fill blanks only.
                    work.iloc[:, i] = col.fillna("N/A")
                per_col[i]["missing_handled"] += n_na
                counts["missing_handled"] += n_na

    report = {
        "rows_before": int(len(before)),
        "rows_after": int(len(work)),
        "rows_cleaned": int(len(before) - len(work)),
        **{k: int(v) for k, v in counts.items()},
        "columns_before": int(before.shape[1]),
        "columns_after": int(work.shape[1]),
        "quality_before": _quality_score(before),
        "quality_after": _quality_score(work),
        "per_column": per_col,
        "preview_before": _preview(before),
        "preview_after": _preview(work),
    }
    return work, report
