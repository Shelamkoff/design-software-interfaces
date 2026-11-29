# Evaluation protocol

The cases and trigger labels are maintained outside the installable skill.
They are test inputs and grading criteria, not evidence of a completed model run.

## Trigger evaluation

Use triggers.json in fresh sessions with implicit invocation enabled. Make the
skill discoverable but do not explicitly invoke it. Give the model only query,
not the expected label. Observe whether the skill was actually selected/loaded
in the available trace, not whether the answer sounds similar. If the harness
does not expose invocation, record unknown rather than infer a pass.
Run across target agents and versions; report each model, settings, commit,
number of repetitions, true positives/negatives, false positives/negatives,
and unknowns. Keep positive and negative cases separate.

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
