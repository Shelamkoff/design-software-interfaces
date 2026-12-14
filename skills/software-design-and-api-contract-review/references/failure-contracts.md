# Specify failure and exception contracts

## Errors and effects

Which outcomes change the caller's next step? A missing record, an empty
result and an unavailable store can need three different responses.
Choose distinct result variants for ordinary branching or stable failures
at an established catch boundary. Keep validation separate from conflict
and distinguish cancellation from a confirmed refusal.

State the invariants and resource obligations after failure. If the operation
promises rollback, name the state and effects it covers. Distinguish partial
effects, confirmed commit followed by a failure, and an unknown outcome.
If both work and cleanup can fail, specify which outcome the caller receives,
how the secondary failure is reported, and who can recover the resource.
[S62](sources.md#s62)

When the caller needs only proof of commit and the store owns recovery,
return success after confirmation even if cleanup fails. An ordinary catch
could otherwise retry completed work. If release itself is a caller-visible
obligation, model both outcomes. [Draft example](#commit-and-cleanup)

Choose [categories](#public-failure-categories) by recovery action and
[exceptions](#exception-contracts) by observation point. Check
[retry safety](async-contracts.md#retrying-an-intent) separately.

## Public failure categories

Define failures from the consumer's required response, such as correcting
invalid input, resolving a conflict, or reconciling an uncertain effect.
Keep expected input, domain, and availability outcomes separate from
programming errors and broken invariants. Map each public operation to the
relevant categories and stable data. Treat messages and provider codes as
diagnostic details unless they are part of the published contract.

## Exception contracts

For each expected exception, document its trigger, stable type or category,
and observation point. The caller may see a failure during the call, while
awaiting or consuming the result, or during cleanup. Record the effects and
recovery options that apply at that point. Check the actual runtime's failure
channel and how it reports errors in cleanup.

Reuse a standard exception if its meaning is sufficient. A library-owned
type can name a distinct recovery category. A shared type or exception
interface can give independent providers one category callers can handle.

```text
try return device.read()
catch DeviceUnavailable as cause:
    recordDiagnostic(cause)
    raise ReadUnavailable
```

Translate the documented failure only. Check that cancellation and unexpected
faults take their own paths.

Keep the cause where diagnostic consumers are allowed to inspect it. Across a
trust boundary, expose a stable public category and safe context. Use an
approved diagnostic channel for provider details and sensitive cause chains.
For HTTP APIs using Problem Details, use the adopted wire contract for the
public representation. [S63](sources.md#s63)

For a changed failure, test existing catch paths and timing as part of
[compatibility](contracts-compatibility.md#api-evolution). For deferred errors
see the [bounded parser](worked-example.md#single-record-and-sequence).

## Commit and cleanup

The caller needs a saved draft and a receipt. The store owns and recovers
the write handle. Cleanup errors go to diagnostics on **every** path.
Neither cleanup nor diagnostic failure can replace the primary outcome.

```text
saveDraft(draft, intent) -> Saved(receipt) | Pending | Conflict | Expired
  raises StorageUnavailable for a transient failure before acceptance
  raises OutcomeUnknown(intent) if the commit decision is uncertain

draftStatus(intent) -> Committed(receipt) | Pending | Unknown
```

Use one store-issued ID per logical write, scoped to the caller. Every retry
uses **the same ID and draft**. In this example the store accepts attempts
for 24 hours from issuance, enforcing expiry even on delayed arrivals.
At or after expiry, return `Expired` without starting work. Before expiry,
the store atomically claims the ID for the first accepted payload.
A different payload conflicts. A matching duplicate sees `Pending` during
work or `Saved` with the original receipt after commit. Commit and receipt
are one durable decision. This example assumes accepted writes eventually
commit, even if pending at expiry. Otherwise define a final rejection.
[S59](sources.md#s59)

- On `Saved`, stop. A cleanup problem requires no caller action.
- `StorageUnavailable` guarantees this attempt had no effect. Permit one
  retry within both the caller deadline and the validity window.
- On `Pending`, a lost reply or `OutcomeUnknown`, check status within the
  remaining budget. Use a committed receipt. Poll pending work at most
  twice. Missing, expired or unavailable history yields `Unknown`.
  On unknown status, expiry, conflict or exhausted budget, stop and refer
  the ID to the store for reconciliation. Never infer rejection from absence.

Inject a release error after commit. Expect `Saved`, one draft and the same
receipt on lookup. Repeat with a confirmed pre-acceptance failure. Expect
`StorageUnavailable` and no write. Check diagnostics and recovery in both.
Lose a reply after commit, race matching attempts, vary the payload, and
delay the first request past lookup and expiry. Verify one effect at most.
