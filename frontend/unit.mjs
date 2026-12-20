import test from "node:test";
import assert from "node:assert/strict";
import { route, delayFor } from "./src/navigation.ts";
test("only navigate to a local page or opaque analysis ID", () => {
  const key = "b".repeat(48);
  assert.equal(route("#" + key), key);
  assert.equal(route("#2"), "2");
  assert.equal(route("#1"), "0");
  assert.equal(route("#3"), "0");
  assert.equal(route("#../users"), "0");
});
test("polling backs off and stops", () => {
  assert.equal(delayFor("queued", 500), 800);
  assert.equal(delayFor("running", 3000), 4000);
  for (const state of ["partial", "failed", "cancelled", "completed"])
    assert.equal(delayFor(state, 350), null);
});

import { compareDomains } from "./src/domains.ts";
test("separate edits preserve neutralized domain labels", () => {
  const a = "portal[.]example",
    b = "p0rta1[.]example";
  const [left, right] = compareDomains(a, b);
  assert.equal(left.map((p) => p.text).join(""), a);
  assert.deepEqual(
    right.filter((p) => p.changed).map((p) => p.text),
    ["0", "1"],
  );
  assert.deepEqual(
    compareDomains("abc[.]example", "ab[.]example")[0]
      .filter((p) => p.changed)
      .map((p) => p.text),
    ["c"],
  );
});
