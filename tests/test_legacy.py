"""Tests for the legacy input adapters."""

from __future__ import annotations

import polars as pl

from agentic_harness.tools.legacy import (
    clean_messy_table,
    read_fixed_width,
    read_html_tables,
)

_HTML = """
<html><body>
<table>
  <tr><th>Product</th><th>Qty</th></tr>
  <tr><td>Widget</td><td>10</td></tr>
  <tr><td>Gadget</td><td>20</td></tr>
</table>
<table>
  <tr><td>no</td><td>header</td></tr>
</table>
</body></html>
"""


def test_read_html_tables():
    tables = read_html_tables(_HTML)
    assert len(tables) == 2

    first = tables[0]
    assert first.columns == ["Product", "Qty"]
    assert first.height == 2
    assert first.get_column("Product").to_list() == ["Widget", "Gadget"]

    # second table has no header row -> generic column names
    assert tables[1].columns == ["col_0", "col_1"]
    assert tables[1].to_dicts()[0] == {"col_0": "no", "col_1": "header"}


def test_read_fixed_width():
    text = "ALICE     030NY\nBOB       025CA\n"
    spec = [("name", 0, 10), ("age", 10, 3), ("state", 13, 2)]
    df = read_fixed_width(text, spec)
    assert df.columns == ["name", "age", "state"]
    assert df.to_dicts() == [
        {"name": "ALICE", "age": "030", "state": "NY"},
        {"name": "BOB", "age": "025", "state": "CA"},
    ]


def test_clean_messy_table_headers_merged_cells_and_blanks():
    raw = pl.DataFrame(
        {
            "column_1": ["REPORT", "Region", "North", None, None, "South"],
            "column_2": [None, "Sales", "100", "200", None, "300"],
            "column_3": ["", "Units", "5", "9", None, "7"],
        }
    )
    cleaned = clean_messy_table(
        raw, skip_rows=1, header_rows=1, forward_fill=["Region"], drop_empty=True
    )
    assert cleaned.columns == ["Region", "Sales", "Units"]
    assert cleaned.height == 3  # the all-blank row was dropped
    assert cleaned.get_column("Region").to_list() == ["North", "North", "South"]
    assert cleaned.get_column("Sales").to_list() == ["100", "200", "300"]
