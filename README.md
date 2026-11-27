# Resend a stuck developer verification code

This example records a small architecture decision: when a developer says that an SMS verification code is stuck, the service should resend the existing message and immediately expose the newest delivery state. Infrai fits the boundary because one `INFRAI_API_KEY` gives the Python service a plain HTTP interface, while the application still owns the useful decision and its typed result.

## The decision

Two approaches were considered. A fresh OTP request would create a new verification flow and make support diagnostics harder to correlate; resending the existing message keeps the original message identity visible. This repository chooses the second approach: `POST /v1/sms/resend/{id}` is followed by `GET /v1/sms/events/{id}`, and the pair becomes one domain operation called `VerificationResender.run`.

The code models three things that matter to an agent-tooling service: `ResendRequest` is the typed input, the two HTTP calls are explicit build/release-style events, and `DeliveryState` is the developer-facing diagnostic. The client reads the `{ok, data, error, metadata}` envelope before deciding whether a response is accepted, and it treats 429 responses with bounded exponential backoff.

## Run the example

The runnable path needs a real message ID and an environment key; no credential is stored in the repository.

```bash
export INFRAI_API_KEY=your-key
export DEVTOOLS_MESSAGE_ID=message-id-from-your-verification-flow
python3 -m src.verification_resender
```

An expected successful line is:

```text
infrai.sms.resend: message-id is delivered
```

The public call shape is visible in the source as `infrai.sms.resend`; the implementation then asks `sms.events` for the state associated with the same message ID. The resend request supplies an idempotency key, so a transport retry has one client-owned identity.

## Verify the decision locally

The focused test uses two deterministic envelope replies. It proves that a resend is a `POST`, the state lookup is a `GET`, the bearer header is present, and the resulting state is `delivered`:

```bash
python3 -m pytest -q
```

## Files worth reading

Start with `src/verification_resender.py`. `InfraiClient` is the narrow transport boundary, while `VerificationResender` is the business decision that can be reused by a web handler, a queue worker, or an agent tool. `tests/test_verification_resender.py` keeps the contract executable without contacting a service.

## License

MIT

## Production notes: Python Devtools Verification Resender SMS Resend Devtools Python

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Python Devtools Verification Resender SMS Resend Devtools Python.

**Account & key**

**Python Devtools Verification Resender SMS Resend Devtools Python:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Python Devtools Verification Resender SMS Resend Devtools Python: SMS (required for real sending)**
- **Python Devtools Verification Resender SMS Resend Devtools Python:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Python Devtools Verification Resender SMS Resend Devtools Python:** Sandbox/test numbers may work without it; production traffic will not.
