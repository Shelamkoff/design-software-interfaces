"""Measure the entry, all first destinations and a multi-file design review."""
from __future__ import annotations

from tiktoken import get_encoding

from validate import REFERENCE_ROUTES, SKILL, headings, validate_reference_routes


FIRST_READ_LIMIT = 4_200
FOCUSED_LIMITS = {
    "failure-contracts.md": 2_100,
    "component-contracts.md": 2_600,
}
CORE = ("contract-design.md", "contract-architecture.md", "contract-verification.md")


def section_text(source: str, anchor: str) -> str:
    """Include nested headings, stopping at the next sibling or ancestor."""
    if not anchor:
        return source
    remaining = headings(source)
    for slug, start, depth in remaining:
        if slug == anchor:
            end = next((line for _, line, level in remaining if level <= depth), None)
            return "".join(source.splitlines(keepends=True)[start:end])
    raise ValueError(f"Unknown section: #{anchor}")


def check(label: str, tokens: int, limit: int, note: str = "") -> bool:
    status = "PASS" if tokens <= limit else "FAIL"
    print(f"{status} {label}: {tokens:,} / {limit:,} o200k_base tokens{note}")
    return tokens <= limit


def main() -> int:
    encode = get_encoding("o200k_base").encode_ordinary
    source = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    validate_reference_routes(source)
    entry = len(encode(source))
    results = [check("entry", entry, 1_100)]
    refs = {path.name: path.read_text(encoding="utf-8")
            for path in (SKILL / "references").glob("*.md")}
    costs = {name: len(encode(text)) for name, text in refs.items()}
    for target in REFERENCE_ROUTES.values():
        name, _, anchor = target.partition("#")
        tokens = entry + len(encode(section_text(refs[name], anchor)))
        note = f" (with full file: {entry + costs[name]:,})" if anchor else ""
        results.append(check(target, tokens, FOCUSED_LIMITS.get(name, FIRST_READ_LIMIT), note))
    results.append(check("core design", entry + sum(costs[name] for name in CORE), 5_800))
    print(f"All skill Markdown: {entry + sum(costs.values()):,} o200k_base tokens")
    return int(not all(results))


if __name__ == "__main__":
    raise SystemExit(main())
