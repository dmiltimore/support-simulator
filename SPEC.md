# Support Simulator project spec

Dec 28, 2026 · @Dalton

## What this is

Support Simulator is a small payments API that breaks on purpose, plus an AI customer who files a ticket about it. Dalton works each ticket the way a technical support engineer would: reproduce it, find the cause, fix or escalate it, and reply to the customer.

Version 1 is done when:

- [ ] The payments API runs locally with one command
- [ ] A command switches on one of three faults without saying which
- [ ] The AI customer files a ticket and answers questions without revealing the cause
- [ ] A script confirms whether the fault is fixed
- [ ] Three tickets, one per fault, are solved and written up

## Rules for Claude Code

1. **Dalton writes `app/`.** Explain, review and give hints there. Write code in `app/` only when he asks for it directly.
2. **Claude Code may write `simulator/` and `tests/`.** This keeps the fault code out of Dalton’s sight.
3. **No spoilers.** While a ticket is open, never say which fault is active, read `.sim/state.json` aloud, or point to the cause. If he is stuck, ask what he has checked, then give one small hint.
4. **Build one step at a time**, in the build order below. Do not start a later step early or add features this spec does not list.
5. **Every error has a real cause.** Never hardcode a status code or add a sleep to fake a failure.
6. **Code decides pass or fail.** The language model never grades a fix.
7. **Fake data only.** Store no card numbers. Keep secrets in `.env`, which is never committed.
8. **Run the tests before calling a step done**, and show the result.

### Repo layout

```
app/          payments API (Dalton)
simulator/    faults, customer agent, grader (Claude Code)
tests/        pytest tests
tickets/      one markdown file per ticket
docs/kb/      help articles written from solved tickets
config/       runtime.json, read by the API
.sim/         active fault and transcripts, not committed
SPEC.md       this document
CLAUDE.md     points Claude Code here
```

## Tools

Support teams use a set of tools, not one. [Spreedly’s payments support role](https://wellfound.com/jobs/5194800-support-engineer), for example, names Zendesk, Intercom, Jira, Datadog and Sentry.

| Job | Common tools | Version 1 | Later |
| --- | --- | --- | --- |
| Customer tickets | Zendesk, Intercom, Jira Service Management | Markdown files in `tickets/` | Jira Service Management |
| Escalations to engineering | Jira | Escalation section in the ticket | Jira |
| Reproducing API calls | Postman, curl | Postman and curl | Same |
| Logs and errors | Datadog, Splunk, Sentry | JSON log file with `grep` and `jq` | Datadog or Sentry |
| Database checks | SQL client, PostgreSQL | SQLite command line | PostgreSQL |
| Help articles | Confluence, Zendesk Guide | Markdown in `docs/kb/` | Confluence |
| Code and fixes | GitHub | GitHub | Same |

Code stack: Python, FastAPI, SQLite, pytest and any language model API.

## How a ticket works

1. **Open:** `python -m simulator start` picks a fault at random, switches it on and creates a ticket file.
2. **Triage:** Dalton sets the priority and sends a first reply.
3. **Ask:** `python -m simulator chat` opens a conversation with the customer. Useful questions are when it started, who is affected, the exact error and the request ID.
4. **Reproduce:** he repeats the failing request in Postman or curl.
5. **Investigate:** he checks the logs, then the database and config.
6. **Fix or escalate:** he fixes the cause, or writes an escalation an engineer could act on.
7. **Verify:** `python -m simulator check` returns pass or fail.
8. **Reply and close:** he tells the customer what happened and what to do next, then finishes the write-up.

Priorities:

| Priority | Meaning | First reply target |
| --- | --- | --- |
| P1 | No payments are going through | 15 minutes |
| P2 | Some payments fail, or a key feature is unusable | 1 hour |
| P3 | Slow or annoying, with a workaround | 4 hours |
| P4 | Question or request | 1 day |

These targets are practice values. Real ones come from each company’s support agreement.

## Payments service

The API lets a merchant create, look up, list and refund test payments. No real money or card data is involved.

### Endpoints

| Endpoint | What it does | Success |
| --- | --- | --- |
| `GET /health` | Confirms the API is running, no key needed | 200 |
| `POST /v1/payments` | Creates a payment | 201 |
| `GET /v1/payments/{id}` | Returns one payment | 200 |
| `GET /v1/payments` | Lists the merchant’s payments, newest first, with `limit` (default 20, max 100) | 200 |
| `POST /v1/payments/{id}/refunds` | Refunds a payment in full | 201 |

Create request:

```json
{"amount": 2500, "currency": "USD", "reference": "order-1042"}
```

`amount` is a whole number of cents, so 2500 is $25.00. IDs start with `pay_` for payments and `ref_` for refunds. A payment’s `status` is `succeeded` or `refunded`.

### Authentication

- Requests send `Authorization: Bearer <key>`.
- Each key belongs to one merchant and has a scope, `full` or `read_only`, and an expiry time.
- Store a hash of the key and its first 8 characters, never the full key.
- A merchant can only see its own payments. Another merchant’s payment returns 404.

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| 401 | `api_key_missing`, `api_key_invalid`, `api_key_expired` | No key, unknown key or expired key |
| 403 | `insufficient_scope` | A read-only key tries to create or refund |
| 404 | `payment_not_found` | Unknown payment ID |
| 405 | `method_not_allowed` | Wrong HTTP method |
| 409 | `idempotency_conflict`, `already_refunded` | Key reused with a different body, or a second refund |
| 422 | `invalid_request`, `currency_not_supported` | Missing or invalid field, or a currency not in the config |
| 500 | `internal_error` | Unhandled error, with details in the logs only |

Every error has the same shape:

```json
{"error": {"code": "api_key_expired", "message": "This API key has expired.", "request_id": "req_8f3a"}}
```

Every response also carries an `X-Request-Id` header. The customer can quote it, and it finds the matching log line.

### Idempotency

`POST /v1/payments` accepts an optional `Idempotency-Key` header, so a retry cannot charge twice. The same key and body returns the original payment. The same key with a different body returns 409.

### Data

| Table | Columns |
| --- | --- |
| `merchants` | id, name |
| `api_keys` | id, merchant_id, key_prefix, key_hash, scope, expires_at |
| `payments` | id, merchant_id, amount, currency, status, reference, created_at |
| `refunds` | id, payment_id, amount, created_at |
| `idempotency_keys` | merchant_id, key, request_hash, payment_id |

Index `payments` on `(merchant_id, created_at)`. A seed script creates 3 merchants and 500,000 payments.

### Config

`config/runtime.json` holds `supported_currencies`, set to `["USD", "CAD", "EUR"]`. The API reads it on every request, so a config fix works without a restart.

### Logs

Write one JSON line per request to `logs/app.log` with: `timestamp`, `level`, `request_id`, `merchant_id`, `key_prefix`, `method`, `path`, `status`, `duration_ms` and `error_code`. Never log a full API key.

## Faults

Version 1 has three faults. Each changes real data or config, and each can be undone with `python -m simulator reset`.

| Fault | What changes | What the customer sees | The fix | Check passes when |
| --- | --- | --- | --- | --- |
| `expired_key` | One merchant’s key gets an `expires_at` in the past | Every request fails with 401 | Issue a new key and send it to the customer | The merchant has a working key and the old one is still rejected |
| `bad_config` | `CAD` is removed from `supported_currencies` | Canadian orders fail with 422, the rest work | Restore `CAD` in the config | A CAD payment succeeds and an unsupported currency still fails |
| `slow_query` | The index on `payments` is dropped | The payment list is slow, but nothing errors | Recreate the index | The query plan uses the index and the list returns correct results |

For `slow_query`, measure the list with and without the index. If the gap is under 5 times, add more seeded rows. Do not add a sleep.

One fault is active at a time. The active fault is stored in `.sim/state.json`.

## Customer agent and grader

### Customer agent

The agent plays a customer who knows their own business but not the API’s internals. Each scenario file gives it:

- **Persona:** name, business, technical level and mood
- **Symptom:** what they noticed and when
- **Known facts:** details to share only if asked, such as the error text or a request ID

The agent is never given the fault name, the cause or the fix, so it cannot leak them. Asked something outside its known facts, it says it doesn’t know. The first ticket is short and vague, such as “Payments stopped working around 2pm. We didn’t change anything.”

Request IDs come from real failed requests: after switching on a fault, the simulator sends a few requests as that merchant and saves the results.

### Grader

`python -m simulator check` runs the fault’s check against the live API and prints pass or fail. On a fail it says only that the problem is still happening, not why.

After a pass, the agent rates the customer reply from 1 to 5 on clarity, accuracy and next steps. That rating is feedback and does not affect the result.

Each session saves the transcript, start and end times, number of checks run and the result to `.sim/sessions/`.

## Ticket template

The simulator creates `tickets/0001.md` with the top part filled in. Dalton writes the rest.

```
Ticket: 0001
Customer:
Opened:
Priority:
Status: Open | Waiting on customer | Escalated | Solved

Customer message

Impact: who is affected, since when, how badly
Steps to reproduce: exact request, response and request ID
What I checked: each step and what it ruled out
Root cause:
Fix:
How I verified it:
Reply to customer:
Prevention: what would stop this happening again
```

An escalation adds these lines:

```
Expected result:
Actual result:
Evidence: log lines, request IDs, query results
Suspected cause:
What I need from engineering:
Workaround given to customer:
```

## Build order

Each step ends with something that runs.

- [x] **1. First endpoint:** `GET /health` and `POST /v1/payments` with one hardcoded test key. A good key returns 201 and a bad key returns 401.
- [ ] **2. Real data:** SQLite tables, seed script, hashed keys with scope and expiry, and the get and list endpoints.
- [ ] **3. Errors and logs:** the shared error shape, request IDs and the JSON log.
- [ ] **4. First fault:** `start`, `check` and `reset` working for `expired_key`, with a scripted ticket and no language model.
- [ ] **5. Customer agent:** the model writes the ticket and answers in `chat`.
- [ ] **6. Other two faults:** `bad_config` and `slow_query`, picked at random.
- [ ] **7. Refunds and idempotency.**
- [ ] **8. Three tickets solved and written up**, and a README with setup steps.

### After version 1

In this order:

1. Customer mistakes with no fault at all, such as sending `25.00` instead of `2500`
2. Tickets created in Jira Service Management
3. Docker, GitHub Actions and a public deployment
4. Webhooks, with a dropped-webhook fault
5. Logs in Datadog or Sentry, and PostgreSQL in place of SQLite

Version 1 leaves out a web interface, real payment providers, user accounts and more than one active fault.
