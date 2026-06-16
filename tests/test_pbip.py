"""Tests for the Power BI .pbip / TMDL catalog extractor."""

from __future__ import annotations

from pathlib import Path

from agentic_harness.tools.pbip import Catalog, extract

FIXTURE = Path(__file__).parent / "fixtures" / "pbip" / "SampleSales.pbip"


def test_extract_returns_catalog():
    catalog = extract(FIXTURE)
    assert isinstance(catalog, Catalog)
    assert catalog.model_name == "SampleSales"


def test_tables_and_columns():
    catalog = extract(FIXTURE)
    assert {t.name for t in catalog.tables} == {"Sales", "Product", "Date"}
    # 3 + 3 + 3 columns across the model
    assert len(catalog.all_columns) == 9

    sales = next(t for t in catalog.tables if t.name == "Sales")
    assert {c.name for c in sales.columns} == {"Amount", "ProductKey", "OrderDate"}
    amount = next(c for c in sales.columns if c.name == "Amount")
    assert amount.data_type == "double"
    # quoted column name with a space is parsed correctly
    product = next(t for t in catalog.tables if t.name == "Product")
    assert "Product Name" in {c.name for c in product.columns}


def test_measures_with_dax():
    catalog = extract(FIXTURE)
    sales = next(t for t in catalog.tables if t.name == "Sales")
    measures = {m.name: m.expression for m in sales.measures}
    assert set(measures) == {"Total Amount", "Order Count"}
    assert "SUM(Sales[Amount])" in measures["Total Amount"]
    assert len(catalog.all_measures) == 2


def test_relationships():
    catalog = extract(FIXTURE)
    rels = {(r.from_table, r.from_column, r.to_table, r.to_column) for r in catalog.relationships}
    assert ("Sales", "ProductKey", "Product", "ProductKey") in rels
    assert ("Sales", "OrderDate", "Date", "Date") in rels
    bidi = next(r for r in catalog.relationships if r.to_table == "Date")
    assert bidi.cross_filter == "bothDirections"


def test_accepts_folder_path():
    # passing the project directory (not the .pbip file) also works
    catalog = extract(FIXTURE.parent)
    assert len(catalog.tables) == 3


def test_to_polars_and_markdown():
    catalog = extract(FIXTURE)
    frames = catalog.to_polars()
    assert set(frames) == {"tables", "columns", "measures", "relationships"}
    assert frames["columns"].height == 9
    assert frames["measures"].height == 2
    md = catalog.to_markdown()
    assert "Total Amount" in md
    assert "Sales.ProductKey -> Product.ProductKey" in md
