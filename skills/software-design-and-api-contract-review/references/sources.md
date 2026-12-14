# Primary sources and applicability

Open a cited ID only when the decision depends on it. Check the applicable
edition and adoption of a specification. Distinguish normative requirements,
research results and design heuristics. The checklists are engineering
guidance. IDs are stable and intentionally nonconsecutive.

## Contents

- Modularity and design principles [S01](#s01) [S02](#s02) [S03](#s03) [S04](#s04) [S05](#s05) [S06](#s06) [S07](#s07)
- Signatures and collaboration [S10](#s10) [S11](#s11) [S12](#s12) [S13](#s13)
- Architecture and versioning [S25](#s25) [S27](#s27) [S28](#s28) [S29](#s29) [S30](#s30) [S32](#s32) [S33](#s33)
- Specification and verification [S54](#s54) [S55](#s55) [S56](#s56) [S57](#s57) [S58](#s58) [S59](#s59) [S60](#s60)
- Network APIs [S71](#s71) [S72](#s72) [S73](#s73) [S74](#s74) [S75](#s75)
- Failure, data and protocols [S62](#s62) [S63](#s63) [S68](#s68) [S69](#s69) [S70](#s70)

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
simplicity. These are heuristics. Measure usability through real calls.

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
[article](https://objectmentor.com/resources/articles/ocp.pdf) ·
[archived PDF](https://web.archive.org/web/20150905081105id_/http://www.objectmentor.com/resources/articles/ocp.pdf).

Strategic Closure limits protection to selected likely changes; closure against
every change is impossible. Do not use OCP to require speculative extension points
or forbid corrections to existing code.

## S06

**Robert C. Martin — The Interface Segregation Principle.** Author explanation:
[article](https://objectmentor.com/resources/articles/isp.pdf) ·
[archived PDF](https://web.archive.org/web/20150905081110id_/http://www.objectmentor.com/resources/articles/isp.pdf).

Separate unrelated operation groups around client needs; one object can implement
several roles. Method count does not replace cohesion or justify one interface
for every method.

## S07

**Robert C. Martin — The Dependency Inversion Principle.** Author explanation:
[article](https://objectmentor.com/resources/articles/dip.pdf) ·
[archived PDF](https://web.archive.org/web/20150905081103id_/http://www.objectmentor.com/resources/articles/dip.pdf).

Derive dependency direction from the roles of policy, abstractions and details.
Apply the principle independently of interfaces and injection tools.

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

**Koen Claessen and John Hughes — QuickCheck (2000).** Original work:
[publication](https://research.chalmers.se/en/publication/237427),
[original paper](https://www.cs.tufts.edu/comp/150FP/archive/john-hughes/quick.pdf).

Derive executable properties from the contract and generate suitable inputs.
Use targeted boundaries and controls alongside generated cases. Generators,
properties, and the sampled inputs determine the strength of the evidence.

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

## S62

**David Abrahams — Exception-Safety in Generic Components.** Author's paper on library components, [exception guarantees](https://www.boost.org/doc/libs/1_32_0/more/generic_exception_safety.html).

Use the distinction between preserving invariants and resources, rolling
back the operation's state, and guaranteeing a particular operation does not
throw. Apply the
distinction to the observable state and effects an API can control.

## S63

**RFC 9457 — Problem Details for HTTP APIs.** IETF specification:
[members](https://www.rfc-editor.org/rfc/rfc9457.html#section-3.1) and
[security considerations](https://www.rfc-editor.org/rfc/rfc9457.html#section-5).

Problem Details represents a problem at the HTTP interface. It can expose
safe fields that clients use while keeping implementation diagnostics at
their own boundary. Apply the format's normative rules when the API adopts it.

## S68

**Protocol Buffers — Schema evolution.** Official guides for
[proto3](https://protobuf.dev/programming-guides/proto3/) and
[ProtoJSON](https://protobuf.dev/programming-guides/json/).
Check binary compatibility, generated consumers and JSON handling separately.
Unknown fields can be lost when crossing a JSON boundary.

## S69

**RFC 9110 — HTTP Semantics.** IETF specification,
[method properties](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2),
[Retry-After](https://www.rfc-editor.org/rfc/rfc9110.html#section-10.2.3),
[If-Match](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.1) and
[status codes](https://www.rfc-editor.org/rfc/rfc9110.html#section-15).
The intended server effect of repeated identical requests defines HTTP
idempotency. Responses may differ. Check application-level replay guarantees.

## S70

**Google AIP-158 — [Pagination](https://google.aip.dev/158).** Google API guidance.
One design uses opaque continuation tokens and allows an empty intermediate
page. Other APIs may choose different end signals and consistency policies.

## S71

**[OpenAPI Specification 3.1.1](https://spec.openapis.org/oas/v3.1.1.html).**
Check the declared version before interpreting operations, schema dialect,
response matching, callbacks and webhooks.

## S72

**[RFC 6585](https://www.rfc-editor.org/rfc/rfc6585.txt), §§3–4.**
The optional codes 428 and 429 distinguish a required precondition from
rate limiting. The provider defines quota accounting.

## S73

**[GraphQL specification, September 2025](https://spec.graphql.org/September2025/#sec-Response).**
Sections 6 and 7 cover execution, null propagation and response shape.

## S74

**gRPC guides on [status codes](https://grpc.io/docs/guides/status-codes/),
[deadlines](https://grpc.io/docs/guides/deadlines/) and
[retries](https://grpc.io/docs/guides/retry/).** Verify client configuration
and the library's behavior separately from the service's effect.

## S75

**[Stripe webhook delivery](https://docs.stripe.com/webhooks#event-delivery-behaviors).**
One example of provider-specific retries, ordering and duplicates.
Check the actual sender's delivery contract.
