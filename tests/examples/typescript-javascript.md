# TypeScript and JavaScript examples and caveats

TypeScript examples use strict checking. Node.js probes use structuredClone
and shared memory. Check the project's supported compiler and runtime.
[State-leak audit](../../skills/software-design-and-api-contract-review/references/state-leak-audit.md)

## Contents

- [TypeScript: options and alternatives](#typescript-options-and-alternatives)
- [TypeScript: readonly types and frozen objects](#typescript-readonly-types-and-frozen-objects)
- [TypeScript: readonly alias compatibility](#typescript-readonly-alias-compatibility)
- [TypeScript: privacy and type boundaries](#typescript-privacy-and-type-boundaries)
- [TypeScript: parameter variance and behavioral substitution](#typescript-parameter-variance-and-behavioral-substitution)
- [JavaScript: buffer views, copies, and shared storage](#javascript-buffer-views-copies-and-shared-storage)
- [TypeScript: variance and replaceable function slots](#typescript-variance-and-replaceable-function-slots)
- [JavaScript: cancelling a wait](#javascript-cancelling-a-wait)

## TypeScript: options and alternatives

Choose an options object for the operation's meaning; request data need not all
be optional. A discriminated union can express alternative pagination modes.
Numeric bounds still require runtime validation. This declaration and call-site
sketch omits the implementation of `searchProducts`:

<!-- example: ts-options -->
```ts
type Pagination =
  | {
      readonly kind: 'offset';
      readonly offset: number;
      readonly limit: number;
    }
  | {
      readonly kind: 'cursor';
      readonly after?: string;
      readonly limit: number;
    };

interface SearchOptions {
  readonly pagination: Pagination;
  readonly sort?: 'priceAsc' | 'priceDesc';
}

interface ProductView {
  readonly id: string;
  readonly name: string;
}

interface ProductPage {
  readonly items: ReadonlyArray<ProductView>;
  readonly nextCursor: string | null;
}

declare function searchProducts(
  query: string,
  options: SearchOptions,
): Promise<ProductPage>;

const result = searchProducts('keyboard', {
  pagination: { kind: 'offset', offset: 0, limit: 25 },
  sort: 'priceAsc',
});
```

In cursor mode, omit `after` for the first page. Pass each returned non-null
`nextCursor` unchanged as `after` with the same query and sort. A null cursor
ends traversal. Even an empty page can have a continuation. [S70](../../skills/software-design-and-api-contract-review/references/sources.md#s70)
In offset mode this example returns null for the cursor and uses a zero-based
offset. Advance by the returned length until an empty page. Require positive
integer limits and nonnegative integer offsets.

Before publication, define size bounds, defaults, query rules and errors.
If callers require each original item once, use a stable order including a
tie breaker and identify who preserves the starting snapshot. Test a price
change across pages and specify expiry and mismatched cursor behavior.
A TypeScript union neither validates arbitrary JSON nor provides general exact
object types; validate external input and define the extra-field policy.

`ReadonlyArray<ProductView>` restricts writes through that type. It does not
freeze the runtime array or create a snapshot. Provide any snapshot guarantee
through implementation and contract [S19](sources.md#s19).

## TypeScript: readonly types and frozen objects

`Readonly<T>` applies read-only properties at that type level; nested objects and
other mutable references can still change state [S19](sources.md#s19).
`Object.freeze()` operates on the supplied object's own properties and returns
that same object. It does not recursively freeze referenced objects
[S35](sources.md#s35). This complete TypeScript example demonstrates the failed
controls and then copies and freezes a known plain-data shape:

<!-- example: ts-readonly -->
```ts
type RetryOptions = {
  policy: { maxAttempts: number };
};

const callerOwned: RetryOptions = { policy: { maxAttempts: 3 } };
const exposed: Readonly<RetryOptions> = callerOwned;
exposed.policy.maxAttempts = 7; // Allowed: the nested property is mutable.

const shallow = Object.freeze({ ...callerOwned });
shallow.policy.maxAttempts = 9; // Also changes callerOwned.policy.

const snapshot = Object.freeze({
  policy: Object.freeze({ maxAttempts: callerOwned.policy.maxAttempts }),
});
callerOwned.policy.maxAttempts = 11;
console.log(snapshot.policy.maxAttempts); // 9: no shared mutable nested object.
```

This control works for the shown shape because it copies its only mutable child
and freezes both plain objects. Validate domain constraints separately. If the
shape gains an array or another object, revisit the whole path. Freezing a
caller-owned object in place can also violate the caller's mutation contract;
copy first when independent ownership is promised. Do not generalize this
example into a universal deep-freeze helper: accessor behavior, class private
state, and resources need their own analysis.

## TypeScript: readonly alias compatibility

TypeScript's structural property compatibility can accept a writable alias
to a readonly property even without a cast. A mutation through that alias is
visible in the original object. Do not confuse a readonly annotation with
a runtime protection or a complete compile-time ownership mechanism
[S19](sources.md#s19). This probe also distinguishes the readonly array type,
which does not assign to a mutable array type in the same way.

<!-- example: ts-writable-alias -->
```ts
const owner = { value: 1 };
const view: Readonly<{ value: number }> = owner;
const writable: { value: number } = view;
writable.value = 7;
if (view.value !== 7) throw new Error('Expected shared writable alias');

const snapshot = Object.freeze({ value: owner.value });
owner.value = 9;
if (snapshot.value !== 7) throw new Error('Snapshot changed');

const list: ReadonlyArray<number> = [1];
// @ts-expect-error ReadonlyArray is not assignable to Array.
const mutableList: number[] = list;
```

ReadonlyArray can still share a mutable original array. The point is to trace
actual assignment and storage semantics, not assume every readonly type has
the same compatibility rules. Preserve a documented live view when intended.

## TypeScript: privacy and type boundaries

Distinguish TypeScript's type-checked `private`/`protected` from JavaScript `#field`
privacy enforced at runtime [S20](sources.md#s20). Neither mechanism makes an
object returned from a private field immutable, replaces authorization, or hides
an in-memory secret from the process owner.

Do not create a TypeScript interface merely to copy a class. Structural
compatibility permits an appropriate contract without explicit `implements`;
it does not prove behavioral guarantees [S21](sources.md#s21). Export consumer
types deliberately instead of exposing every internal module.

`type UserId = string` and `type OrderId = string` do not distinguish value roles.
Separate class names with matching public instance members are also insufficient.
When confusion matters, use types with distinct brands/discriminants or appropriate
private/protected members originating in different classes [S21](sources.md#s21).
Check how values are created and validated; a type assertion performs no validation.

## TypeScript: parameter variance and behavioral substitution

With strictFunctionTypes, function parameter positions receive stricter checks,
but method declarations remain bivariant. The following complete TypeScript
probe compiles in strict mode and catches the runtime violation. Its
@ts-expect-error is a negative type-check control, not a suppressed production
error [S45](sources.md#s45).

<!-- example: ts-variance -->
```ts
interface MethodConsumer {
  consume(value: string | number): void;
}

const unsafe: MethodConsumer = {
  consume(value: string): void {
    value.toLowerCase();
  },
};

let rejected = false;
try {
  unsafe.consume(42);
} catch (error) {
  rejected = error instanceof TypeError;
}
if (!rejected) throw new Error('Expected method contract violation');

interface FunctionConsumer {
  consume: (value: string | number) => void;
}

const narrow = (value: string): void => { value.toLowerCase(); };
// @ts-expect-error A string-only function cannot handle all promised inputs.
const invalid: FunctionConsumer = { consume: narrow };

const safe: FunctionConsumer = {
  consume: value => { String(value).toLowerCase(); },
};
safe.consume(42);
```

For a consumer role, accepting at least the promised input domain and returning
a result within the promised output domain is the behavioral baseline. Mutable
containers and read/write positions often need invariance or explicit ownership
restrictions; do not infer soundness from accepted assignments. Function-valued
properties can help TypeScript enforce parameter variance but do not prove
semantic substitution. Review existing public API compatibility before changing
method syntax.

## JavaScript: buffer views, copies, and shared storage

Object identity alone cannot establish storage isolation. Node.js `Buffer.slice()`
shares bytes, unlike ordinary typed-array `slice()`. Node.js deprecated the
Buffer method in 16.15.0/17.5.0; prefer `subarray()` for intentional sharing
and an explicit copy for independence [S41](sources.md#s41). The example retains
the deprecated method as a legacy-behavior probe, not a recommended new API. `structuredClone()` of shared memory preserves shared bytes
even through distinct wrapper objects [S42](sources.md#s42). This complete Node.js
example checks the observable behavior:

<!-- example: js-buffers -->
```javascript
import assert from "node:assert/strict";
import { Buffer } from "node:buffer";

const owner = Buffer.alloc(2);
owner.set([3, 5]);
const view = owner.slice(); // Deprecated; intentional legacy view probe.
assert.notEqual(view, owner);
view[0] = 9;
assert.equal(owner[0], 9);

const copy = new Uint8Array(owner); // Copy this byte view into independent storage.
copy[0] = 1;
assert.equal(owner[0], 9);

const narrowView = owner.subarray(1, 2); // Preferred API for an intentional view.
narrowView[0] = 6;
assert.equal(owner[1], 6); // A view still shares storage.
new Uint8Array(narrowView.buffer)[owner.byteOffset] = 7;
assert.equal(owner[0], 7); // Access beyond narrowView's visible range.

const shared = new Uint8Array(new SharedArrayBuffer(2));
const cloned = structuredClone(shared);
assert.notEqual(cloned, shared);
assert.notEqual(cloned.buffer, shared.buffer);
cloned[0] = 8;
assert.equal(shared[0], 8); // Distinct objects, shared underlying memory.

const ordinary = new Uint8Array([2, 6]);
const ordinaryClone = structuredClone(ordinary);
ordinaryClone[0] = 7;
assert.equal(ordinary[0], 2); // Control: ordinary buffer bytes were copied.
```

Check the actual overload and runtime. A byte view and its `.buffer` give different
copy/share behavior to constructors; some Node buffers also use pooled storage.
A view's bounds do not restrict all authority reachable through `.buffer`
[S41](sources.md#s41). If isolation is promised, inspect the reachable storage and
test relevant reads/writes; sharing alone is not a defect.

Transferring an ordinary transferable `ArrayBuffer` detaches the source; transfer
is an ownership change, not a transparent snapshot repair. Browser shared-memory
availability also has isolation restrictions [S42](sources.md#s42). Copying a
concurrently changing buffer still needs a consistency protocol if a coherent
snapshot is promised. Do not generalize this byte-copy control to arbitrary graphs.

## TypeScript: variance and replaceable function slots

Function-valued properties improve parameter checking compared with bivariant
methods, but writable properties introduce another aliasing problem. A wider
producer can replace a function with one that no longer returns the narrower
type; a narrower consumer can replace a function so the original wider consumer
can no longer accept its promised inputs. Check operation replacement separately
from call-site variance. The following TypeScript strict-mode probe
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

## JavaScript: cancelling a wait

This JavaScript example isolates a cancelled wait from the underlying
operation. Deferred promises make the interleaving deterministic; the
simulated effect is local, not external I/O.

<!-- example: js-cancel-wait -->
```javascript
import assert from "node:assert/strict";

let complete;
let applied = false;
const operation = new Promise(resolve => {
  complete = () => { applied = true; resolve("committed"); };
});
let stopWaiting;
const cancelledWait = new Promise((_, reject) => {
  stopWaiting = () => reject(new Error("wait cancelled"));
});
const observation = Promise.race([operation, cancelledWait]);
stopWaiting();
const otherObserver = operation.then(value => value);
await assert.rejects(observation, /wait cancelled/);
assert.equal(applied, false);
complete();
assert.equal(await otherObserver, "committed");
assert.equal(await operation, "committed");
assert.equal(applied, true);
```

[Promise.race](sources.md#s65) settles the observation here. The operation
continues and other observers retain their promised result. Define who handles
a late rejection and releases abandoned subscriptions when the original
caller no longer waits.
