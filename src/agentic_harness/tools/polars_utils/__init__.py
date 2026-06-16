"""Reusable Polars helpers.

Intended surface
----------------
- profile(df)            : quick column profile (nulls, cardinality, dtypes).
- assert_unique(df, keys): guard against duplicate-key inflation before joins.
- safe_join(...)         : join with key-validation and match-rate reporting.
- coerce_dates(...)      : parse heterogeneous date formats deterministically.
"""
