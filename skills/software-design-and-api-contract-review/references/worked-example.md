# Design a bounded reader and parser

## Client scenarios

One client validates a single record. Another consumes a sequence from
memory or a borrowed blocking file. It may stop early and accepts up to
one chunk of read-ahead. Both use the same grammar.

## Specify the observable contract

### Bounded read

- `readAtMost(limit)` requires a positive maximum and exclusive sequential
  access to an open blocking byte source.
- `Chunk` lends a read-only view of one to `limit` bytes and advances the
  cursor by that amount. The view stays valid until the next read attempt,
  cursor repositioning if supported, or source closure. A caller that needs
  the bytes longer takes an owned copy. An adapter can return a short chunk
  and cap its own allocation.
- `End` means EOF with no more bytes for this traversal. Repeated reads at EOF
  return `End` while the source stays unchanged. Temporary lack of data in a
  nonblocking source needs a different contract.
- `ReadFailure` reports a read error. The cursor may have partially advanced.
  Callers abandon the traversal and use a new source if they need to restart.
  Byte counts outside the declared positive domain are caller errors. If the
  API admits raw integers, define their validation and effects explicitly.

### Single record and sequence

- `parseRecord` is pure. One to eight ASCII uppercase letters without LF
  yield an independent `Record`. All other inputs yield `InvalidRecord`.
  A sequence contains zero or more such records, each terminated by LF.
  Empty records and CRLF are invalid.
- `parseRecords` creates one traversal without reading or taking the cursor.
  The first `next()` on a fresh traversal starts the exclusive borrow.
  The caller serializes calls and keeps the source open and stable during
  the borrow. Records arrive in input order as independent values.
- Validate the current record at LF. Count only the bytes before its
  delimiter and reject as soon as a ninth byte arrives before LF. At clean
  EOF, an unfinished record is invalid. The first invalid record terminates
  the traversal with `InvalidRecord(number)`, where the number is its
  one-based position. A source failure before termination stops the traversal
  with `ReadFailure`, including if a partial record was awaiting more bytes.
- End of input, failure, or an explicit `close()` ends the borrow and leaves
  the source open. `close()` is idempotent, including before the first read.
  The caller closes the traversal when stopping early and releases the source
  separately. Report a failure once. After failure, `End`, or `close()`,
  every `next()` returns `End` without reading or borrowing again. This
  signals exhaustion. A consumer must still handle the original error.
- Each source read requests at most 256 bytes. After finding a record's LF,
  return that record before requesting another chunk. At that yield, the
  logical cursor may be up to 255 bytes past the LF within the current chunk.
  Closing the traversal discards any unconsumed bytes in that chunk and leaves
  the cursor at its current position. Resumption at a record boundary needs a
  separate cursor contract.
- The parser retains at most one borrowed chunk and one bounded record in progress.
  This bounds byte buffers. An exact one-based record position also requires
  a counter. For an unrestricted sequence its size grows logarithmically with
  the record number. For fixed storage, specify the supported maximum and
  what happens at that boundary before promising a fixed total memory bound.
  Storage already owned by the source, values retained by the consumer, and
  runtime allocation overhead have their own bounds.

See the [client scenarios](#client-scenarios), [signatures](#assign-roles-and-ownership),
[calls](#representative-calls), [acceptance cases](#acceptance-cases) and [adapter](#bounded-adapter).

## Assign roles and ownership

The parser owns record validation and iteration. It can provide two functions
with one grammar because there is no separate parsing extension role. A
shared read role lets memory and stream adapters supply bytes with the same
cursor promises independently of how the caller obtains and closes them.

```text
BlockingByteSource.readAtMost(limit: PositiveByteCount)
  -> Chunk(view: BorrowedBytes) | End | ReadFailure

parseRecord(input: Bytes)
  -> Record | InvalidRecord

parseRecords(source: BlockingByteSource) -> RecordTraversal
RecordTraversal.next() -> Record | End | InvalidRecord(number) | ReadFailure
RecordTraversal.close() -> Unit
```

Construct a memory source from stable bytes, using owned storage or a documented
immutable input. Use a readable blocking source that preserves the input bytes
without newline translation or decoding. A text-mode source that turns CRLF
into LF changes which sequences this parser accepts.
Each adapter makes the same byte-read promise for its supported stream type.

The parser consumes each borrowed view before the next read and retains owned
bytes for any unfinished record. It can interpret short chunks and leaves the
source open. To use a nonblocking source here, an adapter must distinguish
temporary absence from EOF and supply blocking reads.
[Composition](contract-architecture.md#compose-compatible-promises)

## Representative calls

```text
parseRecord(bytes("ABC"))                         -> Record("ABC")
traversal = parseRecords(memorySource(bytes("A\nBC\n")))
traversal.next()                                  -> Record("A")
traversal.next()                                  -> Record("BC")
traversal.next()                                  -> End
```

The stream consumer opens the handle. Cleanup closes the traversal, then
the handle.

## Acceptance cases

| Given and when | Observe |
| --- | --- |
| `parseRecord` receives `A` or `ABCDEFGH` | Return the corresponding independent record, without requiring LF. |
| `parseRecord` receives empty bytes, `ABCDEFGHI`, `a`, or `A\n` | Return `InvalidRecord`. The sequence `A\n` yields one record. |
| After clean end, either failure, or early close, call `next()` twice and close again | Both calls return `End`. No new I/O or cursor movement occurs. Prior records remain usable. |
| An empty source is consumed | The traversal completes with zero records. The same source stays at EOF. |
| A source can deliver two or more records but returns short reads | The sequence yields each complete record in order, even when a read splits a record or its LF. |
| Eight uppercase letters followed by LF are consumed | The traversal yields one record of eight letters and ends. |
| A second record is missing LF, empty, has CRLF, or contains nine bytes before LF | The first valid result remains usable. The second record fails with `InvalidRecord(2)` and the traversal terminates. |
| An opened stream is wrapped and the traversal has yet to advance | Its cursor stays at its starting point. With a recording source, observe zero read requests. |
| The whole source `A\nB\n` arrives in one chunk and the caller takes one step | It receives `A` after one read. The cursor is at byte 4, two bytes past the returned record's LF. |
| A read fails after a result and with no additional complete record buffered | The previous result stays usable. The traversal observes `ReadFailure` and releases its borrow. |
| A source reuses its buffer across short reads | An emitted record and an unfinished record assembled across reads retain their correct bytes. |
| The caller closes a fresh traversal twice and calls `next()` | The result is `End`. The source remains open and unread. |
| A source delivers a ninth byte before LF and would fail on the next read | Report the invalid record without requesting the next chunk. |
| The caller closes the traversal twice after one result | The borrow ends. The source stays open without rewinding, and the caller can use the cursor again. |
| A conforming adapter receives a large requested maximum on small input | The result respects the maximum and the adapter's own resource policy. Verify any claimed allocation bound with an actual probe. |
| The same source suite runs against memory and blocking stream sources | Both meet read size, cursor progress, EOF, and error semantics. They may choose different valid short-read sizes. |

These cases describe expected observations. For an implementation, use a
controlled source for failure and chunk boundaries, exercise the real borrowed
handle, and measure claimed resource bounds with representative inputs.
[Contract verification](contract-verification.md#derive-acceptance-cases)

## Bounded adapter

For a blocking source with distinct data, end and error outcomes, cap the
request before allocating. A positive maximum is a precondition here.

```text
readAtMost(limit):
    n = min(limit, 256)
    match source.readBytes(n):
        Data(bytes) when 1 <= size(bytes) <= n -> Chunk(bytes)
        CleanEnd -> End
        Error or Data(other) -> ReadFailure
```

Verify that the source distinguishes EOF from errors. Use byte-preserving
mode. Feed the literal bytes `A CR LF` through the adapter and verify the
parser rejects the record. Newline conversion would hide the invalid CR.
Test a huge limit on a tiny source, a short read, an
empty result without confirmed EOF and a read error. Inspect requested sizes
and measure allocations separately. The adapter borrows the source.
