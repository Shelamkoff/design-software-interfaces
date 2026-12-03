# Design a bounded reader and parser

This language-neutral example starts with two client journeys and follows
their guarantees to acceptance cases. All declarations and calls are pseudocode.

## Client scenarios

A client already has one record and wants validation. A second client reads
many consecutive records from memory or a borrowed blocking file. It must see
early records before reading the rest of the source and may stop early.
Both clients need the same record grammar.

A record contains one to eight ASCII uppercase letters. A sequence contains
zero or more such records, each terminated by LF. The last record requires LF.
Empty sequences are valid. Empty records, CRLF, and other bytes are invalid.
These clients need sequential reads and block on I/O while consuming a record.
They agree to use a source whose bytes stay stable during traversal. A stream
must support blocking reads and give the parser exclusive use of its cursor
while a traversal is active.

## Specify the observable contract

### Bounded read

- The caller supplies a positive maximum and uses an open source with an
  exclusive sequential cursor during traversal.
- `Bytes` contains one to `limit` bytes and advances the cursor by that amount.
  A short read is allowed when more data remains. An adapter may cap its
  internal request below `limit`. This lets a stream adapter avoid allocating
  the entire caller limit.
- `End` means EOF with no more bytes for this traversal. Repeated reads at EOF
  return `End` while the source stays unchanged. Temporary lack of data in a
  nonblocking source needs a different contract.
- `ReadFailure` reports a read error. The cursor may have partially advanced.
  Callers abandon the traversal and use a new source if they need to restart.
  Byte counts outside the declared positive domain are caller errors. If the
  API admits raw integers, define their validation and effects explicitly.

### Single record and sequence

- `parseRecord` is pure. It returns a value when the supplied bytes meet the
  record grammar and `InvalidRecord` otherwise.
- `parseRecords` creates one traversal. Reads start on consumption. Records
  arrive in input order. Already-emitted values remain valid after subsequent
  reads, failure, or closure.
- Validate the current record at LF. Count only the bytes before its
  delimiter and reject as soon as a ninth byte arrives before LF. At clean
  EOF, an unfinished record is invalid. The first invalid record terminates
  the traversal with `InvalidRecord(number)`, where the number is its
  one-based position. A source failure before termination stops the traversal
  with `ReadFailure`, including if a partial record was awaiting more bytes.
- The parser borrows the source for traversal and leaves it open when the
  consumer stops, including after failure. The caller releases its source.
  While suspended after a yield, the cursor may be ahead of that record because
  the parser can retain the rest of the current chunk. Resumption at a record
  boundary requires a separate cursor contract.
- The parser requests at most 256 bytes per source read. It can retain one
  chunk and a bounded record in progress.
  Parser auxiliary storage is bounded by the chunk and maximum record sizes.
  Storage already owned by the source, values retained by the consumer, and
  runtime allocation overhead have their own bounds.

## Assign roles and ownership

The parser owns record validation and iteration. It can provide two functions
with one grammar because there is no separate parsing extension role. A
shared read role lets memory and stream adapters supply bytes with the same
cursor promises independently of how the caller obtains and closes them.

```text
BlockingByteSource.readAtMost(limit: PositiveByteCount)
  -> Bytes(data) | End | ReadFailure

parseRecord(input: Bytes)
  -> Record | InvalidRecord

parseRecords(source: BlockingByteSource)
  -> SingleUseSequence<Record, InvalidRecord(number) | ReadFailure>
```

Construct a memory source from stable bytes, using owned storage or a documented
immutable input. Construct a stream source around a readable, blocking handle.
Each adapter makes the same byte-read promise for its supported stream type.

Check the composition. The read role allows short nonempty chunks. The parser
assembles bytes across chunk boundaries, stops at EOF or the first failure,
and never needs to close the source. A source with transient empty reads needs
an adapter that can distinguish end of input and support blocking reads.
[Composition](contract-architecture.md#compose-compatible-promises)

## Representative calls

```text
parseRecord(bytes("ABC"))                         -> Record("ABC")
parseRecords(memorySource(bytes("A\nBC\n")))    -> Record("A"), Record("BC"), End
parseRecords(memorySource(bytes("A\nB")))        -> Record("A"), InvalidRecord(2)
```

The stream consumer opens the handle, iterates or stops early, and closes it
in its own cleanup. An in-memory caller can use the same record operations.
Seek, stream creation, framing configuration, and an extension interface for
parsing can be considered when real client scenarios require them.

## Acceptance cases

| Given and when | Observe |
| --- | --- |
| An empty source is consumed | The traversal completes with zero records. The same source stays at EOF. |
| A source can deliver two or more records but returns short reads | The sequence yields each complete record in order, even when a read splits a record or its LF. |
| Eight uppercase letters followed by LF are consumed | The traversal yields one record of eight letters and ends. |
| A second record is missing LF, empty, has CRLF, or contains nine bytes before LF | The first valid result remains usable. The second record fails with `InvalidRecord(2)` and the traversal terminates. |
| An opened stream is wrapped and the returned sequence remains unconsumed | Its cursor stays at its starting point. With a recording source, observe zero read requests. |
| The source fails after at least one result | The earlier result stays usable and the next observation is a read error. |
| The consumer stops after one result | The original handle remains open. A test may observe read-ahead within the documented chunk bound. |
| A conforming adapter receives a large requested maximum on small input | The result respects the maximum and the adapter's own resource policy. Verify any claimed allocation bound with an actual probe. |
| The same source suite runs against memory and blocking stream sources | Both meet read size, cursor progress, EOF, and error semantics. They may choose different valid short-read sizes. |

These cases describe expected observations. For an implementation, use a
controlled source for failure and chunk boundaries, exercise the real borrowed
handle, and measure claimed resource bounds with representative inputs.
[Contract verification](contract-verification.md)

For a concrete runtime check of a bounded read allocation, see the
[PHP stream probe](php.md#php-bounded-stream-reads).
