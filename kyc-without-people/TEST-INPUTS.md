# Documented test inputs (from vendor docs, not run live)

These are the ways each vendor's own documentation says to force verification
outcomes without a real person. None were exercised against a live sandbox for
this build: no vendor accounts were created. Read on 2026-12-01.

## Stripe Identity (test mode)

- Outcome: in the document-upload modal, "Submit the session by selecting a
  predefined test case."
  Source: https://docs.stripe.com/identity/verify-identity-documents.md?platform=web&type=modal
- In test mode, "verification checks won't actually process, though everything
  else will occur as if in live mode."
  Source: https://docs.stripe.com/api/identity/verification_sessions/create
- docs.stripe.com/identity/testing returned HTTP 404 on 2026-12-01.

## Persona (sandbox)

- Outcome: the Inquiries "Perform Simulate Actions" endpoint, with actions such
  as `approve_inquiry`, `decline_inquiry`, `mark_for_review_inquiry`,
  `create_passed_verification` and `create_failed_verification`; or the
  dashboard's "Pass verifications" toggle.
  Source: https://docs.withpersona.com/2026-09-29/integration-testing.md
- "Real verifications are not performed within sandbox mode."
  Source: https://docs.withpersona.com/2026-09-29/environments.md
- "Do not enter real personal information, since this is Sandbox."
  Source: https://docs.withpersona.com/2026-09-29/tutorial-embedded-flow-inquiry-template.md

## Onfido / Entrust (sandbox)

- Outcome: the applicant's `last_name`. "Consider" returns `consider`; "For any
  other applicant last name, the response will be `clear`." Other documented
  values select document types or sub-results.
- "The sandbox API will always return pre-determined responses, regardless of
  what files are uploaded."
- "You should never upload confidential information, including personal data,
  to the sandbox."
  Source for all three: https://documentation.identity.entrust.com/api/latest.md ("Sandbox testing")
