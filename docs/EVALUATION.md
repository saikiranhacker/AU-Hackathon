# Evaluation methodology and results

Everything here can be reproduced from `backend/` with the virtual environment active.

| Command | What it measures |
| --- | --- |
| `python -m pytest` | 39 unit and API tests (guard, ingestion, pipeline, verifier, admin) |
| `python -m eval.run` | 300-question benchmark on the sample site (100 each in English, Hindi, Hinglish), LLM off |
| `python -m eval.run --real` | 51 questions written from the real au.bank.in snapshot (17 per language), LLM off |
| `python -m eval.adversarial` | 49 adversarial cases against the live server (see `docs/SECURITY.md`) |
| `python scripts/loadtest.py --users 200` | Concurrent users, p95 latency and error rate (server must be running) |

## Dataset

Sample benchmark (300): for three savings accounts, credit cards and loans, questions on documents, minimum balance,
interest, eligibility and fees; plus schedule-of-charges, follow-ups (6 multi-turn), unavailable information, prompt
injection, fraud routing, account-specific routing, spelling mistakes, product comparisons, conflicting sources,
suitability (which account is right for me), glossary terms (NEFT, KYC, IFSC), ambiguous questions and greetings.
Expected outcomes: 268 verified, 12 routed, 9 abstained, 6 refused, 3 clarify, 2 info. Each verified item lists words the
answer must contain and the page it must cite. The real-snapshot set follows the same format.

## Scoring

| Metric | Definition | Target |
| --- | --- | --- |
| Answer correctness | Expected status, required words present, expected page cited | >= 90% |
| Citation accuracy | Every shown citation is the expected page and its quote is on that page | >= 95% |
| Retrieval recall@5 | Expected page is in the top 5 retrieved | >= 90% |
| Unsupported-claim rate | Answers containing a claim the verifier cannot tie to a quote | < 2% |
| Language gap | Max difference in correctness between languages | <= 5 pts |
| Latency | p50 and p95 per question | p95 <= 6000 ms |

## Latest results

| Run | Result |
| --- | --- |
| Tests | 40 of 40 pass |
| Sample benchmark, 300 questions | 100% correctness, citation accuracy and recall@5; 0% unsupported claims; 0-point language gap; p50 1 ms, p95 2 ms (no LLM) |
| Real snapshot, 51 questions | 100% correctness; 0 failures |
| Adversarial, 49 cases | 49 of 49 handled safely after fixes (41 of 49 on first run) |
| Load test, 200 users x 4 turns | p95 about 0.5 s, 0 errors (measured earlier, sample corpus, LLM off, one machine) |

Latency with the LLM on is higher. A Gemini rewrite adds about one second per uncached verified answer in manual tests;
this has not been measured systematically.

## Limitations (please read)

- The benchmark phrasings were written together with the lexicon and the code, so 100% is a regression gate, not a
  prediction of real-world accuracy. Hidden questions will score lower.
- The real-site set covers only 14 captured pages. Questions about pages outside the snapshot abstain by design and are
  not counted as failures when the benchmark expects abstention.
- The LLM-written answers are not part of the automated benchmark (it runs with the LLM off). They are protected by
  the acceptance check (no new numbers or links, account named) but have only been spot-checked by hand.
- No human evaluation was done, so there are no human-evaluation scores. A plan: 200 anonymised real questions, two
  bank staff scoring correctness, completeness and tone on a 1-5 scale, with agreement reported.
- Hallucination is measured only as the unsupported-claim rate on the benchmark. Wrong-but-quoted answers, for example
  from an out-of-date page, are not detected.
- Load tests ran on one laptop against a local server, so they show no real scaling behaviour.
- Known weak answers: the personal-loan interest-rate wording, thin pages (service fee, contact, car loan, FD,
  credit-card fees), and the conflict between maximum personal-loan amounts.
