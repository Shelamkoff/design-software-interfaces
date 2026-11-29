# Design Software Interfaces

A language-neutral [Agent Skill](https://agentskills.io/) for designing, reviewing, and refactoring software interfaces and behavioral contracts, with specific guidance for PHP, TypeScript/JavaScript, and Kotlin.

The skill helps coding agents decide what to expose or hide, choose useful abstractions, protect invariants and ownership, trace state leaks, review method signatures, and evaluate compatibility without introducing unnecessary interfaces or refactoring solely to meet numerical thresholds.

The installed skill declares its version in the `metadata.version` field of
[SKILL.md](skills/design-software-interfaces/SKILL.md). See [CHANGELOG.md](CHANGELOG.md)
for version history.

## Installation

Use the [Skills CLI](https://github.com/vercel-labs/skills). It requires Node.js/npm and access to GitHub. No separate npm package or custom installer is needed.

The repository, skill directory, and skill identifier all use `design-software-interfaces`. Installation takes the repository as its source; update and removal commands take the skill identifier.

```sh
npx skills add Shelamkoff/design-software-interfaces
```

Install for Codex in the current project:

```sh
npx skills add Shelamkoff/design-software-interfaces --skill design-software-interfaces -a codex -y
```

Install for Codex across all projects:

```sh
npx skills add Shelamkoff/design-software-interfaces --skill design-software-interfaces -g -a codex -y
```

For another supported agent, replace `codex` with its identifier (for example, `claude-code` or `cursor`). Omit `-a` and `-y` to select agents interactively. See the [CLI reference](https://github.com/vercel-labs/skills/blob/main/docs/commands.md) for additional options.

List available skills without installing:

```sh
npx skills add Shelamkoff/design-software-interfaces --list
```

## Migrating an existing installation

The repository has been renamed to `Shelamkoff/design-software-interfaces`.
The skill identifier has not changed.

If you installed the skill from the former repository URL, reinstall from the
new canonical source to refresh the recorded source in the Skills CLI lock file.
Back up any local modifications before reinstalling. Use the same scope and
agent selection as your original installation:

```sh
# Project installation (select your agents)
npx skills add Shelamkoff/design-software-interfaces --skill design-software-interfaces

# Global installation (select your agents)
npx skills add Shelamkoff/design-software-interfaces --skill design-software-interfaces -g
```

Use `npx skills list` or `npx skills list -g` to inspect the corresponding
installation. If the old source is still recorded, remove the skill in that
scope and install it again using the new URL. No invocation or skill-directory
rename is needed.

## Manual installation

Clone the repository or download the source archive from GitHub:

```sh
git clone https://github.com/Shelamkoff/design-software-interfaces.git
```

Copy the entire `skills/design-software-interfaces/` directory, including its references, assets, agent metadata, and license, into your agent's skills directory. For Codex and Claude Code:

| Agent | Project scope | User scope |
| --- | --- | --- |
| Codex | `.agents/skills/` | `~/.agents/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |

On Windows, `~` refers to the user home directory (for example, `$HOME` in PowerShell). Start a new agent session after copying if the agent does not discover the skill automatically.

## Usage

Invoke the skill explicitly or ask for a relevant design or audit task. Example prompts:

- Use `$design-software-interfaces` to review this library's public API. Identify unnecessary abstractions, encapsulation violations, and compatibility risks.
- Audit this component for mutable aliases, state leaks, and incorrect request/tenant lifetimes. Reproduce confirmed violations and reject false positives.
- Design a minimal sufficient contract for this service. Explain whether an interface, concrete class, function, or orchestrator is appropriate.
- Review the method signatures, constructor dependencies, parameter objects, and backward compatibility of this change.
- Design a sufficient API for this new library; map ordinary and failure scenarios, then justify every public capability and any extension points.
- Compare these related packages for semantic duplication, contract consistency, performance constraints, and safe migration.

The skill concerns software contracts (including UI component props, events,
exposed methods and lifecycle), not visual-only UI/UX design. It does not prescribe a universal maximum number of methods, arguments, or dependencies.

## Updates and removal

For an installation managed by the Skills CLI:

```sh
# List installed skills in the current project or globally
npx skills list
npx skills list -g

# Check installed skills for updates
npx skills check

# Update this skill in the current project
npx skills update design-software-interfaces -p

# Update the globally installed skill
npx skills update design-software-interfaces -g

# Remove the skill from the current project
npx skills remove design-software-interfaces

# Remove the global installation
npx skills remove design-software-interfaces -g
```

For a manual installation, replace or remove the installed skill directory yourself. Review local changes before replacing an existing copy.

## Skill contents

The entry point is [SKILL.md](skills/design-software-interfaces/SKILL.md). Additional guidance is loaded as needed:

| Reference | Scope |
| --- | --- |
| [Abstraction decisions](skills/design-software-interfaces/references/abstraction-decisions.md) | Functions, classes, interfaces, abstract bases, and orchestration |
| [Encapsulation and SOLID](skills/design-software-interfaces/references/encapsulation-solid.md) | Visibility, invariants, sufficient APIs, inheritance, and dependency boundaries |
| [State-leak audit](skills/design-software-interfaces/references/state-leak-audit.md) | Ownership and authority tracing, lifecycle probes, evidence, repairs, and false-positive controls |
| [Signatures](skills/design-software-interfaces/references/signatures.md) | Naming, parameter objects, options, configuration, DI, and builders |
| [Generic contracts](skills/design-software-interfaces/references/generic-contracts.md) | Type relationships, variance, and typed extension boundaries |
| [Async contracts](skills/design-software-interfaces/references/async-contracts.md) | Cancellation, lifecycle, backpressure, concurrency, and deferred errors |
| [Contracts and compatibility](skills/design-software-interfaces/references/contracts-compatibility.md) | Errors, effects, substitution, caching, API evolution, and verification |
| [API surface design](skills/design-software-interfaces/references/api-surface-design.md) | Consumer scenarios, missing/excess operations, construction, atomicity, and API cost |
| [Worked library design](skills/design-software-interfaces/references/worked-example.md) | Complete bounded parser, shared source role, ownership and contract checks |
| [Extensibility](skills/design-software-interfaces/references/extensibility.md) | Capabilities, strategies, resolvers, registries, plugins, factories, and decorators |
| [API family review](skills/design-software-interfaces/references/api-family-review.md) | Semantic consistency, common contracts, duplication, migrations, and integration checks |
| [Language examples](skills/design-software-interfaces/references/language-examples.md) | Index and separate PHP, TypeScript/JavaScript, and Kotlin examples |
| [Primary sources](skills/design-software-interfaces/references/sources.md) | Sources, their status, and applicability |

## Development checks

From the repository root, with Python 3.10 or later:

```sh
python -m pip install -r requirements-dev.txt
python tests/validate.py
python -m unittest discover -s tests
python tests/check_examples.py
python tests/check_fixtures.py --language php --language ts
# With Kotlin/JVM 1.9.x (required for the historical copy() fixtures):
python tests/check_fixtures.py --language kt
```

The first command installs development-only YAML and CommonMark parsers; the
structural validator checks skill metadata, Markdown links and images (including
reference links), installation boundaries, numbered bibliography references,
fenced examples, and evaluation fixtures. Every numbered source must be
cited by installed guidance; IDs need not be consecutive.
Use an example marker immediately before every executable PHP, TypeScript,
JavaScript or Kotlin fence; optional fence info attributes are supported.
Pseudocode should use a text fence. External URL availability and raw HTML
links are not checked by the offline validator.

The separate bibliography workflow runs weekly, on relevant default-branch
changes, and on manual dispatch. It checks deduplicated HTTP(S) pages with
bounded GET requests and saves a JSON report. A repeated 404/410 is reported
as missing; timeouts, access restrictions and other failures are inconclusive,
not proof that a source is dead. Both outcomes require review. This network
check is deliberately not a packaging gate. It verifies reachability, not
HTML fragments, source correctness, or the continuing applicability of advice.

Run it manually with Python and curl:

```sh
python tests/check_source_urls.py
```

Exit codes: 0 = all pages reachable, 1 = at least one confirmed missing page,
2 = unresolved reachability without a confirmed missing page.
The unit tests exercise the validators themselves. The example runner extracts
the actual fenced code from the skill, compiles or executes it, and checks
relevant behavior. Unexpected runtime diagnostics on stderr fail a check;
compiler diagnostics remain visible. It requires PHP 8.5+, Node.js 22+,
TypeScript 5.x/6.x (tsc), Kotlin/JVM 1.9/2.x (kotlinc), and Java.
Use `--allow-missing` for an explicitly partial local run; skipped cases are
reported separately. A complete run requires all cases to pass and reach their
completion marker. CI additionally checks PHP 8.1/8.2/8.3/8.4, TypeScript 5.0 and 6.0, and
Kotlin 1.9 with exact expected PHP skip counts. The fixture runner checks the
actual paired code samples (including intentional negative witnesses); it does
not evaluate model answers.

See [the evaluation protocol](evals/README.md) for trigger and behavioral
evaluation with a model. Static validation and executed examples do not
establish model effectiveness. Developer tests and eval fixtures are not
part of the installed skill directory.

## Package the skill

The validation workflow on the default branch publishes a commit-identified
ZIP artifact only after all validation and compatibility jobs pass. It
contains the installable skill directory, not repository tests, evals, or
developer documentation. Download the artifact from the corresponding
[Actions run](https://github.com/Shelamkoff/design-software-interfaces/actions)
and use the contained `design-software-interfaces.zip`.

To package a specific committed revision locally:

```bash
python tests/package_skill.py --revision "$(git rev-parse HEAD)" --output design-software-interfaces.zip
```

The packager uses only committed blobs, rejects symlinks, verifies the archive
against the selected commit, and reports its SHA-256. Repeated builds with
the same Python/zlib toolchain and committed inputs produce identical bytes.
The output file must not already exist. Packaging does not publish a tagged
release or assert that empirical model evaluations have been completed.

## License

[MIT](LICENSE).
