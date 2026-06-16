"""Extract tabular data from exported HTML pages, using only the stdlib parser."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path

import polars as pl

from agentic_harness.tools.legacy._columns import dedupe_names

# A raw cell is (text, is_header); a raw row is a list of cells; a raw table a list of rows.
_Cell = tuple[str, bool]
_Row = list[_Cell]
_Table = list[_Row]


class _TableExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: list[_Table] = []
        self._table: _Table | None = None
        self._row: _Row | None = None
        self._cell: list[str] | None = None
        self._cell_is_header = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "table":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
            self._cell_is_header = tag == "th"

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(("".join(self._cell).strip(), self._cell_is_header))
            self._cell = None
        elif tag == "tr" and self._row is not None and self._table is not None:
            self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            self.tables.append(self._table)
            self._table = None


def read_html_tables(source: str | Path) -> list[pl.DataFrame]:
    """Return one Polars frame per ``<table>`` in ``source`` (a file path or HTML string).

    If a table's first row is all ``<th>``, it becomes the header; otherwise
    columns are named ``col_0``, ``col_1``, …
    """
    parser = _TableExtractor()
    parser.feed(_read_html(source))
    return [_to_frame(table) for table in parser.tables]


def _to_frame(table: _Table) -> pl.DataFrame:
    if not table:
        return pl.DataFrame()
    first = table[0]
    has_header = len(table) > 1 and all(is_header for _, is_header in first)
    if has_header:
        names = dedupe_names([text for text, _ in first])
        body = table[1:]
    else:
        width = max(len(row) for row in table)
        names = [f"col_{i}" for i in range(width)]
        body = table
    width = len(names)
    data: dict[str, list[str | None]] = {name: [] for name in names}
    for row in body:
        values: list[str | None] = [text for text, _ in row]
        values += [None] * (width - len(values))
        for name, value in zip(names, values[:width], strict=False):
            data[name].append(value)
    return pl.DataFrame(data)


def _read_html(source: str | Path) -> str:
    if isinstance(source, Path):
        return source.read_text(encoding="utf-8")
    text = str(source)
    if "<" not in text and Path(text).exists():
        return Path(text).read_text(encoding="utf-8")
    return text
