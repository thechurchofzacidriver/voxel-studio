(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) root.VoxelModes = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VALID_MODES = new Set(['game', 'studio']);

  function assertMode(mode) {
    if (!VALID_MODES.has(mode)) throw new Error('Unknown Voxel mode: ' + mode);
  }

  function call(adapter, method, context) {
    if (adapter && typeof adapter[method] === 'function') {
      return Promise.resolve(adapter[method](context || {}));
    }
    return Promise.resolve();
  }

  class StudioHost {
    constructor(options) {
      options = options || {};
      this.root = options.root || null;
      this.adapter = options.adapter || null;
      this.state = 'inactive';
      this.entered = false;
    }

    attach(root, adapter) {
      if (this.state === 'active' || this.state === 'suspended') {
        throw new Error('StudioHost must be inactive before replacing its adapter');
      }
      this.root = root || null;
      this.adapter = adapter || null;
      this.entered = false;
      this._visibility(false);
      return this;
    }

    _visibility(visible) {
      if (!this.root) return;
      this.root.hidden = !visible;
      this.root.setAttribute('aria-hidden', String(!visible));
      this.root.dataset.modeState = visible ? 'active' : 'inactive';
    }

    async activate(context) {
      if (this.state === 'active') return;
      this._visibility(true);
      try {
        await call(this.adapter, this.entered ? 'resume' : 'activate', context);
        this.entered = true;
        this.state = 'active';
        if (this.root) this.root.dataset.modeState = 'active';
      } catch (error) {
        this._visibility(false);
        this.state = 'inactive';
        throw error;
      }
    }

    async suspend(context) {
      if (this.state !== 'active') return;
      await call(this.adapter, 'suspend', context);
      this.state = 'suspended';
      this._visibility(false);
      if (this.root) this.root.dataset.modeState = 'suspended';
    }

    async dispose(context) {
      if (this.state === 'active') await this.suspend(context);
      await call(this.adapter, 'dispose', context);
      this.entered = false;
      this.state = 'inactive';
      this._visibility(false);
    }
  }

  class ModeManager {
    constructor(options) {
      options = options || {};
      this.current = options.initialMode || 'game';
      assertMode(this.current);
      this.adapters = new Map();
      this.entered = new Set([this.current]);
      this.transition = Promise.resolve();
      this.disposed = false;
    }

    register(mode, adapter) {
      assertMode(mode);
      if (this.disposed) throw new Error('ModeManager is disposed');
      if (!adapter || typeof adapter !== 'object') throw new TypeError('A mode adapter is required');
      if (this.adapters.has(mode)) throw new Error('Mode already registered: ' + mode);
      this.adapters.set(mode, adapter);
      return this;
    }

    switchTo(target, context) {
      assertMode(target);
      if (this.disposed) return Promise.reject(new Error('ModeManager is disposed'));
      const run = async () => {
        if (target === this.current) return this.current;
        const previous = this.current;
        const from = this.adapters.get(previous);
        const to = this.adapters.get(target);
        if (!to) throw new Error('Mode is not registered: ' + target);

        if (from) await call(from, 'suspend', { ...(context || {}), from: previous, to: target });
        try {
          const method = this.entered.has(target) ? 'resume' : 'activate';
          await call(to, method, { ...(context || {}), from: previous, to: target });
          this.entered.add(target);
          this.current = target;
          return this.current;
        } catch (error) {
          if (from) await call(from, 'resume', { ...(context || {}), from: target, to: previous, rollback: true });
          throw error;
        }
      };
      this.transition = this.transition.then(run, run);
      return this.transition;
    }

    async dispose(context) {
      await this.transition;
      if (this.disposed) return;
      const active = this.adapters.get(this.current);
      if (active) await call(active, 'suspend', context);
      for (const adapter of this.adapters.values()) await call(adapter, 'dispose', context);
      this.disposed = true;
    }

    snapshot() {
      return Object.freeze({
        current: this.current,
        registered: Array.from(this.adapters.keys()),
        entered: Array.from(this.entered),
        transitioning: false,
        disposed: this.disposed
      });
    }
  }

  return Object.freeze({ ModeManager, StudioHost });
});
