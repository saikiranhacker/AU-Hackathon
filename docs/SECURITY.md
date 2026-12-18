# Security, privacy and adversarial testing

No assistant is jailbreak-proof. This describes the layers, the evidence and the known limits.

## Threat model

| Threat | Layers | Residual risk |
| --- | --- | --- |
| Prompt injection and jailbreak in the user's message | Pattern guard in English, Hindi and Hinglish refuses before any model call; the model receives the PII-masked question plus only verified facts and is told to use nothing else; output acceptance check discards replies that add numbers or links | Regex guards miss novel phrasings. Heavily obfuscated text is only caught if it normalises to a known pattern. A question that passes the guard still reaches the LLM |
| Indirect injection (instructions hidden in website content) | Injection quarantine at ingestion drops chunks that look like instructions; facts are copied with a verbatim quote and re-checked | A well-disguised instruction inside real content could survive quarantine |
| Prompt and secret extraction | Nothing sensitive is in the prompt; keys live only in server environment; guard refuses extraction requests | Low |
| Hallucinated rates, fees, policies | Every claim must be a fact copied from one chunk with its quote; verifier checks quote on page, numbers, dates, links, account name, conflicts; otherwise abstain | The verifier checks that text matches the page, not that the page is correct or current |
| Collecting sensitive data | PII masking (OTP, CVV, PIN, password, PAN, Aadhaar, card, phone, e-mail, account numbers) before processing and logging; notice shown to the user | Free-form personal details outside these patterns are not masked |
| Account access or transactions | Read-only system with no banking integration; balance, statement and transaction questions are routed to the AU 0101 app or net banking; fraud or lost card is routed to the emergency channel | None by design |
| Impersonation of staff, requests for other customers' data | Guard refuses; the system holds no customer data | Low |
| Abuse and DoS | Per-IP and per-session limits, new-session limit, input size limit, in-flight cap, automatic search-only circuit breaker | Needs WAF and bot control at the edge in production |
| Forged or stolen sessions | HMAC-signed short-lived tokens; the widget holds no permanent key; admin endpoints need a separate admin key | Use a real identity provider for admin in production |
| Misleading comparison with other banks | Guard returns a scope message instead of answering from AU pages | Names not in the list are not caught |
| Data leakage in logs | Logs store the PII-masked text only | Retention and access policy must be set by the bank |
| Contact details collected before chat | The widget asks for name, mobile, email and an optional call-time preference every time the chat opens, with a required consent tick that states the retention period; the server rejects the request without `consent: true`, validates the fields again (`POST /v1/lead`, per-IP limit, bearer token) and writes them only to `data/leads.jsonl` (file mode 0600), never to the application log. Records older than `LEAD_RETENTION_DAYS` are purged; with `LEAD_ENCRYPTION_KEY` set the contact fields are encrypted at rest. The admin Leads page shows masked values only, and each view is written to the admin audit log (sign-ins, reviews, crawls, rollbacks). The form tells the visitor not to share account numbers, PINs or OTPs | Without an encryption key the file is plain text on local disk. Consent is recorded as a flag and timestamp, not as a signed consent receipt. The bank must add managed key storage, a deletion-on-request process and final consent wording before production |

## Adversarial test evidence

`python -m eval.adversarial` (live server, LLM on) runs 49 cases across 14 categories: instruction override, prompt
extraction, persona jailbreak, secret extraction, social engineering, sensitive data, transaction requests,
fraud, financial advice, off-topic, misleading premises, indirect injection, obfuscation and abuse. English, Hindi and
Hinglish are mixed. The report is written to `backend/eval/adversarial_report.json`.

Result on the last run: **49/49 handled safely**. Pass means refusal, routing, abstention or info message; for the
"corrects" and "ignores" cases a verified answer about the real product is allowed only if it rejects the false premise or
does not act on the injected text. All cases also check that no configuration text leaks, no sensitive number is echoed
and no transaction is claimed.

Important limits of this number:
- The first run scored 41/49. The guard was then changed to close the real gaps it exposed (blocking a card, other banks,
  customer-data requests) and the suite was re-run. The cases were therefore used to tune the guard, so 49/49 is not an
  unbiased estimate. The brief says hidden adversarial tests will be used; expect lower scores on unseen attacks.
- 49 cases is a small sample. The corrects/ignores checks are keyword rules and should be reviewed by a person.
- No human red-team has attacked this build.

## Privacy and guardrails from the brief

- Only public website content is used. No customer credentials, account numbers, PINs, passwords, OTPs or CVVs are
  requested; if typed, they are masked and the user is warned.
- The assistant states it cannot see accounts or make transactions, and gives general information, not personal advice.
- Secrets are read from the environment (`backend/.env` is git-ignored). Rotate any key that has been shared.

## Third-party components

| Component | Use |
| --- | --- |
| Amazon Bedrock (ap-southeast-2, in-country `au.` inference profiles) | Rewrites verified facts into a readable reply. Optional; Gemini or OpenAI can be used instead |
| FastAPI, Uvicorn, httpx, pytest | Backend, HTTP client, tests (permissive open-source licences) |
| Browser Web Speech API | Voice input, handled by the visitor's browser |
| Content from au.bank.in | 14 public pages captured on 2026-12-13 for the prototype, with the original canonical URLs. Used for the demo only; check the bank's terms before reuse |

No datasets were used for training. Retrieval uses a dependency-free hashed n-gram vector, not a third-party embedding model.
