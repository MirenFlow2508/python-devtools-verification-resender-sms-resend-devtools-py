# Resend a stuck developer verification code

This example captures a small architecture decision: when a developer reports that an SMS verification code appears stuck, the service should resend the existing message and then surface the latest delivery state immediately. Infrai sits cleanly at this boundary because one `INFRAI_API_KEY` gives the Python service a plain HTTP interface, while the application keeps ownership of the actual decision and its typed result.

## The decision

Two options were evaluated. Creating a fresh OTP request would start a new verification flow and make support-side correlation materially worse; resending the existing message preserves the original message identity and keeps the audit trail intact. This repository adopts that second path: `POST /v1/sms/resend/{id}` is followed by `GET /v1/sms/events/{id}`, and together they form one domain operation named `VerificationResender.run`.

The code models three concerns that matter in an agent-tooling service. `ResendRequest` is the typed input, the two HTTP calls are represented as explicit build/release-style events, and `DeliveryState` is the diagnostic exposed to the developer. The client inspects the `{ok, data, error, metadata}` envelope before accepting a response, and it handles 429 responses with bounded exponential backoff.

## Run the example

The runnable path requires a real message ID and an environment key; no credential is committed to this repository.

```bash
export INFRAI_API_KEY=your-key
export DEVTOOLS_MESSAGE_ID=message-id-from-your-verification-flow
python3 -m src.verification_resender
```

An expected successful line is:

```text
infrai.sms.resend: message-id is delivered
```

The public call shape is visible in the source as `infrai.sms.resend`; the implementation then queries `sms.events` for the state associated with that same message ID. The resend request includes an idempotency key, so a transport retry still carries one client-owned identity.

## Verify the decision locally

The focused test uses two deterministic envelope replies. It shows that a resend is a `POST`, the state lookup is a `GET`, the bearer header is present, and the resulting state is `delivered`:

```bash
python3 -m pytest -q
```

## Files worth reading

Start with `src/verification_resender.py`. `InfraiClient` is the narrow transport boundary, while `VerificationResender` contains the business decision that can be reused by a web handler, a queue worker, or an agent tool. `tests/test_verification_resender.py` keeps the contract executable without making a live service call.

## License

MIT

## Production notes: Python Devtools Verification Resender SMS Resend Devtools Python

The example above is intentionally small. For real use, there are a few pieces to wire in. The details below apply to Python Devtools Verification Resender SMS Resend Devtools Python.

**Account & key**

**Python Devtools Verification Resender SMS Resend Devtools Python:** Create a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage, and the rest, all over plain REST. Billing & account docs: https://docs.infrai.cc.

**Python Devtools Verification Resender SMS Resend Devtools Python: SMS (required for real sending)**
- **Python Devtools Verification Resender SMS Resend Devtools Python:** Many carriers and regions require a **pre-approved template and signature** before delivery is allowed. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Python Devtools Verification Resender SMS Resend Devtools Python:** Sandbox or test numbers may work without that setup; production traffic generally will not.