"""File-based project memory: one fact per markdown file with frontmatter.

Human-readable and git-friendly — the same shape as this project's own memory.
Each fact is a small ``.md`` file:

    ---
    name: dedup-before-aggregating
    description: dedupe on natural keys before any aggregation
    type: feedback
    tags: [silver, quality]
    ---

    Duplicated rows silently double totals downstream. drop_duplicates on the
    natural key first, and log how many rows were removed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from agentic_harness.context.items import ContextItem, tokenize

_SLUG = re.compile(r"[^a-z0-9]+")


def slugify(name: str) -> str:
    return _SLUG.sub("-", name.strip().lower()).strip("-")


@dataclass
class MemoryFact:
    name: str
    description: str
    body: str
    type: str = "reference"  # user | feedback | project | reference
    tags: list[str] = field(default_factory=list)


class MemoryStore:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, name: str) -> Path:
        return self.root / f"{slugify(name)}.md"

    def save(self, fact: MemoryFact) -> Path:
        path = self._path(fact.name)
        path.write_text(_dump(fact), encoding="utf-8")
        return path

    def get(self, name: str) -> MemoryFact | None:
        path = self._path(name)
        return _load(path) if path.exists() else None

    def all(self) -> list[MemoryFact]:
        return [_load(p) for p in sorted(self.root.glob("*.md"))]

    def search(self, query: str, *, limit: int = 10) -> list[MemoryFact]:
        q = tokenize(query)
        if not q:
            return []
        scored: list[tuple[int, MemoryFact]] = []
        for fact in self.all():
            text = tokenize(f"{fact.description} {fact.body} {' '.join(fact.tags)}")
            overlap = len(q & text)
            if overlap:
                scored.append((overlap, fact))
        scored.sort(key=lambda pair: (pair[0], pair[1].name), reverse=True)
        return [fact for _, fact in scored[:limit]]

    def delete(self, name: str) -> bool:
        path = self._path(name)
        if path.exists():
            path.unlink()
            return True
        return False

    def as_context_items(self) -> list[ContextItem]:
        """Bridge memory into the context selector."""
        return [
            ContextItem(id=f.name, content=f.body, kind="memory", title=f.description)
            for f in self.all()
        ]


def _dump(fact: MemoryFact) -> str:
    lines = [
        "---",
        f"name: {slugify(fact.name)}",
        f"description: {fact.description}",
        f"type: {fact.type}",
    ]
    if fact.tags:
        lines.append("tags: [" + ", ".join(fact.tags) + "]")
    lines.append("---")
    return "\n".join(lines) + f"\n\n{fact.body.rstrip()}\n"


def _load(path: Path) -> MemoryFact:
    meta, body = _split_frontmatter(path.read_text(encoding="utf-8"))
    return MemoryFact(
        name=meta.get("name", path.stem),
        description=meta.get("description", ""),
        body=body,
        type=meta.get("type", "reference"),
        tags=_parse_tags(meta.get("tags", "")),
    )


def _split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return {}, text
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if ":" in line:
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    body = "\n".join(lines[end + 1 :]).lstrip("\n")
    return meta, body


def _parse_tags(raw: str) -> list[str]:
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    return [t.strip() for t in raw.split(",") if t.strip()]
