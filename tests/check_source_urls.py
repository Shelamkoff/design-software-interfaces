"""Check HTTP reachability of bibliography pages, separately from offline CI."""
from __future__ import annotations

import json
import os
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urldefrag, urlsplit

from validate import ROOT, SKILL, markdown_links, require

BIBLIOGRAPHY = SKILL / "references" / "sources.md"
PLATFORM_SOURCES = ROOT / "tests" / "examples" / "sources.md"
WORKERS = 4
REQUEST_TIMEOUT = 15
MISSING = {404, 410}


def source_pages(path: Path) -> dict[str, list[str]]:
    """Deduplicate network requests, retaining all original fragment URLs."""
    pages: dict[str, set[str]] = {}
    for target in markdown_links(path.read_text(encoding="utf-8")):
        parsed = urlsplit(target)
        if not parsed.scheme and not parsed.netloc:
            continue
        require(parsed.scheme in {"http", "https"} and bool(parsed.hostname)
                and parsed.username is None and parsed.password is None,
                f"Invalid bibliography URL: {target}")
        page, _ = urldefrag(target)
        pages.setdefault(page, set()).add(target)
    require(bool(pages), "No bibliography pages to check")
    return {page: sorted(targets) for page, targets in sorted(pages.items())}


def request_status(url: str) -> int | None:
    # GET, not HEAD: some documentation hosts reject HEAD even when accessible.
    # Do not use --fail: HTTP error statuses are observations, not transport errors.
    # No credentials, response body, local curl config, or non-HTTP redirect.
    command = [
        "curl", "--disable", "--silent", "--location",
        "--max-redirs", "5", "--proto", "=https,http",
        "--proto-redir", "=https,http", "--connect-timeout", "8",
        "--max-time", str(REQUEST_TIMEOUT), "--max-filesize", "25000000",
        "--output", os.devnull, "--write-out", "%{http_code}",
        "--user-agent", "software-design-and-api-contract-review-source-check/1.0",
        "--url", url,
    ]
    try:
        # Only the three ASCII status bytes are useful. Localized curl
        # diagnostics may use a different encoding from Python on Windows.
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=REQUEST_TIMEOUT + 5, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0 or len(result.stdout) != 3 or not result.stdout.isdigit():
        return None
    status = int(result.stdout)
    return status if 100 <= status <= 599 else None


def check_page(url: str) -> dict:
    observations = [request_status(url)]
    if observations[0] is not None and 200 <= observations[0] < 300:
        state = "reachable"
    else:
        # Require a second observation before treating a missing page as confirmed.
        observations.append(request_status(url))
        if observations[-1] is not None and 200 <= observations[-1] < 300:
            state = "reachable"
        elif all(status in MISSING for status in observations):
            state = "missing"
        else:
            state = "inconclusive"
    return {"page": url, "state": state, "http_statuses": observations}


def main() -> int:
    pages = source_pages(BIBLIOGRAPHY)
    for page, targets in source_pages(PLATFORM_SOURCES).items():
        pages[page] = sorted(set(pages.get(page, [])) | set(targets))
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(check_page, pages))
    counts = Counter(result["state"] for result in results)
    for result in results:
        result["references"] = pages[result["page"]]
    print(json.dumps({"pages": len(pages), "unique_urls": sum(map(len, pages.values())),
                      "counts": dict(counts), "results": results},
                     ensure_ascii=False, indent=2))
    # Unknown is not a pass, and does not mean that a source is dead.
    return 1 if counts["missing"] else 2 if counts["inconclusive"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
