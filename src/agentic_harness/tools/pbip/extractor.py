"""Extract a catalog from a Power BI ``.pbip`` project.

Supports both serializations of the semantic model:

- **TMDL** (text) under ``<name>.SemanticModel/definition/``  — the modern default.
- **TMSL/BIM** (JSON) at ``<name>.SemanticModel/model.bim``    — the legacy format.

The TMDL reader is a pragmatic, indentation-driven parser: it recognizes the
``table`` / ``column`` / ``measure`` / ``relationship`` declarations and their
key properties. It captures the first line of a measure's DAX expression (enough
for cataloguing/lineage); it is not a full TMDL grammar.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from agentic_harness.tools.pbip.models import Catalog, Column, Measure, Relationship, Table

_NAME_RE = re.compile(r"[^\s=]+")


def extract(project_path: str | Path) -> Catalog:
    """Build a :class:`Catalog` from a ``.pbip`` file, project folder, or model folder."""
    p = Path(project_path)
    root = p.parent if p.is_file() else p
    sm = _find_semantic_model(root)
    if sm is None:
        raise FileNotFoundError(f"No *.SemanticModel folder found under {root}")

    suffix = ".SemanticModel"
    model_name = sm.name[: -len(suffix)] if sm.name.endswith(suffix) else sm.name

    definition = sm / "definition"
    bim = sm / "model.bim"
    if definition.is_dir():
        tables, relationships = _parse_tmdl(sorted(definition.rglob("*.tmdl")))
    elif bim.is_file():
        tables, relationships = _parse_bim(bim)
    else:
        raise FileNotFoundError(f"{sm} has neither definition/ (TMDL) nor model.bim (TMSL)")

    return Catalog(model_name=model_name, tables=list(tables.values()), relationships=relationships)


def _find_semantic_model(root: Path) -> Path | None:
    if root.name.endswith(".SemanticModel") and root.is_dir():
        return root
    for d in sorted(root.rglob("*.SemanticModel")):
        if d.is_dir():
            return d
    return None


def _read_name(s: str) -> tuple[str, str]:
    """Read a TMDL identifier (bare or 'quoted') from ``s``; return (name, remainder)."""
    s = s.lstrip()
    if s.startswith("'"):
        end = s.find("'", 1)
        if end == -1:
            return s[1:], ""
        return s[1:end], s[end + 1 :]
    m = _NAME_RE.match(s)
    if not m:
        return s.strip(), ""
    return m.group(0), s[m.end() :]


def _split_ref(ref: str) -> tuple[str, str]:
    """Split a ``Table.Column`` reference (either part may be 'quoted')."""
    ref = ref.strip()
    if ref.startswith("'"):
        end = ref.find("'", 1)
        table = ref[1:end]
        col = ref[end + 1 :].lstrip(".")
    else:
        table, _, col = ref.partition(".")
    return table.strip().strip("'"), col.strip().strip("'")


def _parse_tmdl(files: list[Path]) -> tuple[dict[str, Table], list[Relationship]]:
    tables: dict[str, Table] = {}
    rel_dicts: list[dict[str, str | None]] = []

    for f in files:
        current_table: Table | None = None
        current_rel: dict[str, str | None] | None = None
        last_column: Column | None = None

        for raw in f.read_text(encoding="utf-8").splitlines():
            if not raw.strip():
                continue
            indent = len(raw) - len(raw.lstrip())
            stripped = raw.strip()
            parts = stripped.split(None, 1)
            kw = parts[0]
            rest = parts[1] if len(parts) > 1 else ""

            if indent == 0:
                current_rel = None
                last_column = None
                if kw == "table":
                    name, _ = _read_name(rest)
                    current_table = tables.setdefault(name, Table(name))
                elif kw == "relationship":
                    current_table = None
                    current_rel = {"from": None, "to": None, "cross": None}
                    rel_dicts.append(current_rel)
                else:
                    current_table = None
                continue

            if current_rel is not None:
                if stripped.startswith("fromColumn:"):
                    current_rel["from"] = stripped.split(":", 1)[1].strip()
                elif stripped.startswith("toColumn:"):
                    current_rel["to"] = stripped.split(":", 1)[1].strip()
                elif stripped.startswith("crossFilteringBehavior:"):
                    current_rel["cross"] = stripped.split(":", 1)[1].strip()
            elif current_table is not None:
                if kw == "column":
                    name, _ = _read_name(rest)
                    last_column = Column(current_table.name, name)
                    current_table.columns.append(last_column)
                elif kw == "measure":
                    name, after = _read_name(rest)
                    expr = after.strip()
                    expr = expr[1:].strip() if expr.startswith("=") else expr
                    current_table.measures.append(Measure(current_table.name, name, expr or None))
                    last_column = None
                elif kw == "partition":
                    last_column = None
                elif stripped.startswith("dataType:") and last_column is not None:
                    last_column.data_type = stripped.split(":", 1)[1].strip()

    relationships = [
        Relationship(*_split_ref(rd["from"]), *_split_ref(rd["to"]), rd["cross"])
        for rd in rel_dicts
        if rd["from"] and rd["to"]
    ]
    return tables, relationships


def _parse_bim(path: Path) -> tuple[dict[str, Table], list[Relationship]]:
    model = json.loads(path.read_text(encoding="utf-8")).get("model", {})
    tables: dict[str, Table] = {}
    for t in model.get("tables", []):
        name = t.get("name", "")
        tab = Table(name)
        for c in t.get("columns", []):
            tab.columns.append(Column(name, c.get("name", ""), c.get("dataType")))
        for m in t.get("measures", []):
            tab.measures.append(Measure(name, m.get("name", ""), _bim_expr(m.get("expression"))))
        tables[name] = tab
    relationships = [
        Relationship(
            r.get("fromTable", ""),
            r.get("fromColumn", ""),
            r.get("toTable", ""),
            r.get("toColumn", ""),
            r.get("crossFilteringBehavior"),
        )
        for r in model.get("relationships", [])
    ]
    return tables, relationships


def _bim_expr(expr: object) -> str | None:
    if expr is None:
        return None
    if isinstance(expr, list):
        return "\n".join(str(x) for x in expr)
    return str(expr)
