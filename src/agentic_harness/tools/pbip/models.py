"""Catalog data model for an extracted Power BI semantic model."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import polars as pl


@dataclass
class Column:
    table: str
    name: str
    data_type: str | None = None


@dataclass
class Measure:
    table: str
    name: str
    expression: str | None = None


@dataclass
class Relationship:
    from_table: str
    from_column: str
    to_table: str
    to_column: str
    cross_filter: str | None = None


@dataclass
class Table:
    name: str
    columns: list[Column] = field(default_factory=list)
    measures: list[Measure] = field(default_factory=list)


@dataclass
class Catalog:
    model_name: str
    tables: list[Table] = field(default_factory=list)
    relationships: list[Relationship] = field(default_factory=list)

    @property
    def all_columns(self) -> list[Column]:
        return [c for t in self.tables for c in t.columns]

    @property
    def all_measures(self) -> list[Measure]:
        return [m for t in self.tables for m in t.measures]

    def to_polars(self) -> dict[str, pl.DataFrame]:
        """Return the catalog as four tidy frames: tables/columns/measures/relationships."""
        import polars as pl

        return {
            "tables": pl.DataFrame(
                {
                    "table": [t.name for t in self.tables],
                    "n_columns": [len(t.columns) for t in self.tables],
                    "n_measures": [len(t.measures) for t in self.tables],
                }
            ),
            "columns": pl.DataFrame(
                {
                    "table": [c.table for c in self.all_columns],
                    "column": [c.name for c in self.all_columns],
                    "data_type": [c.data_type for c in self.all_columns],
                }
            ),
            "measures": pl.DataFrame(
                {
                    "table": [m.table for m in self.all_measures],
                    "measure": [m.name for m in self.all_measures],
                    "expression": [m.expression for m in self.all_measures],
                }
            ),
            "relationships": pl.DataFrame(
                {
                    "from_table": [r.from_table for r in self.relationships],
                    "from_column": [r.from_column for r in self.relationships],
                    "to_table": [r.to_table for r in self.relationships],
                    "to_column": [r.to_column for r in self.relationships],
                    "cross_filter": [r.cross_filter for r in self.relationships],
                }
            ),
        }

    def to_markdown(self) -> str:
        out = [
            f"# Semantic model: {self.model_name}",
            "",
            f"- Tables: {len(self.tables)}",
            f"- Columns: {len(self.all_columns)}",
            f"- Measures: {len(self.all_measures)}",
            f"- Relationships: {len(self.relationships)}",
            "",
        ]
        for t in self.tables:
            out.append(f"## {t.name}")
            if t.columns:
                out += ["", "| Column | Data type |", "| --- | --- |"]
                out += [f"| {c.name} | {c.data_type or ''} |" for c in t.columns]
            if t.measures:
                out += ["", "**Measures**"]
                out += [f"- `{m.name}` = `{(m.expression or '').strip()}`" for m in t.measures]
            out.append("")
        if self.relationships:
            out += ["## Relationships", ""]
            for r in self.relationships:
                arrow = "<->" if (r.cross_filter or "").startswith("both") else "->"
                out.append(f"- {r.from_table}.{r.from_column} {arrow} {r.to_table}.{r.to_column}")
        return "\n".join(out)
