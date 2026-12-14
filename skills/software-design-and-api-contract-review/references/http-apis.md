# Review network API contracts

## Review an endpoint

For a REST review, pick a caller journey through the changed operations.
For a broad review, inventory the requested surface and say which paths
were traced. If no schema or code is available, ask for a representative
request, response and intended effect before claiming a defect.

Trace a real request through the router, handler, storage and client decoder
where available. Compare the published method, path, parameter serialization,
media type and body with the actual status, headers, body and durable effect.
Include one failure that changes the caller's next step. A safe method such
as GET must not ask for a domain change. A `202` acknowledges acceptance.
If completion matters, show how the caller learns the final outcome.
A `204` carries no body. Check clients that always try to decode JSON.
[HTTP semantics](sources.md#s69)

Use the project's OpenAPI version and schema dialect. Resolve relevant
references and parameter overrides. Match the exact status before a range,
then fall back to `default` where supported. Distinguish an optional property from a nullable one.
For example, if the schema requires a string `id` on `201` but the handler
returns `{}`, replay the response through the released SDK. A schema
violation is established even if that client tolerates it. Check generated
names and old clients separately when changing `operationId` or enums.
[S71](sources.md#s71) [Version pairs](contracts-compatibility.md#data-across-versions)

Map errors to actions using stable fields. With Problem Details, check
the problem type and HTTP status at the boundary. Keep human-readable detail
out of branching logic. [S63](sources.md#s63)

For writes check [preconditions](#conditional-writes) and
[repeat effects](async-contracts.md#retrying-an-intent). For collections
follow the [cursor](api-surface-design.md#pagination). Check
[throttling](#rate-limits) or [event delivery](#webhooks) only where relevant.

## Conditional writes

For optimistic locking, identify which changes invalidate a client's edit.
A strong ETag for a selected representation must cover those changes to serve
as the version guard. Otherwise choose a revision that does. Compare and
write atomically at the authority, including competing writers.

```text
A and B read /drafts/7  -> ETag: "v1"
A sends If-Match: "v1" -> commits title A, current tag becomes "v2"
B sends If-Match: "v1" -> 412, title A remains
```

Use different edits. Hold both requests at the write boundary, let either
win and check that only its effect survives. Treat the new tag as opaque
unless the service promises a particular format. Re-read and merge or present
the conflict before resubmitting. Automatically substituting the latest
tag can overwrite the winning edit.

`If-Match` compares entity tags strongly. A weak tag cannot match and `*`
only tests existence. A false condition forbids performing the method.
Expect `412` for this stale edit. HTTP also allows success for an apparently
already applied change under §13.1.1. A policy requiring preconditions can
use `428` for a missing one. Distinguish a separate domain conflict such as
a taken name (`409`). [S69](sources.md#s69) [S72](sources.md#s72)

## Rate limits

Identify who shares the quota, what consumes it, the time window or refill
rule and what happens to refused work. With `429`, `Retry-After` is optional
and may be an HTTP date or delay in seconds. Respect the indicated wait
within the remaining deadline. Stop if it cannot fit. With no usable hint,
follow the service's bounded backoff policy. Apply the same budget across
SDK and application retries. [S69](sources.md#s69) [S72](sources.md#s72)

A delay grants no guarantee about duplicate effects. Retry an unsafe write
only with evidence that it can safely be repeated. With a fake clock test
the last permitted call, first rejection, missing hint and a delay longer
than the budget. Check independent quota scopes as a control.

## Webhooks

Read the provider's delivery terms. Separate the event identity from each
delivery attempt. Define the acknowledgement deadline, retry horizon,
ordering, replay and payload version. OpenAPI can describe the request and
response. Delivery policies still need evidence. [S71](sources.md#s71)
[One provider's rules](sources.md#s75)

If acknowledgement promises durable acceptance, persist the event before
acknowledging and arrange recovery of unfinished work. Deduplicate by scoped
event ID for the promised window. Couple the decision to the protected effect
or pass a stable intent to an idempotent downstream operation. Marking an
event done before the effect can lose it. Marking it afterward alone can
repeat it. [S33](sources.md#s33) [S59](sources.md#s59)

Lose the acknowledgement, redeliver concurrently and restart between
acceptance and processing. Check one promised effect, then a different event
on the same object. Deliver an older revision last and verify the agreed
ordering or reconciliation policy.

## GraphQL

Replay an existing operation with its variables against the proposed schema.
Check omission, explicit null, defaults, required arguments and generated
consumers of new enum or union members. Separate request errors (no `data`)
from execution errors (`errors` with possibly partial or null `data`).
Trace the error path through non-null fields to the nearest nullable
position or the root. [S73](sources.md#s73)

For nullable `order` with `total: Money!`, fail the total resolver.
Expect a null order and an error path of `["order", "total"]` for that
unaliased root selection. Check that an independent successful sibling remains
usable. HTTP success alone cannot establish field success or mutation rollback.

## gRPC

Check the service and method, unary or streaming shape, message presence,
field numbers and client handling of final status. Exercise old generated
clients against the new service. Preserve field numbers and reserve deleted
ones. Check JSON relays separately. [S68](sources.md#s68)

For a stream, fail after a delivered prefix. Decide whether callers can use
it and where resumption begins. For a write, delay the reply until after the
client deadline. `DEADLINE_EXCEEDED` can accompany a committed effect.
Check downstream time budgets, cancellation and configured retries against
the [intent policy](async-contracts.md#retrying-an-intent).
[S74](sources.md#s74)
