"""Create an installable skill archive from an exact committed Git tree."""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]


def git(repository: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(repository), *args])


def committed_files(repository: Path, revision: str) -> dict[str, tuple[int, bytes]]:
    if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", revision):
        raise ValueError("Supply the full Git commit ID")
    actual = git(repository, "rev-parse", "--verify", f"{revision}^{{commit}}").decode().strip()
    if actual != revision:
        raise ValueError("Revision is not the exact commit ID")
    # Derive the archive root from the selected commit, independent of the checkout.
    roots = git(repository, "ls-tree", "-d", "-z", "--name-only", revision, "--", "skills/")
    candidates = [path for path in roots.split(b"\0") if path]
    if len(candidates) != 1 or not re.fullmatch(rb"skills/[a-z0-9]+(?:-[a-z0-9]+)*", candidates[0]):
        raise ValueError("Expected one named skill directory at the selected revision")
    prefix = candidates[0].decode("ascii") + "/"
    skill_name = prefix.split("/")[1]
    entries = git(repository, "ls-tree", "-r", "-z", "--full-tree", revision, "--", prefix)
    files = {}
    seen = set()
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        header, raw_path = entry.split(b"\t", 1)
        mode, kind, object_id = header.decode("ascii").split()
        path = raw_path.decode("utf-8")
        if not path.startswith(prefix) or kind != "blob" or mode not in {"100644", "100755"}:
            raise ValueError(f"Unsupported archive entry: {path}")
        parts = path[len(prefix):].split("/")
        if any(p in {"", ".", ".."} or "\\" in p or ":" in p for p in parts):
            raise ValueError(f"Unsafe archive path: {path}")
        name = skill_name + "/" + "/".join(parts)
        if name.casefold() in seen:
            raise ValueError(f"Ambiguous archive path: {path}")
        seen.add(name.casefold())
        files[name] = (int(mode, 8), git(repository, "cat-file", "blob", object_id))
    required = {f"{skill_name}/SKILL.md", f"{skill_name}/LICENSE"}
    if not required <= files.keys():
        raise ValueError("Incomplete skill tree")
    return files


def build_archive(repository: Path, revision: str, output: Path) -> str:
    files = committed_files(repository, revision)
    # Do not overwrite an existing archive. If creation fails, remove only our
    # incomplete output. The working tree is deliberately never read.
    with output.open("xb") as stream:
        try:
            with ZipFile(stream, "w") as archive:
                for name, (mode, data) in sorted(files.items()):
                    info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                    info.create_system = 3  # Unix file mode, no symlink entries.
                    info.external_attr = mode << 16
                    archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
            stream.flush()
            # Close and reopen the archive by its name to verify the actual bytes.
            with ZipFile(output) as archive:
                if archive.namelist() != sorted(files):
                    raise ValueError("Archive file set differs from the committed skill")
                for name, (mode, data) in files.items():
                    if archive.read(name) != data or archive.getinfo(name).external_attr >> 16 != mode:
                        raise ValueError(f"Archive entry differs from the committed blob: {name}")
        except BaseException:
            stream.close()
            output.unlink()
            raise
    return hashlib.sha256(output.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True, help="Exact Git commit ID")
    parser.add_argument("--output", type=Path, required=True, help="New zip file")
    args = parser.parse_args()
    digest = build_archive(ROOT, args.revision, args.output)
    print(f"SHA-256 {digest}  {args.output}")


if __name__ == "__main__":
    main()
