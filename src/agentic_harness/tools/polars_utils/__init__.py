"""Reusable Polars helpers for the recurring data-engineering gotchas.

- ``profile``        : a quick column profile (dtype, nulls, cardinality).
- ``assert_unique`` / ``duplicate_keys`` : guard against duplicate-key inflation.
- ``safe_join``      : join with key-cardinality validation and match-rate reporting.
- ``coerce_dates``   : parse heterogeneous date formats deterministically.

See ``knowledge/data_gotchas.md`` for the failures these defend against.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import polars as pl

_DEFAULT_DATE_FORMATS = [
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%d.%m.%Y",
]


class DuplicateKeyError(ValueError):
    """Raised when a key expected to be unique has duplicates."""


def _as_list(keys: str | Iterable[str]) -> list[str]:
    return [keys] if isinstance(keys, str) else list(keys)


def profile(df: pl.DataFrame) -> pl.DataFrame:
    """One row per column: dtype, null count/fraction and distinct-value count."""
    n = df.height
    rows = []
    for col in df.columns:
        series = df.get_column(col)
        nulls = series.null_count()
        rows.append(
            {
                "column": col,
                "dtype": str(series.dtype),
                "n_rows": n,
                "n_nulls": nulls,
                "null_fraction": round(nulls / n, 4) if n else 0.0,
                "n_unique": series.n_unique(),
            }
        )
    return pl.DataFrame(rows)


def duplicate_keys(df: pl.DataFrame, keys: str | Sequence[str]) -> pl.DataFrame:
    """Return the key groups that occur more than once, with their counts."""
    cols = _as_list(keys)
    return df.group_by(cols).len().filter(pl.col("len") > 1).sort("len", descending=True)


def assert_unique(df: pl.DataFrame, keys: str | Sequence[str]) -> pl.DataFrame:
    """Raise :class:`DuplicateKeyError` if ``keys`` is not unique; else return ``df``."""
    dups = duplicate_keys(df, keys)
    if dups.height:
        extra = int(dups.get_column("len").sum()) - dups.height
        raise DuplicateKeyError(
            f"{dups.height} duplicated key(s) on {_as_list(keys)} "
            f"({extra} extra rows) — dedupe before joining/aggregating"
        )
    return df


@dataclass
class JoinResult:
    frame: pl.DataFrame
    left_rows: int
    matched_rows: int
    match_rate: float

    @property
    def unmatched_rows(self) -> int:
        return self.left_rows - self.matched_rows


def safe_join(
    left: pl.DataFrame,
    right: pl.DataFrame,
    *,
    on: str | Sequence[str],
    how: str = "left",
    validate: str | None = None,
) -> JoinResult:
    """Join with optional cardinality validation and a match-rate report.

    ``validate`` ∈ {"1:1", "1:m", "m:1"} asserts the relevant side is unique on
    ``on`` (catching fan-out before it silently inflates rows). The result also
    reports how many left rows actually found a match.
    """
    cols = _as_list(on)
    if validate in ("1:1", "1:m"):
        assert_unique(left, cols)
    if validate in ("1:1", "m:1"):
        assert_unique(right, cols)

    left_rows = left.height
    matched = left.join(right.select(cols).unique(), on=cols, how="semi").height
    frame = left.join(right, on=cols, how=how)
    rate = round(matched / left_rows, 4) if left_rows else 0.0
    return JoinResult(frame=frame, left_rows=left_rows, matched_rows=matched, match_rate=rate)


def coerce_dates(
    df: pl.DataFrame,
    columns: str | Sequence[str],
    *,
    formats: Sequence[str] | None = None,
) -> pl.DataFrame:
    """Parse string date columns trying each format in order; first match wins.

    Unparseable values become null (quarantine, not crash). The default format
    order treats ambiguous ``dd/mm`` vs ``mm/dd`` as day-first.
    """
    fmts = list(formats) if formats else _DEFAULT_DATE_FORMATS
    exprs = []
    for col in _as_list(columns):
        attempts = [pl.col(col).str.to_date(fmt, strict=False) for fmt in fmts]
        exprs.append(pl.coalesce(attempts).alias(col))
    return df.with_columns(exprs)
