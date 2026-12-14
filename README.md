# Software Design and API Contract Review

A language-independent [Agent Skill](https://agentskills.io/) for designing and reviewing software APIs. It helps you decide what callers can rely on, who owns each guarantee, and how to test the behavior that matters.

[Download v1.1.0](https://github.com/Shelamkoff/software-design-and-api-contract-review/releases/download/v1.1.0/software-design-and-api-contract-review-1.1.0.zip) · [Installation](#installation) · [Example review](#example-review) · [Guides](#guides) · [Development](#development)

## Installation

To install the skill for Codex in the current project, run the [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) with Node.js and npm.

```sh
npx skills add Shelamkoff/software-design-and-api-contract-review@v1.1.0 --skill software-design-and-api-contract-review -a codex -y
```

Add `-g` for a user-wide installation. To choose another agent interactively, omit `-a codex -y`.

For manual installation, extract the skill ZIP from [GitHub Releases](https://github.com/Shelamkoff/software-design-and-api-contract-review/releases). Place the entire `software-design-and-api-contract-review` folder in one of these locations.

| Agent | Project | User |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills) | `.agents/skills/` | `~/.agents/skills/` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` |

Start a fresh session if the skill has yet to appear. The portable instructions live in [SKILL.md](skills/software-design-and-api-contract-review/SKILL.md) and its references. The bundled `agents/openai.yaml` and icon are optional Codex metadata. Claude Code uses the same skill without requiring them. The skill has no runtime dependencies.

## Example review

Ask a question directly or invoke the skill by name in Codex. You can start with a design question or include code and a proposed change.

```text
$software-design-and-api-contract-review
Our export stops when a page is empty. The service can return
an empty page with a continuation token. Is the client correct?
```

**The client can silently omit products.** If the service uses `End` to signal completion, keep following the token even when the page contains no items. Keep the query and sort order fixed. A regression test can use these two responses.

```text
list(query, First(20))    -> Page([], t1)
list(query, Continue(t1)) -> Page([a, b], End)
expect exported IDs       -> [a, b]
```

If the export must include each original item once while prices change, also define who holds the snapshot, how to order ties and what happens when a token expires. See [Pagination](skills/software-design-and-api-contract-review/references/api-surface-design.md#pagination).

The [worked review](skills/software-design-and-api-contract-review/references/review.md#review-a-change) follows the export code through two defects, a missing guarantee, a conditional risk and a dismissed finding.

## What to ask

| Question | What the review should establish |
| --- | --- |
| Can two PATCH requests overwrite each other despite If-Match? | The version guard, the atomic write and a test with two distinct edits |
| Two clients reserve the last unit concurrently. Who wins? | The owner of the atomic decision, valid outcomes and a controlled race test |
| Can a reader reuse its buffer after returning a snapshot? | Which bytes remain reachable and how to detect changes after reuse |
| One subscriber cancels a shared operation. What continues? | Which result each subscriber receives and who releases each subscription |
| Can a defaulted parameter break existing clients? | Effects on callers, providers and compiled consumers |
| May a component emit a ready event after disposal? | The event boundary, late completions and cleanup obligations |

For a new design, ask for representative calls, assumptions, outcomes and acceptance cases. For a review, expect the affected caller, the guarantee at risk, an observable failure path and a focused repair.

Examples use pseudocode. Ask for concrete syntax when you need declarations or implementation code. For platform-dependent behavior, the skill calls for checking versions, flags, official rules and a minimal client, and identifying any claims that remain unverified.

## Guides

The [entry point](skills/software-design-and-api-contract-review/SKILL.md#references-by-decision) directs the agent to the relevant section for each open question.

| Topic | References |
| --- | --- |
| Design and verification | [Contract design](skills/software-design-and-api-contract-review/references/contract-design.md) · [Architecture](skills/software-design-and-api-contract-review/references/contract-architecture.md) · [Verification](skills/software-design-and-api-contract-review/references/contract-verification.md) |
| Network APIs | [REST and OpenAPI](skills/software-design-and-api-contract-review/references/http-apis.md#review-an-endpoint) · [Conditional writes](skills/software-design-and-api-contract-review/references/http-apis.md#conditional-writes) · [Rate limits](skills/software-design-and-api-contract-review/references/http-apis.md#rate-limits) · [Webhooks](skills/software-design-and-api-contract-review/references/http-apis.md#webhooks) · [GraphQL](skills/software-design-and-api-contract-review/references/http-apis.md#graphql) · [gRPC](skills/software-design-and-api-contract-review/references/http-apis.md#grpc) |
| Public API | [Operations and CLI output](skills/software-design-and-api-contract-review/references/api-surface-design.md) · [Signatures](skills/software-design-and-api-contract-review/references/signatures.md) · [Components](skills/software-design-and-api-contract-review/references/component-contracts.md) |
| Types and boundaries | [Abstractions](skills/software-design-and-api-contract-review/references/abstraction-decisions.md) · [Generics](skills/software-design-and-api-contract-review/references/generic-contracts.md) · [Extension points](skills/software-design-and-api-contract-review/references/extensibility.md) · [Encapsulation](skills/software-design-and-api-contract-review/references/encapsulation-solid.md) |
| State and effects | [Ownership and aliases](skills/software-design-and-api-contract-review/references/state-leak-audit.md) · [Async behavior](skills/software-design-and-api-contract-review/references/async-contracts.md) · [Failures](skills/software-design-and-api-contract-review/references/failure-contracts.md) |
| Compatibility | [Substitution and evolution](skills/software-design-and-api-contract-review/references/contracts-compatibility.md) · [Related APIs](skills/software-design-and-api-contract-review/references/api-family-review.md) |
| Further reading | [Worked example of a bounded parser](skills/software-design-and-api-contract-review/references/worked-example.md) · [Primary sources](skills/software-design-and-api-contract-review/references/sources.md) |

## Development

Run the following checks from the repository root with Python 3.10 or later.

```sh
python -m pip install -r requirements-dev.txt
python tests/validate.py
python -m unittest discover -s tests
python tests/check_context.py
```

The validator checks metadata, references, citations, pseudocode and installation boundaries. The context check counts `o200k_base` tokens in the entry point, each first section, selected multi-section tasks and whole files. It downloads the encoding on first use. These are source estimates. Actual model usage depends on the client and the sections it loads.

[Executable examples](tests/examples/README.md) and [model evaluations](evals/README.md) are kept outside the installable skill. For the full set of program checks, use PHP 8.5, Node.js 22, TypeScript 5.8, Kotlin/JVM 1.9 and Java 17. See the [CI workflow](.github/workflows/validate.yml) for the compatibility matrix.

```sh
python tests/check_examples.py
python tests/check_fixtures.py
```

To build the installable ZIP from a clean Git checkout, choose a new output file. The packager verifies the archive against the selected commit and prints its SHA-256 digest.

```sh
python tests/package_skill.py --revision "$(git rev-parse HEAD)" --output software-design-and-api-contract-review-1.1.0.zip
```

## License

[MIT](LICENSE).
