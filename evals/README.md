# Evaluation protocol

Use the [trigger prompts](triggers.json) to check when the skill is selected
and the [behavioral cases](cases.json) to grade its answers. Run the two
suites separately. Keep prompts and grading criteria outside the installed skill.

## Comparing revisions

Use the same tasks, criteria, settings and fresh sessions for both revisions.
Keep `tests/examples` out of the model's context. Include both general design
and explicitly requested platform syntax. Check for unsupported runtime
claims as well as regressions on previously covered languages.

Report fixed excerpts separately from autonomous reading. For fixed excerpts
record the exact heading and text size in each revision. For autonomous runs
record actual reads. Compare input, cached input and output separately.
A smaller installation alone cannot establish lower model usage.

## Trigger evaluation

Use triggers.json in fresh sessions with implicit invocation enabled. Make the
skill discoverable but do not explicitly invoke it. Give the model only query,
not the expected label. Observe whether the skill was actually selected/loaded
in the available trace, not whether the answer sounds similar. If the harness
does not expose invocation, record unknown rather than infer a pass.
Run across target agents and versions; report each model, settings, commit,
number of repetitions, true positives/negatives, false positives/negatives,
and unknowns. Keep positive and negative cases separate.

Record whether the skill was present in the catalog before the prompt. A
successful read of the entry or an explicit load event is observable evidence.
If only file reads are visible, report a separate file-open rate. No read can
also mean the client supplied the text directly. Keep project guidance naming
the skill and explicit invocations in separate runs from implicit selection.

For a clean discovery run, install one copy of the skill in an empty project.
Leave out project instructions that could select the skill explicitly.
Keep the other installed skills and the host's default discovery settings
constant. Record whether the catalog exposes descriptions or just names
and paths. In Codex CLI, check `codex features list` for
`omit_skill_descriptions` when available. Run each original query unchanged.
After a pilot, start fresh sessions for the entire suite, including pilot
cases. Report the other cases separately to expose tuning effects.

## Behavioral evaluation

For each cases.json entry, run prompt in fresh sessions with and without this
skill using the same model/settings. Explicit invocation is allowed here to
isolate instruction quality from discovery. Supply no expected criteria to the
answering agent. For code cases, provide the fixture content alongside the prompt,
without rubric, file ID, or access to neighboring cases. Pairs share a task but
have distinct implementations/contracts; fresh isolated sessions are essential.
The Kotlin 1.9 fixtures intentionally scope generated copy behavior to that version. Record outputs, exact skill revision, model/version, settings,
and tool access; use the same context in both arms. Use repeated trials where
practical. A reviewer (human or independent grader with the same rubric) checks
each must and avoid item; mark each yes/no/unknown with supporting evidence.
A case passes only when every must is satisfied and no avoid is present.
Unknown is not a pass. Judge semantics, not literal wording. Do not claim a
test was executed merely because a model says so.

Record per-case verdicts, regressions, and differences between baseline and
skill. Prioritize false-positive refactoring, contract violations, and fabricated
verification evidence. Report uncertainty and do not infer broad superiority
from a small sample. These fixtures use no private projects; many are explicitly
valid controls rather than bugs.

No live model calls are required for static validation. Running the model evals
requires an external agent runner and credentials or manual sessions.

### Focused-answer calibration

The five `focus-*` cases exercise common narrow design questions and specify a
short response. Use them for a quick paired smoke evaluation before a larger
run. Grade the contract decision and the requested response depth separately
using their must/avoid criteria; an answer that is short but wrong, or correct
but ignores the explicit request for brevity, does not pass. These public cases
are calibration inputs, not proof of real-agent effectiveness. A separate
evaluation on real project tasks and fresh agents is still needed.

### Workflow calibration

The `workflow-*` cases check whether the answer connects the caller's task
and known facts to promises, ownership, and verification. Include a narrow
answer and a design with missing facts. Judge the decisions using the
case-specific rubrics. A walkthrough by the skill author checks the written
procedure. Run both arms to evaluate its effect on a model's answers.

For routing calibration, inspect the first relevant read, any extra reads, and
the answer together. Try a component update (T76), public failure (T89),
equality and ordering (T93), and paired controls (T92 and T94). An answer
covered by `SKILL.md` can finish without reference reads. Compare observed
choices with the [reference map](../skills/software-design-and-api-contract-review/SKILL.md#references-by-decision).

For network contracts, pair T109–T120 with the `rest-*`, `events-redelivery`,
`graphql-nullability` and `grpc-expired` cases. The `review-*` cases separate a
reproducible defect from a missing decision and a conforming control. Check
severity against the described consequence independently of evidence.
`effects-primary-outcome`, `parser-*`, `preview-retry` and `snapshot-expired`
exercise recovery and terminal behavior.

Separate a heading search from reading the section itself. Count repeated
reads and check if each additional section affects the decision. For paired
cost measurements, compare first-request input, peak input for a single call,
total input, its cached portion and output separately. When cached input is a
subset of total input, subtract it once to get uncached input. Report source
text estimates from `tests/check_context.py` separately from these counters.

## Transfer and held-out evaluation

The `transfer-*` cases combine multiple contract boundaries and include
legitimate-use controls. Run them separately as well as
with the full suite. They are public regression cases, not an unseen benchmark.
Use the same explicit --case list in both arms when measuring a subset.

For a genuine holdout, an independent evaluator should author additional
unseen cases and rubrics outside the installed skill and keep them inaccessible
to both answering agents and skill authors during tuning. A maintainer can
commit them on a separate, access-controlled evaluation checkout and run the
same versioned runner against that revision, retaining the unchanged skill
file hash and recording the suite hash separately. Do not merge holdout
answers or rubrics into the skill or optimize against them before grading.
Report public regressions and independent holdout results separately.

## Automated adapter protocol

Run from the repository root after installing requirements-dev.txt. Supply
your own agent adapter as an executable command; no account or CLI is assumed.
The runner requires POSIX process groups; use WSL on Windows. A timeout kills
the owned local process group, including ordinary descendants. Processes that
create another session and remote API requests cannot be cancelled this way;
the adapter must implement any provider-side cancellation.
For example, on a POSIX shell (replace the adapter path with a real one):

```sh
python evals/run.py --arm trigger --revision "$(git rev-parse HEAD)" \
  --output triggers-run.jsonl --adapter python /absolute/path/to/adapter.py
python evals/run.py --arm baseline --revision "$(git rev-parse HEAD)" \
  --output baseline-run.jsonl --adapter python /absolute/path/to/adapter.py
python evals/run.py --arm skill --revision "$(git rev-parse HEAD)" \
  --output skill-run.jsonl --adapter python /absolute/path/to/adapter.py
```

Use the same model/settings in all arms; keep the checked-out tree unchanged.
The revision must be the exact Git HEAD and evaluation inputs must be tracked
and clean. The runner verifies exact file bytes against the HEAD tree and
hashes the actual skill files and suite inputs, including rubrics and fixtures,
before and after every trial. Use an unfiltered checkout with original LF line
endings; working-tree transformations are deliberately not accepted.
Each adapter call receives JSON on stdin containing arm, prompt, and skill_path
(null for baseline). It runs in a fresh temporary working directory containing
only a copy of the installed skill when applicable. The runner verifies that
copy against the recorded skill hash before and after execution; the adapter
must leave it unchanged (copy it elsewhere if installation requires moving
files). This detects persistent changes, not transient modification/restoration
or use of other installations. It must create a fresh
agent session, exclude all other copies of this skill and unrelated context,
make the copied skill discoverable for trigger, explicitly activate it for
skill, and leave it absent for baseline. A working directory alone is not an
OS sandbox; the adapter is responsible for restricting agent access to rubric
files, other cases, personal settings, and external modifying actions.
The adapter writes one JSON object on stdout: answer (nonempty string),
model (exact model/version), agent and agent_version (nonempty strings),
settings (JSON object containing effective generation, tool and session settings),
invoked (boolean or null), and invocation_evidence (nonempty trace evidence
when invoked is a boolean; optional evidence for unknown invocation must
also be nonempty text if supplied). Do not put credentials or private trace content
in the response. A contradictory invocation in a baseline or explicit-skill
arm is a protocol failure. Use null when actual invocation is not observable.
Exit nonzero on transport failure. Only the answering agent's prompt should
contain the task text; never include expected labels or rubric.

The adapter can also include these fields when its trace exposes them.

- `read_paths` is an ordered array of observed skill document reads. Each
  item has a skill-relative `path` such as `SKILL.md` or
  `references/component-contracts.md`. Include `start_line` and `end_line`
  together for a known one-based inclusive range of lines actually read.
  If the tool exposes only a requested limit, record the path alone.
  Ranges past the last line are invalid. Keep repeated reads. Use an
  empty array when the trace shows zero reads and omit the field for unknown
  reads. The baseline arm has no installed copy.
- `usage` can contain `input_tokens`, `cached_input_tokens`, `output_tokens`,
  and `model_requests`. Record available provider totals across the trial as
  nonnegative integers. Cached input is part of total input. Omit unknown
  counts and omit the object when all counts are unknown. Keep measurements
  outside `settings`, which is used to establish comparable runs.

The runner saves one JSONL row per trial, including the revision, case ID, arm,
trial, skill_sha256, suite_sha256, prompt_sha256, the complete planned case IDs
and repeat count, status and adapter response or a sanitized error category.
Nonfinite numbers, duplicate JSON keys and invalid UTF-8/Unicode are rejected.
Only documented adapter fields are retained; credentials must never be placed
in those fields. It refuses to overwrite results.
Use --case ID to run a subset and --repeat N for repeated trials. The runner
does not grade behavioral outputs automatically. Compare the saved baseline and
skill answers with the must/avoid rubric, and compute trigger accuracy from
observable invocation traces; keep failures and unknowns separate. The
transport unit tests use a fake adapter and do not count as model evaluations.

## Comparing results

Check out the exact clean revision used for the experiment. Run
`python evals/report.py --trigger triggers-run.jsonl` to count observed
trigger outcomes, unknowns, and transport errors per model/settings.
Run `python evals/report.py --baseline baseline-run.jsonl --skill skill-run.jsonl`
to match trials by case and trial number and verify identical inputs and
settings and identical experiment plans. Unknown invocation, missing one or
both arms, and errors are reported separately against the planned trials,
even when neither arm contains a particular result. Trigger reports likewise
list missing trials independently of model-specific counts. A wholly empty
file is invalid. If one side is missing and the other failed, the trial is
`unpaired` and `error_arms` identifies the failed side. Use the same --case selection
and --repeat in both arms. Each JSONL result requires a complete experiment plan.
No grade is inferred from a completed answer.

When present, the trigger report includes per-trial `context_trials` and the
behavioral report includes per-arm `context` on each trial. Compare these
observations only within matching model, agent, settings, and prompt. The
reports distinguish missing telemetry from observed zero reads.

For manual/independent grading add `--grades grades.json`. The JSON array
contains one object per graded answer, with id, trial, arm, answer_sha256
and rubric_sha256 (both from the initial comparison report), must and avoid
arrays in rubric order. The rubric hash binds the ordered criteria to the
actual prompt including fixture contents, so a change to the prompt or criteria requires a fresh grade.
For must, true means satisfied; for avoid, true means prohibited behavior
was present. Use false for the opposite and null for unknown. A definite
failure takes precedence over uncertainty. The report counts improvements,
regressions and other outcomes only for comparable, fully graded pairs.
Keep the actual evidence and grader notes alongside these verdicts.
