# Executable contract probes

The [installed guide](../../skills/software-design-and-api-contract-review/SKILL.md)
uses pseudocode. These independent programs exercise concrete toolchains.
Run `python tests/check_examples.py` from the repository root.
Keep this directory out of the installation and model evaluation context.

| Probe IDs | Question in the installed guide |
| --- | --- |
| `js-export-review`, `js-commit-cleanup`, `js-parser-terminal`, `js-preview-retry` | [How do the worked examples behave on failure, retry and early exit?](contract-reviews.md) |
| `stock` | [Where does the complete state transition belong?](../../skills/software-design-and-api-contract-review/references/contract-architecture.md#place-atomicity-at-the-authority) |
| `date-range` | [What does a pair of dates represent?](../../skills/software-design-and-api-contract-review/references/signatures.md#parameter-object-requirements) |
| `leaky-deadline`, `deadline`, `php-copy`, `kotlin-snapshot`, `ts-readonly`, `ts-writable-alias`, `js-buffers` | [Which aliases, elements or bytes survive copying?](../../skills/software-design-and-api-contract-review/references/state-leak-audit.md#copies-and-views) |
| `php-hook`, `php85-wither`, `kotlin-copy-invariant` | [Can a hook or generated operation bypass validation?](../../skills/software-design-and-api-contract-review/references/encapsulation-solid.md#data-and-invariants) |
| `php-composite` | [Which roles must the same provider implement?](../../skills/software-design-and-api-contract-review/references/extensibility.md#capabilities-and-composition) |
| `php-exceptions` | [Which failures can the adapter translate?](../../skills/software-design-and-api-contract-review/references/failure-contracts.md#exception-contracts) |
| `php-typed-lookup` | [What establishes the actual type of an entry?](../../skills/software-design-and-api-contract-review/references/generic-contracts.md#express-the-relationship) |
| `php-bounded-stream-read` | [How are short reads, limits, bytes and EOF handled?](../../skills/software-design-and-api-contract-review/references/worked-example.md#bounded-adapter) |
| `ts-options` | [What advances a paginated query?](../../skills/software-design-and-api-contract-review/references/api-surface-design.md#pagination) |
| `ts-variance`, `ts-generics`, `kotlin-generics` | [Can a wider alias replace an operation?](../../skills/software-design-and-api-contract-review/references/generic-contracts.md#check-variance-and-writable-capabilities) |
| `js-cancel-wait` | [What does cancelling an observation stop?](../../skills/software-design-and-api-contract-review/references/async-contracts.md#state-transitions-and-failure) |

See the [PHP](php.md), [TypeScript and JavaScript](typescript-javascript.md)
and [Kotlin](kotlin.md) cases and [platform sources](sources.md).
Each executable fence has a stable marker used by the runner. A passing
probe tests the stated scenario on the recorded versions only.
