"""Run isolated model evaluation tasks through an external agent adapter."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from validate import SKILL, read_json, resolve_fixture, validate_evals, unique_json_object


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


def run_one(arm: str, prompt: str, command: list[str], timeout: int) -> dict:
    with tempfile.TemporaryDirectory(prefix="interface-eval-") as tmp:
        directory = Path(tmp)
        installed = None
        if arm != "baseline":
            installed = directory / SKILL.name
            shutil.copytree(SKILL, installed)
        # No ID, expected trigger label, grading rubric, or neighboring fixtures.
        payload = {"arm": arm, "prompt": prompt,
                   "skill_path": str(installed) if installed is not None else None}
        completed = subprocess.run(command, input=json.dumps(payload, ensure_ascii=False),
                                   text=True, capture_output=True, cwd=directory,
                                   timeout=timeout, check=False)
        if completed.returncode != 0:
            raise RuntimeError(f"Adapter exited {completed.returncode}: {completed.stderr}")
        result = json.loads(completed.stdout, object_pairs_hook=unique_json_object)
        if not isinstance(result, dict):
            raise ValueError("Adapter must return a JSON object")
        for key in ("answer", "model"):
            if not isinstance(result.get(key), str) or not result[key].strip():
                raise ValueError(f"Adapter response missing {key}")
        invoked = result.get("invoked")
        if invoked is not None and not isinstance(invoked, bool):
            raise ValueError("invoked must be true, false, or null")
        evidence = result.get("invocation_evidence")
        if invoked is not None and (not isinstance(evidence, str) or not evidence.strip()):
            raise ValueError("A definite invocation decision requires trace evidence")
        result["invoked"] = invoked
        return result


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
    command = [str(Path(executable).resolve()), *args.adapter[1:]]
    validate_evals()
    selected = [(key, prompt) for key, prompt in tasks(args.arm)
                if not args.case or key in args.case]
    if not selected or (args.case and {key for key, _ in selected} != set(args.case)):
        parser.error("Unknown or empty case selection")
    failures = 0
    # Never overwrite prior measurements. Flush each completed task.
    with args.output.open("x", encoding="utf-8") as output:
        for key, prompt in selected:
            for trial in range(1, args.repeat + 1):
                row = {"id": key, "arm": args.arm, "trial": trial, "revision": args.revision}
                try:
                    row.update(status="completed", result=run_one(args.arm, prompt, command,
                                                                  args.timeout))
                except (OSError, subprocess.TimeoutExpired, ValueError, RuntimeError) as error:
                    failures += 1
                    row.update(status="error", error=str(error))
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
                output.flush()
                print(f"{key} trial {trial}: {row['status']}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
