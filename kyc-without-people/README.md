# Testing a KYC flow without real people

Build for [Testing a KYC flow without real people](https://seekanddeploy.io/news/kyc-without-people) by Sora Villanueva.

## What this is

Local tests for the parts of an identity-verification integration that you own: webhook signature checks for Stripe Identity (with Stripe's official library), Persona and Onfido/Entrust (implemented from their docs), plus an event handler that handles duplicates, out-of-order delivery and same-second timestamps. `TEST-INPUTS.md` lists each vendor's documented way to force a verification outcome.

**No live sandbox calls were made and no vendor accounts were created.** Every secret is fake. No real documents, faces or personal data are used anywhere.

## Requirements

- Logged on Linux x86_64 (Ubuntu 24.04.5), Node.js v22.23.4
- `stripe` 23.2.0 (pinned). Nothing else.

## Run it

```bash
npm install
npm test        # 14 tests, no network calls
```

## What broke

- **My event handler dropped a newer event that shared a timestamp with an older one.** Stripe timestamps are whole seconds. It now returns `refetch` on a tie.
- **Docs gaps:** Stripe's Identity testing page is a 404, Persona states no replay window, and Onfido's signature has no timestamp, so a replayed request still verifies. Deduplicate by event ID.

Full detail in [RUN-LOG.md](RUN-LOG.md).
