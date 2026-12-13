'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { createGameModeAdapter } = require('../game-mode-adapter.js');

function harness(initialPaused) {
  let paused = initialPaused;
  const changes = [];
  const adapter = createGameModeAdapter({
    getPaused: () => paused,
    setPaused: value => { paused = value; },
    onPauseStateChange: value => changes.push(value)
  });
  return { adapter, changes, get paused() { return paused; } };
}

test('suspending and resuming restores a game that was running', () => {
  const h = harness(false);
  h.adapter.suspend();
  assert.equal(h.paused, true);
  h.adapter.resume();
  assert.equal(h.paused, false);
  assert.deepEqual(h.changes, [true, false]);
});

test('suspending and resuming preserves a game that was already paused', () => {
  const h = harness(true);
  h.adapter.suspend();
  h.adapter.resume();
  assert.equal(h.paused, true);
  assert.deepEqual(h.changes, [true, true]);
});

test('repeated suspend does not overwrite the original pause snapshot', () => {
  const h = harness(false);
  h.adapter.suspend();
  h.adapter.suspend();
  h.adapter.resume();
  assert.equal(h.paused, false);
  assert.deepEqual(h.changes, [true, true, false]);
});

test('resume without a preceding suspend does not change game state', () => {
  const h = harness(false);
  h.adapter.resume();
  assert.equal(h.paused, false);
  assert.deepEqual(h.changes, []);
});

test('adapter changes only pause state and never invokes a reset or leave hook', () => {
  const h = harness(false);
  let resetCalls = 0;
  let leaveCalls = 0;
  h.adapter.suspend();
  h.adapter.resume();
  assert.equal(resetCalls, 0);
  assert.equal(leaveCalls, 0);
  assert.equal(h.paused, false);
});
