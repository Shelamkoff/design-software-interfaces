# PHP examples and caveats

Examples use PHP 8.1+ unless marked 8.2, 8.4 or 8.5. Verify the project minimum and runtime. Each code block is independent; storage and concurrency guarantees are limited to the shown scenario. See [State-leak audit](../../skills/software-design-and-api-contract-review/references/state-leak-audit.md) for ownership probes and [sources](sources.md) for language rules.

## Contents

- [PHP: a complete operation instead of arbitrary writes](#php-a-complete-operation-instead-of-arbitrary-writes)
- [PHP: a domain parameter made from two values](#php-a-domain-parameter-made-from-two-values)
- [PHP: incoming and outgoing mutable aliases](#php-incoming-and-outgoing-mutable-aliases)
- [PHP: array copies and shallow clones](#php-array-copies-and-shallow-clones)
- [PHP: compatibility surface](#php-compatibility-surface)
- [PHP: property contracts and clone overrides](#php-property-contracts-and-clone-overrides)
- [PHP: composite and intersection contracts](#php-composite-and-intersection-contracts)
- [PHP: contract exceptions](#php-contract-exceptions)
- [PHP: a typed lookup with a runtime check](#php-a-typed-lookup-with-a-runtime-check)
- [PHP: bounded stream reads](#php-bounded-stream-reads)

## PHP: a complete operation instead of arbitrary writes

Making a stock field private and adding an unrestricted setter is insufficient.
The caller needs a valid state transition, and the object must protect its local
invariant. This standalone PHP 8.1+ example performs one in-memory operation:

<!-- example: stock -->
```php
<?php
declare(strict_types=1);

final class Stock
{
    private int $available;

    public function __construct(int $available)
    {
        if (isset($this->available)) {
            throw new LogicException('Stock is already initialized.');
        }
        if ($available < 0) {
            throw new InvalidArgumentException('Stock cannot be negative.');
        }
        $this->available = $available;
    }

    public function available(): int
    {
        return $this->available;
    }

    public function reserve(int $quantity): void
    {
        if ($quantity <= 0) {
            throw new InvalidArgumentException('Quantity must be positive.');
        }

        if ($quantity > $this->available) {
            throw new DomainException('Insufficient stock.');
        }

        $this->available -= $quantity;
    }
}
```

`available()` is a useful query; `reserve()` validates the complete transition.
A rejected call leaves state unchanged. Scalar coercion depends on the
[calling file](https://www.php.net/manual/en/language.types.declarations.php#language.types.declarations.strict).
Validate external input before constructing domain arguments.
This example explicitly chooses one-time
construction: PHP permits calling a public constructor as a method, so validating
before assignment and rejecting reinitialization protects this lifecycle too.
Do not add such guards indiscriminately; first establish whether reinitialization
is supported, whether failure can leave an existing object invalid, and which
construction paths the project supports. This does not provide atomicity across
processes: a real store needs a transaction or conditional write and a conflict
policy. If callers need to manage the reservation afterward, the operation might
return a `Reservation` instead of `void`. The existence of `Stock` does not itself
justify a separate interface.

## PHP: a domain parameter made from two values

A shared invariant can justify a type even for two parameters. This PHP 8.2+
declaration represents a nonempty, half-open interval of instants `[from, to)`:

<!-- example: date-range -->
```php
<?php
declare(strict_types=1);

final readonly class DateRange
{
    private DateTimeImmutable $from;
    private DateTimeImmutable $to;

    public function __construct(DateTimeInterface $from, DateTimeInterface $to)
    {
        $ownedFrom = DateTimeImmutable::createFromInterface($from);
        $ownedTo = DateTimeImmutable::createFromInterface($to);
        if ($ownedFrom >= $ownedTo) {
            throw new InvalidArgumentException('Expected from < to.');
        }
        $this->from = $ownedFrom;
        $this->to = $ownedTo;
    }

    public function from(): DateTimeImmutable
    {
        return DateTimeImmutable::createFromInterface($this->from);
    }

    public function to(): DateTimeImmutable
    {
        return DateTimeImmutable::createFromInterface($this->to);
    }
}

// Usage sketch; $reporter and its methods are not implemented here.
// $reporter->sales(period: new DateRange(from: $from, to: $to));
```

Public value components can preserve encapsulation. Calendar dates require a
different contract and boundary rules; a date need not have a time zone
[S31](sources.md#s31). A zone and conversion rules become necessary when mapping
local dates or times to instants. Do not treat this as a universal model of dates.

This example promises independently owned endpoint values. Normalize the retained
representation before checking its invariant, and return independent date values
at the output boundary. Ordinary DateTimeImmutable modification methods return
new values, but its public constructor can also be called again on an existing
date object; relying only on the type and readonly properties would not protect
this stronger ownership promise. PHP's readonly restriction protects the slots,
not arbitrary behavior of their contents [S17](sources.md#s17),
[S34](sources.md#s34). This is a supported-client contract, not a claim of
isolation from reflection, crafted serialization, or hostile code in the same
process. If independent endpoint ownership is not required, sharing an
appropriately immutable value may be cheaper. See the next example for the
general input/output alias distinction.

## PHP: incoming and outgoing mutable aliases

Suppose a deadline must capture its supplied date and remain stable. This PHP
8.1+ implementation breaks that promise in both directions:

<!-- example: leaky-deadline -->
```php
<?php
declare(strict_types=1);

final class LeakyDeadline
{
    public function __construct(private readonly DateTime $dueAt)
    {
    }

    public function dueAt(): DateTime
    {
        return $this->dueAt;
    }
}

$input = new DateTime('2030-01-01T00:00:00+00:00');
$deadline = new LeakyDeadline($input);
$input->modify('+1 day');                  // Incoming alias changes stored state.
$deadline->dueAt()->modify('+1 day');      // Outgoing alias changes stored state.
echo $deadline->dueAt()->format('Y-m-d');   // 2030-01-03
```

Ordinary PHP object assignment, arguments, and returns copy an object identifier;
they do not clone the object. This sharing does not require PHP's `&` reference
operator [S34](sources.md#s34). `private readonly` protects access and reassignment
of the property, not mutation of the stored date [S17](sources.md#s17).

For this contract, capture an immutable date value on intake and return an
independent date value. This separate PHP 8.1+ example isolates both boundaries:

<!-- example: deadline -->
```php
<?php
declare(strict_types=1);

final class Deadline
{
    private readonly DateTimeImmutable $dueAt;

    public function __construct(DateTimeInterface $dueAt)
    {
        $this->dueAt = DateTimeImmutable::createFromInterface($dueAt);
    }

    public function dueAt(): DateTimeImmutable
    {
        return DateTimeImmutable::createFromInterface($this->dueAt);
    }
}

$input = new DateTime('2030-01-01T00:00:00+00:00');
$deadline = new Deadline($input);
$input->modify('+1 day');
$later = $deadline->dueAt()->modify('+1 day'); // Creates a different date value.
echo $deadline->dueAt()->format('Y-m-d');      // 2030-01-01
```

`createFromInterface()` creates a new immutable date with the input's date, time,
and zone information; `modify()` returns a new date value [S34](sources.md#s34).
The getter's additional copy makes independent result identity explicit. Sharing
an immutable value can also be sufficient when its supported operations and the
contract justify that choice. For mutable values, copying only in the getter
leaves the incoming alias; copying only in the constructor leaves an outgoing
alias. If mutation or shared identity is intentional, specify that contract
rather than applying this snapshot policy automatically.

## PHP: array copies and shallow clones

Array value copying does not clone object elements. Object cloning is shallow
unless the type defines the required copying behavior. Explicit references inside
an array can also survive an ordinary copy [S34](sources.md#s34). This standalone
PHP 8.1+ probe distinguishes these cases:

<!-- example: php-copy -->
```php
<?php
declare(strict_types=1);

$stored = [
    'label' => 'Original',
    'dueAt' => new DateTime('2030-01-01T00:00:00+00:00'),
];
$copy = $stored;
$copy['label'] = 'Local';          // $stored['label'] remains 'Original'.
$copy['dueAt']->modify('+1 day');  // Both arrays still refer to the same date.

$box = new stdClass();
$box->dueAt = $stored['dueAt'];
$clonedBox = clone $box;
$clonedBox->dueAt->modify('+1 day'); // The original box's date changes too.

$quantity = 1;
$withReference = ['quantity' => &$quantity];
$referenceCopy = $withReference;
$referenceCopy['quantity'] = 9;    // Also sets $quantity and $withReference['quantity'].
```

Do not flag every returned PHP array as mutable shared state. Ordinary scalar
and nested-array values without `&` references retain value semantics; trace
objects, resources, and explicit references within them. For the date example,
mapping to immutable date values or scalar output can provide the required
snapshot. A blanket `clone`, recursive copy, or serialization round trip is not a
general ownership policy: inspect nested identities, resources, clone hooks, and
the promised behavior. PHP 8.3+ permits readonly-property reinitialization during
`__clone()`, while PHP 8.4+ forbids indirect modification such as acquiring a
reference to that property during the hook. Do not assume an arbitrary deep-copy
hook is legal on the minimum supported version [S17](sources.md#s17).

## PHP: compatibility surface

- Language-interface methods are public. In PHP 8.4+, interfaces can also declare
  public property read/write requirements; they are not limited to methods
  [S16](sources.md#s16).
- Preserve parameter names when implementing public interfaces. PHP permits
  different names, but named calls can break. Renaming `$key` to `$id` is not
  necessarily an internal refactoring [S16](sources.md#s16).
- Adding a required method requires implementations to provide it. Even an
  optional new parameter on a PHP interface method can make old implementations
  with shorter signatures incompatible. Consider a separate interface for an
  independent capability, and check callers and implementers [S16](sources.md#s16).
- Avoid constructors in behavioral interfaces unless creation is part of their
  purpose. A factory can express a necessary creation contract while leaving
  implementation assembly flexible.
- PHP 8.4+ `private(set)` limits writes, not necessarily reads. A public value with
  restricted assignment is different from a fully hidden property, and a mutable
  referenced object still needs ownership analysis [S18](sources.md#s18).
- PHP 8.4+ property hooks can make a read/write look like ordinary property access
  while executing behavior. Specify costs, effects, failure, reference access,
  and invariants as for methods. An interface get-only property requires public
  reading, not a guarantee that every implementation is immutable; a set
  requirement grants public writing. A get-only abstract/virtual property may be covariant, a set-only property
  contravariant; a property with both operations is invariant. A concrete
  read/write property satisfying a get-only interface does not become covariant
  for subsequent inheritance. Check hook and readonly restrictions in the
  selected version [S16](sources.md#s16), [S43](sources.md#s43).
- PHP 8.5+ clone with property overrides (clone($object, [...])) can replace
  readonly slots on the new instance, subject to property visibility. Overrides
  occur after __clone(); constructor validation and validation performed only in
  __clone() cannot establish the validity of the final override combination.
  Validate the complete prospective state before cloning or use an appropriate
  checked construction path. Overrides are assigned in array iteration order;
  setters and magic __set can run during assignment. Review intermediate-state
  observation and side effects rather than assuming the whole override is atomic.
  Publicly writable overrides can bypass a private
  wither, and nested aliases remain shared unless handled explicitly
  [S44](sources.md#s44).
- Preserve PSR-11 and PSR-7 semantics as well as their method names. PSR-11 does
  not let consumers assume that every `get()` returns the same instance without
  an additional contract. PSR-7 message immutability does not make the reachable
  message-and-stream graph deeply immutable
  [S14](sources.md#s14), [S15](sources.md#s15).

## PHP: property contracts and clone overrides

PHP 8.4+ allows a readable interface property to be satisfied by a virtual hook.
The contract concerns the read operation, not storage layout:

<!-- example: php-hook -->
```php
<?php
declare(strict_types=1);

interface HasLabel
{
    public string $label { get; }
}

final class ItemLabel implements HasLabel
{
    public function __construct(private readonly string $code) {}

    public string $label {
        get => 'Item ' . $this->code;
    }
}
```

A setter requirement would be a different capability. Do not add a hook merely
to replace a meaningful domain operation or expose a mutable child.

PHP 8.5+ example: a controlled wither validates the new value before overriding
a private readonly property. For an invariant involving several properties,
validate the complete resulting combination, not each field independently.

<!-- example: php85-wither -->
```php
<?php
declare(strict_types=1);

final readonly class RetryBudget
{
    private int $attempts;

    public function __construct(int $attempts)
    {
        self::validate($attempts);
        $this->attempts = $attempts;
    }

    public function attempts(): int
    {
        return $this->attempts;
    }

    public function withAttempts(int $attempts): self
    {
        self::validate($attempts);
        return clone($this, ['attempts' => $attempts]);
    }

    private static function validate(int $attempts): void
    {
        if ($attempts < 1) {
            throw new InvalidArgumentException('Expected positive attempts.');
        }
    }
}
```

The earlier PHP 8.1/8.2 examples remain applicable to projects without these
features. No version-specific syntax should be introduced before checking the
project minimum.

## PHP: composite and intersection contracts

PHP 8.1+ supports intersection types for class/interface types. Unlike an
intersection, a new named derived interface is a nominal contract: implementing
its parents separately does not imply implementing the derived interface.
Use the intersection when the consumer needs just the conjunction of roles;
use a named composite when it expresses a meaningful stable combined role
and implementations explicitly adopt it [S46](sources.md#s46).

<!-- example: php-composite -->
```php
<?php
declare(strict_types=1);

interface Reader
{
    /**
     * Read 1..$length bytes, advancing by the number returned, or '' at EOF.
     * @throws InvalidArgumentException for length < 1, with no cursor change
     */
    public function read(int $length): string;
}

interface Seekable
{
    /**
     * Seek to an absolute byte offset from zero through the source length.
     * @throws InvalidArgumentException if out of range, with no cursor change
     */
    public function seek(int $offset): void;
}

interface SeekableReader extends Reader, Seekable {}

final class MemoryReader implements Reader, Seekable
{
    private int $offset = 0;

    public function __construct(private readonly string $bytes) {}

    public function read(int $length): string
    {
        if ($length < 1) {
            throw new InvalidArgumentException('Expected positive length.');
        }
        $part = substr($this->bytes, $this->offset, $length);
        $this->offset += strlen($part);
        return $part;
    }

    public function seek(int $offset): void
    {
        if ($offset < 0 || $offset > strlen($this->bytes)) {
            throw new InvalidArgumentException('Offset outside source.');
        }
        $this->offset = $offset;
    }
}

function readFirst(Reader&Seekable $source): string
{
    $source->seek(0);
    return $source->read(1);
}
```

MemoryReader satisfies Reader&Seekable, but is not an instance of SeekableReader.
Changing its declaration to implement SeekableReader would opt into that named
contract. Neither type mechanism proves the behavioral guarantees. Here seek
and read use byte offsets, reject invalid arguments, and share a cursor. Check
those semantics in addition to the declared types.

## PHP: contract exceptions

A public failure category can be a marker interface extending Throwable.
A user-defined throwable class inherits from Exception or Error, directly
or indirectly.
Use a marker only if independent implementations need the same catchable role.
The PHP language does not enforce @throws declarations [S47](sources.md#s47).

This example models one boundary that translates a specific documented device
failure; the callback must return a string or throw DeviceReadFailure for
expected device failure. It deliberately does not catch TypeError or arbitrary
Throwable, and preserves the original failure as the previous exception.

<!-- example: php-exceptions -->
```php
<?php
declare(strict_types=1);

interface ReadFailureInterface extends Throwable {}

final class StreamReadFailure extends RuntimeException
    implements ReadFailureInterface {}

final class DeviceReadFailure extends RuntimeException {}

function readFromDevice(callable $provider): string
{
    try {
        return $provider();
    } catch (DeviceReadFailure $error) {
        throw new StreamReadFailure('Read failed.', 0, $error);
    }
}
```

A caller can catch ReadFailureInterface without knowing the provider error.
A single public concrete exception may be simpler if the library owns the
failure type. Do not automatically translate all exceptions, require marker
interfaces everywhere, or leak provider-specific details merely for uniformity.
See [Exception contracts](../../skills/software-design-and-api-contract-review/references/failure-contracts.md#exception-contracts).

## PHP: a typed lookup with a runtime check

A class-string type parameter can link the expected runtime role and returned
type for an analyzer. Do not cast a registry entry to that type merely because
its lookup key has the same name. This PHP 8.1+ example is a focused lookup
operation; it is not a complete DI container or dynamic plugin loader.

<!-- example: php-typed-lookup -->
```php
<?php
declare(strict_types=1);

/**
 * @template T of object
 * @param class-string<T> $type
 * @param array<string, object> $services
 * @return T
 * @throws OutOfBoundsException When the requested key is absent.
 * @throws UnexpectedValueException When a registered value violates the role.
 */
function resolveTyped(string $type, array $services): object
{
    if (!array_key_exists($type, $services)) {
        throw new OutOfBoundsException('No service for the requested key.');
    }
    $service = $services[$type];
    if (!$service instanceof $type) {
        throw new UnexpectedValueException('Service has an incompatible type.');
    }
    return $service;
}

interface ClockRole
{
    public function now(): int;
}

final class FixedClock implements ClockRole
{
    public function now(): int { return 42; }
}
```

The PHPDoc type relationship is intended for a compatible static analyzer.
The runtime probes verify identity, missing registration and invalid values,
including an untyped caller supplying a scalar. They do not prove PHPStan or
Psalm inference; run the project's actual analyzer for that claim. This
example only accepts known class/interface keys from the caller's contract;
arbitrary external names require a separate validated lookup or allowlist.

## PHP: bounded stream reads

A read role can accept a maximum requested size while allowing a shorter result.
A blocking file or memory adapter can then limit its own request to `fread()`,
including when a caller supplies a large positive maximum. This example borrows
an open, readable, blocking file or memory stream in binary mode, without
transforming filters. Its supported sources report read errors distinctly
and reserve an empty read with an EOF indication for clean end of input.
Verify that assumption for the actual source. The caller releases it. The limit
bounds the maximum requested bytes and result length of this adapter. Runtime
and stream buffering have their own costs.

<!-- example: php-bounded-stream-read -->
```php
<?php
declare(strict_types=1);

/** @param resource $stream A borrowed blocking binary stream preserving input bytes. */
function readBounded($stream, int $maxBytes): string
{
    if ($maxBytes < 1) {
        throw new InvalidArgumentException('Expected positive byte count.');
    }

    $bytes = fread($stream, min($maxBytes, 256));
    if ($bytes === false || ($bytes === '' && !feof($stream))) {
        throw new RuntimeException('Read failed or made no progress.');
    }

    return $bytes;
}
```

An empty successful string represents EOF for this role. A positive read can
return fewer bytes than requested. Check [stream semantics](sources.md#s64)
for the selected source. The EOF indicator alone can also signal an error.
See the [bounded parser](../../skills/software-design-and-api-contract-review/references/worked-example.md) for the separate obligations.
