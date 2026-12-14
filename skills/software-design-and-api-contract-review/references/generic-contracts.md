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

```text
resolve(key):
    if absent(entries, key): return Missing
    value = entries[key]
    if not key.accepts(value): return IncompatibleEntry
    return Found(value)
```

Use a trusted witness for the requested role. If type arguments disappear
at runtime, supply the missing evidence explicitly or validate before
registration. Try a mismatched provider through a decorator as well. For substitution,
check [variance and writable aliases](#check-variance-and-writable-capabilities).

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

```text
dogs.read = () -> new Dog
animals = widenReader(dogs)        // shared object
animals.read = () -> new Cat       // try replacement through the wider alias
dogs.read().bark()                 // would fail if both assignments succeeded
```

Identify the exact mechanism. Some systems allow method parameters to vary
in either direction (bivariance). The zero-argument example above needs
no such rule. The failure comes from replacing a function through an alias.
Try the dual case of replacing an all-animal writer with a dog-only writer.
A read-only declaration can still admit writable aliases. If stability
is promised, control replacement at runtime and check other access paths.
Locking the slot leaves captured state and returned objects potentially mutable.

Compare the actual method, field and callback forms on the supported
toolchain. Read access generally permits narrower results, write access
requires accepting every promised input. Recheck both directions for a
concrete read/write implementation of a narrower role. A tool accepting
an assignment supplies only part of the [evidence](contract-verification.md#platform-evidence).
