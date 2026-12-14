# Design Software Interfaces

A language-neutral [Agent Skill](https://agentskills.io/) for designing,
reviewing, and evolving observable software contracts.

Start with the caller's task, specify observable promises, assign owners,
then check the design and derive acceptance cases. Use pseudocode by default
and concrete syntax when the decision or request calls for it. Examples cover
functions, components, commands and data crossing version boundaries.
For a platform-specific claim, check the target toolchain and a minimal client.
The bundled PHP, TypeScript/JavaScript and Kotlin probes are starting points.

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

Invoke the skill explicitly or ask for a decision about a software contract.
Example prompts include the following.

- Use `$design-software-interfaces` to design this API from the client scenarios. Specify valid calls, outcomes, effects, and acceptance cases.
- Define the contract for reserving the last unit when two callers submit requests at the same time.
- Review this component's props, exposed methods, and notifications when a request finishes after unmount.
- Decide who owns the buffer returned by this reader and which consumers need a snapshot.
- Review this change for caller, implementer, and runtime compatibility. Verify the guarantees that clients rely on.
- Compare these packages' reader contracts, including EOF, partial reads, and ownership.

The scope includes libraries, module boundaries, extensions, and the behavioral
API of components. Work on visual styling or syntax alone has its own scope.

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

After an update, confirm the agent's discovered skill path and the
`metadata.version` in that copy of `SKILL.md`. Project and user installations
can point to different versions. Start a fresh session to verify discovery.

## Skill contents

The entry point is [SKILL.md](skills/design-software-interfaces/SKILL.md). Additional guidance is loaded as needed:

| Reference | Scope |
| --- | --- |
| [Contract design](skills/design-software-interfaces/references/contract-design.md) | Client obligations, supplier guarantees, invariants, and outcome specifications |
| [Contract architecture](skills/design-software-interfaces/references/contract-architecture.md) | Invariant owners, roles, composition, and consistency boundaries |
| [Contract verification](skills/design-software-interfaces/references/contract-verification.md) | Acceptance cases, properties, conformance, and compatibility checks |
| [Component contracts](skills/design-software-interfaces/references/component-contracts.md) | Props, events, exposed commands, and late completion across lifecycle changes |
| [Abstraction decisions](skills/design-software-interfaces/references/abstraction-decisions.md) | Functions, classes, interfaces, abstract bases, and orchestration |
| [Encapsulation and SOLID](skills/design-software-interfaces/references/encapsulation-solid.md) | Visibility, invariants, sufficient APIs, inheritance, and dependency boundaries |
| [State-leak audit](skills/design-software-interfaces/references/state-leak-audit.md) | Ownership and authority tracing, lifecycle probes, evidence, repairs, and false-positive controls |
| [Signatures](skills/design-software-interfaces/references/signatures.md) | Naming, parameter objects, options, configuration, DI, and builders |
| [Generic contracts](skills/design-software-interfaces/references/generic-contracts.md) | Type relationships, variance, and typed extension boundaries |
| [Async contracts](skills/design-software-interfaces/references/async-contracts.md) | Cancellation, lifecycle, backpressure, concurrency, and deferred errors |
| [Failure contracts](skills/design-software-interfaces/references/failure-contracts.md) | Public outcomes, exceptions, effects, and recovery |
| [Contracts and compatibility](skills/design-software-interfaces/references/contracts-compatibility.md) | Conflicting evidence, substitution, caching, ownership, and API evolution |
| [API surface design](skills/design-software-interfaces/references/api-surface-design.md) | Consumer scenarios, missing/excess operations, construction, atomicity, and API cost |
| [Worked library design](skills/design-software-interfaces/references/worked-example.md) | Bounded reader and parser in pseudocode, shared source role, ownership, and acceptance cases |
| [Extensibility](skills/design-software-interfaces/references/extensibility.md) | Capabilities, strategies, resolvers, registries, plugins, factories, and decorators |
| [API family review](skills/design-software-interfaces/references/api-family-review.md) | Semantic consistency, common contracts, duplication, migrations, and integration checks |
| [Language probes](skills/design-software-interfaces/references/language-examples.md) | Executable probes for PHP, TypeScript/JavaScript, and Kotlin |
| [Primary sources](skills/design-software-interfaces/references/sources.md) | Research findings, primary sources, status, and applicability |

## Development checks

Use Python 3.10 or later. A fresh checkout uses LF for text files so the
evaluation runner can compare them with Git blobs. On Windows, use WSL for
the automated model runner. For a new clone with explicit LF settings run
`git clone --config core.autocrlf=false https://github.com/Shelamkoff/design-software-interfaces.git`.

Run the checks from the repository root.

```sh
python -m pip install -r requirements-dev.txt
python tests/validate.py
python -m unittest discover -s tests
python tests/check_context.py
python tests/check_examples.py
python tests/check_fixtures.py --language php --language ts
# With Kotlin/JVM 1.9.x (required for the historical copy() fixtures):
python tests/check_fixtures.py --language kt
```

The first command installs the development dependencies. The offline validator
checks metadata, the entry text size, expected first reference targets, local
links and anchors, installation boundaries, bibliography citations, examples,
and evaluation fixtures. Installed guidance cites each numbered source.

The context check counts Markdown using `o200k_base` and enforces budgets for
the entry and three representative whole-file routes. The encoding is downloaded
on first use unless already cached. The measurement represents skill text size.
The [evaluation protocol](evals/README.md) records observed model usage separately.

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
TypeScript 5.x/6.x/7.x (tsc), Kotlin/JVM 1.9/2.x (kotlinc), and Java.
Use `--allow-missing` for an explicitly partial local run; skipped cases are
reported separately. A complete run requires every case to pass. Executed
programs must reach a completion marker. The `ts-options` declaration example
uses `tsc --noEmit` with valid calls and expected errors. CI also checks PHP
on Windows, PHP 8.1–8.4 with exact skip counts, TypeScript 5.0 and 6.0, and
Kotlin 1.9. CI pairs Kotlin 2.4.21 with Java 21 and uses Kotlin 1.9.0 with
Java 17 for the historical F09/F10 fixtures. The fixture runner checks the
actual paired code samples (including intentional negative witnesses); it does
not evaluate model answers.

See [the evaluation protocol](evals/README.md) for trigger and behavioral
evaluation with a model. Static validation and executed examples do not
establish model effectiveness. Developer tests and eval fixtures are not
part of the installed skill directory.

## Package the skill

Download a versioned ZIP from
[GitHub Releases](https://github.com/Shelamkoff/design-software-interfaces/releases)
for manual installation. Match its SHA-256 to the value in the release notes.
The ZIP contains the installable skill directory.

The default-branch workflow also publishes a commit-identified ZIP artifact
after its validation and compatibility jobs pass. Find the corresponding
[Actions run](https://github.com/Shelamkoff/design-software-interfaces/actions)
and use the contained `design-software-interfaces.zip`.

To package a specific committed revision locally:

```bash
python tests/package_skill.py --revision "$(git rev-parse HEAD)" --output design-software-interfaces.zip
```

The packager uses only committed blobs, rejects symlinks, verifies the archive
against the selected commit, and reports its SHA-256. Repeated builds with
the same Python/zlib toolchain and committed inputs produce identical bytes.
Use a new output file. For distribution, record the skill version, full commit
ID, and ZIP SHA-256 together. Match the digest before installing a forwarded
copy with the same filename. Keep already distributed archives immutable.

## License

[MIT](LICENSE).
