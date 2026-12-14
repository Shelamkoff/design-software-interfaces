# Primary Sources and Applicability

Source baseline reviewed: **2026-11-22**. PHP property/clone rules,
TypeScript strict function variance, SemVer release guidance, TypeScript/PHPStan
generics and Reactive Streams references rechecked: **2026-11-29**.
The original S05–S07 PDFs and the Node.js Buffer deprecation guidance were
also rechecked on **2026-11-29**. The design and verification sources S54–S61
were rechecked against the cited works on **2026-12-03**, including the
2021 correction to the definition of linearizability. Recheck version-dependent
sources when used.

Source identifiers are stable across revisions; S26 was retired rather than
renumbering existing citations.

**Status of rules.** Apply PSR and SemVer requirements within a project's declared
adoption of the relevant specification; distinguish `MUST`, `SHOULD`, and `MAY`.
Language documentation describes version-specific behavior. Research supports
reasoning; author/platform guidelines supply scoped recommendations. This skill's
thresholds, decision trees, audit procedure, and checklists are engineering
synthesis unless explicitly attributed. Do not present them as universal standards.

## Contents

- Foundations: [S01 Parnas](#s01), [S02 Bloch](#s02), [S03 Liskov and Wing](#s03).
- SOLID: [S04 SRP](#s04), [S05 OCP](#s05), [S06 ISP](#s06), [S07 DIP](#s07).
- Signatures and collaboration: [S08 C++](#s08), [S09 Swift](#s09), [S10 Parameter Object](#s10), [S11 Flags](#s11), [S12 Tell Don't Ask](#s12), [S13 Constructor Over-injection](#s13).
- PHP: [S14 PSR-11](#s14), [S15 PSR-7](#s15), [S16 Interfaces](#s16), [S17 Properties](#s17), [S18 Visibility](#s18), [S34 Ownership and copies](#s34), [S43 Property hooks](#s43), [S44 Clone with](#s44), [S46 Intersection types](#s46), [S47 Throwable](#s47).
- TypeScript/JavaScript: [S19 Object types](#s19), [S20 Classes](#s20), [S21 Compatibility](#s21), [S35 Object.freeze](#s35), [S39 Node.js events](#s39), [S45 Strict function variance](#s45).
- Binary storage and transfer: [S41 Buffer views](#s41), [S42 Structured cloning](#s42).
- Kotlin and API evolution: [S22 Compatibility](#s22), [S23 Visibility/properties](#s23), [S24 Functions](#s24), [S25 SemVer](#s25), [S31 LocalDate](#s31), [S36 Collections/copy](#s36), [S48 Copy visibility](#s48).
- Architecture and behavior: [S27 Role Interface](#s27), [S28 Service Layer](#s28), [S29 Transaction Script](#s29), [S30 CQS/CQRS](#s30), [S32 Ports and Adapters](#s32), [S33 Outbox](#s33).
- Ownership and lifecycle: [S37 CERT mutable inputs/outputs](#s37), [S38 Constructor escape](#s38), [S40 DI lifetimes](#s40).
- Equality and ordering: [S49 Object](#s49), [S50 Comparator](#s50).
- Generics and async: [S51 TypeScript generics](#s51), [S52 PHPStan generics](#s52), [S53 Reactive Streams](#s53).
- Contract design and verification: [S54 Meyer](#s54), [S55 MIT specifications and testing](#s55), [S56 state and time](#s56), [S57 linearizability](#s57), [S58 QuickCheck](#s58), [S59 idempotent retries](#s59), [S60 Pact](#s60), [S61 component lifecycle](#s61).
- Failure guarantees and representation: [S62 exception safety](#s62), [S63 HTTP Problem Details](#s63).
- Further language examples: [S64 PHP streams](#s64), [S65 promises](#s65), [S66 Kotlin generics](#s66), [S67 Rust equality](#s67).
- Protocols and data: [S68 Protocol Buffers](#s68), [S69 HTTP idempotency](#s69), [S70 pagination](#s70).

## Designing and verifying contracts

The workflow combines research, descriptive references, and engineering
guidance. Follow the row relevant to the guarantee being considered.

| Design question | What to take from the sources | Scope |
| --- | --- | --- |
| What belongs in the promise? | Define client obligations, provider guarantees, and invariants. Specify the abstract state and an appropriate strength of outcome. [S54](#s54) [S55](#s55) | Enforcement depends on the boundary and language. |
| Where should that promise live? | Hide replaceable decisions. Identify what the client needs from the role and check behavioral substitution. [S01](#s01) [S03](#s03) [S27](#s27) | Add roles where a consumer benefits from the boundary. |
| What can happen across calls? | Model observable states, allowed transitions, and conditions for progress. Use linearizability when real-time ordering and an atomic sequential view are required. [S56](#s56) [S57](#s57) | The needed consistency model is a client requirement. |
| What happens after a lost response? | Define the identity of a retried intent, conflicting input, late repetition, and the lifetime of the duplicate record. [S59](#s59) | Replay safety depends on which underlying effects honor those guarantees. |
| What does failure guarantee? | Specify preserved invariants, resource obligations, and the scope of any rollback. [S62](#s62) | Confirmed effects and unconfirmed effects need distinct promises. |
| How can the promise be checked? | Derive partitions and properties from the contract. Verify consumer interactions at the proper boundary and exercise domain and resource behavior. [S55](#s55) [S58](#s58) [S60](#s60) | Each check supports claims about its inputs, evidence, and scope. |
| What survives disposal? | Identify host lifecycle hooks and the scope of owned, borrowed, and shared work. Verify effects that can arrive after disposal. [S56](#s56) [S61](#s61) | Framework callbacks and a component's own promises each need review. |

## S01

**David L. Parnas — On the Criteria To Be Used in Decomposing Systems into Modules
(1972).** Research paper, university-hosted author text:
[paper](https://www.cs.lafayette.edu/~gexia/cs301/resources/parnas.html).

Use for decomposition around hidden design decisions and the cost of unnecessary
ordering guarantees. Information hiding extends beyond `private`. The HTML
transcription warns that digitization may contain inaccuracies.

## S02

**Joshua Bloch — Bumper-Sticker API Design.** Author guidance:
[article](https://www.infoq.com/articles/API-Design-Joshua-Bloch/).

Use client scenarios, minimal accessibility, meaningful names, and conceptual
simplicity. These are heuristics, with examples influenced by Java API experience;
method counts alone do not measure usability.

## S03

**Barbara Liskov and Jeannette M. Wing — A Behavioral Notion of Subtyping (1994).**
Research with a formal model:
[paper](https://www.cs.columbia.edu/~wing/publications/LiskovWing94.pdf).

Evaluate substitution through behavior, preconditions, postconditions, invariants,
and history constraints. Matching signatures are insufficient; differences that
the contract permits do not themselves violate subtyping.

## S04

**Robert C. Martin — The Single Responsibility Principle.** Author explanation:
[article](https://blog.cleancoder.com/uncle-bob/2014/05/08/SingleReponsibilityPrinciple.html).

Relate responsibilities to reasons for change and the needs of a coherent business
function. Do not derive a one-method-per-class rule.

## S05

**Robert C. Martin — The Open-Closed Principle.** Author explanation:
[article](https://objectmentor.com/resources/articles/ocp.pdf).

Strategic Closure limits protection to selected likely changes; closure against
every change is impossible. Do not use OCP to require speculative extension points
or forbid corrections to existing code.

## S06

**Robert C. Martin — The Interface Segregation Principle.** Author explanation:
[article](https://objectmentor.com/resources/articles/isp.pdf).

Separate unrelated operation groups around client needs; one object can implement
several roles. Method count does not replace cohesion or justify one interface
for every method.

## S07

**Robert C. Martin — The Dependency Inversion Principle.** Author explanation:
[article](https://objectmentor.com/resources/articles/dip.pdf).

Use for the direction of dependencies among policy, abstractions, and details.
The discussion includes C without abstract classes, so DIP is not a requirement
for a language-level interface per class or for a DI container.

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

## S10

**Martin Fowler — Introduce Parameter Object.** Author refactoring catalog:
[entry](https://refactoring.com/catalog/introduceParameterObject.html).

Use for grouping semantically related inputs into a named concept. The entry
sets no universal numerical threshold and does not justify a generic config bag
of unrelated data or dependencies.

## S11

**Martin Fowler — Flag Argument.** Author guidance:
[article](https://martinfowler.com/bliki/FlagArgument.html).

Evaluate flags selecting different operations and methods expressing client intent.
The author allows useful boolean cases, including forwarding an existing boolean
value; do not ban the type universally.

## S12

**Martin Fowler — Tell Dont Ask.** Author discussion:
[article](https://martinfowler.com/bliki/TellDontAsk.html).

Look for decisions misplaced away from the data and behavior they belong with.
The article also rejects eliminating every query/getter: information access and
layer separation can be appropriate.

## S13

**Mark Seemann — On Constructor Over-injection.** Author DI guidance:
[article](https://blog.ploeh.dk/2018/08/27/on-constructor-over-injection/).

Treat many dependencies as a diagnostic signal, not a self-sufficient defect.
Dependency catalogs can hide symptoms. Extract cohesive behavior or decorators
when actual responsibilities justify them.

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

## S25

**Semantic Versioning 2.0.0.** Versioning specification:
[SemVer](https://semver.org/spec/v2.0.0.html).

First identify the declared public API and adopted version policy. For stable
nonzero-major versions, incompatible public API changes require a major version,
compatible additions and deprecation a minor version, and compatible fixes a
patch version. Initial development (0.x) has different stability assumptions;
do not modify an existing published release. Adding a method/field does not
prove compatibility; check implementers, callers, and behavioral guarantees.

## S27

**Martin Fowler — Role Interface (22 December 2006).** Author guidance:
[article](https://martinfowler.com/bliki/RoleInterface.html).

Define an interface around a particular supplier/consumer interaction rather than
copying all public class methods. The article does not set an implementation-count
threshold; this skill's selection algorithm also weighs present benefits and costs.

## S28

**Randy Stafford — Service Layer, Patterns of Enterprise Application Architecture.**
Author pattern catalog:
[entry](https://martinfowler.com/eaaCatalog/serviceLayer.html).

Define an application boundary and available operations, coordinating responses
and transactions. It does not require a language-level interface for every service.
The page is hosted by Martin Fowler; the pattern author is Randy Stafford.

## S29

**Martin Fowler — Transaction Script.** Author pattern catalog:
[entry](https://martinfowler.com/eaaCatalog/transactionScript.html).

Organize business logic as a procedure for a request/use case, extracting shared
subtasks where useful. Do not impose a rich domain model on every small application
or prohibit all domain checks in a handler.

## S30

**Martin Fowler — Command Query Separation and CQRS.** Author explanations:
[CQS](https://martinfowler.com/bliki/CommandQuerySeparation.html),
[CQRS](https://martinfowler.com/bliki/CQRS.html).

Strict CQS uses queries without observable state change and commands without
returned values; useful exceptions are discussed. CQRS separates read/write models.
Separate databases are an option, not a necessary consequence of either principle.

## S31

**Kotlin kotlinx-datetime — LocalDate.** Official library documentation:
[type contract](https://kotlinlang.org/api/kotlinx-datetime/kotlinx-datetime/kotlinx.datetime/-local-date/).

A calendar date has no time zone and does not identify an instant. Use this as a
counterexample to requiring a zone for every date. Mapping local dates/times to
instants requires an explicit conversion contract.

## S32

**Alistair Cockburn — Hexagonal Architecture, original 2005 article.**
Author architecture description:
[article](https://alistair.cockburn.us/hexagonal-architecture).

Separate application semantics from UI and infrastructure through ports/adapters,
including operation without real external devices. The article does not prescribe
a fixed port count or an interface declaration for every class.

## S33

**Chris Richardson — Transactional Outbox.** Author pattern catalog:
[entry](https://microservices.io/patterns/data/transactional-outbox.html).

Store an outgoing message in the same transaction as the relevant data, then relay
it. Publication can repeat, so outbox alone does not prove exactly-once delivery.
Apply it to actual consistency/delivery requirements, not every orchestrator.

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

Variance annotations describe structural variance; they do not change all
structural comparisons. Apply to the selected TypeScript compiler, not to
nominal languages.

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

## S54

**Bertrand Meyer — Applying “Design by Contract” (1992).** Original paper:
[paper](https://www.kth.se/social/files/59526bfb56be5b4f17000807/meyer-92-contracts.pdf).

Use caller preconditions, supplier postconditions, and invariants to state
obligations and guarantees. Adapt enforcement to the actual boundary. A
public validation outcome belongs in the promised behavior. Selective runtime
assertions and language mechanisms have their own scope.

## S55

**MIT 6.031 — Software Construction readings.** Course guidance:
[specifications](https://web.mit.edu/6.031/www/sp22/classes/06-specifications/),
[designing specifications](https://web.mit.edu/6.031/www/sp22/classes/07-designing-specs/),
[abstraction functions and representation invariants](https://web.mit.edu/6.031/www/sp22/classes/11-abstraction-functions-rep-invariants/),
[testing](https://web.mit.edu/6.031/www/sp22/classes/03-testing/).

Use preconditions and postconditions, declarative results, sufficient
determinacy, and deliberate strength. Separate the abstract value that a
client can reason about from the representation invariant that an implementer
checks. Choose behavioral partitions and boundary cases from the specification.

## S56

**Leslie Lamport — Specifying Systems.** Author's book and examples:
[book and contents](https://lamport.azurewebsites.net/tla/book.html),
[author's PDF](https://lamport.azurewebsites.net/tla/book-02-08-08.pdf).

Use Chapter 3 for asynchronous interfaces and Chapter 8 for liveness and
fairness. Separate rules forbidding observable invalid histories from progress
promises that need environment or scheduling assumptions. A state table
captures these decisions for modest designs. Formal modeling and verification
depend on the guarantees and assumptions of the actual system.

## S57

**Maurice P. Herlihy and Jeannette M. Wing — Linearizability: A Correctness
Condition for Concurrent Objects (1990)** and **Gal Sela, Maurice Herlihy,
and Erez Petrank — Linearizability: A Typo (2021).** Original definition
and research correction.
[1990 paper, §2.2](https://www.cs.cmu.edu/~wing/publications/HerlihyWing90.pdf#page=6)
[2021 correction](https://arxiv.org/abs/2105.06737)

Linearizability relates concurrent histories to legal sequential behavior.
The corrected definition applies real-time precedence to the extended history
that includes responses added for selected pending invocations. A finite set
of passing histories gives bounded evidence. The client contract determines
whether linearizability or a weaker consistency model is appropriate.

## S58

**Koen Claessen and John Hughes — QuickCheck: A Lightweight Tool for Random
Testing of Haskell Programs (2000).** Original work:
[publication](https://research.chalmers.se/en/publication/237427),
[original paper](https://www.cs.tufts.edu/comp/150FP/archive/john-hughes/quick.pdf).

Derive executable properties from the contract and generate suitable inputs.
Use targeted boundaries and controls alongside generated cases. Generators,
properties, and the sampled inputs determine the strength of the evidence.
The approach applies beyond the paper's Haskell implementation.

## S59

**Malcolm Featonby — Making Retries Safe with Idempotent APIs.** AWS
engineering guidance:
[article](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/).

Distinguish repeated intent from a different request sharing an identifier.
Define the caller scope, duplicate record lifetime, late arrivals, and conflict
behavior. Featonby describes a response with equivalent semantics within the
retry window and an atomic record of the intent together with the protected
effect in the example service. Derive the actual replay and recovery guarantees
from the authority available for those effects.

## S60

**Pact — How Pact works.** Tool documentation:
[consumer and provider verification](https://docs.pact.io/getting_started/how_pact_works).

Replay a consumer's independently specified interactions with the provider
and compare responses to the consumer's expectations under the relevant
provider states. Use the approach across independent deployments where valuable.
Domain invariants, ordering across interactions, ownership, and concurrency
need checks that observe those properties.

## S61

**Vue — Lifecycle Hooks and Global API.** Official framework documentation.
[Unmount lifecycle](https://vuejs.org/api/composition-api-lifecycle.html#onunmounted)
[DOM update timing and nextTick](https://vuejs.org/api/general.html#nexttick)

Use the actual host's mount, rendering, and cleanup rules. Vue distinguishes
a reactive state mutation from the later DOM flush. That distinction motivates
checking the observable commit before a ready event. The component's guarantees
about retired requests, shared work, and notifications require their own design.

## S62

**David Abrahams — Exception-Safety in Generic Components.** Author's paper
on C++ library components: [exception guarantees](https://www.boost.org/doc/libs/1_32_0/more/generic_exception_safety.html).

Use the distinction between preserving invariants and resources, rolling
back the operation's state, and guaranteeing a particular operation does not
throw. The paper's guarantees are scoped to C++ components. Apply the
distinction to the observable state and effects an API can control.

## S63

**RFC 9457 — Problem Details for HTTP APIs.** IETF specification:
[security considerations](https://www.rfc-editor.org/rfc/rfc9457.html#section-5).

Problem Details represents a problem at the HTTP interface. It can expose
safe fields that clients use while keeping implementation diagnostics at
their own boundary. Apply the format's normative rules when the API adopts it.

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

## S68

**Protocol Buffers — Schema evolution.** Official guides for
[proto3](https://protobuf.dev/programming-guides/proto3/) and
[ProtoJSON](https://protobuf.dev/programming-guides/json/).
Check binary compatibility, generated consumers and JSON handling separately.
Unknown fields can be lost when crossing a JSON boundary.

## S69

**RFC 9110 — HTTP Semantics.** IETF specification,
[section 9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2).
The intended server effect of repeated identical requests defines HTTP
idempotency. Responses may differ. Check application-level replay guarantees.

## S70

**Google AIP-158 — [Pagination](https://google.aip.dev/158).** Google API guidance.
One design uses opaque continuation tokens and allows an empty intermediate
page. Other APIs may choose different end signals and consistency policies.
