import { test } from 'node:test';
import assert from 'node:assert/strict';
import { verifyStripe, hmacHex } from './verify.mjs';

const SECRET = 'whsec_FAKE_test_secret_for_local_tests';
const OLD = 'whsec_FAKE_rotated_out_secret';
const body = '{"id":"evt_test_2","type":"identity.verification_session.requires_input"}';
const t = Math.floor(Date.now() / 1000);
const v1 = (s) => hmacHex(s, `${t}.${body}`);

test('accepts a header with two v1 entries during secret rotation', () => {
  assert.ok(verifyStripe(body, `t=${t},v1=${v1(OLD)},v1=${v1(SECRET)}`, SECRET));
});
test('ignores debug entries and a v0 entry, as the docs require', () => {
  assert.ok(verifyStripe(body, `t=${t},v1=${v1(SECRET)},v0=${v1('x')},payload=a25aefc6`, SECRET));
});
test('rejects a header with only a v0 signature (downgrade)', () => {
  assert.throws(() => verifyStripe(body, `t=${t},v0=${v1(SECRET)}`, SECRET));
});
