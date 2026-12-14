# Evidence for platform-specific probes

These notes belong to the development tests. Verify the current version and
configuration before applying a claim. General references retain their IDs in
the [skill bibliography](../../skills/software-design-and-api-contract-review/references/sources.md).

## Contents

[S08](#s08) [S09](#s09) [S14](#s14) [S15](#s15) [S16](#s16) [S17](#s17) [S18](#s18) [S19](#s19) [S20](#s20) [S21](#s21) [S22](#s22) [S23](#s23) [S24](#s24) [S31](#s31) [S34](#s34) [S35](#s35) [S36](#s36) [S37](#s37) [S38](#s38) [S39](#s39) [S40](#s40) [S41](#s41) [S42](#s42) [S43](#s43) [S44](#s44) [S45](#s45) [S46](#s46) [S47](#s47) [S48](#s48) [S49](#s49) [S50](#s50) [S51](#s51) [S52](#s52) [S53](#s53) [S61](#s61) [S64](#s64) [S65](#s65) [S66](#s66) [S67](#s67)

## S08

**C++ Core Guidelines — I.23, I.24, C.2, C.3, C.9, C.10, C.121, C.129.**
Evolving professional guidance:
[guidelines](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines).

I.23 encourages fewer than four parameters and allows exceptions; it is neither
an ISO C++ requirement nor a universal limit. I.24 highlights interchangeable
adjacent arguments. C.2 concerns invariants and data representation; C.9 concerns
minimizing exposure. C.3/C.10 and C.121/C.129 support deliberate separation of
interfaces, concrete types, and implementation inheritance. A pure abstract class
can express an interface in C++; do not generalize C++ cost claims to other languages.

## S09

**Swift — API Design Guidelines.** Official platform guidance:
[guidelines](https://www.swift.org/documentation/api-design-guidelines/).

Use for call-site clarity, naming, argument labels, and defaults. Transfer the
priority of clarity over brevity thoughtfully; do not impose Swift conventions
unchanged on PHP, TypeScript, or Kotlin.

## S14

**PHP-FIG — PSR-11 Container Interface and Meta Document.** Specification and rationale:
[PSR-11](https://www.php-fig.org/psr/psr-11/),
[meta](https://www.php-fig.org/psr/psr-11/meta/).

Preserve `SHOULD NOT` for injecting a container into an ordinary object to obtain
its own dependencies; do not restate it as `MUST NOT`. The meta document discusses
routers and factories, qualifying its factory example with a replaceable factory
interface. Successive `get()` calls for the same identifier SHOULD return the
same value. PSR-11 advises callers against relying on equal returns. A
specific container may document an additional guarantee. A false `has()`
requires `get()` to throw the specified not-found category. A true `has()` can
still be followed by a construction or other container error.

## S15

**PHP-FIG — PSR-7 HTTP Message Interfaces.** Specification:
[PSR-7](https://www.php-fig.org/psr/psr-7/).

Message modification methods preserve the original message state and return an
instance with the change. Streams can remain mutable: content, cursor position,
close, and detach operations have observable consequences. Do not infer an
immutable resource graph from immutable-style messages.

## S16

**PHP Manual — Object Interfaces and Signature Compatibility.** Official language
documentation: [interfaces](https://www.php.net/manual/en/language.oop5.interfaces.php),
[signatures](https://www.php.net/manual/en/language.oop5.basic.php).

Check public interface methods, implementation compatibility, and parameter names
for named calls. Adding an optional parameter still requires checking existing
implementers. PHP 8.4+ interfaces can also require public property read/write
capabilities; they are not restricted exclusively to methods.

## S17

**PHP Manual — Properties.** Official language documentation:
[properties](https://www.php.net/manual/en/language.oop5.properties.php).

`readonly` does not prohibit interior mutation of a stored object/resource.
PHP 8.3 allows readonly property reinitialization in `__clone()`; PHP 8.4 prohibits
indirect modification through a reference in that hook. Check version labels in
the current manual, including newer additions, before applying them to PHP 8.4/8.5.

## S18

**PHP Manual — Visibility.** Official language documentation:
[visibility](https://www.php.net/manual/en/language.oop5.visibility.php).

Use the actual semantics of public/protected/private and PHP 8.4+ asymmetric
property visibility. Starting design with minimal access is a policy, not a
claim that PHP makes every declaration private by default.

## S19

**TypeScript Handbook — Object Types and Utility Types.** Official language
documentation: [objects](https://www.typescriptlang.org/docs/handbook/2/objects.html),
[Readonly](https://www.typescriptlang.org/docs/handbook/utility-types.html#readonlytype).

Use typed options and optional/readonly properties accurately. `readonly` and
`Readonly<T>` constrain assignments through types; they do not establish deep
or runtime immutability. Follow nested values and other mutable aliases.

## S20

**TypeScript Handbook — Classes.** Official language documentation:
[classes](https://www.typescriptlang.org/docs/handbook/2/classes.html).

Distinguish type-checking restrictions of TypeScript private/protected from
JavaScript `#field` privacy at runtime. Neither replaces application authorization
or protects secrets from the owner of the execution environment.

## S21

**TypeScript Handbook — Type Compatibility.** Official language documentation:
[compatibility](https://www.typescriptlang.org/docs/handbook/type-compatibility.html).

Account for structural compatibility and its limitations. Compiler acceptance
does not prove domain invariants or behavioral substitution. Class names alone
do not distinguish matching instance types; discriminants/brands or private/protected
members with the appropriate declaration origin can distinguish intended roles.

## S22

**Kotlin — Backward Compatibility Guidelines for Library Authors.** Official
guidance: [compatibility](https://kotlinlang.org/docs/api-guidelines-backward-compatibility.html).

Separate source, binary, and behavioral compatibility. A new default argument can
preserve source calls while changing a JVM signature needed by compiled clients.
Check platform and generated signatures; do not prescribe experimental migration
annotations without version/toolchain verification.

## S23

**Kotlin — Visibility Modifiers, API Guidelines: Simplicity, and Properties.**
Official documentation/guidance:
[visibility](https://kotlinlang.org/docs/visibility-modifiers.html),
[simplicity](https://kotlinlang.org/docs/api-guidelines-simplicity.html),
[properties](https://kotlinlang.org/docs/properties.html).

Use deliberate visibility, including module-level `internal`, and avoid needless
public abstractions. Kotlin's default visibility is public. `val` does not imply
deep immutability; a computed getter can produce a fresh value on each access.

## S24

**Kotlin — Coding Conventions and Functions.** Official guidance/documentation:
[conventions](https://kotlinlang.org/docs/coding-conventions.html),
[functions](https://kotlinlang.org/docs/functions.html).

Use named arguments and defaults for readable calls, especially for repeated
primitive types. These features can avoid unnecessary wrappers but do not repair
an incoherent function responsibility.

## S31

**Kotlin kotlinx-datetime — LocalDate.** Official library documentation:
[type contract](https://kotlinlang.org/api/kotlinx-datetime/kotlinx-datetime/kotlinx.datetime/-local-date/).

A calendar date has no time zone and does not identify an instant. Use this as a
counterexample to requiring a zone for every date. Mapping local dates/times to
instants requires an explicit conversion contract.

## S34

**PHP Manual — Object identity, references, copying, and immutable dates.**
Official documentation:
[objects and references](https://www.php.net/manual/en/language.oop5.references.php),
[object cloning](https://www.php.net/manual/en/language.oop5.cloning.php),
[arrays](https://www.php.net/manual/en/language.types.array.php),
[what references do](https://www.php.net/manual/en/language.references.whatdo.php),
[DateTimeImmutable::createFromInterface](https://www.php.net/manual/en/datetimeimmutable.createfrominterface.php),
[DateTimeImmutable::modify](https://www.php.net/manual/en/datetimeimmutable.modify.php).

Distinguish an object identifier from an explicit variable reference. Ordinary
array copies preserve value semantics while nested objects and explicit reference
elements need separate ownership analysis. Object cloning starts shallow.
Use date normalization/new-value operations with their documented versions;
do not generalize the date example to arbitrary object graphs.

## S35

**ECMAScript 2025 — Object.freeze and SetIntegrityLevel.** Language specification:
[Object.freeze](https://tc39.es/ecma262/2025/multipage/fundamental-objects.html#sec-object.freeze),
[SetIntegrityLevel](https://tc39.es/ecma262/2025/multipage/abstract-operations.html#sec-setintegritylevel).

These algorithms set object extensibility and own-property restrictions; they do
not recursively freeze referenced values. Infer guarantees from the relevant
operations and descriptors, not the method name. Freezing an outer plain-data
object does not establish immutability of its entire reachable graph.

## S36

**Kotlin — Collections Overview, Create Collections, and Data Classes.** Official
documentation: [collection interfaces](https://kotlinlang.org/docs/collections-overview.html),
[collection copies](https://kotlinlang.org/docs/constructing-collections.html#copy),
[data-class copy](https://kotlinlang.org/docs/data-classes.html#copying).

A read-only interface does not exclude other mutable aliases. Collection copies
capture membership while retaining references to elements; generated data-class
`copy()` is shallow. Distinguish structural snapshots from deep immutable values.

## S37

**SEI CERT Oracle Coding Standard for Java — OBJ05-J and OBJ06-J.** Secure coding
guidance: [mutable output exposure](https://cmu-sei.github.io/secure-coding-standards/sei-cert-oracle-coding-standard-for-java/rules/object-orientation-obj/obj05-j/),
[mutable input retention](https://cmu-sei.github.io/secure-coding-standards/sei-cert-oracle-coding-standard-for-java/rules/object-orientation-obj/obj06-j/).

Use complementary input/output examples to trace representation exposure. A shallow
container copy can suffice for immutable elements. When copying defensively, validate
the retained copy rather than a changeable original. Keep Java examples and threat
assumptions scoped; this is not a requirement to clone every argument in every language.

## S38

**SEI CERT Oracle Coding Standard for Java — TSM01-J.** Secure coding guidance:
[constructor escape](https://cmu-sei.github.io/secure-coding-standards/sei-cert-oracle-coding-standard-for-java/rules/thread-safety-miscellaneous-tsm/tsm01-j/).

Inspect publication of partially initialized objects through callbacks, foreign
calls, or shared storage, including subclass initialization. The transferable
audit question is premature observation; Java memory-ordering rules and remedies
must remain language-specific.

## S39

**Node.js — Events.** Official runtime documentation:
[listener receiver](https://nodejs.org/api/events.html#passing-arguments-and-this-to-listeners),
[synchronous dispatch](https://nodejs.org/api/events.html#asynchronous-vs-synchronous),
[off](https://nodejs.org/api/events.html#emitteroffeventname-listener).

Ordinary EventEmitter listeners receive the emitter as `this`; dispatch invokes
listeners synchronously. Inspect receivers and reentrancy when wrapping event APIs.
`off()` also returns the emitter, so inspect forwarded cleanup return values.
This is documented EventEmitter behavior, not a defect by itself or a rule for
every event/callback system.

## S40

**Microsoft — .NET Dependency Injection Guidelines.** Official platform guidance:
[captive dependencies](https://learn.microsoft.com/en-us/dotnet/core/extensions/dependency-injection/guidelines#captive-dependency).

A longer-lived service can retain a shorter-lived dependency beyond its intended
scope. Use this as a concrete lifetime-mismatch example; do not assume every DI
container enforces .NET's registrations or scope-validation behavior.

## S41

**Node.js — Buffer.** Official runtime documentation:
[buffers and typed arrays](https://nodejs.org/api/buffer.html#buffers-and-typedarrays),
[underlying buffer](https://nodejs.org/api/buffer.html#bufbuffer),
[buffer views](https://nodejs.org/api/buffer.html#static-method-bufferfromarraybuffer-byteoffset-length),
[deprecated slice](https://nodejs.org/api/buffer.html#bufslicestart-end),
[subarray](https://nodejs.org/api/buffer.html#bufsubarraystart-end).

Distinguish byte copies from views and inspect the selected overload. `Buffer.slice()`
shares storage and is deprecated; `subarray()` is the recommended view API,
not a copying operation. `.buffer` may expose more memory than the visible
range. Pooled allocations require care when reasoning about independent ownership.

## S42

**WHATWG HTML Standard — Structured Data.** Platform specification:
[serialization](https://html.spec.whatwg.org/multipage/structured-data.html#structuredserializeinternal),
[deserialization](https://html.spec.whatwg.org/multipage/structured-data.html#structureddeserialize),
[transfer](https://html.spec.whatwg.org/multipage/structured-data.html#structuredserializewithtransfer).

Shared-buffer serialization preserves shared backing data; ordinary-buffer
serialization copies bytes. Deserialization can create distinct objects around
shared data. Transferring an eligible ordinary buffer detaches its source.
Respect host restrictions, including browser cross-origin isolation requirements;
do not equate cloning, copying, sharing, and ownership transfer.

## S43

**PHP Manual — Property Hooks.** Official documentation:
[property hooks](https://www.php.net/manual/en/language.oop5.property-hooks.php),
[property variance](https://www.php.net/manual/en/language.oop5.variance.php).

PHP 8.4 introduces property hooks; the read/write capability can be virtual or
backed. Account for visibility, hook effects, reference behavior, and the
version-specific restrictions on readonly properties. A property read contract
does not universally promise constant-time work or an immutable object.

## S44

**PHP Manual — Object Cloning; PHP RFC Clone with v2.** Official documentation
and implemented RFC:
[cloning](https://www.php.net/manual/en/language.oop5.cloning.php),
[RFC](https://wiki.php.net/rfc/clone_with_v2).

PHP 8.5 adds clone with overrides. Overrides run after __clone(), honour
property visibility and can change readonly properties on the new object.
Assignments follow array order and may invoke property hooks and magic setters.
Validate final state and consider copy/share semantics; constructor or
pre-override validation alone does not prove final validity.

## S45

**TypeScript — strictFunctionTypes.** Official language documentation:
[TSConfig option](https://www.typescriptlang.org/tsconfig/strictFunctionTypes.html),
[release notes](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-2-6.html).

Strict function parameter checking excludes types originating in method or
constructor declarations. A compiler
accepted assignment may therefore narrow a method's accepted input domain.
Compare behavioral contracts and test the actual client call; use more strictly
checked function types where appropriate.

## S46

**PHP Manual — Type declarations and interfaces.** Official documentation:
[intersection types](https://www.php.net/manual/en/language.types.declarations.php),
[interfaces](https://www.php.net/manual/en/language.oop5.interfaces.php).

PHP 8.1 introduces intersection types. A conjunction of interface types is
not identical to a nominal interface extending the component roles. Check
the actual type and behavioral requirements at the consumer boundary.

## S47

**PHP Manual — Throwable and exceptions.** Official documentation:
[Throwable](https://www.php.net/manual/en/class.throwable.php),
[Error](https://www.php.net/manual/en/class.error.php),
[try...catch](https://www.php.net/manual/en/control-structures.try-catch.php).

A user-defined throwable class inherits from an existing exception/error
hierarchy. An interface may extend Throwable for an implementation-independent
failure category. Document expected public errors and preserve causes;
marker interfaces do not establish a checked-exception mechanism.

## S48

**Kotlin — ConsistentCopyVisibility and Kotlin 2.0.20.** Official documentation:
[copy visibility](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/-consistent-copy-visibility/),
[migration overview](https://kotlinlang.org/docs/whatsnew2020.html).

Older generated data-class copy methods can expose a non-public constructor.
The migration is phased and can affect source and JVM binary compatibility.
Treat the dates in the migration plan as estimates. Verify the actual compiler
version, language mode, and flags. Test invariants along all supported creation
paths, including copy.

## S49

**Java SE — Object.equals and Object.hashCode.** Official API documentation:
[Object](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/Object.html).

Use as a concrete example of an equivalence relation and equal-hash
requirement. Java's particular method and null rules are not universal;
define the operand domain and follow the project's language/collection contract.

## S50

**Java SE — Comparator.** Official API documentation:
[Comparator](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Comparator.html).

Use for sign symmetry, transitivity, comparator equivalence, and the effect of
inconsistency with equals in sorted collections. Do not interpret the Java
total-order comparator contract as a requirement that every domain comparison
be total; explicitly represent partial ordering when the domain needs it.

## S51

**TypeScript Handbook: Generics.** Official language/toolchain guidance:
[generics and variance](https://www.typescriptlang.org/docs/handbook/2/generics.html).

Variance annotations apply to instantiation-based comparisons. They do
not change structural comparisons. Verify the form and compiler in use.

## S52

**PHPStan: Generics by Examples.** Analyzer-specific documentation:
[examples and bounds](https://phpstan.org/blog/generics-by-examples).

PHPDoc templates preserve relationships for static analysis; they do not add
runtime PHP generics. Verify the project's analyzer and version.

## S53

**Reactive Streams for the JVM.** Adopted protocol specification:
[Reactive Streams specification](https://github.com/reactive-streams/reactive-streams-jvm).

Provides normative requirements on demand, signal ordering and cancellation
for conforming implementations. The bounded-work and lifecycle checklist
is a synthesis; do not transfer specific Reactive Streams requirements to
unrelated async APIs.

## S61

**Vue — Lifecycle Hooks and Global API.** Official framework documentation.
[Unmount lifecycle](https://vuejs.org/api/composition-api-lifecycle.html#onunmounted)
[DOM update timing and nextTick](https://vuejs.org/api/general.html#nexttick)

Use the actual host's mount, rendering, and cleanup rules. Vue distinguishes
a reactive state mutation from the later DOM flush. That distinction motivates
checking the observable commit before a ready event. The component's guarantees
about retired requests, shared work, and notifications require their own design.

## S64

**PHP Manual — Binary streams and end of input.** Official documentation:
[fopen](https://www.php.net/manual/en/function.fopen.php),
[fread](https://www.php.net/manual/en/function.fread.php),
[feof](https://www.php.net/manual/en/function.feof.php).
Choose a byte-preserving mode when framing depends on the original bytes.
Check actual source error behavior before treating an empty read as clean EOF.

## S65

**ECMAScript — Promise.race.** Language specification:
[algorithm](https://tc39.es/ecma262/multipage/control-abstraction-objects.html#sec-promise.race).
Settlement of the returned promise does not itself cancel the other work.

## S66

**Kotlin — Generics.** Official documentation:
[variance and type erasure](https://kotlinlang.org/docs/generics.html).
Review parameter positions, projections and available runtime evidence.

## S67

**Rust — Equality traits.** Standard library documentation:
[PartialEq](https://doc.rust-lang.org/std/cmp/trait.PartialEq.html),
[Eq](https://doc.rust-lang.org/std/cmp/trait.Eq.html).
PartialEq for a type compared to itself permits non-reflexive cases.
Eq additionally requires reflexivity. Check the relation a collection requires.
