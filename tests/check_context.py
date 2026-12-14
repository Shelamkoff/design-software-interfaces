"""Measure installed Markdown by section, by task and by complete file."""
from __future__ import annotations

from statistics import median

from tiktoken import get_encoding

from validate import REFERENCE_ROUTES, SKILL, headings, validate_reference_routes


FIRST_READ_LIMIT = 1_900
# Preserve the old whole-file limits for clients without section reads.
FULL_FILE_LIMITS = {
    "failure-contracts.md": 2_100,
    "component-contracts.md": 2_600,
}
CORE = ("contract-design.md", "contract-architecture.md", "contract-verification.md")

# Fixed paths exercise follow-up reads. They are estimates, not model usage.
TASK_PATHS = {
    "conditional REST edit": (
        "http-apis.md#review-an-endpoint",
        "http-apis.md#conditional-writes",
        "contract-architecture.md#place-atomicity-at-the-authority",
    ),
    "uncertain commit": (
        "failure-contracts.md#errors-and-effects",
        "failure-contracts.md#commit-and-cleanup",
        "async-contracts.md#retrying-an-intent",
    ),
    "snapshot review": (
        "state-leak-audit.md#discover-and-trace-paths",
        "state-leak-audit.md#copies-and-views",
        "state-leak-audit.md#reject-false-positives",
        "review.md#review-a-change",
    ),
    "parser contract and cases": (
        "worked-example.md#specify-the-observable-contract",
        "worked-example.md#acceptance-cases",
    ),
}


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


def check(label: str, tokens: int, limit: int) -> bool:
    status = "PASS" if tokens <= limit else "FAIL"
    print(f"{status} {label}: {tokens:,} / {limit:,} o200k_base tokens")
    return tokens <= limit


def main() -> int:
    encode = get_encoding("o200k_base").encode_ordinary
    source = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    validate_reference_routes(source)
    entry = len(encode(source))
    results = [check("entry", entry, 1_050)]
    refs = {path.name: path.read_text(encoding="utf-8")
            for path in (SKILL / "references").glob("*.md")}
    costs = {name: len(encode(text)) for name, text in refs.items()}

    def section_cost(target: str) -> int:
        name, anchor = target.split("#", 1)
        return len(encode(section_text(refs[name], anchor)))

    first_reads = []
    for target in REFERENCE_ROUTES.values():
        tokens = entry + section_cost(target)
        first_reads.append(tokens)
        results.append(check(target, tokens, FIRST_READ_LIMIT))
    print(f"Median first read including entry: {median(first_reads):,} o200k_base tokens")

    for label, path in TASK_PATHS.items():
        results.append(check(label, entry + sum(map(section_cost, path)), 2_700))
    for name in sorted({target.split("#")[0] for target in REFERENCE_ROUTES.values()}):
        results.append(check(f"full {name}", entry + costs[name],
                             FULL_FILE_LIMITS.get(name, 4_200)))
    results.append(check("core design", entry + sum(costs[name] for name in CORE), 5_800))
    print(f"All skill Markdown: {entry + sum(costs.values()):,} o200k_base tokens")
    return int(not all(results))


if __name__ == "__main__":
    raise SystemExit(main())
