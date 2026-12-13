'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { ModeManager, StudioHost } = require('../mode-manager.js');

test('ModeManager suspends the current mode and activates the target', async () => {
  const calls = [];
  const manager = new ModeManager();
  manager.register('game', {
    suspend: () => calls.push('game:suspend'),
    resume: () => calls.push('game:resume')
  });
  manager.register('studio', {
    activate: () => calls.push('studio:activate'),
    suspend: () => calls.push('studio:suspend')
  });

  assert.equal(await manager.switchTo('studio'), 'studio');
  assert.equal(manager.snapshot().current, 'studio');
  assert.deepEqual(calls, ['game:suspend', 'studio:activate']);
});

test('returning to a visited mode resumes it instead of activating it again', async () => {
  const calls = [];
  const manager = new ModeManager();
  manager.register('game', {
    suspend: () => calls.push('game:suspend'),
    resume: () => calls.push('game:resume')
  });
  manager.register('studio', {
    activate: () => calls.push('studio:activate'),
    suspend: () => calls.push('studio:suspend'),
    resume: () => calls.push('studio:resume')
  });

  await manager.switchTo('studio');
  await manager.switchTo('game');
  await manager.switchTo('studio');
  assert.deepEqual(calls, [
    'game:suspend', 'studio:activate',
    'studio:suspend', 'game:resume',
    'game:suspend', 'studio:resume'
  ]);
});

test('failed activation rolls back by resuming the previous mode', async () => {
  const calls = [];
  const manager = new ModeManager();
  manager.register('game', {
    suspend: () => calls.push('game:suspend'),
    resume: () => calls.push('game:resume')
  });
  manager.register('studio', {
    activate: () => { calls.push('studio:activate'); throw new Error('engine unavailable'); }
  });

  await assert.rejects(manager.switchTo('studio'), /engine unavailable/);
  assert.equal(manager.snapshot().current, 'game');
  assert.deepEqual(calls, ['game:suspend', 'studio:activate', 'game:resume']);
});

test('concurrent requests are serialized in request order', async () => {
  const calls = [];
  const manager = new ModeManager();
  manager.register('game', { suspend: () => calls.push('game:suspend'), resume: () => calls.push('game:resume') });
  manager.register('studio', { activate: () => calls.push('studio:activate'), suspend: () => calls.push('studio:suspend') });

  const first = manager.switchTo('studio');
  const second = manager.switchTo('game');
  await Promise.all([first, second]);
  assert.equal(manager.snapshot().current, 'game');
  assert.deepEqual(calls, ['game:suspend', 'studio:activate', 'studio:suspend', 'game:resume']);
});

test('StudioHost controls visibility and preserves its adapter between visits', async () => {
  const calls = [];
  const attrs = {};
  const root = {
    hidden: true,
    dataset: {},
    setAttribute: (key, value) => { attrs[key] = value; }
  };
  const host = new StudioHost({
    root,
    adapter: {
      activate: () => calls.push('activate'),
      suspend: () => calls.push('suspend'),
      resume: () => calls.push('resume'),
      dispose: () => calls.push('dispose')
    }
  });

  await host.activate();
  assert.equal(root.hidden, false);
  assert.equal(attrs['aria-hidden'], 'false');
  await host.suspend();
  assert.equal(root.hidden, true);
  await host.activate();
  assert.deepEqual(calls, ['activate', 'suspend', 'resume']);
  await host.dispose();
  assert.deepEqual(calls, ['activate', 'suspend', 'resume', 'suspend', 'dispose']);
  assert.equal(root.hidden, true);
});

test('unknown modes and duplicate adapters are rejected', () => {
  const manager = new ModeManager();
  assert.throws(() => manager.register('dance', {}), /Unknown Voxel mode/);
  manager.register('studio', {});
  assert.throws(() => manager.register('studio', {}), /already registered/);
});
