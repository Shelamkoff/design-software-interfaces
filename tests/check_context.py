"""Check token budgets for the skill entry and representative whole-file routes."""
from __future__ import annotations

from tiktoken import get_encoding

from validate import SKILL


ROUTES = {
    "entry": (1_250, ()),
    "public failures": (2_350, ("failure-contracts.md",)),
    "component lifecycle": (2_850, ("component-contracts.md",)),
    "core design": (6_000, ("contract-design.md", "contract-architecture.md", "contract-verification.md")),
}


def main() -> int:
    encode = get_encoding("o200k_base").encode_ordinary
    entry = len(encode((SKILL / "SKILL.md").read_text(encoding="utf-8")))
    costs = {}
    failed = False
    for route, (budget, files) in ROUTES.items():
        unique_files = tuple(dict.fromkeys(files))
        for name in unique_files:
            if name not in costs:
                costs[name] = len(encode((SKILL / "references" / name).read_text(encoding="utf-8")))
        tokens = entry + sum(costs[name] for name in unique_files)
        within_budget = tokens <= budget
        failed = failed or not within_budget
        status = "PASS" if within_budget else "FAIL"
        print(f"{status} {route}: {tokens:,} / {budget:,} o200k_base tokens")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
