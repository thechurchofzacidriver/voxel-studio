import assert from "node:assert/strict";
import { exportGeometryAsset, validateGeometryAsset, createStagePackage, createStageBundle, validateStageBundle, loadStageGeometry } from "../stage-tools/geometry-package.mjs";

// A deterministic sphere-like point sample, matching the renderer-neutral data
// shape produced by Studio's current geometry pipeline (xyz + t + size + edges).
const positions = new Float32Array([
  0, 1, 0,
  1, 0, 0,
  0, -1, 0,
  -1, 0, 0,
  0, 0, 1,
  0, 0, -1
]);
const asset = exportGeometryAsset({
  geometryId: "sphere",
  positions,
  parameters: new Float32Array([0, .2, .4, .6, .8, 1]),
  sizes: new Float32Array(6).fill(.02),
  edges: [[0,1],[1,2],[2,3],[3,0],[0,4],[0,5]],
  metadata: { sourceShapeId: "sphere", generator: "stage-contract-test", generatorVersion: "1.0.0" }
});
assert.equal(validateGeometryAsset(asset), true);
const stage = createStagePackage({
  stageId: "contract-smoke-sphere",
  title: { fa: "آزمون کره", en: "Sphere contract smoke test" },
  geometryAsset: asset,
  design: { palette: "aurora", motion: { tempo: 1 } },
  progression: { events: [{ eventId: "reveal-form", trigger: { type: "stage-start" }, reveal: ["geometry"] }] }
});

const bundle = createStageBundle({ stage, geometryAsset: asset });
const independent = validateStageBundle(JSON.parse(JSON.stringify(bundle)));
assert.deepEqual(Array.from(independent.geometry.positions), Array.from(positions));
assert.equal(bundle.manifest.files.length, 2);
const brokenBundle = structuredClone(bundle);
brokenBundle.files["stage.json"].title.fa = "دستکاری";
assert.throws(() => validateStageBundle(brokenBundle), /integrity check failed/);
assert.throws(() => validateStageBundle({ ...bundle, files: { "stage.json": stage } }), /manifest contains a missing or duplicate file/);

const loaded = loadStageGeometry(stage, asset);
assert.deepEqual(Array.from(loaded.positions), Array.from(positions));
assert.equal(loaded.parameters.length, 6);
assert.equal(loaded.sizes.length, 6);
assert.equal(loaded.edges.length, 12);
assert.equal(stage.geometry.geometryId, "sphere");

// Defensive validation: malformed indices, non-finite coordinates and mismatched IDs.
assert.throws(() => exportGeometryAsset({ geometryId: "bad", positions: [0, NaN, 0] }), /non-finite/);
assert.throws(() => exportGeometryAsset({ geometryId: "bad", positions: [0,0,0], edges: [[0,1]] }), /invalid point index/);
assert.throws(() => loadStageGeometry(stage, { ...asset, geometryId: "cube" }), /IDs do not match/);
assert.throws(() => validateGeometryAsset({ ...asset, points: [{ position: [0, Infinity, 0], t: 0, size: .02 }] }), /finite coordinates/);

console.log("PASSED stage-data contract: sphere export → package → independent load");
console.log("PASSED validation: finite coordinates, point indices, stable IDs, schema");
