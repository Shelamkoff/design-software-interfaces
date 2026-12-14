"""Compare evaluation results without confusing execution with model quality."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from run import CONTEXT_FIELDS, ROOT, canonical_json, digest, normalize_adapter_result, provenance, tasks
from validate import parse_json, read_json, require


def key(row):
    return row["id"], row["trial"]


def model_config(result):
    return {name: result[name] for name in ("model", "agent", "agent_version", "settings")}


def context_observations(row):
    result = row.get("result", {}) if row else {}
    return {field: result[field] for field in CONTEXT_FIELDS if field in result}


def expected_keys(plan: dict) -> set:
    return {(case_id, trial) for case_id in plan["case_ids"]
            for trial in range(1, plan["repeat"] + 1)}


def validate_plan(plan, prompts) -> dict:
    require(isinstance(plan, dict) and set(plan) == {"case_ids", "repeat"},
            "Missing or invalid experiment plan; rerun legacy results")
    case_ids = plan["case_ids"]
    require(isinstance(case_ids, list) and bool(case_ids)
            and all(isinstance(i, str) and i in prompts for i in case_ids)
            and len(case_ids) == len(set(case_ids)), "Invalid planned cases")
    require(type(plan["repeat"]) is int and plan["repeat"] > 0,
            "Invalid planned repetition count")
    return plan


def load_rows(path: Path, arm: str) -> tuple[dict, dict]:
    # JSON Lines is delimited by LF (or CRLF), not every Unicode character
    # that str.splitlines() treats as a line break. Answers may contain U+2028,
    # U+2029 or U+0085 as literal JSON string content.
    with path.open(encoding="utf-8") as source:
        lines = [parse_json(line) for line in source if line.strip()]
    require(bool(lines) and all(isinstance(row, dict) for row in lines), "Empty or invalid results")
    identity = provenance(lines[0]["revision"])
    prompts = dict(tasks(arm))
    plan = validate_plan(lines[0].get("plan"), prompts)
    planned_cases = set(plan["case_ids"])
    rows = {}
    for row in lines:
        # Reject escaped lone surrogates in imported result files as well.
        canonical_json(row).encode("utf-8")
        require(row.get("arm") == arm, "Unexpected result arm")
        require(all(row.get(k) == v for k, v in identity.items()), "Mismatched evaluation inputs")
        require(validate_plan(row.get("plan"), prompts) == plan, "Mismatched experiment plan")
        require(isinstance(row.get("id"), str) and row["id"] in planned_cases
                and type(row.get("trial")) is int and 1 <= row["trial"] <= plan["repeat"],
                "Invalid or unplanned trial identity")
        require(row.get("prompt_sha256") == digest(prompts[row["id"]]), "Mismatched prompt")
        require(key(row) not in rows, "Duplicate trial")
        require(row.get("status") in ("completed", "error"), "Invalid trial status")
        if row["status"] == "completed":
            require("error" not in row, "Completed trial also has an error")
            row["result"] = normalize_adapter_result(arm, row.get("result"))
        else:
            require("result" not in row and isinstance(row.get("error"), str)
                    and bool(row["error"].strip()), "Invalid failed trial")
        rows[key(row)] = row
    return rows, plan


def trigger_report(rows: dict, expected: dict, plan: dict) -> dict:
    grouped = {}
    context_trials = []
    for trial_key in sorted(rows):
        row = rows[trial_key]
        if row["status"] != "completed":
            config = "transport_errors"
            category = "error"
        else:
            result = row["result"]
            config = canonical_json(model_config(result))
            invoked = result.get("invoked")
            label = expected[row["id"]]
            category = ("unknown_positive" if label else "unknown_negative") if invoked is None else (
                "true_positive" if label and invoked else "false_negative" if label else
                "false_positive" if invoked else "true_negative")
            observed = context_observations(row)
            if observed:
                context_trials.append({"id": row["id"], "trial": row["trial"],
                                       "model_config": model_config(result), **observed})
        grouped.setdefault(config, Counter())[category] += 1
    planned = expected_keys(plan)
    require(set(rows) <= planned, "Unplanned trigger trial")
    missing = sorted(planned - set(rows))
    report = {"expected_trials": len(planned), "received_trials": len(rows),
              "missing_trials": [{"id": case_id, "trial": trial} for case_id, trial in missing],
              "counts_by_config": {config: dict(counts) for config, counts in grouped.items()}}
    if context_trials:
        report["context_trials"] = context_trials
    return report


def read_grades(path: Path | None) -> dict:
    if path is None:
        return {}
    entries = read_json(path)
    require(isinstance(entries, list), "Grades must be a JSON array")
    grades = {}
    for entry in entries:
        require(isinstance(entry, dict), "Invalid grade")
        require(isinstance(entry.get("id"), str) and bool(entry["id"].strip())
                and type(entry.get("trial")) is int and entry["trial"] > 0
                and entry.get("arm") in ("baseline", "skill"), "Invalid grade identity")
        identifier = (entry["id"], entry["trial"], entry["arm"])
        require(identifier not in grades, "Duplicate grade identity")
        grades[identifier] = entry
    return grades


def grading_context_digest(row, rubric) -> str:
    """Bind ordered criteria to the actual prompt, including fixture contents."""
    return digest({"prompt_sha256": row["prompt_sha256"],
                   "must": rubric["must"], "avoid": rubric["avoid"]})


def grade_row(row, grade, rubric):
    if grade is None:
        return "ungraded"
    require(grade.get("answer_sha256") == digest(row["result"]["answer"]), "Grade answer mismatch")
    require(grade.get("rubric_sha256") == grading_context_digest(row, rubric),
            "Grade rubric or prompt mismatch")
    for field in ("must", "avoid"):
        verdicts = grade.get(field)
        require(isinstance(verdicts, list) and len(verdicts) == len(rubric[field])
                and all(v is None or type(v) is bool for v in verdicts),
                f"Invalid {field} verdicts for {row['id']}")
    if False in grade["must"] or True in grade["avoid"]:
        return "fail"
    if None in grade["must"] or None in grade["avoid"]:
        return "unknown"
    return "pass"


def compare(baseline: dict, skill: dict, rubrics: dict, grades: dict, plan: dict) -> dict:
    counts = Counter()
    details = []
    used = set()
    configs = {canonical_json(model_config(row["result"]))
               for rows in (baseline, skill) for row in rows.values()
               if row["status"] == "completed"}
    require(len(configs) <= 1, "Model or settings differ across the experiment")
    planned = expected_keys(plan)
    require(set(baseline) | set(skill) <= planned, "Unplanned behavioral trial")
    for k in sorted(planned):
        before, after = baseline.get(k), skill.get(k)
        item = {"id": k[0], "trial": k[1]}
        context = {}
        for arm, row in (("baseline", before), ("skill", after)):
            observed = context_observations(row)
            if observed:
                context[arm] = observed
        if context:
            item["context"] = context
        failed_arms = [name for name, row in (("baseline", before), ("skill", after))
                       if row is not None and row["status"] == "error"]
        if failed_arms:
            item["error_arms"] = failed_arms
        if before is None and after is None:
            item["status"] = "missing_both"
        elif before is None or after is None:
            item["status"] = "unpaired"
            item["missing_arm"] = "baseline" if before is None else "skill"
        elif before["status"] != "completed" or after["status"] != "completed":
            item["status"] = "transport_error"
        else:
            require(all(before[field] == after[field] for field in
                        ("revision", "skill_sha256", "suite_sha256", "prompt_sha256")),
                    f"Inputs differ for {k}")
            require(model_config(before["result"]) == model_config(after["result"]),
                    f"Model or settings differ for {k}")
            if before["result"].get("invoked") is not False or after["result"].get("invoked") is not True:
                item["status"] = "unverified_invocation"
            else:
                rubric = rubrics[k[0]]
                item["rubric_sha256"] = grading_context_digest(before, rubric)
                scores = []
                for row in (before, after):
                    grade_key = (*k, row["arm"])
                    grade = grades.get(grade_key)
                    if grade is not None:
                        used.add(grade_key)
                    scores.append(grade_row(row, grade, rubric))
                    item[row["arm"] + "_answer_sha256"] = digest(row["result"]["answer"])
                item["baseline_grade"], item["skill_grade"] = scores
                if scores == ["pass", "fail"]:
                    item["status"] = "regression"
                elif scores == ["fail", "pass"]:
                    item["status"] = "improvement"
                elif all(score in ("pass", "fail") for score in scores):
                    item["status"] = "both_" + scores[0]
                else:
                    item["status"] = "not_fully_graded"
        counts[item["status"]] += 1
        details.append(item)
    require(used == set(grades), "Grades do not refer to comparable completed trials")
    return {"model_config": parse_json(next(iter(configs))) if configs else None,
            "expected_pairs": len(planned), "baseline_received": len(baseline),
            "skill_received": len(skill), "counts": dict(counts), "trials": details}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trigger", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--skill", type=Path)
    parser.add_argument("--grades", type=Path)
    args = parser.parse_args()
    if args.trigger and not (args.baseline or args.skill or args.grades):
        labels = {c["id"]: c["should_trigger"] for c in read_json(ROOT / "evals" / "triggers.json")}
        rows, plan = load_rows(args.trigger, "trigger")
        report = trigger_report(rows, labels, plan)
    elif args.baseline and args.skill and not args.trigger:
        rubrics = {c["id"]: c for c in read_json(ROOT / "evals" / "cases.json")}
        baseline, baseline_plan = load_rows(args.baseline, "baseline")
        skill, skill_plan = load_rows(args.skill, "skill")
        require(baseline_plan == skill_plan, "Experiment plans differ between arms")
        report = compare(baseline, skill, rubrics, read_grades(args.grades), baseline_plan)
    else:
        parser.error("Provide --trigger, or --baseline and --skill (optionally --grades)")
    print(canonical_json(report))


if __name__ == "__main__":
    main()
