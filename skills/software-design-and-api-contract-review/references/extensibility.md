# Design extension points and compose contracts

## Contents

- [Choose a real variation](#choose-a-real-variation)
- [Capabilities and composition](#capabilities-and-composition)
- [Strategies and resolvers](#strategies-and-resolvers)
- [Registries and plugins](#registries-and-plugins)
- [Factories and decorators](#factories-and-decorators)
- [Worked selection example](#worked-selection-example)
- [Verify extensions](#verify-extensions)

## Choose a real variation

Start with a consumer, an actual independent axis of change, and the semantic
role that remains stable. Compare a simple conditional, lookup table, callable,
concrete service, and interface before introducing a plugin architecture.
A finite, closed set can be represented directly; a growing or third-party
set may warrant an open registry. More than one implementation does not by
itself establish a common contract. See [Abstraction decisions](abstraction-decisions.md#when-a-separate-interface-is-useful)
and [Role Interface, S27](sources.md#s27).

For selection check [matching and ties](#strategies-and-resolvers). For
external authors check [registration and lifetime](#registries-and-plugins).
See the [index](#contents) for factories, decorators and verification.

## Capabilities and composition

Separate intrinsic capabilities (e.g., reading and seeking) when real
implementations or consumer roles differ. A narrow reader should not promise
seek unless every conforming reader supports the specified seek behavior.
A concrete class may implement both roles; a composed interface is useful
when a client genuinely requires both. Prefer an existing ecosystem contract
when its semantics fit. Do not create a separate interface for every method
or force clients to repeatedly test capabilities required by their use case.

A capability may be negotiated at runtime (configuration, supported formats,
permissions, connection state). Represent stable roles with types when useful,
and dynamic support with a documented result or query. A get-only property
does not imply immutable ownership. Distinguish permanent unsupported capability
from temporary unavailability or a failed execution. Capability queries are
advisory unless the contract explicitly provides a reservation or atomic token;
always validate the actual operation.

For composed contracts, inspect overlapping signatures, names, guarantees,
failure modes, ordering, ownership, lifetime, and configuration. Combining
incompatible promises into one inherited interface makes implementations
impossible or misleading. Keep roles independent when they vary independently.
Intersection or inheritance syntax does not resolve semantic conflicts.
Check whether satisfying both roles also satisfies a named composite.
A nominal system may require explicit adoption. Structural compatibility
still leaves behavioral obligations to verify.

```text
readAt(source requiring both Reader and Seekable, byteOffset):
    seekFromStart(source, byteOffset) or return SeekFailure
    return read(source, maxBytes = 1)

source holds bytes [C3, A9, 41] in hexadecimal
readAt(source, 2) -> byte 41
```

Use one object with a shared cursor. A named `SeekableReader` can add a
joint promise. Test an existing provider of the two separate roles and a
provider that explicitly adopts the composite. Start each at a different
position. Verify the origin and units of the offset using multibyte data
so byte and character offsets yield different observations.

Define short reads, end of input, temporary lack of data, errors, cursor
movement and lifetime. Keep a read-only client independent of seeking
unless the existing role already fits.

## Strategies and resolvers

A strategy performs one stable role. Selection and execution are different
responsibilities if they vary independently. An orchestrator can call a
resolver and execute the selected strategy; it need not implement its own
interface unless a consumer needs one.

Define matching inputs, selection ordering, priority/tie policy, absence,
exceptions during matching, context and lifetime, whether support can change,
and whether selection itself performs I/O or mutates state. Prefer pure
matching when appropriate, not an expensive trial execution disguised as
supports(). A wildcard/default strategy must not unintentionally swallow
specific matches. Stable first-match order, explicit priority, and explicit
ambiguity errors can all be valid if documented and deterministic.

Avoid a required canDo() then do() sequence where support can change. A
selected strategy can still reject malformed input, encounter a failure, or
lose access to a resource. Distinguish no match from selected implementation
failure. Fall back after failure only when promised, safe with respect to
partial effects, and appropriate for that failure category.

## Registries and plugins

For open extension sets, define identity, duplicate/conflict handling, order,
replacement/removal policy, discovery and initialization, validation, and
lifetime. Choose immutable configured registrations when runtime mutation is
not needed. If registration is dynamic, define concurrent observation,
cleanup, invalidation, and visibility between scopes. A registry should
expose the needed operation, not grant mutable access to its backing map.

Distinguish the public consumer API from the extension-author API. Document
which hook receives what data, when it may run or reenter, which effects and
failures are allowed, and how compatibility of external implementations is
maintained. Use contract tests for third-party implementations. An in-process
plugin interface is not a security sandbox; apply appropriate trust boundaries
outside this design guide. Do not require dynamic discovery or a marketplace
when explicit composition suffices.

## Factories and decorators

A factory establishes creation policy and may isolate dependencies or select
an implementation. Specify whether creation returns new, shared, scoped,
pooled, or otherwise owned instances; who disposes them; and what failures
are exposed. Avoid assuming identity based on naming. A default factory can
make a typical configuration easy without making all behavior implicit.

A transparent decorator should preserve the wrapped role's guarantees:
valid inputs, result shape, errors, ordering, ownership, identity where
promised, timing constraints, cleanup, and effects. Logging/metrics must
respect data boundaries; retries can repeat effects; caches can return stale
or shared results. If a wrapper intentionally changes the contract, expose
that policy rather than describing it as transparently interchangeable.
For several decorators, verify ordering, repeated wrapping, partial failure,
and cleanup. Adding a convenience method to a decorator does not add that
operation to the shared role.

## Worked selection example

A format converter supports a demonstrated open set of external codecs.
Consumers need to check whether a known source/target format pair is supported;
no consumer needs an enumeration of all targets. Actual input validity and
resource availability are checked during conversion. Registrations are fixed
and format matching is deterministic for the life of the converter.

Illustrative pseudocode, not a production implementation:

```text
Codec.supports(sourceFormat, targetFormat): Boolean
Codec.convert(source, targetFormat, options): Result
CodecResolver.resolve(sourceFormat, targetFormat): Codec | NoMatch | Ambiguous
Converter.canConvertFormat(sourceFormat, targetFormat): Boolean
  raises AmbiguousConfiguration if the highest-priority match is tied
Converter.convert(source, targetFormat, options): Result
  raises AmbiguousConfiguration if the highest-priority match is tied
```

Here the resolver selects the highest-priority codec that matches the
format pair. A tie at that priority produces `Ambiguous`. The converter
coordinates detection when needed, resolution, and execution. A fixed
injected list suffices for fixed registrations. The public query returns
false for `NoMatch` and true when resolution selects a codec. Both the query
and conversion report a configuration error for `Ambiguous`. Matching
performs no I/O in this example. Conversion still resolves and validates
independently. If enumeration becomes a supported task, define its selection
policy and what it can report about unknown or dynamic formats. A positive
pair check never proves that a file is valid or
that conversion will succeed. No match, ambiguous configuration, invalid
input, and codec failure remain distinguishable.
No fallback after a partial write unless the contract defines safe recovery.

If the supported set is small and intentionally closed, a direct lookup or
conditional may remain clearer. Do not expose codec resolution or internal
metadata to ordinary clients without a supported task.

## Verify extensions

Use a shared contract suite for alternative implementations; test ordinary
and boundary inputs, promised failure modes, state transitions, ownership,
and resource cleanup. For selection test exact match, overlap/tie, absence,
fallback policy, registration conflict, and any runtime invalidation; check
that discovery and execution agree under the stated assumptions. For
composite/decorated APIs compare observable behavior and supported capabilities
with the base contract. Include a legitimate-use control: a simple closed
implementation without extension layers may be the right design.
