"""Power BI `.pbip` / TMDL catalog extractor (generic).

Parses the *open* Power BI project format (`.pbip` + `.SemanticModel/` TMDL or
the legacy `model.bim`/TMSL JSON) into a flat catalog:

    tables, columns, measures (DAX), relationships, roles

Works on any `.pbip` project — it is format-driven, not tied to any specific
report. Useful for documentation, lineage, and feeding a model's structure into
an agent's context without opening Power BI Desktop.

Intended surface
----------------
- extract(project_path) -> Catalog
- Catalog.to_polars() / .to_markdown()
"""
