# Design a component contract

Check the actual framework's scheduling and cleanup guarantees.

## Choose observable capabilities

- **Inputs.** Document required props, defaults, valid combinations, how updates
  take effect, and whether a mutable input is borrowed, copied, or shared.
  Consider existing hosts when introducing a new prop or default.
- **Events.** Record what causes an event, its required payload, when it is
  visible relative to state changes, and whether it can repeat. Establish
  how the component handles a listener that updates or disposes it.
- **Exposed methods.** Add a method for a supported imperative host action.
  Define its usable states and what callers observe after disposal.
- **Work and lifetime.** Decide whether work is scoped to the instance, its
  current input, or a shared provider. Define freshness and late completion.
  Identify the owner of cancellation, unsubscription, and cleanup.

See [the preview API](#worked-example-with-deferred-rendering),
[its transitions](#define-the-lifecycle-and-race-outcomes) and
[host tests](#verify-through-the-host-boundary).

## Worked example with deferred rendering

A host embeds a document preview. It changes the desired document when a user
makes a selection. The host needs a notification when the active preview is
ready or unavailable. The toolbar can focus the preview or retry a failed load.

```text
PreviewProps = { documentId: DocumentId }
PreviewEvent = Ready(documentId) | Unavailable(documentId)
PreviewHandle.focus() -> Focused | NotAvailable
PreviewHandle.retry() -> Started | NotAvailable
```

Mounting starts a load for the supplied document ID and gives the host a
handle for this instance. Changing the ID loads the new document. Repeating
the ID leaves the current load or result in place. After failure the host
can request a new attempt with `retry()`. A shared provider must support
that fresh attempt even if it caches failures.

The previous preview may remain visible until a replacement or placeholder
commits. Only the current, visibly committed preview accepts focus.
A `Ready` listener can use the handle immediately if the target is available.
All failures use the same fallback in this host.

## Define the lifecycle and race outcomes

Model updates, completions, and disposal as ordered transitions in the host's
execution context. Apply the result only while both the mounted instance and
its request generation are current. Two requests for document A in an A–B–A
sequence have different generations. Enter loading before starting provider
work. The provider owns shared work and the preview owns its waits.

| Given | Event | Required observation |
| --- | --- | --- |
| Any mounted state | A different document is assigned | Retire the earlier generation, including any queued render, and start loading the new document. |
| Mounted and unavailable | Host calls `retry()` | Retire the failed generation and any queued event, start a fresh load for the current ID and return `Started`. |
| Loading, rendering, ready or disposed | Host calls `retry()` | Return `NotAvailable` without starting work. |
| Current request is loading | The current load succeeds | Stage the render for this generation. The host may defer committing it. |
| Current render is staged | Its result commits to the visible view | Enter the ready state. Once the result is visible, deliver one `Ready` while the generation remains current. |
| Current request is loading or its render is staged | The load or render fails | Enter the unavailable state. Deliver one `Unavailable` while the generation remains current. |
| A request was replaced or the instance is disposed | An earlier load or queued render settles | The retired generation causes no new host-visible update or event. Handle errors and release owned resources according to their contracts. |
| Any mounted state | Host unmounts | Mark the instance disposed and release its owned subscriptions or waits. A listener already entered may finish. Later completions cannot begin a new listener call. |
| Ready and focus target available | Host calls `focus()` | Focus the active target and return `Focused`. |
| Loading, rendering, unavailable, disposed, or target unavailable | Host calls `focus()` | Return `NotAvailable`. The call leaves current focus alone. |

Retire a generation on replacement even if cancellation cannot stop the remote
work. Cancel owned work when supported. With shared work, detach the instance's
waiter and leave other consumers' promises intact. Guard the visible commit
and event delivery against the current generation. Delivery may follow
immediately once the result is visible. If the host defers either step or
invokes foreign code between them, check the generation again at the next
step. An event still queued when its generation is retired is discarded.
This example assumes a single host listener. Record the terminal event
before invoking it. A listener can call `retry()` from `Unavailable`.
It can also change props or unmount the component.
For multiple listeners, specify whether retirement stops a dispatch already
in progress and check what the host's dispatcher can guarantee. [Async contracts](async-contracts.md#state-transitions-and-failure)

## Verify through the host boundary

- Mount with A, resolve A, and observe a visible A preview and exactly one
  `Ready(A)`. Check that the ordinary focus use case works.
- Start A, switch to B, resolve B, then resolve or reject A. Observe only B's
  completion and appearance. Repeat with A–B–A and deliver the first A last.
- Switch from a ready A to B while the host delays its next commit. Even if A
  stays visible, the handle returns `NotAvailable` until B commits.
- Resolve A and hold its render before the visible commit. Supersede A or
  unmount, then release the queued work. Verify that A cannot commit or emit
  an event. In the active case, verify that `Ready` occurs after the commit.
  If notification is deferred, also retire the generation between a valid
  commit and event delivery and verify that the queued event is discarded.
- Fail the current load, then in a separate run fail the current render.
  Expect one `Unavailable`, no `Ready`, and `NotAvailable` from focus.
  Repeat the current identifier and verify that it starts no new load.
- From `Unavailable(A)`, retry twice while the provider defers completion.
  Expect `Started`, then `NotAvailable`, one new load and no focus yet.
  Commit its successful result and observe one `Ready(A)`. Check no new
  load for a retry when ready or disposed. In a separate run, supersede
  the retry before commit and verify silence from that attempt.
- Unmount during a load and settle it afterward. Observe release of the
  instance's wait handle and silence at the host boundary. With a second
  consumer of shared work, verify its result remains available.
- Have the host unmount from within `Ready`. Verify cleanup and absence of
  new notifications after disposal. Invoke the retained handle and verify
  `NotAvailable`.
- If an optional prop is added, exercise old callers without the prop and
  verify the old default result, event behavior, and ownership guarantees.

Use controllable dependencies to choose completion order. These cases test
the host's expectations independently of the component's private state names
or rendering implementation. [Contract verification](contract-verification.md#derive-acceptance-cases)
