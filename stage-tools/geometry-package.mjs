/**
 * Voxel Stage Data — dependency-free geometry package primitives.
 * This module intentionally knows nothing about Studio UI or Game renderer internals.
 */
export const GEOMETRY_SCHEMA = "voxel-geometry";
export const STAGE_SCHEMA = "voxel-stage";

const finite = Number.isFinite;
const fail = (message) => { throw new TypeError(message); };

export function exportGeometryAsset({
  geometryId, positions, parameters = [], sizes = [], edges = [],
  coordinateSystem = "right-handed-y-up", units = "normalized", metadata = {}
}) {
  if (typeof geometryId !== "string" || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(geometryId)) fail("geometryId must be a stable kebab-case ID");
  if (!positions || positions.length === 0 || positions.length % 3 !== 0) fail("positions must contain one or more xyz triples");
  const count = positions.length / 3;
  const points = [];
  let min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < count; i++) {
    const p = [Number(positions[i * 3]), Number(positions[i * 3 + 1]), Number(positions[i * 3 + 2])];
    if (!p.every(finite)) fail(`point ${i} contains a non-finite coordinate`);
    const t = parameters.length ? Number(parameters[i]) : (count === 1 ? 0 : i / (count - 1));
    const size = sizes.length ? Number(sizes[i]) : 0.02;
    if (!finite(t) || t < 0 || t > 1) fail(`point ${i} parameter t must be in [0,1]`);
    if (!finite(size) || size <= 0) fail(`point ${i} size must be positive and finite`);
    points.push({ position: p, t, size });
    for (let axis = 0; axis < 3; axis++) {
      min[axis] = Math.min(min[axis], p[axis]);
      max[axis] = Math.max(max[axis], p[axis]);
    }
  }
  const safeEdges = edges.map((edge, i) => {
    if (!Array.isArray(edge) || edge.length !== 2 || !edge.every(Number.isInteger) ||
        edge.some(index => index < 0 || index >= count)) fail(`edge ${i} contains an invalid point index`);
    return [...edge];
  });
  return {
    schema: GEOMETRY_SCHEMA, formatVersion: 1, geometryId,
    primitive: "point-cloud", coordinateSystem, units,
    bounds: { min, max }, points, edges: safeEdges,
    metadata: structuredClone(metadata)
  };
}

export function validateGeometryAsset(asset) {
  if (!asset || asset.schema !== GEOMETRY_SCHEMA || asset.formatVersion !== 1) fail("unsupported geometry schema/version");
  if (typeof asset.geometryId !== "string" || !Array.isArray(asset.points) || asset.points.length === 0) fail("geometryId and non-empty points are required");
  for (let i = 0; i < asset.points.length; i++) {
    const point = asset.points[i];
    if (!point || !Array.isArray(point.position) || point.position.length !== 3 ||
        !point.position.every(finite)) fail(`point ${i} must have three finite coordinates`);
    if (!finite(point.t) || point.t < 0 || point.t > 1) fail(`point ${i} has invalid t`);
    if (!finite(point.size) || point.size <= 0) fail(`point ${i} has invalid size`);
  }
  if (!Array.isArray(asset.edges)) fail("edges must be an array");
  for (const edge of asset.edges) {
    if (!Array.isArray(edge) || edge.length !== 2 || !edge.every(Number.isInteger) ||
        edge.some(index => index < 0 || index >= asset.points.length)) fail("edge index out of range");
  }
  return true;
}

export function createStagePackage({ stageId, title, geometryAsset, difficulty = "normal", design = {}, progression = { events: [] }, objectives = [], controlsProfile = "default-touch", minGameVersion = "1.0.0" }) {
  validateGeometryAsset(geometryAsset);
  if (typeof stageId !== "string" || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(stageId)) fail("stageId must be a stable kebab-case ID");
  if (!["easy", "normal", "hard"].includes(difficulty)) fail("unsupported default difficulty");
  return {
    schema: STAGE_SCHEMA, schemaVersion: 1, stageId, revision: 1,
    title: title || { en: stageId },
    difficulty: { default: difficulty, supported: ["easy", "normal", "hard"] },
    geometry: { geometryId: geometryAsset.geometryId, asset: `assets/geometry/${geometryAsset.geometryId}.json` },
    design: structuredClone(design),
    progression: structuredClone(progression),
    objectives: structuredClone(objectives),
    controlsProfile,
    compatibility: { minGameVersion }
  };
}

/** Game-side adapter: validates package data and returns renderer-neutral point data. */
export function loadStageGeometry(stage, asset) {
  if (!stage || stage.schema !== STAGE_SCHEMA || stage.schemaVersion !== 1) fail("unsupported stage schema/version");
  validateGeometryAsset(asset);
  if (stage.geometry?.geometryId !== asset.geometryId) fail("stage and geometry asset IDs do not match");
  return {
    geometryId: asset.geometryId,
    positions: new Float32Array(asset.points.flatMap(point => point.position)),
    parameters: new Float32Array(asset.points.map(point => point.t)),
    sizes: new Float32Array(asset.points.map(point => point.size)),
    edges: new Uint32Array(asset.edges.flat())
  };
}


/** Create a portable, single-file bundle containing stage.json and its geometry asset.
 * The manifest uses FNV-1a for accidental-corruption detection, not cryptographic trust.
 */
export function createStageBundle({ stage, geometryAsset }) {
  validateGeometryAsset(geometryAsset);
  if (!stage || stage.schema !== STAGE_SCHEMA || stage.schemaVersion !== 1 ||
      stage.geometry?.geometryId !== geometryAsset.geometryId) fail("stage and geometry asset do not match");
  const geometryPath = stage.geometry.asset;
  if (typeof geometryPath !== "string" || !geometryPath.startsWith("assets/geometry/") ||
      geometryPath.includes("..") || geometryPath.startsWith("/")) fail("unsafe geometry asset path");
  const files = {
    "stage.json": structuredClone(stage),
    [geometryPath]: structuredClone(geometryAsset)
  };
  const entries = Object.entries(files).map(([path, value]) => {
    const content = JSON.stringify(value);
    let hash = 0x811c9dc5;
    for (const byte of new TextEncoder().encode(content)) {
      hash ^= byte;
      hash = Math.imul(hash, 0x01000193) >>> 0;
    }
    return { path, mediaType: "application/json", byteLength: new TextEncoder().encode(content).length,
      checksum: "fnv1a32:" + hash.toString(16).padStart(8, "0") };
  });
  return {
    schema: "voxel-stage-package",
    packageVersion: 1,
    manifest: { files: entries },
    files
  };
}

export function validateStageBundle(bundle) {
  if (!bundle || bundle.schema !== "voxel-stage-package" || bundle.packageVersion !== 1 ||
      !bundle.files || !Array.isArray(bundle.manifest?.files)) fail("unsupported stage package/version");
  const listed = new Set();
  for (const entry of bundle.manifest.files) {
    if (!entry || typeof entry.path !== "string" || listed.has(entry.path) ||
        !Object.hasOwn(bundle.files, entry.path)) fail("manifest contains a missing or duplicate file");
    listed.add(entry.path);
    const content = JSON.stringify(bundle.files[entry.path]);
    const bytes = new TextEncoder().encode(content);
    let hash = 0x811c9dc5;
    for (const byte of bytes) { hash ^= byte; hash = Math.imul(hash, 0x01000193) >>> 0; }
    if (entry.byteLength !== bytes.length ||
        entry.checksum !== "fnv1a32:" + hash.toString(16).padStart(8, "0")) fail("package file integrity check failed");
  }
  if (listed.size !== Object.keys(bundle.files).length ||
      !listed.has("stage.json")) fail("manifest does not cover every package file");
  const stage = bundle.files["stage.json"];
  const geometryPath = stage?.geometry?.asset;
  if (!geometryPath || !listed.has(geometryPath)) fail("stage geometry asset is missing");
  const loaded = loadStageGeometry(stage, bundle.files[geometryPath]);
  return { stage, geometry: loaded };
}
