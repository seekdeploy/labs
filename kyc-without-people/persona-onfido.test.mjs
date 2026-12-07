import { test } from 'node:test';
import assert from 'node:assert/strict';
import { verifyPersona, verifyOnfido, hmacHex } from './verify.mjs';

const P = 'persona_FAKE_webhook_secret';
const body = '{"data":{"attributes":{"name":"inquiry.approved","created-at":"2026-12-01T15:00:00Z"}}}';
const t = Math.floor(Date.now() / 1000);
const sig = (s, ts = t) => `t=${ts},v1=${hmacHex(s, `${ts}.${body}`)}`;

test('Persona: valid, tampered and wrong-secret signatures', () => {
  assert.equal(verifyPersona(body, sig(P), P), true);
  assert.equal(verifyPersona(body.replace('approved', 'declined'), sig(P), P), false);
  assert.equal(verifyPersona(body, sig('persona_FAKE_other'), P), false);
});
test('Persona: rotation header with two sets, one valid', () => {
  assert.equal(verifyPersona(body, `${sig('persona_FAKE_old')} ${sig(P)}`, P), true);
});
test('Persona: an old timestamp fails our 300 s window', () => {
  assert.equal(verifyPersona(body, sig(P, t - 600), P), false);
});
test('Onfido: body-only HMAC verifies, and so does a replay of the same request', () => {
  const O = 'onfido_FAKE_webhook_token';
  const header = hmacHex(O, body);
  assert.equal(verifyOnfido(body, header, O), true);
  assert.equal(verifyOnfido(body, header, O), true); // nothing in the signature expires
  assert.equal(verifyOnfido(body.replace('approved', 'declined'), header, O), false);
});
