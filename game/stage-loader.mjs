/**
 * Voxel Cube Game — Stage Data ingress adapter.
 * Imports only the versioned, renderer-neutral Stage Data contract.
 * It does not import Studio UI, state, renderer, or generation code.
 */
import { validateStageBundle } from "../stage-tools/geometry-package.mjs";

export function loadGameStageBundle(input) {
  let bundle = input;
  if (typeof input === "string") {
    try { bundle = JSON.parse(input); }
    catch { throw new TypeError("stage package must be valid JSON"); }
  }
  const loaded = validateStageBundle(bundle);
  const { stage, geometry } = loaded;

  // This is the minimal shape expected by the current Game simulation adapter:
  // home: packed xyz positions, t: per-point parameter, size: cube size,
  // idx: packed edge indices.
  const rendererGeometry = {
    home: geometry.positions,
    t: geometry.parameters,
    size: geometry.sizes,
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
