# Review an implementation

## Review a change

For a diff, compare the same call before and after the change. Attribute
existing problems separately. For a specification, trace the client using
only documented promises. A missing implementation limits what you can prove.
Use the [review labels and impact scale](../SKILL.md#review).

### Code under review

The export API promises every row exactly once, in order, from a fixed
snapshot. Tokens advance even across empty pages. Only `End` completes a
scan. The exporter owns its cursor and must release it on every exit.
`page` borrows the cursor. Rows are immutable values. Calls are serialized.

```text
export(query, sink):
    cursor = open(query)
    token = First
    while token != End:
        rows, token = page(cursor, token)
        if rows.empty: break          // added in this change
        sink.append(rows)             // can raise SinkFull
    cursor.close()                    // moved out of finally
    return Complete
```

### Findings

**High · defect — a successful export can omit rows.** The new break lets
`([], t1)` return `Complete` before the exporter sees `([A], End)`.
A client publishing on success silently publishes an incomplete snapshot.
Skip the append on an empty page and continue with the returned token.
Replay both pages and expect exactly `[A]`. Also check `([], End)` finishes.

**Medium · defect — a rejected batch leaves a cursor open.** If the sink
raises `SinkFull`, control skips `cursor.close()`. A worker can accumulate
unreleased cursors. Restore scoped cleanup after successful acquisition.
Inject the rejection, observe the same failure and one close. Keep a
successful run as a control.

### Open questions

**Risk · potentially High — duplicate rows on restart.** If the worker
replays a partial export into an append-only sink, it can publish rows
twice. Check the worker's retry policy and whether it discards staging
data. Restart into a fresh staging area if needed. Fail after one batch,
then complete a retry and count each published row.

**Gap · potentially Medium — what if closing also fails?** The release
obligation leaves error precedence open. If the worker recovers
by handling `SinkFull`, preserve that signal and report cleanup separately.
Check the actual [failure contract](failure-contracts.md#errors-and-effects)
before changing published behavior.

### Dismissed candidate

Passing rows to the sink shares values. The client can retain those immutable
rows without changing the snapshot. Copying them would solve no demonstrated
problem. Reopen this question if the provider lends reusable storage.

These conclusions follow from the snippet. The checks above are proposed.
In a real review omit dismissed candidates unless they resolve a disputed
claim, and report only what the inspected paths support.
