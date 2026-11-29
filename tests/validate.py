"""Validate skill structure, local links, example coverage and eval fixtures."""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "design-software-interfaces"
EXAMPLE = re.compile(
    r"^<!-- example: ([a-z0-9-]+) -->\n"
    r"^\x60\x60\x60(php|ts|javascript|kotlin)\n(.*?)^\x60\x60\x60[ \t]*$",
    re.M | re.S,
)
FENCE = re.compile(r"^\x60\x60\x60[^\n]*\n.*?^\x60\x60\x60[ \t]*$", re.M | re.S)
EXECUTABLE = re.compile(r"^\x60\x60\x60(?:php|ts|javascript|kotlin)[ \t]*$", re.M)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def load_examples() -> dict[str, tuple[str, str]]:
    result = {}
    for path in sorted(SKILL.rglob("*.md")):
        source = path.read_text(encoding="utf-8")
        matches = list(EXAMPLE.finditer(source))
        require(len(matches) == len(EXECUTABLE.findall(source)),
                f"Unmarked executable example in {path.relative_to(ROOT)}")
        for match in matches:
            key, language, code = match.groups()
            require(key not in result, f"Duplicate example ID: {key}")
            require(bool(code.strip()), f"Empty example: {key}")
            result[key] = (language, code)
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
    # Project budget for progressive disclosure, not a format requirement.
    require(len(source.splitlines()) <= 500, "SKILL.md exceeds 500-line budget")
    require((ROOT / "LICENSE").read_bytes() == (SKILL / "LICENSE").read_bytes(),
            "Root and installable licenses differ")
    if "license" in metadata:
        require(nonempty_text(metadata["license"]), "Invalid license")
    if "compatibility" in metadata:
        compatibility = metadata["compatibility"]
        require(nonempty_text(compatibility) and len(compatibility) <= 500,
                "Invalid compatibility")
    if "metadata" in metadata:
        extra = metadata["metadata"]
        require(isinstance(extra, dict) and all(isinstance(v, str) for v in extra.values()),
                "Invalid additional metadata")
    if "allowed-tools" in metadata:
        require(nonempty_text(metadata["allowed-tools"]), "Invalid allowed-tools")
    agent = load_mapping((SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8"),
                         "agent metadata")
    interface = agent.get("interface")
    require(isinstance(interface, dict), "Invalid agent interface")
    for key in ("display_name", "short_description", "default_prompt"):
        require(nonempty_text(interface.get(key)), f"Invalid agent interface: {key}")
    policy = agent.get("policy")
    require(isinstance(policy, dict) and policy.get("allow_implicit_invocation") is True,
            "Expected implicit invocation to be enabled")
    for key in ("icon_small", "icon_large"):
        relative = interface.get(key)
        require(nonempty_text(relative) and not Path(relative).is_absolute()
                and ".." not in Path(relative).parts and "\\" not in relative
                and not re.match(r"^[A-Za-z]:", relative), f"Unsafe agent icon: {key}")
        icon = (SKILL / relative).resolve()
        require(icon.is_relative_to(SKILL.resolve()) and icon.is_file(),
                f"Missing or external agent icon: {key}")


def heading_anchors(source: str) -> set[str]:
    counts = {}
    anchors = set()
    for title in re.findall(r"^#{1,6}\s+(.+?)\s*$", FENCE.sub("", source), re.M):
        slug = re.sub(r"[^\w\s-]", "", title.lower()).replace(" ", "-")
        count = counts.get(slug, 0)
        anchors.add(slug if count == 0 else f"{slug}-{count}")
        counts[slug] = count + 1
    return anchors


def validate_links() -> int:
    files = [ROOT / "README.md", ROOT / "evals" / "README.md",
             *sorted(SKILL.rglob("*.md"))]
    checked = 0
    for path in files:
        content = FENCE.sub("", path.read_text(encoding="utf-8"))
        for target in re.findall(r"\[[^\]\n]+\]\(([^)\s]+)\)", content):
            url = urlsplit(target)
            if url.scheme or url.netloc:
                continue  # Offline check intentionally excludes external availability.
            dest = (path.parent / unquote(url.path)).resolve() if url.path else path.resolve()
            require(dest.is_relative_to(ROOT), f"Link escapes repository: {path}: {target}")
            require(dest.exists(), f"Broken local link: {path.relative_to(ROOT)}: {target}")
            if url.fragment:
                require(dest.is_file() and dest.suffix.lower() == ".md"
                        and unquote(url.fragment) in heading_anchors(dest.read_text(encoding="utf-8")),
                        f"Broken anchor: {path.relative_to(ROOT)}: {target}")
            checked += 1
    return checked


def nonempty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_evals() -> tuple[int, int]:
    triggers = json.loads((ROOT / "evals" / "triggers.json").read_text(encoding="utf-8"))
    cases = json.loads((ROOT / "evals" / "cases.json").read_text(encoding="utf-8"))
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
    for case in cases:
        require(nonempty_text(case.get("prompt")), f"Missing prompt: {case['id']}")
        for key in ("must", "avoid"):
            values = case.get(key)
            require(isinstance(values, list) and bool(values) and all(nonempty_text(v) for v in values)
                    and len(set(values)) == len(values), f"Invalid {key}: {case['id']}")
    require(len({c["prompt"] for c in cases}) == len(cases), "Duplicate behavioral prompts")
    return len(triggers), len(cases)


def main() -> None:
    validate_metadata()
    links = validate_links()
    examples = load_examples()
    triggers, cases = validate_evals()
    print(f"PASS: metadata, {links} local links/anchors, {len(examples)} example IDs, "
          f"{triggers} trigger and {cases} behavioral fixtures")
    print("External link availability and model effectiveness were not tested.")


if __name__ == "__main__":
    main()
