"""Adapters for legacy / messy inputs.

Real data work rarely starts with clean Parquet. These adapters normalize the
usual suspects into tidy Polars frames.

Intended surface
----------------
- read_html_tables(path_or_html) : extract tabular data from exported HTML pages.
- read_fixed_width(path, spec)    : parse fixed-width / COBOL-style flat files.
- read_messy_excel(path, ...)     : multi-header, merged-cell, multi-sheet Excel.
"""
