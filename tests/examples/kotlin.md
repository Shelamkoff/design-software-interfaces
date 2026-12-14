# Kotlin examples and caveats

Examples use standard language and collection features in Kotlin 1.9/2.x. Distinguish JVM-specific ABI rules from other targets. Check the selected toolchain and [State-leak audit](../../skills/software-design-and-api-contract-review/references/state-leak-audit.md).

## Contents

- [Kotlin: read-only collections and snapshots](#kotlin-read-only-collections-and-snapshots)
- [Kotlin: visibility and ABI](#kotlin-visibility-and-abi)
- [Kotlin: generated copy and invariants](#kotlin-generated-copy-and-invariants)
- [Kotlin: producer and consumer roles](#kotlin-producer-and-consumer-roles)

## Kotlin: read-only collections and snapshots

`List<T>` omits collection mutation operations; it does not guarantee immutable
backing storage or immutable elements. `toList()` captures collection membership
but retains references to its elements [S36](sources.md#s36). This complete
Kotlin 1.9/2.x example contrasts a live alias, a shallow snapshot, and a projection
to independent string values:

<!-- example: kotlin-snapshot -->
```kotlin
data class Item(var name: String)

fun main() {
    val input = mutableListOf(Item("A"))
    val live: List<Item> = input
    val shallowSnapshot: List<Item> = input.toList()
    val nameSnapshot: List<String> = input.map { it.name }

    input.add(Item("B"))
    input[0].name = "Changed"

    check(live.size == 2)                       // The read-only alias is live.
    check(shallowSnapshot.size == 1)            // Membership was captured.
    check(shallowSnapshot[0].name == "Changed") // The mutable element is shared.
    check(nameSnapshot == listOf("A"))          // Captured string values stay A.
}
```

For a getter returning `List<Item>`, check both the collection and its elements;
`internalItems.toList()` alone cannot isolate mutable `Item` state. Returning
copied value projections can protect the owner. The projected list above is
independent of the original input, but its `List` type does not promise that every
runtime cast or Java caller is unable to mutate its backing collection. Choose
and verify an immutable collection implementation if that stronger guarantee is
required; its element types still need review. A documented live view may be the
right API, so do not report shared storage as a defect without a broken promise.

## Kotlin: visibility and ABI

Choose `private`, `internal`, and `public` deliberately. Visibility defaults to
`public`; `internal` is module-scoped. Consider explicit API mode for a published
library and check the selected toolchain [S23](sources.md#s23). `val` prevents
assignment through that declaration, not mutation of the referenced object. A
computed getter can even return a different reference each time
[S23](sources.md#s23).

Named arguments help distinguish primitive parameters of the same type, but do
not replace a responsibility review [S24](sources.md#s24). A `data class`
constructor also determines generated API such as `copy` and `componentN`;
include it in compatibility analysis instead of assuming that a new defaulted
field is automatically safe [S22](sources.md#s22).

For Kotlin/JVM, distinguish source from binary compatibility. Adding a defaulted
parameter can preserve source calls on recompilation while breaking an existing
compiled client. Preserve required old signatures and use the project's ABI
validation tools [S22](sources.md#s22). Do not transfer this platform-specific
rule unchanged to PHP or JavaScript, or prescribe experimental annotations
without checking the version.

## Kotlin: generated copy and invariants

In older Kotlin versions, a data class with a private primary constructor can
still expose public copy(). A factory-only positive-value check can therefore
be bypassed by Positive.of(1).copy(value = -1). Kotlin introduced a phased
migration to consistent copy visibility starting in 2.0.20; inspect the compiler
version, language mode, flags, annotations, and existing JVM callers rather
than assuming the same visibility in every Kotlin 2.x release
[S48](sources.md#s48). In the checked Kotlin/JVM 2.4.21 configuration, the
default invocation still accepted this call with a migration warning.
With `-Xconsistent-data-class-copy-visibility`, it rejected the call to the
private copy method.

If construction and copying are intended to be public, validate the invariant
in the constructor/init path shared by both. This example works without a
version-specific copy-visibility annotation:

<!-- example: kotlin-copy-invariant -->
```kotlin
data class Positive(val value: Int) {
    init {
        require(value > 0)
    }
}

fun main() {
    val value = Positive(1)
    check(value.copy(value = 2).value == 2)
    check(runCatching { value.copy(value = -1) }.exceptionOrNull()
            is IllegalArgumentException)
    check(runCatching { Positive(0) }.exceptionOrNull()
            is IllegalArgumentException)
    check(value.value == 1)
}
```

When a factory must control construction or identity, choose a regular class
or a version-appropriate consistent copy visibility policy. Revisit source
and binary compatibility before changing a published generated method.

## Kotlin: producer and consumer roles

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
