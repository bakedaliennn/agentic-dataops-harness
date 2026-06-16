"""Tests for the context engineering pillar."""

from __future__ import annotations

from agentic_harness.context import (
    ContextBuilder,
    ContextItem,
    MemoryFact,
    MemoryStore,
    Pruner,
    estimate_tokens,
    lexical_relevance,
)


def _item(id_: str, content: str, **kw) -> ContextItem:
    return ContextItem(id=id_, content=content, **kw)


def test_estimate_tokens():
    assert estimate_tokens("") == 0
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("a" * 40) == 10


def test_lexical_relevance_ranks_relevant_higher():
    on_topic = _item("a", "fill rate per order line shipped")
    off_topic = _item("b", "payments and invoices reconciliation")
    assert lexical_relevance("fill rate", on_topic) > lexical_relevance("fill rate", off_topic)
    assert lexical_relevance("", on_topic) == 0.0


def test_builder_selects_most_relevant_within_budget():
    items = [
        _item("a", "fill rate shipped quantity", tokens=30),
        _item("b", "supplier payments invoices", tokens=30),
        _item("c", "fill rate order line", tokens=30),
    ]
    result = ContextBuilder().select(items, "fill rate", budget=70)
    assert {it.id for it in result.items} == {"a", "c"}
    assert result.total_tokens == 60
    assert not result.over_budget
    assert {it.id for it in result.dropped} == {"b"}


def test_builder_excludes_zero_relevance_noise():
    items = [
        _item("relevant", "fill rate shipped", tokens=10),
        _item("noise", "weather forecast tomorrow", tokens=10),
    ]
    result = ContextBuilder().select(items, "fill rate", budget=1000)
    assert {it.id for it in result.items} == {"relevant"}
    assert {it.id for it in result.dropped} == {"noise"}


def test_builder_always_includes_pinned():
    items = [
        _item("task", "irrelevant task instructions", tokens=100, pinned=True),
        _item("a", "fill rate", tokens=30),
    ]
    result = ContextBuilder().select(items, "fill rate", budget=50)
    assert [it.id for it in result.items][0] == "task"
    assert {it.id for it in result.dropped} == {"a"}


def test_render_includes_titles():
    items = [_item("a", "body text", title="A Title", tokens=5)]
    result = ContextBuilder().select(items, "body", budget=100)
    assert "# A Title" in result.render()


def test_pruner_truncates_oversized():
    item = _item("big", "word " * 200)
    fitted = Pruner().fit(item, max_tokens=10)
    assert fitted.cost() <= 12
    assert len(fitted.content) < len(item.content)


def test_pruner_uses_summarizer_when_given():
    item = _item("big", "x" * 1000)
    pruner = Pruner(summarizer=lambda text, n: "SUMMARY")
    assert pruner.fit(item, max_tokens=5).content == "SUMMARY"


def test_pruner_passes_through_small_items():
    item = _item("small", "tiny")
    assert Pruner().fit(item, max_tokens=100) is item


def test_memory_roundtrip(tmp_path):
    store = MemoryStore(tmp_path)
    fact = MemoryFact(
        name="Fill Rate Rule",
        description="how fill rate is capped",
        body="Capped at 1.0 so over-shipments don't read as >100%.",
        type="project",
        tags=["gold", "fulfillment"],
    )
    store.save(fact)

    got = store.get("Fill Rate Rule")
    assert got is not None
    assert got.name == "fill-rate-rule"
    assert got.description == fact.description
    assert "Capped at 1.0" in got.body
    assert got.type == "project"
    assert got.tags == ["gold", "fulfillment"]


def test_memory_search_and_delete(tmp_path):
    store = MemoryStore(tmp_path)
    store.save(MemoryFact("dup-keys", "duplicate keys inflate totals", "check uniqueness first"))
    store.save(MemoryFact("tz", "timezone drift", "store UTC, convert at edges"))

    hits = store.search("duplicate totals")
    assert hits and hits[0].name == "dup-keys"

    assert store.delete("tz") is True
    assert store.get("tz") is None
    assert {f.name for f in store.all()} == {"dup-keys"}


def test_memory_bridges_into_context_selection(tmp_path):
    store = MemoryStore(tmp_path)
    store.save(MemoryFact("dedup", "dedupe before aggregating", "drop_duplicates on keys"))
    store.save(MemoryFact("tz", "timezone drift", "store UTC"))

    items = store.as_context_items()
    result = ContextBuilder().select(items, "dedupe aggregating", budget=1000)
    assert result.items[0].id == "dedup"
