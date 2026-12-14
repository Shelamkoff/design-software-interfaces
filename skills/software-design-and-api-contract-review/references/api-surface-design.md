# Design a minimal sufficient API

## Contents

- [Establish the scope](#establish-the-scope)
- [Map scenarios to calls](#map-scenarios-to-calls)
- [Find missing and excessive operations](#find-missing-and-excessive-operations)
- [Choose construction and lifecycle](#choose-construction-and-lifecycle)
- [Review the cost of a contract](#review-the-cost-of-a-contract)
- [Worked design sketch](#worked-design-sketch)
- [Pagination](#pagination)
- [Command output and partial failure](#command-output-and-partial-failure)
- [Acceptance](#acceptance)

Start with real client calls and keep capabilities tied to supported
scenarios. [S02](sources.md#s02) [S27](sources.md#s27)

## Establish the scope

Use the [contract intake](contract-design.md#start-with-clients-and-evidence).
Identify the surface the supported role uses, such as a package export,
extension hook, or protocol message. Check the project's stability policy
and published promises when deciding whether a visible member is supported.

When relevant, inspect dependent packages, external implementations, subclass
hooks, dependency registrations, reflection, configuration-driven calls, and
generated code as well as direct calls. State the scope of the search and any
material coverage gaps when reasoning about removing members.

## Map scenarios to calls

For each real task, sketch the smallest ordinary call sequence and a boundary
or failure case. Include advanced scenarios only when supported or requested.

| Scenario evidence | Contract question |
| --- | --- |
| Client wants a complete operation | What inputs, output, errors, and effects are needed? |
| Multiple calls must occur in a precise order | Who owns that sequence and its atomicity? |
| Client wants to vary an implementation | Is variation a separate role, a configuration value, or internal policy? |
| Input is unavailable, unsupported, or changes | Can the client handle a meaningful failure without private knowledge? |
| Client needs partial or lazy output | What ordering, lifetime, termination, and resource guarantees are required? |

Classify each scenario as covered, awkward (possible but burdensome), missing,
or outside the supported scope. For each public member, record its supported
role, scenarios, semantic distinction, and compatibility obligation. Do not
invent hypothetical clients to justify speculative operations.

## Find missing and excessive operations

Consider adding a capability if a supported client must:

- reimplement the library's own validation, matching, conversion, or policy;
- access concrete types or private storage to accomplish a promised task;
- assemble a correctness-sensitive sequence with no way to preserve invariants;
- copy or consume unbounded input to perform an ordinary bounded operation;
- infer error categories from implementation messages or ambiguous sentinel values.

Choose the smallest cohesive addition that solves the witnessed scenario. A
convenience method can be justified for a common, error-prone sequence; it need
not duplicate all possible parameter combinations. A safe, already documented
composition of independent operations is not automatically a gap.

Consider removing, narrowing, or consolidating a member when it serves no
supported task, duplicates the same semantics without usability benefit, leaks
a representation unnecessarily, or gives more authority than a role requires.
Before removal, distinguish synonyms from genuinely different semantics
(e.g., throwing lookup versus nullable lookup; first match versus unique match;
partial read versus exact read). Preserve supported aliases or provide a migration.
Do not equate an unused local method with an unused published contract.

A capability inquiry can improve planning when a client must choose a provider
or format. Separate a stable structural capability (e.g., a seekable reader)
from a predicate about a particular input or current state. Define whether
the predicate is advisory, what work it performs, and how it relates to the
operation's own checks. A successful check does not reserve resources or prove
a later operation succeeds; the operation must still validate and handle
races, permissions, and failures. Do not require check-then-act for safety.
See [Extensibility](extensibility.md).

## Choose construction and lifecycle

Compare a constructor, named factory, configured instance, and operation
options by the actual work involved. Constructors and factories are part of
the contract: state when a usable instance exists, what is retained, who owns
resources, and whether creation performs I/O or can fail. A default factory
can assemble the standard implementation when consumers repeatedly need the
same configuration; make the policy visible and allow justified customization.
Do not add a static factory that only duplicates a clear constructor unless
it supplies a useful semantic distinction or integration boundary.

Prefer an operation that returns a valid object over mandatory setter sequences
whose failure leaves ambiguous state. If staged or session-oriented behavior
is the requirement, make allowed states, transitions, reuse, and cleanup
explicit. For resource ownership use [Contracts](contracts-compatibility.md)
and [State-leak audit](state-leak-audit.md).

## Review the cost of a contract

Distinguish a measured implementation bottleneck from a public contract that
prevents cheaper implementations. Inspect realistic sizes, call frequency,
lifetime, cold/warm paths, failure paths, and resource constraints.

| Contract shape | Possible cost / alternative |
| --- | --- |
| Eager list of every result | Materialization and memory; consider iterator, stream, or pagination if the client needs incremental consumption. |
| One remote operation per item | N+1 calls; consider a batch with explicit ordering, partial failure, and limits. |
| Repeated format conversion or copying | Hidden allocations; consider owned immutable values, bounded views, or a documented streaming interface. |
| Exposed vendor representation | Prevents provider substitution; expose semantic data or intentionally define a low-level API. |
| Repeated setup for each call | Consider a reusable configured service, with explicit scope and retained state. |
| Generic wrappers on a measured hot path | Measure indirection, allocations, and normalization; simplify only where the contract allows. |

Each alternative changes something. Lazy iteration can defer exceptions and
keep resources alive; batching may change failure semantics; views may expose
mutable storage. Avoid zero-copy, streaming, batching, or caching by default
when the simple contract is sufficient. Document any required complexity or
resource guarantees independently of current timings. Benchmark comparable
workloads with equivalent results, errors, and observable effects; record
versions, inputs, warmup, repetitions, memory, and uncertainty. Preserve
identity, lifetime, security scope, and other promised semantics.

## Worked design sketch

A parser library supports parsing one in-memory document and processing large
sequences of independently framed records. Current consumers use the
single-document API. Another supported consumer currently loads the entire
record sequence and manually splits it, although framing belongs to the
library. Parsing an arbitrary unframed stream incrementally is not promised.

Illustrative signatures (language-neutral pseudocode):

```text
parse(document: Bytes, options: ParseOptions): Document
parseRecords(source: ReadableSource, options: RecordOptions): Iterable<Document>
```

The second client needs library-owned framing. Keep the existing operation
and compare its old and new behavior. Add a low-level framing API only for
a separate client role. Share options only where their semantics agree.
See the [bounded parser](worked-example.md) for a concrete grammar, borrowed
source lifetime, failure positions and acceptance cases.

## Pagination

Choose one traversal contract per request. Validate the query, page size,
defaults and alternatives at the input boundary. Reject conflicting modes.

```text
list(query, page: First(size) | Continue(token)) -> Page(items, next: Token | End) | Expired | Invalid
list(q, First(20))     -> Page([], t1)
list(q, Continue(t1))  -> Page([a, b], t2)
list(q, Continue(t2))  -> Page([c], End)
```

Here only `End` finishes the traversal. Send the opaque token unchanged with
the same query and sort. A page may be empty or short and still advance.
[S70](sources.md#s70) Require progress even with no matches. Reject a
mismatched token. On expiry discard the partial export and restart if the
client needs a single snapshot. Define replay behavior for lost replies.

For each original item once, pin a snapshot or materialize the required
values at the start. Bind each continuation to that version and a scan
position in a total order such as `(price, uniqueId)`. A tie breaker alone
cannot prevent omissions when prices change. Test ties across pages, edits,
inserts, deletions and an empty middle page against the initial ordered list.

With offset paging specify the origin, advance rule and end signal separately.
For a dense zero-based sequence require a nonnegative integer offset and a
positive integer limit. Advance by the returned count only if every
nonterminal page delivers at least one item.

## Command output and partial failure

A script publishes a complete job list. It stages rows while reading the
command's output. Some rows may already have left the process when a later
read fails. In this example the contract spans three channels.

```text
list-jobs
  stdout   one UTF-8 JSON object per line, terminated by LF
  stderr   optional progress and diagnostics
  exit 0   enumeration finished and all output was written
  exit 1   enumeration or output failed, possibly after partial output
```

Drain both channels as the command runs. Publish the staged rows only after
valid complete records, clean stream completion and exit 0. Otherwise discard
the staging data. A failed write can leave a partial line. The producer
cannot promise publication by the consumer without acknowledgement.

Check an empty success, progress interleaved with two rows, and a failure
after the same two rows. The last two runs can have identical stdout and
different publication decisions. Preserve the existing exit codes of an
established command when applying this example.

## Acceptance

Tie each proposed public member to a supported scenario or a compatibility
commitment. Include a representative external caller or implementer when one
depends on the change. Use [contract verification](contract-verification.md)
to turn the scenarios into acceptance cases.
