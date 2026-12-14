/**
 * Voxel Cube Game — Stage Data ingress adapter.
 * Imports only the versioned, renderer-neutral Stage Data contract.
 * It does not import Studio UI, state, renderer, or generation code.
 */
import { validateStageBundle } from "../stage-tools/geometry-package.mjs";

/* Ingress limits and capabilities of this Game build (contract §9, items 7 and 8). */
export const GAME_LIMITS = Object.freeze({ maxBytes: 16 * 1024 * 1024, maxPoints: 20000, maxEdges: 40000 });
export const GAME_VERSION = "1.0.0";
const CONTROLS = ["default-touch"];

const newer = (a, b) => {
  const x = a.split(".").map(Number), y = b.split(".").map(Number);
  for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] > y[i];
  return false;
};

/**
 * Game-space geometry: centred on the origin and, only when it falls outside the
 * camera's working range, uniformly scaled. The package data is not modified.
 */
function fitToGame(home, sizes) {
  const n = home.length / 3, min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < home.length; i++) {
    min[i % 3] = Math.min(min[i % 3], home[i]);
    max[i % 3] = Math.max(max[i % 3], home[i]);
  }
  const centre = min.map((v, a) => (v + max[a]) / 2);
  let radius = 0;
  for (let i = 0; i < n; i++) {
    radius = Math.max(radius, Math.hypot(home[3 * i] - centre[0], home[3 * i + 1] - centre[1], home[3 * i + 2] - centre[2]));
  }
  if (!(radius > 1e-6) || !Number.isFinite(radius)) throw new TypeError("stage geometry has no usable extent");
  const scale = radius < 0.8 ? 0.8 / radius : radius > 3 ? 3 / radius : 1;
  return {
    home: home.map((v, i) => (v - centre[i % 3]) * scale),
    size: sizes.map(v => Math.min(v * scale, 0.15))
  };
}

export function loadGameStageBundle(input) {
  let bundle = input;
  if (typeof input === "string") {
    if (input.length > GAME_LIMITS.maxBytes) throw new TypeError("stage package is too large");
    try { bundle = JSON.parse(input); }
    catch { throw new TypeError("stage package must be valid JSON"); }
  }
  // Count before the deep validation copies anything.
  for (const file of Object.values(bundle?.files ?? {})) {
    if (file?.points?.length > GAME_LIMITS.maxPoints) throw new TypeError("stage package has too many points");
    if (file?.edges?.length > GAME_LIMITS.maxEdges) throw new TypeError("stage package has too many edges");
  }
  const loaded = validateStageBundle(bundle);
  const { stage, geometry } = loaded;

  if (!CONTROLS.includes(stage.controlsProfile)) {
    throw new TypeError("unsupported controls profile");
  }
  const min = stage.compatibility?.minGameVersion;
  if (typeof min !== "string" || !/^\d+\.\d+\.\d+$/.test(min)) throw new TypeError("invalid minGameVersion");
  if (newer(min, GAME_VERSION)) throw new TypeError("stage needs a newer game version");

  // This is the minimal shape expected by the current Game simulation adapter:
  // home: packed xyz positions, t: per-point parameter, size: cube size,
  // idx: packed edge indices.
  const fitted = fitToGame(geometry.positions, geometry.sizes);
  const rendererGeometry = {
    home: fitted.home,
    t: geometry.parameters,
    size: fitted.size,
    idx: geometry.edges,
    homeGrow: 0
  };

  return Object.freeze({
    stage,
    geometry,
    rendererGeometry,
    instanceCount: geometry.positions.length / 3,
    edgeCount: geometry.edges.length / 2
  });
}
