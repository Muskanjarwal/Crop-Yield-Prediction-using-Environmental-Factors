import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { recommend } from "../site/predict.js";

const read = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url)));
const model = read("../site/model.json");

test("the browser gives the same top 3 as Python", () => {
  for (const { values, top3 } of read("./expected.json"))
    assert.deepEqual(recommend(model, values).top.map((t) => t.crop), top3);
});

test("an impossible field is flagged, a normal one is not", () => {
  assert.equal(recommend(model, [0, 0, 0, 5, 10, 9.5, 1000]).reliable, false);
  assert.equal(recommend(model, [80, 48, 40, 23.7, 82, 6.4, 236]).reliable, true);
});

test("in-range values that suit no crop together are flagged", () => {
  const result = recommend(model, [140, 5, 205, 43, 15, 3.6, 25]);
  assert.deepEqual(result.outside, []);
  assert.equal(result.reliable, false);
});

test("works without a soil test", () => {
  const result = recommend(model, [null, null, null, 23.7, 82, 6.4, 236]);
  assert.ok(result.top.some((t) => t.crop === "rice"));
  assert.equal(result.top[0].checks.length, 4);
});

test("a crop with one very wrong condition is not suitable", () => {
  const { top } = recommend(model, [40, 68, 80, 19, 17, 7.3, 80]);
  assert.deepEqual(top.map((t) => t.suitable), [true, false, false]);
});
