# Language examples and caveats

Load only the relevant example, if any. Use the project's execution model.
For a language or feature without a matching example, isolate one observable
claim. Identify the supported versions, target and relevant flags. Compare a
minimal client that must work with a contrasting case. Check the applicable
specification or official documentation and, where possible, the real toolchain.
Distinguish compilation, runtime behavior and project policy. When a check is
unavailable, state the remaining uncertainty and the observation that resolves it.

- [PHP](php.md): domain operations, parameter values, ownership, cloning,
  public contracts, PHP 8.4 hooks and 8.5 clone overrides.
- [TypeScript/JavaScript](typescript-javascript.md): options, mutability,
  runtime privacy, structural typing, parameter variance, and shared storage.
- [Kotlin](kotlin.md): collection ownership, visibility, and ABI.

Use the [state-leak audit](state-leak-audit.md) when a retained alias or
authority path needs tracing.

## Counterexamples to mechanical design

Pair each suspected violation with a legitimate use. For example, a borrowed
live view should reflect updates, while an owned snapshot may promise stable
values. Run the same mutation against both. For design choices independent
of the toolchain, see [signature trade-offs](signatures.md#decision-tree),
[encapsulation](encapsulation-solid.md#what-to-hide) and
[behavioral substitution](contracts-compatibility.md#substitutability-and-optimization).
