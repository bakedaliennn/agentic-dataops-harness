"""Smoke tests — verify the package and its subpackages import cleanly."""

import importlib

import agentic_harness


def test_version():
    assert agentic_harness.__version__ == "0.1.0"


def test_subpackages_import():
    for mod in (
        "agentic_harness.context",
        "agentic_harness.loop",
        "agentic_harness.harness",
        "agentic_harness.tools.pbip",
        "agentic_harness.tools.polars_utils",
        "agentic_harness.tools.legacy",
    ):
        assert importlib.import_module(mod) is not None
