# Contract examples in JavaScript

These local models test specific decisions in the installed pseudocode.
They do not simulate database durability, network delivery or a UI framework.

## Export and cleanup

Replay the [review example](../../skills/software-design-and-api-contract-review/references/review.md#review-a-change)
against the proposed code and a repair. The sink stores the same immutable
row in both runs. These cases assume closing succeeds.

<!-- example: js-export-review -->
```javascript
import assert from "node:assert/strict";

const row = Object.freeze({id: 7});
const full = new Error("SinkFull");

function run(pages, fixed, reject = false) {
  const saved = [];
  let closes = 0;
  let outcome;
  const close = () => { closes++; };
  try {
    try {
      let token = 0;
      while (token !== null) {
        const page = pages[token];
        token = page.next;
        if (page.rows.length === 0) {
          if (!fixed) break;
          continue;
        }
        if (reject) throw full;
        saved.push(...page.rows);
      }
      if (!fixed) close();
      outcome = "Complete";
    } finally {
      if (fixed) close();
    }
  } catch (error) {
    outcome = error;
  }
  return {saved, closes, outcome};
}

const last = {rows: [row], next: null};
const pages = [{rows: [], next: 1}, last];
assert.deepEqual(run(pages, false), {saved: [], closes: 1, outcome: "Complete"});
const repaired = run(pages, true);
assert.deepEqual(repaired, {saved: [row], closes: 1, outcome: "Complete"});
assert.equal(repaired.saved[0], row);
assert.deepEqual(run([{rows: [], next: null}], true), {saved: [], closes: 1, outcome: "Complete"});
assert.deepEqual(run([last], false, true), {saved: [], closes: 0, outcome: full});
assert.deepEqual(run([last], true, true), {saved: [], closes: 1, outcome: full});
```

## Recording a cleanup error

The [draft store](../../skills/software-design-and-api-contract-review/references/failure-contracts.md#commit-and-cleanup)
owns the handle. Force release to fail on all paths. The injected commit
outcomes model information available to the caller, including a lost reply.

<!-- example: js-commit-cleanup -->
```javascript
import assert from "node:assert/strict";

// One caller and fixed payload within the validity window. Calls are serialized.
const receipts = new Map();
const diagnostics = [];
const releaseError = new Error("release");
const release = () => { throw releaseError; };
function save(intent, mode) {
  try {
    if (mode === "offline") throw new Error("StorageUnavailable");
    if (receipts.has(intent)) return {saved: receipts.get(intent)};
    const receipt = {id: receipts.size + 1};
    receipts.set(intent, receipt);
    if (mode === "lost") throw new Error("OutcomeUnknown");
    return {saved: receipt};
  } finally {
    try {
      release();
    } catch (error) {
      diagnostics.push({intent, error});
    }
  }
}

assert.deepEqual(save("a", "ok"), {saved: {id: 1}});
assert.throws(() => save("b", "offline"), /StorageUnavailable/);
assert.equal(receipts.has("b"), false);
assert.throws(() => save("b", "lost"), /OutcomeUnknown/);
assert.deepEqual(receipts.get("b"), {id: 2});
const original = receipts.get("b");
assert.equal(save("b", "ok").saved, original);
assert.equal(receipts.size, 2);
assert.deepEqual(diagnostics, ["a", "b", "b", "b"].map(intent => ({intent, error: releaseError})));
```

## Terminal traversal

Use a recording source to check [record grammar and termination](../../skills/software-design-and-api-contract-review/references/worked-example.md#single-record-and-sequence).
Each read supplies one byte, EOF or failure. The byte source stays open.
This probe concerns terminal calls and framing, independent of chunk size.

<!-- example: js-parser-terminal -->
```javascript
import assert from "node:assert/strict";

function parseRecord(bytes) {
  return bytes.length >= 1 && bytes.length <= 8 && bytes.every(b => b >= 65 && b <= 90)
    ? String.fromCharCode(...bytes) : "InvalidRecord";
}

function traversal(readAtMost) {
  let number = 1;
  let stopped = false;
  function close() { stopped = true; }
  function finish(result) { close(); return result; }
  function next() {
    if (stopped) return "End";
    const bytes = [];
    for (;;) {
      const byte = readAtMost(1);
      if (byte === "ReadFailure") return finish(byte);
      if (byte === "End" && bytes.length === 0) return finish("End");
      const invalid = "InvalidRecord(" + number + ")";
      if (byte === "End") return finish(invalid);
      if (byte === 10) {
        const result = parseRecord(bytes);
        if (result === "InvalidRecord") return finish(invalid);
        number++;
        return result;
      }
      if (bytes.length === 8) return finish(invalid);
      bytes.push(byte);
    }
  }
  return {next, close};
}

for (const input of ["A", "ABCDEFGH"]) assert.equal(parseRecord(Buffer.from(input)), input);
for (const input of ["", "ABCDEFGHI", "a", "A\n"]) {
  assert.equal(parseRecord(Buffer.from(input)), "InvalidRecord");
}
for (const [input, final, expected] of [
  ["A\n", "End", ["A", "End"]],
  ["A\nB", "End", ["A", "InvalidRecord(2)"]],
  ["A\nB", "ReadFailure", ["A", "ReadFailure"]],
  ["A\r\n", "End", ["InvalidRecord(1)"]],
  ["ABCDEFGHI", "ReadFailure", ["InvalidRecord(1)"]],
  ["A\nB\n", "End", ["A"]],
  ["A\n", "End", []],
]) {
  const source = [...Buffer.from(input), final];
  let reads = 0;
  const it = traversal(() => source[reads++]);
  assert.equal(reads, 0);
  for (const result of expected) assert.equal(it.next(), result);
  const position = reads;
  if (input === "ABCDEFGHI") assert.equal(position, 9);
  if (expected.at(-1) === "A" || !expected.length) it.close();
  assert.equal(it.next(), "End");
  it.close();
  it.close();
  assert.equal(it.next(), "End");
  assert.equal(reads, position);
}
```

## Preview retry

Drive [retry and visible commit](../../skills/software-design-and-api-contract-review/references/component-contracts.md#define-the-lifecycle-and-race-outcomes)
in a single host with a deferred render queue. Compare generations even
when document identifiers coincide.

<!-- example: js-preview-retry -->
```javascript
import assert from "node:assert/strict";

let state, current;
const loads = [], events = [];
function start(id) {
  state = "loading";
  current = {id};
  loads.push(current);
}
function assign(id) {
  if (id !== current?.id) start(id);
}
function retry() {
  if (state !== "unavailable") return "NotAvailable";
  start(current.id);
  return "Started";
}
function settle(request, success) {
  if (state !== "loading" || request !== current) return;
  if (!success) {
    state = "unavailable";
    events.push("Unavailable " + request.id);
    return;
  }
  state = "rendering";
  return () => {
    if (state !== "rendering" || request !== current) return;
    state = "ready";
    events.push("Ready " + request.id);
  };
}

assign("A");
settle(current, false);
assign("A");
assert.equal(loads.length, 1);
assert.equal(retry(), "Started");
assert.equal(retry(), "NotAvailable");
assert.equal(loads.length, 2);
const commit = settle(current, true);
assert.deepEqual(events, ["Unavailable A"]);
commit();
assert.equal(retry(), "NotAvailable");
assign("B");
settle(current, false);
assert.equal(retry(), "Started");
const stale = settle(current, true);
assign("A");
assign("B");
const queued = settle(current, true);
stale();
state = "disposed";
queued();
assert.equal(retry(), "NotAvailable");
assert.deepEqual(events, ["Unavailable A", "Ready A", "Unavailable B"]);
```
