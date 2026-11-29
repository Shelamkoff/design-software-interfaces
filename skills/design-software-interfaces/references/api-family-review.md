# Review a family of related software APIs

## Contents

- [Inventory boundaries and versions](#inventory-boundaries-and-versions)
- [Compare semantic roles](#compare-semantic-roles)
- [Choose a unification boundary](#choose-a-unification-boundary)
- [Worked comparison](#worked-comparison)
- [Migration and verification](#migration-and-verification)

This procedure is for related libraries or modules with overlapping concepts,
not a reason to force every package to use one naming convention or dependency.

## Inventory boundaries and versions

Record each relevant repository/module, version or branch/commit, declared
support policy, public types, concrete implementations, factories/config,
exceptions/results, extension mechanisms, and known dependents. Include
released and unreleased variants when a migration spans them. Inspect actual
callers and integrations, not just package names. Identify unavailable code
or dependency graphs; do not infer ecosystem-wide coverage from one repo.

Map ownership of each shared concept and dependency direction. Determine
whether duplication is an implementation detail, a repeated public role,
a compatibility adapter, or intentionally independent policy.

## Compare semantic roles

Build a comparison matrix for each suspected overlap.

| Dimension | Compare |
| --- | --- |
| Role | Consumer tasks and authority, intended abstraction level |
| Inputs | Types, units, defaults, valid domain, nullable/optional values |
| Results | Meaning, shape, ordering, absence, partial/full completion |
| Failures | Categories, propagation, recovery, technical causes |
| Effects | Mutation, external I/O, atomicity, timing |
| State | Ownership, aliasing, scope, reuse, identity, cleanup |
| Extension | Selection, priority, discovery, supported capabilities |
| Evolution | External implementers, package dependencies, version constraints |
| Cost | Required allocations, I/O, conversion, eagerness, measured hot path |

Distinguish exact equivalence, compatible specialization, shared vocabulary
with different promises, and unrelated similarity. Compare edge cases and
negative controls; equal signatures or identical code fragments alone do
not establish substitutability. Look for method synonyms, needless adapters,
repeated normalization, and missing symmetric operations only where consumer
roles actually warrant symmetry.

## Choose a unification boundary

Consider these alternatives in order of sufficient benefit:

- Keep independent APIs when the semantics or independent evolution differ.
- Harmonize names/documentation and error vocabulary without creating a
  shared package when consistency is the actual goal.
- Reuse an established contract if it already fits.
- Extract a shared helper or internal algorithm if behavior is common but
  public roles differ.
- Extract a small shared role/value or contract package when multiple consumers
  genuinely need the same promise and it reduces coupling. Place ownership
  where the abstraction is stable; avoid cyclic dependencies or a universal
  utilities package with unrelated obligations.
- Provide an adapter for a deliberate semantic difference or migration. Define
  what is lost, translated, or unsupported rather than silently approximating.

Compare dependency graph, release coupling, installation weight, runtime cost,
and test ownership before extraction. Avoid forcing all packages onto a shared
interface because they have a method named read, create, resolve, or execute.
Avoid broadening a low-level package to accommodate one high-level consumer.
Keep common implementations and contracts independently justified.

## Worked comparison

A file reader and stream reader both expose read(n). A consumer wants a common
bounded-reading role. The file reader opens its own resource; the stream reader
can borrow an already open handle. One treats empty output as EOF, while a
nonblocking stream can temporarily return no bytes without reaching EOF.

A shared read contract is reasonable only after agreeing on units, partial
reads, EOF versus unavailable data, failures, and resource lifetime. Separate
construction and ownership policies from the shared operation. If the common
role is blocking reads only, adapt or exclude nonblocking implementations
explicitly; never map temporary absence to EOF. Keep source-specific creation
factories and any additional seek/close capability when their contracts differ.
If the only shared code is byte-length validation, a helper may be sufficient.
Test both implementations against the same read scenarios and distinct
ownership/lifecycle scenarios.

## Migration and verification

Establish the baseline and compare old/new behavior on identical client calls:
valid and invalid inputs, exact error categories, result shape, ordering,
ownership, identity when promised, lifetime, and relevant effects. Where cached
and uncached, compiled and dynamic, or optimized and ordinary paths coexist,
run the same contract scenarios across them. Test representative external
implementers and dependency resolution. Measure any claimed hot-path gain
under equivalent work; record trade-offs and unknowns.

For each package, classify its own API changes under the adopted version policy
and identify required dependency changes. Plan migration order, adapters and
deprecations, version constraints, and rollback when applicable. A change
can be compatible in the shared package but breaking for a downstream
implementer. Do not claim that a dependency upgrade alone proves integration.
Preserve existing consumers or explicitly document permitted breaking changes.

Conclude with a table of confirmed equivalences, intentional differences,
remaining duplicates, migration decisions, checked versions, tests, and
unresolved blockers. A successful sample does not prove all consumers or
behavior paths equivalent. Scope the conclusion to inspected evidence.
