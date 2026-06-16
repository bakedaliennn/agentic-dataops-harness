"""Clean messy spreadsheet-style tables: junk preamble, multi-row headers,
merged cells, blank rows.

``clean_messy_table`` is the reusable logic and works on any Polars frame (read
with no header). ``read_messy_excel`` is a thin wrapper that reads a sheet and
applies it; it needs an Excel engine (``fastexcel``).
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import polars as pl

from agentic_harness.tools.legacy._columns import dedupe_names


def clean_messy_table(
    df: pl.DataFrame,
    *,
    skip_rows: int = 0,
    header_rows: int = 1,
    forward_fill: Sequence[str] | None = None,
    drop_empty: bool = True,
) -> pl.DataFrame:
    """Turn a raw (header-less) frame into a tidy one.

    Steps, in order: drop ``skip_rows`` of preamble; fold ``header_rows`` rows
    into column names (joining the non-blank parts); drop fully-blank rows;
    forward-fill ``forward_fill`` columns (merged cells leave blanks below).
    """
    if skip_rows:
        df = df.slice(skip_rows)

    if header_rows > 0:
        header_block = df.head(header_rows)
        df = df.slice(header_rows)
        names = []
        for col in header_block.columns:
            parts = [
                str(v).strip()
                for v in header_block.get_column(col).to_list()
                if v is not None and str(v).strip()
            ]
            names.append(" ".join(parts) if parts else col)
        df.columns = dedupe_names(names)

    if drop_empty and df.height:
        df = df.filter(~_blank_row())

    if forward_fill:
        df = df.with_columns([pl.col(col).forward_fill() for col in forward_fill])

    return df


def _blank_row() -> pl.Expr:
    text = pl.all().cast(pl.Utf8, strict=False).str.strip_chars()
    return pl.all_horizontal(text.is_null() | (text == ""))


def read_messy_excel(
    path: str | Path,
    sheet_name: str | int = 0,
    *,
    skip_rows: int = 0,
    header_rows: int = 1,
    forward_fill: Sequence[str] | None = None,
    drop_empty: bool = True,
) -> pl.DataFrame:
    """Read an Excel sheet (no header) and clean it with :func:`clean_messy_table`."""
    try:
        raw = pl.read_excel(path, sheet_name=sheet_name, has_header=False)
    except ImportError as exc:  # no excel engine installed
        raise RuntimeError(
            "read_messy_excel needs an Excel engine; install with: pip install fastexcel"
        ) from exc
    return clean_messy_table(
        raw,
        skip_rows=skip_rows,
        header_rows=header_rows,
        forward_fill=forward_fill,
        drop_empty=drop_empty,
    )
