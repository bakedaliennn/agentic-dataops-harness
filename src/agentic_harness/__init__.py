"""agentic-dataops-harness: infrastructure for driving LLM agents over data work.

Pillars
-------
context : context engineering — assemble, prune, budget, and remember.
loop    : loop engineering — iterate with convergence criteria and guarded retries.
harness : execution harness — fixtures, golden comparison, structured run logs.

Tools
-----
tools.pbip         : generic Power BI .pbip / TMDL catalog extractor.
tools.polars_utils : reusable Polars helpers.
tools.legacy       : adapters for HTML tables, fixed-width, messy Excel.
"""

__version__ = "0.1.0"
