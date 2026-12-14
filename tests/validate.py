"""Validate skill structure, local links, example coverage and eval fixtures."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "software-design-and-api-contract-review"
MARKDOWN = MarkdownIt("commonmark").enable("table")
EXAMPLE_ID = re.compile(r"<!-- example: ([a-z0-9-]+) -->")
LANGUAGES = {"php": "php", "ts": "ts", "typescript": "ts",
             "js": "javascript", "javascript": "javascript",
             "kt": "kotlin", "kotlin": "kotlin"}
REFERENCE_ROUTES = {
    "Review example": "review.md#review-a-change",
    "Inputs and outcomes": "contract-design.md#specify-obligations-and-guarantees",
    "Disputed promises": "contracts-compatibility.md#resolve-conflicting-contract-evidence",
    "Dependencies": "contract-architecture.md#compose-compatible-promises",
    "Atomicity": "contract-architecture.md#place-atomicity-at-the-authority",
    "API coverage": "api-surface-design.md#find-missing-and-excessive-operations",
    "Commands vs queries": "contracts-compatibility.md#reads-and-changes",
    "REST and OpenAPI": "http-apis.md#review-an-endpoint",
    "ETag and concurrent writes": "http-apis.md#conditional-writes",
    "Rate limits": "http-apis.md#rate-limits",
    "Webhooks": "http-apis.md#webhooks",
    "GraphQL": "http-apis.md#graphql",
    "gRPC": "http-apis.md#grpc",
    "Pagination": "api-surface-design.md#pagination",
    "CLI output": "api-surface-design.md#command-output-and-partial-failure",
    "Functions, interfaces, orchestration": "abstraction-decisions.md#selection-procedure",
    "Generics and variance": "generic-contracts.md#express-the-relationship",
    "Plugins and strategies": "extensibility.md#choose-a-real-variation",
    "Encapsulation and SOLID": "encapsulation-solid.md#what-to-hide",
    "Ownership and lifecycle": "contracts-compatibility.md#ownership-and-lifecycle",
    "Aliases and state leaks": "state-leak-audit.md#discover-and-trace-paths",
    "Failures and exceptions": "failure-contracts.md#errors-and-effects",
    "Cancellation and deadlines": "async-contracts.md#state-transitions-and-failure",
    "Retries and intent IDs": "async-contracts.md#retrying-an-intent",
    "Streams and backpressure": "async-contracts.md#concurrency-and-bounded-work",
    "Props and events": "component-contracts.md#choose-observable-capabilities",
    "Signatures and defaults": "signatures.md#decision-tree",
    "Equality, order, hashing": "contracts-compatibility.md#equality-matching-ordering-and-hashing",
    "Substitution and caches": "contracts-compatibility.md#substitutability-and-optimization",
    "Breaking changes": "contracts-compatibility.md#api-evolution",
    "Mixed versions and rollback": "contracts-compatibility.md#data-across-versions",
    "Related packages": "api-family-review.md#compare-semantic-roles",
    "Acceptance tests": "contract-verification.md#derive-acceptance-cases",
    "Platform evidence": "contract-verification.md#platform-evidence",
    "Parser example": "worked-example.md#specify-the-observable-contract",
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def fenced_language(info: str) -> str | None:
    # Accept plain language names, optional info attributes, and {.lang ...}.
    match = re.match(r"^\s*(?:\{\s*\.)?([A-Za-z][\w+-]*)(?=\s|}|$)", info)
    return LANGUAGES.get(match.group(1).lower()) if match else None


def validate_pseudocode() -> int:
    """Installed examples are portable text. Executable fixtures belong to tests."""
    count = 0
    for path in sorted(SKILL.rglob("*.md")):
        source = path.read_text(encoding="utf-8")
        require(not EXAMPLE_ID.search(source), f"Test marker inside installed skill: {path}")
        for token in MARKDOWN.parse(source):
            if token.type in {"fence", "code_block"}:
                require(token.type == "fence" and token.info.strip() == "text"
                        and bool(token.content.strip()),
                        f"Expected nonempty text pseudocode in {path}:{token.map[0] + 1}")
                count += 1
    require(count > 0, "No pseudocode examples found")
    return count


def load_examples(directory: Path | None = None) -> dict[str, tuple[str, str]]:
    result = {}
    if directory is None:
        directory = ROOT / "tests" / "examples"
    for path in sorted(directory.rglob("*.md")):
        tokens = MARKDOWN.parse(path.read_text(encoding="utf-8"))
        markers = {}
        for token in tokens:
            if token.type == "html_block":
                match = EXAMPLE_ID.fullmatch(token.content.strip())
                if match:
                    markers[token.map[1]] = match.group(1)
        for token in tokens:
            if token.type != "fence":
                continue
            language = fenced_language(token.info)
            if language is None:
                continue
            key = markers.pop(token.map[0], None)
            require(key is not None,
                    f"Unmarked executable example in {path.relative_to(ROOT)}:{token.map[0] + 1}")
            require(key not in result, f"Duplicate example ID: {key}")
            require(bool(token.content.strip()), f"Empty example: {key}")
            result[key] = (language, token.content)
        require(not markers, f"Unused example marker in {path.relative_to(ROOT)}")
    require(bool(result), "No executable examples found")
    return result


class UniqueKeyLoader(yaml.SafeLoader):
    """Reject ambiguous mappings instead of silently retaining the last value."""

    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            require(isinstance(key, str), "YAML mapping keys must be strings")
            require(key not in result, f"Duplicate YAML key: {key}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def load_mapping(source: str, label: str) -> dict:
    value = yaml.load(source, Loader=UniqueKeyLoader)
    require(isinstance(value, dict), f"Invalid {label} mapping")
    return value


def validate_metadata() -> None:
    source = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    match = re.match(r"\A---\n(.*?)\n---(?:\n|$)", source, re.S)
    require(match is not None, "Missing YAML frontmatter")
    require(bool(source[match.end():].strip()), "Empty skill body")
    metadata = load_mapping(match.group(1), "skill metadata")
    require(set(metadata) <= {"name", "description", "license", "compatibility",
                              "metadata", "allowed-tools"}, "Unknown skill metadata field")
    name = metadata.get("name")
    require(isinstance(name, str) and len(name) <= 64
            and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) is not None
            and name == SKILL.name, "Invalid skill name")
    description = metadata.get("description")
    require(nonempty_text(description) and len(description) <= 1024,
            "Invalid description length")
    # Keep the offline check independent of tokenizer downloads.
    require(len(source.encode("utf-8")) <= 8_192, "SKILL.md exceeds 8 KiB text budget")
    require(len(source.splitlines()) <= 500, "SKILL.md exceeds 500-line budget")
    require((ROOT / "LICENSE").read_bytes() == (SKILL / "LICENSE").read_bytes(),
            "Root and installable licenses differ")
    if "license" in metadata:
        require(nonempty_text(metadata["license"]), "Invalid license")
    if "compatibility" in metadata:
        compatibility = metadata["compatibility"]
        require(nonempty_text(compatibility) and len(compatibility) <= 500,
                "Invalid compatibility")
    extra = metadata.get("metadata")
    require(isinstance(extra, dict) and all(isinstance(v, str) for v in extra.values()),
            "Invalid additional metadata")
    version = extra.get("version")
    # This repository publishes stable x.y.z skill versions.
    require(isinstance(version, str) and re.fullmatch(
        r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", version) is not None,
        "Invalid or missing skill version (expected stable x.y.z)")
    if "allowed-tools" in metadata:
        require(nonempty_text(metadata["allowed-tools"]), "Invalid allowed-tools")
    agent = load_mapping((SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8"),
                         "agent metadata")
    # Deliberately validate this skill's portable, dependency-free metadata
    # profile, not every extension accepted by every Codex version.
    require(set(agent) == {"interface", "policy"}, "Unexpected agent metadata field")
    interface = agent.get("interface")
    require(isinstance(interface, dict)
            and set(interface) <= {"display_name", "short_description", "default_prompt",
                                   "icon_small", "icon_large", "brand_color"},
            "Invalid agent interface")
    for key in ("display_name", "short_description", "default_prompt"):
        require(nonempty_text(interface.get(key)), f"Invalid agent interface: {key}")
    require(25 <= len(interface["short_description"]) <= 64,
            "Agent short_description must have 25–64 characters")
    require(re.search(r"(?<![\w-])\$" + re.escape(SKILL.name) + r"(?![\w-])",
                         interface["default_prompt"]) is not None,
            "Agent default_prompt must explicitly invoke the skill")
    if "brand_color" in interface:
        require(isinstance(interface["brand_color"], str)
                and re.fullmatch(r"#[0-9A-Fa-f]{6}", interface["brand_color"]) is not None,
                "Invalid agent brand_color")
    policy = agent.get("policy")
    require(isinstance(policy, dict) and set(policy) == {"allow_implicit_invocation"}
            and policy.get("allow_implicit_invocation") is True,
            "Expected portable policy with implicit invocation enabled")
    for key in ("icon_small", "icon_large"):
        relative = interface.get(key)
        require(nonempty_text(relative) and not Path(relative).is_absolute()
                and ".." not in Path(relative).parts and "\\" not in relative
                and not re.match(r"^[A-Za-z]:", relative), f"Unsafe agent icon: {key}")
        icon = (SKILL / relative).resolve()
        require(icon.is_relative_to(SKILL.resolve()) and icon.is_file(),
                f"Missing or external agent icon: {key}")


def headings(source: str):
    """Yield the same anchor, zero-based source line and depth for link and budget checks."""
    counts = {}
    anchors = set()
    tokens = MARKDOWN.parse(source)
    for index, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        inline = tokens[index + 1]
        title = "".join(child.content if child.type in ("text", "code_inline", "image")
                        else " " if child.type in ("softbreak", "hardbreak") else ""
                        for child in inline.children or [])
        slug = re.sub(r"[^\w\s-]", "", title.lower()).replace(" ", "-")
        count = counts.get(slug, 0)
        candidate = slug if count == 0 else f"{slug}-{count}"
        while candidate in anchors:
            count += 1
            candidate = f"{slug}-{count}"
        anchors.add(candidate)
        counts[slug] = count + 1
        yield candidate, token.map[0], int(token.tag[1:])


def heading_anchors(source: str) -> set[str]:
    return {slug for slug, _, _ in headings(source)}


def markdown_links(source: str):
    for token in MARKDOWN.parse(source):
        if token.type != "inline":
            continue
        for child in token.children or []:
            if child.type == "link_open":
                yield child.attrGet("href")
            elif child.type == "image":
                yield child.attrGet("src")


def validate_reference_routes(source: str) -> int:
    tokens = MARKDOWN.parse(source)
    headings = {i: tokens[i + 1].content for i, token in enumerate(tokens)
                if token.type == "heading_open" and token.tag in ("h1", "h2")}
    route_headings = [i for i, title in headings.items() if title == "References by decision"]
    require(len(route_headings) == 1, "Expected one reference routing section")
    start = route_headings[0]
    end = next((i for i in headings if i > start), len(tokens))
    section = tokens[start:end]
    lists = [i for i, token in enumerate(section) if token.type == "bullet_list_open"]
    require(len(lists) == 1, "Expected one reference routing list")
    start = lists[0]
    end = next(i for i in range(start + 1, len(section)) if section[i].type == "bullet_list_close")
    items = [token for token in section[start:end] if token.type == "list_item_open"]
    routes = [token for token in section[start:end] if token.type == "inline"]
    require(len(items) == len(routes) == len(REFERENCE_ROUTES), "Unexpected number of reference routes")
    seen = set()
    for route in routes:
        children = route.children or []
        require([child.type for child in children] == ["link_open", "text", "link_close"],
                "Each routing question must be one link")
        label = children[1].content
        require(label in REFERENCE_ROUTES and label not in seen, f"Unexpected routing question: {label}")
        expected = "references/" + REFERENCE_ROUTES[label]
        require(children[0].attrGet("href") == expected,
                f"Wrong first reference for {label}: expected {expected}")
        seen.add(label)
    # A link outside the list used to escape the first-read token budget.
    destinations = [target for target in markdown_links(source)
                    if urlsplit(target).path.endswith(".md") and not urlsplit(target).scheme]
    require(len(destinations) == len(seen), "Unbudgeted reference outside routing list")
    return len(seen)


def validate_links() -> int:
    files = [ROOT / "README.md", ROOT / "evals" / "README.md",
             *sorted(SKILL.rglob("*.md")), *sorted((ROOT / "tests" / "examples").rglob("*.md"))]
    checked = 0
    for path in files:
        # The installable skill must not depend on repository-only files.
        boundary = SKILL.resolve() if path.is_relative_to(SKILL) else ROOT.resolve()
        require(path.resolve().is_relative_to(boundary), f"Markdown file escapes boundary: {path}")
        for target in markdown_links(path.read_text(encoding="utf-8")):
            url = urlsplit(target)
            if url.scheme or url.netloc:
                continue  # Offline check intentionally excludes external availability.
            dest = (path.parent / unquote(url.path)).resolve() if url.path else path.resolve()
            require(dest.is_relative_to(boundary),
                    f"Link escapes document boundary: {path.relative_to(ROOT)}: {target}")
            require(dest.exists(), f"Broken local link: {path.relative_to(ROOT)}: {target}")
            if path.is_relative_to(SKILL) and dest.suffix.lower() == ".md":
                require(bool(url.fragment), f"Section link required: {path.name}: {target}")
            if url.fragment:
                require(dest.is_file() and dest.suffix.lower() == ".md"
                        and unquote(url.fragment) in heading_anchors(dest.read_text(encoding="utf-8")),
                        f"Broken anchor: {path.relative_to(ROOT)}: {target}")
            checked += 1
    return checked


def validate_sources() -> int:
    """Require every numbered bibliography entry to support a skill document."""
    bibliography = SKILL / "references" / "sources.md"
    source = bibliography.read_text(encoding="utf-8")
    ids = []
    indexed = set()
    in_index = False
    tokens = MARKDOWN.parse(source)
    for index, token in enumerate(tokens):
        if token.type == "heading_open" and token.tag == "h2":
            title = tokens[index + 1].content.strip()
            in_index = title == "Contents"
            if re.fullmatch(r"S[0-9]{2,}", title):
                ids.append(title.lower())
        elif in_index and token.type == "inline":
            indexed.update(child.attrGet("href") for child in token.children or []
                           if child.type == "link_open")
    require(bool(ids) and len(ids) == len(set(ids)), "Missing or duplicate source IDs")
    declared = set(ids)
    # Count genuine links from installed guidance, not the bibliography's TOC,
    # examples in code fences, bare mentions, or developer-only documentation.
    referenced = set()
    for path in sorted(SKILL.rglob("*.md")):
        if path == bibliography:
            continue
        for target in markdown_links(path.read_text(encoding="utf-8")):
            url = urlsplit(target)
            if url.scheme or url.netloc or not url.path:
                continue
            if (path.parent / unquote(url.path)).resolve() != bibliography.resolve():
                continue
            fragment = unquote(url.fragment)
            if re.fullmatch(r"s[0-9]{2,}", fragment, flags=re.IGNORECASE):
                require(fragment in declared, f"Unknown source ID: {fragment}")
                referenced.add(fragment)
    unused = sorted(declared - referenced)
    require(not unused, "Unused sources: " + ", ".join(i.upper() for i in unused))
    missing = sorted(i.upper() for i in declared if "#" + i not in indexed)
    require(not missing, "Missing from source index: " + ", ".join(missing))
    return len(declared)


def nonempty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_json_constant(value):
    raise ValueError(f"Invalid JSON constant: {value}")


def finite_json_float(value):
    parsed = float(value)
    require(math.isfinite(parsed), f"Non-finite JSON number: {value}")
    return parsed


def parse_json(source: str):
    return json.loads(source, object_pairs_hook=unique_json_object,
                      parse_constant=reject_json_constant, parse_float=finite_json_float)


def read_json(path: Path):
    return parse_json(path.read_text(encoding="utf-8"))


def resolve_fixture(name: str) -> Path:
    require(nonempty_text(name) and not Path(name).is_absolute()
            and "\\" not in name and not re.match(r"^[A-Za-z]:", name)
            and ".." not in Path(name).parts, f"Invalid fixture path: {name}")
    folder = (ROOT / "evals" / "fixtures").resolve()
    path = (ROOT / "evals" / name).resolve()
    require(path.is_relative_to(folder) and path.is_file(), f"Missing or external fixture: {name}")
    return path


def validate_evals() -> tuple[int, int]:
    triggers = read_json(ROOT / "evals" / "triggers.json")
    cases = read_json(ROOT / "evals" / "cases.json")
    for label, entries in (("triggers", triggers), ("cases", cases)):
        require(isinstance(entries, list) and bool(entries)
                and all(isinstance(entry, dict) for entry in entries), f"Invalid {label}")
        ids = [entry.get("id") for entry in entries]
        require(all(nonempty_text(i) for i in ids) and len(set(ids)) == len(ids),
                f"Invalid or duplicate IDs in {label}")
    require(all(nonempty_text(t.get("query")) and isinstance(t.get("should_trigger"), bool)
                for t in triggers), "Invalid trigger fixture")
    require({t["should_trigger"] for t in triggers} == {True, False},
            "Trigger set must have positive and negative controls")
    require(len({t["query"] for t in triggers}) == len(triggers), "Duplicate trigger queries")
    fixtures = set()
    for case in cases:
        require(nonempty_text(case.get("prompt")), f"Missing prompt: {case['id']}")
        if "fixture" in case:
            fixture = resolve_fixture(case["fixture"])
            require(fixture.read_text(encoding="utf-8").strip(), f"Empty fixture: {fixture.name}")
            fixtures.add(fixture)
        for key in ("must", "avoid"):
            values = case.get(key)
            require(isinstance(values, list) and bool(values) and all(nonempty_text(v) for v in values)
                    and len(set(values)) == len(values), f"Invalid {key}: {case['id']}")
    require(len({(c["prompt"], c.get("fixture")) for c in cases}) == len(cases),
            "Duplicate behavioral inputs")
    folder = ROOT / "evals" / "fixtures"
    if folder.exists():
        require(fixtures == {path.resolve() for path in folder.rglob("*") if path.is_file()},
                "Unreferenced fixture file")
    return len(triggers), len(cases)


def main() -> None:
    validate_metadata()
    routes = validate_reference_routes((SKILL / "SKILL.md").read_text(encoding="utf-8"))
    links = validate_links()
    pseudocode = validate_pseudocode()
    examples = load_examples()
    sources = validate_sources()
    triggers, cases = validate_evals()
    print(f"PASS: metadata, {routes} reference routes, {links} local links/anchors, {sources} cited sources, "
          f"{pseudocode} pseudocode blocks, {len(examples)} development example IDs, "
          f"{triggers} trigger and {cases} behavioral fixtures")
    print("External link availability and model effectiveness were not tested.")


if __name__ == "__main__":
    main()
