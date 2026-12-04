# Language examples and caveats

Load the relevant language only. Examples demonstrate contracts and controls,
not production storage or concurrent workflows. Verify actual feature support
against the project minimum; distinguish source checks from executed tests.

- [PHP](php.md): domain operations, parameter values, ownership, cloning,
  public contracts, PHP 8.4 hooks and 8.5 clone overrides.
- [TypeScript/JavaScript](typescript-javascript.md): options, mutability,
  runtime privacy, structural typing, parameter variance, and shared storage.
- [Kotlin](kotlin.md): collection ownership, visibility, and ABI.

For version-specific semantics, follow the primary source cited by the relevant
probe. Use the [state-leak audit](state-leak-audit.md) when a retained alias or
authority path needs tracing.

## Counterexamples to mechanical design

| Proposal | How to assess it |
|---|---|
| Wrap a genuinely symmetric scalar operation in an options object. | Preventing argument interchange adds no benefit when symmetry includes the relevant edge cases and identity promises. |
| Replace every Boolean with an enum. | Check whether the value is genuinely binary. |
| Hide eight services in `ApplicationContext`. | The number of underlying dependencies has not decreased. |
| Store request inputs through setters so `run()` has no arguments. | Check lifecycle, isolation, reuse, and call order. |
| Make every DTO field private and add getters. | Identify an invariant or representation choice that this protects. |
| Every getter exposes implementation details. | Check what it returns and whether callers can break a promise. |
| A new interface method is compatible because the old methods remain. | Check all implementers and subclasses. |
| One universal `execute()` is the smallest API. | Count independent contracts and invalid combinations. |
| A cache must always return the same object. | Read the scope, identity, freshness, and mutation contract. |
| `readonly` makes configuration deeply immutable. | Trace nested values and other references to them. |
| A read-only list is a snapshot. | Determine whether membership and element values can still change. |
| Copying every object fixes ownership. | Check required identity, nested state, resources, and the cost of copying. |
