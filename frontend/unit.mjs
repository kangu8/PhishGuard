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
