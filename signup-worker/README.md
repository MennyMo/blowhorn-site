# Blowhorn signup worker

The API behind the coming-soon waitlist forms, the newsletter signup and the
support page's contact form:
`POST /api/waitlist`, `POST /api/subscribe`, `POST /api/support`, `GET /api/unsubscribe` (confirmation page), `POST /api/unsubscribe`.
No confirmation step: a signup is live as soon as it is stored. The
confirmation email below is a receipt, not an opt-in. Every email carries an
unsubscribe link built from the row token.

## Confirmation emails

After a signup is accepted and stored, the Worker asks Layer5 Cloud to send
one confirmation email, for exactly two cases:

| Signup | `templateSlug` |
| --- | --- |
| `POST /api/subscribe` (newsletter) | `newsletter-confirm` |
| `POST /api/waitlist` with topic `windows` | `waitlist-windows-confirm` |

Every other waitlist topic sends nothing. It sends only for a new row or a
re-subscribe (a row that had been unsubscribed); a repeat submit for an
active row sends nothing, so repeated submissions cannot mail-bomb an
address. The checks that come first are unchanged: body size, the honeypot
(a filled `website` field sends nothing), validation and the per-IP rate
limit. There is no Turnstile in this Worker today.

The send never fails or slows the signup. The visitor gets the same 200 JSON
or 303 redirect whether the email is sent, fails, throws or is skipped. It
runs under `ctx.waitUntil` (awaited inline only when there is no `ctx`, as
in the tests).

**The Cloud contract is a draft.** `POST {baseUrl}/api/orgs/{orgId}/email/messages`
with `Authorization: Bearer <token>` and the body
`{ templateSlug, to, variables, idempotencyKey }`; the answer is
`{ messageId, status }` with status `sent`, `queued`, `suppressed` or
`deduplicated`. Every field name lives in `CLOUD_EMAIL_CONTRACT` in
`src/worker.js`, so a rename is a one-line change there (and a path change is
`cloud.messagesPath` in the config). `to` goes only in the request body. The `idempotencyKey` is `<slug>:<row id>` for a new row and `<slug>:<row id>:<unsubscribed_at>` for a re-subscribe, so a re-subscribe is not deduplicated against the original signup while a retry of the same send is.

- **Token:** the Worker secret `CLOUD_EMAIL_TOKEN`, set in `signup-worker/`
  with `wrangler secret put CLOUD_EMAIL_TOKEN`. Never commit it.
- **Base URL:** `cloud.baseUrl` in the config (`https://cloud.blowhorn.ai`).
  A non-empty `CLOUD_EMAIL_BASE_URL` var overrides it (staging); it must be
  https, or the send is skipped.
- **Skip when unset:** with no token (missing or blank) or no usable base URL
  the Worker skips the send, logs one line and carries on.
- **429:** a `Retry-After` (seconds or HTTP date) at or under
  `cloud.maxRetryAfterSeconds` (5) is waited out, then the call is retried
  once. A longer wait, or none, gives up and logs the status and the
  Retry-After. No other status is retried, and nothing is stored for a later
  retry (no D1 bookkeeping, no cron).
- **Timeout:** `cloud.timeoutMs` (10000) per call.
- **Idempotency key:** `<slug>:<signup row id>` for a new row and
  `<slug>:<signup row id>:<unsubscribed_at>` for a re-subscribe, so a replay of
  the same send is deduplicated by Cloud but a re-subscribe still mails.
- **Variables:** the template copy comes from the config; the only per-send
  values are `unsubscribeUrl` (`https://api.blowhorn.ai/api/unsubscribe?token=<row token>`)
  and `year` (UTC).

**Config and schema.** `email.config.json` holds the `cloud` settings,
`unsubscribeUrlBase` and the `templates` (route plus copy per slug). It is
validated by `schemas/signup_email.schema.json`, which reuses the per-slot
rules of `schemas/defs/confirmation-email.schema.json` (a byte-for-byte copy
of the product repository's `marketing/email/confirmation.schema.json`, so
update both together). `make check-schemas` runs it. To change the copy, edit
the config; the schema enforces the limits and the no-dash rule.

**Logs.** One line per attempt:
`confirmation_email {"slug","outcome","httpStatus","cloudStatus","retryAfter"}`
with outcome `sent`, `skipped_no_token`, `skipped_no_base_url`,
`skipped_no_row` (the row could not be read back, or its token is unusable),
`rate_limited`, `rejected` (any other 4xx) or `error` (5xx, a network error or
a timeout). It never logs the address, the token, the unsubscribe URL, the
Authorization header, the response body or the message id.

**Unsubscribe.** The emailed link is the Worker's own route. `GET` shows a
confirm page and changes nothing; `POST` to the same URL unsubscribes. A mail
provider's RFC 8058 one-click request (`POST` with
`content-type: application/x-www-form-urlencoded`, body
`List-Unsubscribe=One-Click`, the token only in the query string) marks the
row unsubscribed and returns 200. Both are covered by tests.

**Release dependency:** the Cloud email route must be live, the templates
stored there, and a token minted and set as `CLOUD_EMAIL_TOKEN`. Until then
the Worker skips the send (`skipped_no_token`) and signups behave as before.

## Support messages

`POST /api/support` accepts a required `message` (5,000 characters), and:

- `reason`: `feedback` (default), `issue`, `product`, `pricing`, `connect`.
- `contact_preference`: `anonymous` (default without email), `reply`.
  A response requires a valid email; name is optional. Anonymous discards name
  and email on the server even if a client submits them. For old clients that
  omit the preference, an email implies `reply`.
- Server-generated `subject` (reason plus a unique UUID case number); any submitted subject is ignored. Optional `details`
  (5,000 characters), `diagnostics_reference` (single line, 500 characters).
  References are unverified text, never fetched. Files are not accepted.

The D1 table `support_messages` is the local record (migrations 0003 to
0006). The deploy workflow applies migrations before deploying the Worker.
0004 adds reason, response preference, diagnostic reference and a unique case
number; old rows default to feedback/reply. 0005 adds the per-case creation
proof. 0006 adds the retry bookkeeping (`forward_attempts`,
`forward_last_status`, `next_forward_at`). Empty identity stays empty,
never a placeholder email.

Every submission becomes a durable Cloud support case: the Worker POSTs to
`SUPPORT_CASES_URL` (the cases route) with the website client key in
`SUPPORT_CASES_CLIENT_KEY` (a wrangler secret, set with
`wrangler secret put SUPPORT_CASES_CLIENT_KEY`). The case number is the
`caseId`; the creation proof authenticates an idempotent replay, so a
retried forward never duplicates the case or its private GitHub issue. A
201 (created) or 200 (identical replay) marks the row forwarded; a 409
payload conflict or any other failure leaves `forwarded_at` NULL.
Anonymous submissions send no email or name.
Reason, preference and reference ride in the case payload. The case
contract: `docs/reference/support-cases.md` in meshery-cloud.

**Release dependency:** deploy only after the Cloud support-cases route
(https://github.com/layer5io/meshery-cloud/pull/6542, tracking
https://github.com/layer5io/meshery-cloud/issues/6533) is live and a
`website` client key is provisioned there. The form records whether a
response is requested, not a notification subscription. The team still
needs an owned response workflow and a verified notification path before
promising automated fix emails.

Forwarding is best-effort: a failure leaves `forwarded_at` NULL in D1, and
the cron trigger (every 15 minutes) retries it:

- It re-sends only rows with a stored case number and creation proof, and
  rebuilds the same payload from the row, so Cloud answers an already
  created case with 200 instead of opening a second case or issue. It never
  mints a new case number. Rows from before migrations 0004 and 0005 have
  neither and are never touched.
- Each run sends at most 5 rows, oldest first, and skips rows younger than
  two minutes so it never races the request still forwarding them.
- After failed attempt n (the request path's own try counts as the first)
  the next try waits 15 minutes times 2^(n-1), capped at 24 hours. After 10
  failures the row is left for investigation. A 409 means Cloud holds a
  different payload under the case number, so it is never retried.
- `forwarded_at` is set only on a 201 or 200. The only call it makes is to
  `SUPPORT_CASES_URL`: no email to the submitter, nothing public.

To retry a capped or 409 row by hand after fixing the cause, reset its
`forward_attempts`, `forward_last_status` and `next_forward_at`.

Test forwarding and inspect the destination before claiming end-to-end delivery. A missing URL or client
key stores only. Honeypot, per-IP rate limit and CORS are unchanged. Form
posts redirect to `/support/thanks/`. Anonymous does not mean network
anonymity: the Worker receives an IP for rate limiting, and free text can
identify people. Diagnostics packages never travel through this form; the
reviewed CLI flow (`blowhorn diagnostics bundle`, then `case-prepare` and
`case-send`) creates its own case with the package attached.

## Hosting

- Worker: `blowhorn-signups`, served at `https://api.blowhorn.ai`
  (custom domain). A `blowhorn.ai/api/*` route was dropped: the apex is
  DNS-only, so such a route can never serve traffic, and creating it
  failed the deploy (the Cloudflare API refused the routes update).
  If the apex is ever proxied, the route can be re-added then.
- Store: Cloudflare D1 database `blowhorn-signups`, bound as
  `SIGNUPS_DB`. The same database is bound to the internal worker,
  which serves the Access-gated admin page and CSV export at
  `https://internal.blowhorn.ai/internal/signups/`. Support messages
  live in the same database (`support_messages`).
- CORS: only `https://blowhorn.ai` may call the API from a browser.

## Deploy

`.github/workflows/signup-worker.yml` deploys on pushes to master
that touch `signup-worker/`, and on manual dispatch. It runs the
node tests, then `.github/scripts/resolve-d1.sh` (creates the D1
database if it is missing and writes its id into `wrangler.json`),
applies `migrations/`, and deploys with wrangler. The
`database_id` committed here is a placeholder on purpose: never
deploy this worker by hand without running `resolve-d1.sh` first,
or wrangler will fail on the placeholder.

## Tests

`node --test signup-worker/worker.test.mjs` (also run by the
deploy workflow). The tests inject an in-memory fake for the six
db methods, so no D1 instance is needed. Cloud is a mocked `fetch` with an
injected sleep, so nothing is sent and no test waits. A small JSON Schema
subset validator in the test file checks the full variables for both slugs
against the vendored schema without installing anything. The schema and the
config are checked by `make check-schemas`.
