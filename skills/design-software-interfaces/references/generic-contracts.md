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
are otherwise compatible. A mutable read/write role generally requires
invariance. Split producer and consumer only if distinct roles help clients.
Check every use of the type parameter, including callbacks, mutable properties,
nested containers and inherited methods. Variance syntax cannot repair an
unsound contract. Check the target language and actual toolchain.

The following TypeScript 5.x/6.x strict-mode example exercises producer and
consumer assignments and rejects an unsafe read/write substitution. It is a
type-contract example, not a proposal for an obligatory repository hierarchy.

<!-- example: ts-generics -->
```ts
type Animal = { name: string };
type Dog = Animal & { bark: () => string };
type Reader<T> = { read: () => T };
type Writer<T> = { write: (value: T) => void };
type Store<T> = Reader<T> & Writer<T>;

const dog: Dog = { name: 'D', bark: () => 'woof' };
const dogReader: Reader<Dog> = { read: () => dog };
const animalReader: Reader<Animal> = dogReader;
if (animalReader.read().name !== 'D') throw new Error('Read contract');

let saved: Animal | undefined;
const animalWriter: Writer<Animal> = { write: value => { saved = value; } };
const dogWriter: Writer<Dog> = animalWriter;
dogWriter.write(dog);
if (saved !== dog) throw new Error('Write contract');

const dogStore: Store<Dog> = {
  read: () => dog,
  write: value => { value.bark(); },
};
// @ts-expect-error A store of dogs cannot accept every animal.
const unsafe: Store<Animal> = dogStore;

function first<T>(values: readonly T[]): T | undefined {
  return values[0];
}
if (first([dog])?.bark() !== 'woof') throw new Error('Lost type relation');
if (first<Dog>([]) !== undefined) throw new Error('Empty result contract');
```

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
