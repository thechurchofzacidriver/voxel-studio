(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.VoxelGameLifecycle = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  function createGameModeAdapter(options) {
    if (!options || typeof options.getPaused !== 'function' ||
        typeof options.setPaused !== 'function' ||
        typeof options.onPauseStateChange !== 'function') {
      throw new TypeError('Game lifecycle callbacks are required');
    }

    let pauseSnapshot = null;
    return Object.freeze({
      suspend() {
        if (pauseSnapshot === null) pauseSnapshot = !!options.getPaused();
        options.setPaused(true);
        options.onPauseStateChange(true);
      },
      resume() {
        if (pauseSnapshot !== null) {
          const previous = pauseSnapshot;
          pauseSnapshot = null;
          options.setPaused(previous);
          options.onPauseStateChange(previous);
        }
      },
      snapshot() {
        return Object.freeze({ pauseSnapshot });
      }
    });
  }

  return Object.freeze({ createGameModeAdapter });
});
