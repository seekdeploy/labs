# Run log: kyc-without-people

- **Writer:** Sora Villanueva
- **Started:** 2026-12-01
- **Environment:** Linux cloud container, Ubuntu 24.04.5 LTS, x86_64, Node.js v22.23.4
- **Versions:** `stripe` (official Node library) 23.2.0. Everything else uses Node built-ins.
- **Vendor accounts, API keys, sandbox calls:** **none.** No live sandbox calls were made. Every secret in this folder is fake (`whsec_FAKE...`, `persona_FAKE...`, `onfido_FAKE...`, `sk_test_FAKE...`), and the Stripe client is constructed only for its local webhook helpers.
- **Real identities:** none. No documents, faces or personal data were used.

The vendor behaviour this build relies on (signature formats, test-mode switches) comes from the vendors' public docs, linked in `TEST-INPUTS.md` and the article. Entries marked *(from the terminal)* weren't captured to a file.

## Log

### 2026-12-01 ~14:41 UTC: install *(from the terminal)*

```text
$ npm view stripe version
23.2.0
$ npm i stripe@23.2.0
added 1 package in 2s
$ node -e "...; console.log(typeof s.webhooks.constructEvent, typeof s.webhooks.generateTestHeaderString, s.webhooks.DEFAULT_TOLERANCE)"
function function 300
```

### 2026-12-01 14:42 UTC: signature tests, all local, fake secrets, stripe@23.2.0

```text
$ node --test
ok 1 - Persona: valid, tampered and wrong-secret signatures
ok 2 - Persona: rotation header with two sets, one valid
ok 3 - Persona: an old timestamp fails our 300 s window
ok 4 - Onfido: body-only HMAC verifies, and so does a replay of the same request
ok 5 - accepts a header with two v1 entries during secret rotation
ok 6 - ignores debug entries and a v0 entry, as the docs require
ok 7 - rejects a header with only a v0 signature (downgrade)
ok 8 - accepts a correctly signed event
ok 9 - rejects a body changed after signing
ok 10 - rejects the wrong secret
ok 11 - rejects a replay older than the 300 s tolerance
# tests 11
# pass 11
# fail 0
```

All 11 signature tests passed on the first run.

### 2026-12-01 14:42 UTC: mutation check (deliberate): break the verifier, the tests must fail

```text
mutation 1: remove Persona's timestamp check
0
$ node --test persona-onfido.test.mjs
ok 1 - Persona: valid, tampered and wrong-secret signatures
ok 2 - Persona: rotation header with two sets, one valid
not ok 3 - Persona: an old timestamp fails our 300 s window
ok 4 - Onfido: body-only HMAC verifies, and so does a replay of the same request
# pass 3
# fail 1
mutation 2: Onfido comparison always true
1
$ node --test persona-onfido.test.mjs
ok 1 - Persona: valid, tampered and wrong-secret signatures
ok 2 - Persona: rotation header with two sets, one valid
ok 3 - Persona: an old timestamp fails our 300 s window
not ok 4 - Onfido: body-only HMAC verifies, and so does a replay of the same request
# pass 3
# fail 1
restored:
# pass 11
# fail 0
```

**Deliberate mutations**, so the tests were shown to catch broken code. The `0` after mutation 1 is a grep confirming the timestamp check was removed. The `1` after mutation 2 confirms the always-true replacement. Each mutation failed exactly the expected test, and the restored code passes all 11.

### 2026-12-01 14:42 UTC: event handler: duplicates and out-of-order delivery

```text
$ node --test handler.test.mjs
ok 1 - a repeated delivery is applied once
ok 2 - an older event arriving late does not overwrite a newer status
# pass 2
# fail 0
$ node --test   (whole suite)
# tests 13
# pass 13
# fail 0
```

Duplicate and out-of-order handling.

### 2026-12-01 14:43 UTC: equal timestamps (Stripe's created is in whole seconds)

```text
$ node --test handler.test.mjs
ok 1 - a repeated delivery is applied once
ok 2 - an older event arriving late does not overwrite a newer status
not ok 3 - two different events in the same second: neither may be silently dropped
    Expected "actual" to be strictly unequal to:
  expected: 'stale'
  actual: 'stale'
# pass 2
# fail 1
```

**A real bug.** I added a test for two different events with the same whole-second timestamp, the case Stripe's docs warn about. The handler marked the newer `verified` event as `stale` and dropped it.

### 2026-12-01 14:43 UTC: fix: a timestamp tie returns 'refetch' (ask the API for the current object) instead of 'stale'

```text
$ node --test
ok 1 - a repeated delivery is applied once
ok 2 - an older event arriving late does not overwrite a newer status
ok 3 - two different events in the same second: neither may be silently dropped
ok 4 - Persona: valid, tampered and wrong-secret signatures
ok 5 - Persona: rotation header with two sets, one valid
ok 6 - Persona: an old timestamp fails our 300 s window
ok 7 - Onfido: body-only HMAC verifies, and so does a replay of the same request
ok 8 - accepts a header with two v1 entries during secret rotation
ok 9 - ignores debug entries and a v0 entry, as the docs require
ok 10 - rejects a header with only a v0 signature (downgrade)
ok 11 - accepts a correctly signed event
ok 12 - rejects a body changed after signing
ok 13 - rejects the wrong secret
ok 14 - rejects a replay older than the 300 s tolerance
# tests 14
# pass 14
# fail 0
```

Fix: on a timestamp tie, return `refetch` (fetch the current object from the vendor's API). The final suite has 14 tests, all passing.

## What broke

**The handler dropped a newer event on a timestamp tie (fixed).**
- **Expected:** a `verified` event arriving in the same second as `processing` is applied.
- **Actual:** `not ok 3`, with the result `'stale'`.
- **Cause:** `current.at >= at` treats equal timestamps as old. Stripe's `created` is in whole seconds, and its docs say not to use it for ordering.
- **Fix:** `>` for stale, and `refetch` on a tie. The test's assertion changed with the fix, from `assert.notEqual(result, 'stale')` to `assert.equal(result, 'refetch')`.

**Documentation gaps found while building:**
- `https://docs.stripe.com/identity/testing` returned 404 on 2026-12-01. The test guidance is in the web modal quickstart.
- Persona's docs don't state a replay window for webhook timestamps. The 300 s in `verify.mjs` is our choice.
- Onfido's webhook signature covers only the body, so replays can't be detected from the signature. `persona-onfido.test.mjs` shows that a replay verifies.

**Not done: live sandbox runs.** No accounts were created. SeekDeploy's bylines aren't real people, and Stripe's quickstart requires a verified business before Identity can be used.

## Screenshots

None. The terminal output above is the record.
