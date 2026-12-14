# Specify failure and exception contracts

## Errors and effects

Choose an error mechanism after identifying the outcomes callers act on.
Use explicit result variants when clients branch on them as part of normal
flow and the project supports that convention. Exceptions can express stable
failure categories at an established catch or rejection boundary. Use a
channel capable of distinguishing every outcome the caller needs.

Distinguish these where clients need different responses:

- A missing record and unavailable storage.
- An empty list and an inability to execute the query.
- Invalid input and a conflict with current state.
- Cancellation or timeout and confirmed failure before a side effect.
- Full completion, partial results, and an unknown outcome.

State the invariants and resource obligations after failure. If the operation
promises rollback, name the state and effects it covers. Distinguish partial
effects, confirmed commit followed by a failure, and an unknown outcome.
If both work and cleanup can fail, specify which outcome the caller receives,
how the secondary failure is reported, and who can recover the resource.
[S62](sources.md#s62)

Base recovery and retry on the outcome and the promises of the authority
that controls the effect. [Retry and reconciliation](async-contracts.md#state-transitions-and-failure)

### Public failure categories

Define failures from the consumer's required response, such as correcting
invalid input, resolving a conflict, or reconciling an uncertain effect.
Keep expected input, domain, and availability outcomes separate from
programming errors and broken invariants. Map each public operation to the
relevant categories and stable data. Treat messages and provider codes as
diagnostic details unless they are part of the published contract.

### Exception contracts

For each expected exception, document its trigger, stable type or category,
and observation point. The caller may see a failure during the call, while
awaiting or consuming the result, or during cleanup. Record the effects and
recovery options that apply at that point. Check the actual runtime's failure
channel and how it reports errors in cleanup.

Reuse a standard exception if its meaning is sufficient. A library-owned
type can name a distinct recovery category. A shared type or exception
interface can give independent providers one category callers can handle.
At adapters, translate documented failures the boundary can interpret and
preserve the semantics of cancellation and unexpected faults. Use types and
declarations where available, and conformance checks for runtime behavior.

Keep the cause where diagnostic consumers are allowed to inspect it. Across a
trust boundary, expose a stable public category and safe context. Use an
approved diagnostic channel for provider details and sensitive cause chains.
For HTTP APIs using Problem Details, use the adopted wire contract for the
public representation. [S63](sources.md#s63)

In this example, the caller supplies a fresh intent ID for each draft write
and needs a receipt. The store owns the write handle. The same caller can
look up the write decision by ID even if the original response is lost.

```text
saveDraft(draft, intent) -> Saved(receipt) after confirmed commit and release
  raises StorageUnavailable when a provider failure confirms no commit
  raises OutcomeUnknown(intent) when the outcome of commit is unconfirmed
  raises ReleaseFailed(receipt) when commit is confirmed and release fails

draftStatus(intent) -> Committed(receipt) | Pending | Rejected | Unknown
```

A release failure after a failed or uncertain write is a secondary diagnostic.
The store recovers the handle. With `ReleaseFailed` the receipt is usable.
After `OutcomeUnknown` or a lost response, check `draftStatus` before retrying.
`Committed` confirms the write independently of cleanup. `Pending` permits
another check within the caller's time budget. `Rejected` is final only if
the store rules out a later commit for this intent. A delayed request, expired
history or unavailable lookup can leave the result `Unknown`. In that case
the caller refers the ID to the store for reconciliation and avoids a new
write. Specify the retention window and who resolves outstanding intents.

Lose the reply just after commit and verify the receipt. Then delay the
original request until after a lookup. Absence alone cannot establish
rejection. Check expiry separately from a confirmed refusal.

Check the category at its observation point, the visible state, and the
promised cleanup. Use a control for unexpected provider faults, and check
the public representation separately from diagnostics when they cross
different boundaries. When changing a published exception, test callers'
catch paths and the changed failure timing as part of
[compatibility](contracts-compatibility.md#api-evolution). See the [PHP probe](php.md#php-contract-exceptions)
and [bounded parser](worked-example.md#specify-the-observable-contract).
