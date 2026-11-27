import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {buildings,cumulative,positionAt} from "../web/scene.js";

test("distance-based interpolation is stable at path corners and edges", () => {
  const path = [[0,0],[1,0],[1,3]];
  const length = cumulative(path);
  assert.deepEqual(length,[0,1,4]);
  assert.deepEqual(positionAt(path,length,.5),[1,1]);
  assert.deepEqual(positionAt(path,length,-1),[0,0]);
  assert.deepEqual(positionAt(path,length,2),[1,3]);
});
test("every borough has a renderable network and five valid routes", () => {
  const demo = JSON.parse(readFileSync(new URL("../web/demo-data.json",import.meta.url)));
  assert.equal(demo.scenes.length,5);
  const ids = new Set();
  for (const {roads,routes} of demo.scenes) {
    assert.ok(buildings(roads).length > 50);
    assert.equal(routes.length,5);
    for (const route of routes) {
      assert.equal(ids.has(route.id),false);
      ids.add(route.id);
      assert.ok(cumulative(route.line).at(-1) > 0);
      assert.equal(route.features.length,7);
      assert.ok(route.eta_s > 0);
    }
  }
});
