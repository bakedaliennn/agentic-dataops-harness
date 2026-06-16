"""Adapters for legacy / messy inputs.

Real data work rarely starts with clean Parquet. These normalize the usual
suspects into tidy Polars frames.

    from agentic_harness.tools.legacy import (
        read_html_tables, read_fixed_width, clean_messy_table, read_messy_excel,
    )

- read_html_tables : tables from exported HTML pages (stdlib parser, no deps).
- read_fixed_width : fixed-width / COBOL-style flat files.
- clean_messy_table / read_messy_excel : junk preamble, multi-row headers,
  merged cells and blank rows.
"""

from agentic_harness.tools.legacy.fixed_width import read_fixed_width
from agentic_harness.tools.legacy.html_tables import read_html_tables
from agentic_harness.tools.legacy.messy import clean_messy_table, read_messy_excel

__all__ = [
    "read_html_tables",
    "read_fixed_width",
    "clean_messy_table",
    "read_messy_excel",
]
