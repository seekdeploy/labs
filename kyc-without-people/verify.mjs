// Webhook signature verification for three identity-verification vendors,
// written from each vendor's public docs. Stripe's own library is used for Stripe.
import { createHmac, timingSafeEqual } from 'node:crypto';
import Stripe from 'stripe';

const hmacHex = (secret, data) => createHmac('sha256', secret).update(data).digest('hex');
const sameHex = (a, b) => a.length === b.length && timingSafeEqual(Buffer.from(a), Buffer.from(b));

// Stripe: official library. Throws on a bad signature or a timestamp older than `tolerance` seconds.
const stripe = new Stripe('sk_test_FAKE_never_used_for_network');
export const verifyStripe = (rawBody, header, secret, tolerance = 300) =>
  stripe.webhooks.constructEvent(rawBody, header, secret, tolerance);
export const signStripe = (rawBody, secret, timestamp) =>
  stripe.webhooks.generateTestHeaderString({ payload: rawBody, secret, timestamp });

// Persona: "Persona-Signature: t=<ts>,v1=<sig>", HMAC-SHA256 over `${t}.${rawBody}`.
// During secret rotation the header holds several space-separated sets; accept if any is valid.
// Persona's docs don't state a replay window; 300 s here is our choice, mirroring Stripe's default.
export const verifyPersona = (rawBody, header, secret, { now = Date.now() / 1000, tolerance = 300 } = {}) =>
  header.split(' ').some((set) => {
    const { t, v1 } = Object.fromEntries(set.split(',').map((kv) => kv.split('=')));
    if (!t || !v1 || Math.abs(now - Number(t)) > tolerance) return false;
    return sameHex(hmacHex(secret, `${t}.${rawBody}`), v1);
  });

// Onfido / Entrust: "X-SHA2-Signature" = HMAC-SHA256 of the request body, keyed with the webhook token.
// There is no timestamp in the signed data, so a captured request stays valid: deduplicate instead.
export const verifyOnfido = (rawBody, header, token) => sameHex(hmacHex(token, rawBody), header);
export { hmacHex };
