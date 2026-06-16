"""Tests for the polars_utils data-quality helpers."""

from __future__ import annotations

import datetime as dt

import polars as pl
import pytest

from agentic_harness.tools.polars_utils import (
    DuplicateKeyError,
    assert_unique,
    coerce_dates,
    duplicate_keys,
    profile,
    safe_join,
)


def test_profile_reports_nulls_and_cardinality():
    df = pl.DataFrame({"a": [1, 2, 2, None], "b": ["x", "y", "z", "w"]})
    prof = profile(df)
    row_a = prof.filter(pl.col("column") == "a").to_dicts()[0]
    assert row_a["n_rows"] == 4
    assert row_a["n_nulls"] == 1
    assert row_a["null_fraction"] == 0.25
    assert row_a["n_unique"] == 3  # {1, 2, null}


def test_duplicate_keys_and_assert_unique():
    df = pl.DataFrame({"k": [1, 1, 2, 3], "v": [10, 11, 20, 30]})
    dups = duplicate_keys(df, "k")
    assert dups.height == 1
    assert dups.filter(pl.col("k") == 1).get_column("len")[0] == 2

    with pytest.raises(DuplicateKeyError):
        assert_unique(df, "k")
    # unique on the composite key -> passes through unchanged
    assert assert_unique(df, ["k", "v"]) is df


def test_safe_join_reports_match_rate():
    left = pl.DataFrame({"k": [1, 2, 3, 4], "x": ["a", "b", "c", "d"]})
    dup_right = pl.DataFrame({"k": [1, 2, 2, 5], "y": [10, 20, 21, 50]})

    with pytest.raises(DuplicateKeyError):
        safe_join(left, dup_right, on="k", validate="m:1")

    right = pl.DataFrame({"k": [1, 2, 5], "y": [10, 20, 50]})
    result = safe_join(left, right, on="k", how="left", validate="m:1")
    assert result.left_rows == 4
    assert result.matched_rows == 2  # keys 1, 2 match; 3, 4 do not
    assert result.match_rate == 0.5
    assert result.unmatched_rows == 2
    assert result.frame.height == 4


def test_coerce_dates_handles_mixed_formats():
    df = pl.DataFrame({"d": ["2025-01-15", "31/12/2025", "07/04/2025", "garbage"]})
    out = coerce_dates(df, "d").get_column("d").to_list()
    assert out[0] == dt.date(2025, 1, 15)
    assert out[1] == dt.date(2025, 12, 31)
    assert out[2] == dt.date(2025, 4, 7)  # day-first wins on ambiguous values
    assert out[3] is None  # unparseable -> quarantined as null
