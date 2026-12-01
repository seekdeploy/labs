import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHandler } from './handler.mjs';

const completed = { eventId: 'evt_1', subjectId: 'inq_FAKE', status: 'completed', at: '2026-12-01T15:00:00Z' };
const approved = { eventId: 'evt_2', subjectId: 'inq_FAKE', status: 'approved', at: '2026-12-01T15:00:05Z' };

test('a repeated delivery is applied once', () => {
  const h = createHandler();
  assert.equal(h.handle(approved), 'applied');
  assert.equal(h.handle(approved), 'duplicate');
});
test('an older event arriving late does not overwrite a newer status', () => {
  const h = createHandler();
  h.handle(approved);
  assert.equal(h.handle(completed), 'stale');
  assert.equal(h.statusOf('inq_FAKE'), 'approved');
});

test('two different events in the same second: neither may be silently dropped', () => {
  const h = createHandler();
  const at = 1796137200; // Stripe-style `created`: whole seconds
  h.handle({ eventId: 'evt_a', subjectId: 'vs_FAKE', status: 'processing', at });
  const result = h.handle({ eventId: 'evt_b', subjectId: 'vs_FAKE', status: 'verified', at });
  assert.equal(result, 'refetch');
});
