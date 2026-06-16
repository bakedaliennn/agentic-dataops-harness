"""Parse fixed-width / COBOL-style flat files into Polars frames."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import polars as pl

# A field spec is (name, start, length) with a 0-based start offset.
FieldSpec = tuple[str, int, int]


def read_fixed_width(
    source: str | Path,
    spec: Sequence[FieldSpec],
    *,
    skip_rows: int = 0,
    strip: bool = True,
) -> pl.DataFrame:
    """Slice each line by ``spec`` (name, start, length); blank lines are skipped."""
    lines = _read_lines(source)[skip_rows:]
    data: dict[str, list[str]] = {name: [] for name, _, _ in spec}
    for line in lines:
        if not line.strip():
            continue
        for name, start, length in spec:
            value = line[start : start + length]
            data[name].append(value.strip() if strip else value)
    return pl.DataFrame(data)


def _read_lines(source: str | Path) -> list[str]:
    if isinstance(source, Path):
        return source.read_text(encoding="utf-8").splitlines()
    text = str(source)
    if "\n" not in text and Path(text).exists():
        return Path(text).read_text(encoding="utf-8").splitlines()
    return text.splitlines()
