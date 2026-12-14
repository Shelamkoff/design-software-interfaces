"""Run isolated model evaluation tasks through an external agent adapter."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import signal
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from validate import SKILL, parse_json, read_json, resolve_fixture, validate_evals


CONTEXT_FIELDS = ("read_paths", "usage")
USAGE_FIELDS = {"input_tokens", "cached_input_tokens", "output_tokens", "model_requests"}


def tasks(arm: str):
    if arm == "trigger":
        for case in read_json(ROOT / "evals" / "triggers.json"):
            yield case["id"], case["query"]
        return
    for case in read_json(ROOT / "evals" / "cases.json"):
        prompt = case["prompt"]
        if "fixture" in case:
            source = resolve_fixture(case["fixture"])
            prompt += "\n\nSource under review:\n\n" + source.read_text(encoding="utf-8")
        yield case["id"], prompt


def canonical_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False)


def digest(value) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def file_manifest(paths, blobs: dict[str, str], object_format: str) -> dict[str, str]:
    manifest = {}
    for path in sorted(paths):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected ordinary input file: {path}")
        relative = path.relative_to(ROOT).as_posix()
        data = path.read_bytes()
        blob_hash = hashlib.new(object_format)
        blob_hash.update(f"blob {len(data)}\0".encode("ascii"))
        blob_hash.update(data)
        if blobs.get(relative) != blob_hash.hexdigest():
            raise ValueError(f"Input differs from committed blob: {relative}")
        manifest[relative] = hashlib.sha256(data).hexdigest()
    return manifest


def provenance(revision: str) -> dict:
    """Verify the checkout and bind results to the actual evaluated inputs."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, check=True,
                              capture_output=True, text=True, timeout=30).stdout.strip()

    actual = git("rev-parse", "HEAD")
    if revision != actual:
        raise ValueError(f"Expected exact HEAD {actual}, got {revision}")
    skill_files = [path for path in SKILL.rglob("*") if path.is_file() or path.is_symlink()]
    inputs = [ROOT / "evals" / name for name in ("cases.json", "triggers.json", "run.py", "report.py")]
    inputs += [ROOT / "tests" / "validate.py"]
    inputs += [path for path in (ROOT / "evals" / "fixtures").rglob("*")
               if path.is_file() or path.is_symlink()]
    scopes = [SKILL.relative_to(ROOT).as_posix(), "evals/fixtures",
              "evals/cases.json", "evals/triggers.json", "evals/run.py", "evals/report.py", "tests/validate.py"]
    object_format = git("rev-parse", "--show-object-format")
    if object_format not in ("sha1", "sha256"):
        raise ValueError(f"Unsupported Git object format: {object_format}")
    blobs = {}
    for entry in git("ls-tree", "-r", "-z", actual, "--", *scopes).split("\0"):
        if not entry:
            continue
        header, relative = entry.split("\t", 1)
        mode, kind, object_id = header.split(" ")
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError(f"Unsupported committed evaluation input: {relative}")
        blobs[relative] = object_id
    # Compare actual bytes to HEAD, even if Git status hides changes through
    # assume-unchanged, sparse checkout or ignore rules.
    skill_manifest = file_manifest(skill_files, blobs, object_format)
    eval_manifest = file_manifest(inputs, blobs, object_format)
    if set(skill_manifest) | set(eval_manifest) != set(blobs):
        raise ValueError("Evaluation inputs differ from the committed file set")
    if git("status", "--porcelain", "--untracked-files=all", "--", *scopes):
        raise ValueError("Evaluation inputs differ from the recorded revision")
    return {"revision": actual, "skill_sha256": digest(skill_manifest),
            "suite_sha256": digest(eval_manifest)}


def execute_adapter(command: list[str], directory: Path, payload: dict, timeout: int) -> str:
    # Only claim process-tree cleanup for a platform on which we own a process
    # group. On Windows use WSL rather than pretending taskkill can guarantee
    # the cleanup of children whose parent already exited.
    if os.name != "posix":
        raise RuntimeError("Agent evaluation requires a POSIX environment (use WSL on Windows)")
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, encoding="utf-8",
                          errors="strict", cwd=directory, start_new_session=True) as proc:
        try:
            stdout, stderr = proc.communicate(canonical_json(payload), timeout=timeout)
        finally:
            # The PID is also the new process group ID, including when the
            # adapter has exited but descendants still hold pipes.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=5)
        if proc.returncode != 0:
            # Do not put arbitrary stderr (possibly containing credentials) in JSONL.
            raise RuntimeError(f"Adapter exited {proc.returncode}")
        return stdout


def skill_copy_digest(directory: Path) -> str:
    """Hash a skill copy using the same logical paths as provenance()."""
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Expected an ordinary skill directory")
    prefix = SKILL.relative_to(ROOT)
    manifest = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError("Unexpected symlink in skill copy")
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError("Unexpected special file in skill copy")
        name = (prefix / path.relative_to(directory)).as_posix()
        manifest[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return digest(manifest)


def validate_read_paths(arm: str, reads) -> None:
    if not isinstance(reads, list) or (arm == "baseline" and reads):
        raise ValueError("Invalid skill read trace for this arm")
    for read in reads:
        if not isinstance(read, dict) or set(read) not in (
                {"path"}, {"path", "start_line", "end_line"}):
            raise ValueError("Expected a skill path with an optional inclusive line range")
        name = read["path"]
        if not isinstance(name, str) or not name or "\\" in name:
            raise ValueError("Invalid relative skill path")
        path = PurePosixPath(name)
        if (path.is_absolute() or path.as_posix() != name or ".." in path.parts
                or not (name == "SKILL.md"
                        or (path.parts[:1] == ("references",) and path.suffix == ".md"))
                or not (SKILL / path).is_file()):
            raise ValueError("Invalid relative skill path")
        if "start_line" in read:
            start, end = read["start_line"], read["end_line"]
            lines = (SKILL / path).read_text(encoding="utf-8").splitlines()
            if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
                raise ValueError("Invalid skill read line range")


def validate_usage(usage) -> None:
    if (not isinstance(usage, dict) or not usage or not usage.keys() <= USAGE_FIELDS
            or any(type(value) is not int or value < 0 for value in usage.values())):
        raise ValueError("Invalid model usage metrics")
    if ("input_tokens" in usage and "cached_input_tokens" in usage
            and usage["cached_input_tokens"] > usage["input_tokens"]):
        raise ValueError("Cached input exceeds total input")


def normalize_adapter_result(arm: str, result) -> dict:
    """Apply the same response contract when running or reading results."""
    if not isinstance(result, dict):
        raise ValueError("Adapter must return a JSON object")
    for key in ("answer", "model", "agent", "agent_version"):
        if not isinstance(result.get(key), str) or not result[key].strip():
            raise ValueError(f"Adapter response missing {key}")
    if not isinstance(result.get("settings"), dict):
        raise ValueError("Adapter response missing settings mapping")
    invoked = result.get("invoked")
    if invoked is not None and type(invoked) is not bool:
        raise ValueError("invoked must be true, false, or null")
    evidence = result.get("invocation_evidence")
    if (invoked is not None or evidence is not None) and (
            not isinstance(evidence, str) or not evidence.strip()):
        raise ValueError("A definite invocation decision requires trace evidence; "
                         "optional evidence must also be nonempty text")
    if (arm == "baseline" and invoked is True) or (arm == "skill" and invoked is False):
        raise ValueError(f"Invocation contradicts evaluation arm: {arm}")
    if "read_paths" in result:
        validate_read_paths(arm, result["read_paths"])
    if "usage" in result:
        validate_usage(result["usage"])
    result = {key: result[key] for key in (
        "answer", "model", "agent", "agent_version", "settings",
        "invocation_evidence", *CONTEXT_FIELDS) if key in result}
    result["invoked"] = invoked
    # JSON permits escaped lone surrogates; our UTF-8 output format does not.
    canonical_json(result).encode("utf-8")
    return result


def run_one(arm: str, prompt: str, command: list[str], timeout: int,
            *, expected_skill_sha256: str | None = None) -> dict:
    with tempfile.TemporaryDirectory(prefix="interface-eval-") as tmp:
        directory = Path(tmp)
        installed = None
        if arm != "baseline":
            expected = (expected_skill_sha256 if expected_skill_sha256 is not None
                        else skill_copy_digest(SKILL))
            installed = directory / SKILL.name
            shutil.copytree(SKILL, installed, symlinks=True)
            if skill_copy_digest(installed) != expected:
                raise ValueError("Installed skill differs from evaluation inputs")
        # No ID, expected trigger label, grading rubric, or neighboring fixtures.
        payload = {"arm": arm, "prompt": prompt,
                   "skill_path": str(installed) if installed is not None else None}
        raw = execute_adapter(command, directory, payload, timeout)
        if installed is not None and skill_copy_digest(installed) != expected:
            raise ValueError("Installed skill changed during the trial")
        return normalize_adapter_result(arm, parse_json(raw))


def safe_error(error: Exception, stage: str) -> str:
    """Never include adapter-controlled strings, command arguments or paths."""
    if isinstance(error, subprocess.TimeoutExpired):
        return f"{stage}: timeout"
    if isinstance(error, UnicodeError):
        return f"{stage}: invalid Unicode"
    if isinstance(error, ValueError):
        return f"{stage}: invalid data"
    if isinstance(error, subprocess.SubprocessError):
        return f"{stage}: subprocess failure"
    if isinstance(error, OSError):
        return f"{stage}: operating system failure"
    return f"{stage}: execution failure"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=("trigger", "baseline", "skill"), required=True)
    parser.add_argument("--output", type=Path, required=True, help="New JSONL result file")
    parser.add_argument("--revision", required=True, help="Exact checked-out skill commit")
    parser.add_argument("--case", action="append", help="Limit to selected case IDs")
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--adapter", nargs=argparse.REMAINDER, required=True,
                        help="Adapter executable and arguments; use absolute argument paths")
    args = parser.parse_args()
    if not args.adapter or args.repeat < 1 or args.timeout < 1 or not args.revision.strip():
        parser.error("adapter, positive repeat/timeout and revision are required")
    executable = shutil.which(args.adapter[0])
    if executable is None:
        parser.error("Adapter executable not found")
    command = [os.path.abspath(executable), *args.adapter[1:]]
    validate_evals()
    if os.name != "posix":
        parser.error("Use a POSIX environment (WSL on Windows) for agent evaluation")
    try:
        identity = provenance(args.revision)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        parser.error(f"Cannot verify evaluation inputs: {error}")
    selected = [(key, prompt) for key, prompt in tasks(args.arm)
                if not args.case or key in args.case]
    if not selected or (args.case and {key for key, _ in selected} != set(args.case)):
        parser.error("Unknown or empty case selection")
    plan = {"case_ids": [key for key, _ in selected], "repeat": args.repeat}
    failures = 0
    # Never overwrite prior measurements. Flush each completed task.
    with args.output.open("x", encoding="utf-8") as output:
        for key, prompt in selected:
            for trial in range(1, args.repeat + 1):
                row = {"id": key, "arm": args.arm, "trial": trial, **identity,
                       "prompt_sha256": digest(prompt), "plan": plan}
                stage = "input verification"
                try:
                    # Detect edits between trials; do not attribute a changed skill to HEAD.
                    if provenance(args.revision) != identity:
                        raise ValueError("Evaluation inputs changed during the run")
                    stage = "adapter"
                    result = run_one(args.arm, prompt, command, args.timeout,
                                     expected_skill_sha256=identity["skill_sha256"])
                    stage = "input verification"
                    if provenance(args.revision) != identity:
                        raise ValueError("Evaluation inputs changed during the trial")
                    row.update(status="completed", result=result)
                except (OSError, subprocess.SubprocessError, ValueError, RuntimeError) as error:
                    failures += 1
                    # Keep adapter-controlled contents and command arguments out of errors.
                    row.update(status="error", error=safe_error(error, stage))
                output.write(canonical_json(row) + "\n")
                output.flush()
                print(f"{key} trial {trial}: {row['status']}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
