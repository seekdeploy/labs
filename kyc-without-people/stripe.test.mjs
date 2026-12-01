import { test } from 'node:test';
import assert from 'node:assert/strict';
import { verifyStripe, signStripe } from './verify.mjs';

const SECRET = 'whsec_FAKE_test_secret_for_local_tests';
const body = JSON.stringify({ id: 'evt_test_1', type: 'identity.verification_session.verified' });
const now = Math.floor(Date.now() / 1000);

test('accepts a correctly signed event', () => {
  assert.equal(verifyStripe(body, signStripe(body, SECRET, now), SECRET).id, 'evt_test_1');
});
test('rejects a body changed after signing', () => {
  assert.throws(() => verifyStripe(body.replace('verified', 'requires_input'), signStripe(body, SECRET, now), SECRET));
});
test('rejects the wrong secret', () => {
  assert.throws(() => verifyStripe(body, signStripe(body, 'whsec_FAKE_other', now), SECRET));
});
test('rejects a replay older than the 300 s tolerance', () => {
  assert.throws(() => verifyStripe(body, signStripe(body, SECRET, now - 600), SECRET), /tolerance/i);
});
