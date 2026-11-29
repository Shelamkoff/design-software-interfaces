# Generic contracts and typed extension boundaries

Use this when type parameters express real client relationships; do not introduce
generics solely to reduce the number of declarations.

## Model the relationship

1. Name the meaning and scope of every type parameter. If changing a parameter
   changes no supported input/output relationship, consider removing it.
2. Prefer a parameter on the operation when each invocation chooses a type;
   put it on the instance when its configured role fixes the type. Do not
   require callers to supply redundant types already inferred from arguments.
3. Express the narrowest sufficient bound: required capabilities, not concrete
   implementation identity. A generic repository is not justified merely
   because multiple entity types can be stored; compare their semantics.
4. Preserve relationships between input and output through decorators,
   registries and factories. Do not cast an arbitrary provider's result to a
   caller-selected type. A runtime discriminator, typed key or checked lookup
   may be necessary. For heterogeneous storage, keep any unavoidable type
   erasure and validated reconstruction inside the boundary.
5. Distinguish static guarantees from runtime validation. Check nullability,
   empty results, unknown types, and failed lookups. A type assertion does not
   prove that data obtained from a wire format or untyped client is valid.

## Variance and capabilities

A producer of a subtype can satisfy a producer of its supertype; a consumer
of a supertype can satisfy a consumer of its subtype, provided the promises
are otherwise compatible and the receiving role cannot replace or otherwise
alter the operation to violate the original role. A mutable read/write role
generally requires invariance. Split producer and consumer only if distinct
roles help clients. Check every use of the type parameter, including callbacks,
mutable properties, nested containers and inherited methods. Variance syntax
cannot repair an unsound contract. Check the target language and actual toolchain.

### TypeScript: variance and replaceable function slots

Function-valued properties improve parameter checking compared with bivariant
methods, but writable properties introduce another aliasing problem. A wider
producer can replace a function with one that no longer returns the narrower
type; a narrower consumer can replace a function so the original wider consumer
can no longer accept its promised inputs. Check operation replacement separately
from call-site variance. The following TypeScript 5.x/6.x strict-mode probe
demonstrates the first defect, then uses stable read-only function slots. It is
a type-contract example, not a proposal for an obligatory repository hierarchy.

<!-- example: ts-generics -->
```ts
type Animal = { name: string };
type Dog = Animal & { bark: () => string };
type MutableReader<T> = { read: () => T };
type Reader<T> = { readonly read: () => T };
type Writer<T> = { readonly write: (value: T) => void };
type Store<T> = Reader<T> & Writer<T>;

const dog: Dog = { name: 'D', bark: () => 'woof' };
const mutableDogReader: MutableReader<Dog> = { read: () => dog };
const mutableAnimalReader: MutableReader<Animal> = mutableDogReader;
mutableAnimalReader.read = () => ({ name: 'cat' });
let broken = false;
try {
  mutableDogReader.read().bark();
} catch (error) {
  broken = error instanceof TypeError;
}
if (!broken) throw new Error('Expected writable-slot substitution failure');

const dogReader: Reader<Dog> = Object.freeze({ read: () => dog });
const animalReader: Reader<Animal> = dogReader;
if (animalReader.read().name !== 'D') throw new Error('Read contract');

if (false) {
  // @ts-expect-error The role does not permit replacing its read operation.
  animalReader.read = () => ({ name: 'cat' });
}
// TypeScript still permits a writable structural alias to a readonly property.
// The known frozen object prevents runtime replacement of this own data slot.
const writableAlias: MutableReader<Animal> = animalReader;
let replacementRejected = false;
try {
  writableAlias.read = () => ({ name: 'cat' });
} catch (error) {
  replacementRejected = error instanceof TypeError;
}
if (!replacementRejected || dogReader.read().bark() !== 'woof') {
  throw new Error('Stable read operation was not protected');
}

let saved: Animal | undefined;
const animalWriter: Writer<Animal> = Object.freeze({
  write: (value: Animal) => { saved = value; },
});
const dogWriter: Writer<Dog> = animalWriter;
dogWriter.write(dog);
if (saved !== dog) throw new Error('Write contract');

const dogStore: Store<Dog> = Object.freeze({
  read: () => dog,
  write: (value: Dog) => { value.bark(); },
});
// @ts-expect-error A store of dogs cannot accept every animal.
const unsafe: Store<Animal> = dogStore;

function first<T>(values: readonly T[]): T | undefined {
  return values[0];
}
if (first([dog])?.bark() !== 'woof') throw new Error('Lost type relation');
if (first<Dog>([]) !== undefined) throw new Error('Empty result contract');
```

The freeze here protects only known own function slots; it is not deep
immutability of values, captured state or arbitrary objects. Use a stable
callable, closure, or another suitable boundary when callers must not rebind
operations. Readonly syntax alone does not guarantee runtime enforcement or
prevent every writable structural alias. See
[TypeScript readonly alias compatibility](typescript-javascript.md#typescript-readonly-alias-compatibility).
The read/write role remains invariant even when the operation slots are fixed,
because callers can pass and retrieve values.

### PHP: a typed lookup with a runtime check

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

### Kotlin: producer and consumer roles

Declaration-site variance can express the supported substitution relationship
directly. This Kotlin/JVM 1.9/2.x example uses methods rather than mutable
function properties; a read/write role with the same type parameter must
not declare it as solely in or out.

<!-- example: kotlin-generics -->
```kotlin
open class Animal(val name: String)
class Dog(name: String) : Animal(name)

interface Producer<out T> {
    fun read(): T
}

interface Consumer<in T> {
    fun write(value: T)
}

fun main() {
    val dog = Dog("D")
    val dogs: Producer<Dog> = object : Producer<Dog> {
        override fun read() = dog
    }
    val animals: Producer<Animal> = dogs
    check(animals.read() === dog)

    var saved: Animal? = null
    val animalConsumer: Consumer<Animal> = object : Consumer<Animal> {
        override fun write(value: Animal) { saved = value }
    }
    val dogConsumer: Consumer<Dog> = animalConsumer
    dogConsumer.write(dog)
    check(saved === dog)
}
```

Kotlin's checked variance is not a guarantee about the mutability of returned
values or behavioral substitution. Check actual input/output domains, lifetime,
exceptions and effects. On JVM, erased generic type arguments cannot generally
be validated from an arbitrary object without suitable runtime type evidence.

## Language differences

- TypeScript uses structural compatibility; method parameter bivariance and
  other unsound assignments matter. Use function-valued properties when their
  stricter checking fits the role; explicit variance annotations are not a way
  to force structural compatibility. See [S51](sources.md#s51) and
  [TypeScript examples](typescript-javascript.md).
- PHPDoc templates and variance are analyzer contracts, not PHP runtime type
  enforcement. Check the installed PHPStan/Psalm version, its exact syntax
  and actual analyzer diagnostics. Use native types and validation where
  required; do not infer PHP behavior from TypeScript [S52](sources.md#s52).
- Kotlin has nominal generic types, declaration-site variance, projections and
  JVM erasure where applicable. Check actual variance, platform/ABI and runtime
  type information rather than relying on a cast. See
  [Kotlin examples](kotlin.md) and [official generics guidance](https://kotlinlang.org/docs/generics.html).

## Verify the public promise

Use supported and rejected subtype substitutions, heterogeneous keys, a
decorator retaining the concrete result type, unknown lookup and invalid
untyped input as appropriate. Verify semantic behavior independently of
compiler/analyzer success. Compare the old and new generic signatures against
real callers and implementers, inference, overloads and ABI where applicable.
Do not widen types to any/mixed/unknown merely to silence a check, and do not
mandate a generic abstraction when specialized contracts better express the
domain.
