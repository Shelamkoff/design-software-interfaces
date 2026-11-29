# Worked library design: bounded record parser

This small PHP 8.1+ library demonstrates end-to-end contract design, not a
general-purpose parser or filesystem library.

## Scope and client calls

A client parses one already available record; a second consumes a sequence of
newline-framed records from an in-memory buffer or borrowed blocking
file/memory stream. It must receive early records without loading the whole
source. A record is 1–8 ASCII uppercase letters, without a line terminator.
A sequence contains zero or more records each terminated by LF, including the
last; empty records, CRLF, other bytes and oversized records are invalid.
No encoding conversion, seeking, asynchronous I/O, or recovery after a bad
record is required.

The public surface is a concrete stateless RecordParser with parse and
parseRecords. It needs no separate parser interface because no consumer
needs to substitute parsing policy. ByteSource is an independent role because
two implementations share bounded sequential reads. Source creation and
ownership differ and stay outside the parser. No options or builder are needed
because framing is fixed. Constants and the validation helper remain private.

## Behavioral contract

- parse returns a validated record or InvalidRecord with recordNumber = 1.
- parseRecords returns a lazy, single-traversal iterable with one-based keys;
  reads begin on iteration. Yielded strings are independent values. Empty input
  yields no records; malformed records throw InvalidRecord at their one-based
  position and terminate processing. Prior yielded records remain valid.
- A source returns at most the requested positive number of bytes; empty
  string means EOF, never temporary lack of data. Expected read failures are
  distinct from malformed records. Clients catch ReadFailure regardless of
  implementation; invalid size is an input/programming error. An invalid size
  leaves the cursor unchanged. After an I/O failure the source position may be
  indeterminate or partially advanced; no retry/resumption guarantee is made.
  Abandon that traversal and let the caller decide whether to reopen the source.
- The parser borrows the source. It never closes or seeks it. Clients retain
  an open readable blocking source during iteration, avoid other cursor
  changes, and release it when finished, including failure or early stop.
  Reads may advance the source ahead of the last yielded record by up to the
  current chunk; resumption at the record boundary is not promised.
- The parser's own auxiliary storage is bounded independently of sequence
  length: O(chunk size + maximum record size), with a constant number of
  temporary buffers and values. The configured chunk is 256 bytes and an
  overlength record is rejected after its ninth byte. This does not bound the
  source's storage, caller-retained values, allocator/regex/stream overhead,
  or transient allocations in the runtime. It is a source-based asymptotic
  guarantee, not a measured memory limit or benchmark. A conforming ByteSource
  honors its bounded read contract.

## Implementation

The stream adapter is scoped to borrowed readable blocking file/memory streams.
It does not promise behavior for custom wrappers, concurrent external stream
mutation, or arbitrary user-installed error handlers. Plain file/memory streams need not report a blocked metadata field; an
explicit false is rejected. It translates false, no-progress, and ErrorException
from fread without swallowing programming
errors. PHP has no native resource property type, so creation validates mixed.

<!-- example: php-record-parser -->
```php
<?php
declare(strict_types=1);

interface ReadFailure extends Throwable {}

final class StreamReadFailure extends RuntimeException implements ReadFailure {}

final class InvalidRecord extends RuntimeException
{
    public function __construct(public readonly int $recordNumber)
    {
        parent::__construct('Invalid record ' . $recordNumber);
    }
}

interface ByteSource
{
    /**
     * Read 1..$maxBytes bytes, or '' only at EOF.
     * Advance the cursor by the bytes returned.
     * @throws InvalidArgumentException for maxBytes < 1
     * @throws ReadFailure for an expected read failure
     */
    public function read(int $maxBytes): string;
}

final class StringSource implements ByteSource
{
    private int $offset = 0;

    public function __construct(private readonly string $bytes) {}

    public function read(int $maxBytes): string
    {
        if ($maxBytes < 1) {
            throw new InvalidArgumentException('Expected positive byte count.');
        }
        $part = substr($this->bytes, $this->offset, $maxBytes);
        $this->offset += strlen($part);
        return $part;
    }
}

final class StreamSource implements ByteSource
{
    /** @param resource $stream Borrowed readable blocking file/memory stream. */
    public function __construct(private readonly mixed $stream)
    {
        if (!is_resource($stream) || get_resource_type($stream) !== 'stream') {
            throw new InvalidArgumentException('Expected open stream.');
        }
        $meta = stream_get_meta_data($stream);
        if (($meta['blocked'] ?? true) === false ||
            !(str_starts_with($meta['mode'], 'r') || str_contains($meta['mode'], '+'))) {
            throw new InvalidArgumentException('Expected readable blocking stream.');
        }
    }

    public function read(int $maxBytes): string
    {
        if ($maxBytes < 1) {
            throw new InvalidArgumentException('Expected positive byte count.');
        }
        if (!is_resource($this->stream)) {
            throw new StreamReadFailure('Stream is closed.');
        }
        try {
            $part = @fread($this->stream, $maxBytes);
        } catch (ErrorException $error) {
            throw new StreamReadFailure('Read failed.', 0, $error);
        }
        if ($part === false || ($part === '' && !feof($this->stream))) {
            throw new StreamReadFailure('Read failed or made no progress.');
        }
        return $part;
    }
}

final class RecordParser
{
    private const MAX_RECORD_BYTES = 8;
    private const CHUNK_BYTES = 256;

    /** @throws InvalidRecord */
    public function parse(string $record): string
    {
        return $this->validate($record, 1);
    }

    /**
     * @return iterable<int, string> Single traversal, one-based record keys.
     * @throws InvalidRecord during iteration
     * @throws ReadFailure during iteration
     */
    public function parseRecords(ByteSource $source): iterable
    {
        $record = '';
        $number = 1;
        while (($chunk = $source->read(self::CHUNK_BYTES)) !== '') {
            for ($i = 0, $length = strlen($chunk); $i < $length; ++$i) {
                if ($chunk[$i] === "\n") {
                    yield $number => $this->validate($record, $number);
                    ++$number;
                    $record = '';
                } else {
                    $record .= $chunk[$i];
                    if (strlen($record) > self::MAX_RECORD_BYTES) {
                        throw new InvalidRecord($number);
                    }
                }
            }
        }
        if ($record !== '') {
            throw new InvalidRecord($number); // Missing final LF.
        }
    }

    private function validate(string $record, int $number): string
    {
        if (strlen($record) > self::MAX_RECORD_BYTES ||
            preg_match('/\A[A-Z]+\z/', $record) !== 1) {
            throw new InvalidRecord($number);
        }
        return $record;
    }
}
```

## Consumer calls and contract verification

Typical calls (illustrative pseudocode):

```text
parser.parse("ABC")                         -> "ABC"
parser.parseRecords(StringSource("A\nB\n")) -> [1 => "A", 2 => "B"]
parser.parseRecords(StreamSource(handle))   -> same record contract
```

The stream caller closes handle in its own finally block after iteration or
abandonment. It must not reuse a partially consumed source as if the cursor
were positioned at the last emitted record.

Shared source checks: bounded reads, partial final read, repeat EOF, invalid
size without cursor advancement, and identical record parsing. Parser checks:
empty input, malformed and oversized records, missing LF, chunk boundary,
partial results before failure, deferred I/O failure, no eager read, and
early termination without closing the borrowed stream.

Use these scenarios to verify an implementation. The
[source repository's development runner](https://github.com/Shelamkoff/design-software-interfaces/blob/master/tests/check_examples.py)
extracts this example and exercises them; the installable skill intentionally
does not include that runner or the repository tests. For independent
verification, use the matching source revision and its
[development check instructions](https://github.com/Shelamkoff/design-software-interfaces#development-checks).

If a future client needs another encoding, resumption, or nonblocking I/O,
first establish the changed contract; do not silently reinterpret EOF or
modify current result/error semantics. A separate role or version may be
appropriate. Compare [API surface design](api-surface-design.md),
[Extensibility](extensibility.md), and [Contracts](contracts-compatibility.md).
