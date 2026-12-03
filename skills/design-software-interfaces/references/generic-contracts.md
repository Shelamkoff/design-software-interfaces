# Generic contracts and typed extension boundaries

Use a type parameter when it expresses a relationship that callers need.
State the meaning and scope of each parameter. An invocation may choose the
type on every call. An instance may fix a role or result type during setup.

## Express the relationship

Suppose a client selects a handler with a typed key. A valid lookup returns
the handler for that key. The type chosen by a caller must have a witness
that the registry can check at any untyped boundary.

```text
resolve(key: Key<T>) -> Found(value: T) | Missing | IncompatibleEntry
```

Define what a key identifies, how entries are registered, and which errors
are possible. A registry can validate registrations before publishing them or
verify a retrieved value with runtime type evidence. A valid key paired with
an incompatible entry is a distinct broken registration. Keep erasure and
checked reconstruction inside the boundary. A cast of an arbitrary stored
value to the type requested by the caller supplies no evidence.

Use the narrowest bound required by the consumer's operations. Compare the
behavior shared by entities before making a generic repository. A type
parameter affects an API when changing it changes a real input, output,
callback, ownership, or substitution decision. Preserve that decision through
decorators and factories.

## Check variance and writable capabilities

```text
Reader<T>.read() -> T
Writer<T>.write(value: T)
Store<T> = Reader<T> and Writer<T>
```

A reader of dogs can serve a consumer that asks for an animal when behaviors
and lifetimes agree. A writer that accepts every animal can serve a consumer
that supplies only dogs. A store that both accepts and returns dogs cannot
stand in for a store that must accept every animal. Check each use of the
type parameter, including callbacks, inherited members, and nested aliasing.

Check whether the receiving role can replace an operation or change the values
behind it. A wider reader that could replace a narrow reader's operation with
one returning a different animal breaks the original client's promise.
Check the stability of the operation and the ownership of returned values
independently. Splitting producer and consumer roles is useful when callers
need different powers. [Behavioral subtyping, S03](sources.md#s03)

## Apply the selected toolchain

Type systems can express part of the promise. Test actual supported and
rejected substitutions, including where types disappear at runtime. PHPDoc
templates express an analyzer relationship. TypeScript has structural
comparisons and variance rules that depend on the kind of declaration. Kotlin
has declaration-site variance, projections, and JVM erasure where applicable.

- [TypeScript slots and variance](typescript-javascript.md#typescript-variance-and-replaceable-function-slots)
  and its [generics guidance, S51](sources.md#s51)
- [PHP checked lookup](php.md#php-a-typed-lookup-with-a-runtime-check)
  and [analysis guidelines, S52](sources.md#s52)
- [Kotlin producer and consumer roles](kotlin.md#kotlin-producer-and-consumer-roles)
  and [official Kotlin generics guidance](https://kotlinlang.org/docs/generics.html)

Check conformance and compatibility with representative callers. Try an unknown
key, an invalid value from an untyped input, and valid and invalid subtype
substitutions. Compare the actual relation through a decorator or replacement.
Use [contract verification](contract-verification.md) for behavioral witnesses.
