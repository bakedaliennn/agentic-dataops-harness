"""Power BI `.pbip` / TMDL catalog extractor (generic).

Parses the *open* Power BI project format (`.pbip` + `.SemanticModel/` TMDL or
the legacy `model.bim` TMSL JSON) into a flat catalog:

    tables, columns, measures (DAX), relationships

Works on any `.pbip` project — it is format-driven, not tied to any specific
report. Useful for documentation, lineage, and feeding a model's structure into
an agent's context without opening Power BI Desktop.

    from agentic_harness.tools.pbip import extract
    catalog = extract("path/to/Project.pbip")
    print(catalog.to_markdown())
"""

from agentic_harness.tools.pbip.extractor import extract
from agentic_harness.tools.pbip.models import Catalog, Column, Measure, Relationship, Table

__all__ = ["extract", "Catalog", "Column", "Measure", "Relationship", "Table"]
