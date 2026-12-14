import assert from "node:assert/strict";
import { exportGeometryAsset, createStagePackage, createStageBundle } from "../stage-tools/geometry-package.mjs";
import { loadGameStageBundle } from "../game/stage-loader.mjs";

const sourcePositions = new Float32Array([
  -1,0,0, 0,1,0, 1,0,0, 0,-1,0, 0,0,1
]);
const sourceT = new Float32Array([0,.25,.5,.75,1]);
const sourceSizes = new Float32Array([.02,.021,.022,.023,.024]);
const sourceEdges = [[0,1],[1,2],[2,3],[3,0],[0,4]];
const asset = exportGeometryAsset({
  geometryId: "game-loader-roundtrip",
  positions: sourcePositions,
  parameters: sourceT,
  sizes: sourceSizes,
  edges: sourceEdges,
  metadata: { sourceProduct: "voxel-studio" }
});
const stage = createStagePackage({
  stageId: "game-loader-roundtrip-stage",
  title: { en: "Game loader round-trip" },
  geometryAsset: asset
});
const bundle = createStageBundle({ stage, geometryAsset: asset });

// Exercise the same JSON boundary as a downloaded file selected by Game.
const loaded = loadGameStageBundle(JSON.stringify(bundle));
assert.equal(loaded.stage.stageId, stage.stageId);
assert.equal(loaded.instanceCount, sourcePositions.length / 3);
assert.equal(loaded.edgeCount, sourceEdges.length);
// radius 1 is inside the camera range and the cloud is centred on (0,0,0.5)
assert.deepEqual(Array.from(loaded.rendererGeometry.home), Array.from(sourcePositions, (v, i) => i % 3 === 2 ? v - .5 : v));
assert.deepEqual(Array.from(loaded.rendererGeometry.t), Array.from(sourceT));
assert.deepEqual(Array.from(loaded.rendererGeometry.size), Array.from(sourceSizes));
assert.deepEqual(Array.from(loaded.rendererGeometry.idx), sourceEdges.flat());
assert.equal(loaded.rendererGeometry.homeGrow, 0);

// Reject malformed JSON, unsupported package data, and tampered assets.
assert.throws(() => loadGameStageBundle("{broken"), /valid JSON/);
assert.throws(() => loadGameStageBundle({ schema: "not-a-stage-package" }), /unsupported stage package/);
const tampered = structuredClone(bundle);
tampered.files["assets/geometry/game-loader-roundtrip.json"].points[0].position[0] = 999;
assert.throws(() => loadGameStageBundle(tampered), /integrity check failed/);

const pack = (positions, extra = {}) => {
  const a = exportGeometryAsset({ geometryId: "limits", positions });
  return createStageBundle({ stage: { ...createStagePackage({ stageId: "limits-stage", geometryAsset: a }), ...extra }, geometryAsset: a });
};
const huge = loadGameStageBundle(pack([-100,0,0, 100,0,0])).rendererGeometry;
assert.deepEqual(Array.from(huge.home), [-3,0,0, 3,0,0]);
assert.throws(() => loadGameStageBundle(pack([1,1,1, 1,1,1])), /usable extent/);
assert.throws(() => loadGameStageBundle(pack(new Array(20001 * 3).fill(0))), /too many points/);
assert.throws(() => loadGameStageBundle(pack([0,0,0, 1,0,0], { controlsProfile: "gamepad" })), /controls profile/);
assert.throws(() => loadGameStageBundle(pack([0,0,0, 1,0,0], { compatibility: { minGameVersion: "2.0.0" } })), /newer game/);

console.log("PASSED Game loader: JSON bundle → validated stage → renderer-neutral geometry");
