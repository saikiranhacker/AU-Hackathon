# AU Sahayak - evidence-first, multilingual search assistant (prototype)

Answers questions about AU Small Finance Bank products, charges and policies in English, Hindi and Hinglish, only from
the bank's own pages. Every answer ships with a **Proof Card** (source, exact quote, authority, dates, checks).
When the evidence is missing or conflicting it says so and points to the closest official page.

Documents for the AU Bank AI Discovery Challenge deliverables:
[architecture and data flow](docs/ARCHITECTURE.md) (diagrams, AWS design, cost per interaction),
[security and adversarial testing](docs/SECURITY.md) (threat model, third-party disclosure),
[evaluation](docs/EVALUATION.md) (methodology, results, limitations).

## Run it

macOS / Linux (Terminal):

```bash
cd backend
python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt   # first time only
python -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Windows (PowerShell, from the project folder; use `py -3` if `python` is not found):

```powershell
cd backend
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt   # first time only
python -m uvicorn app.main:app --host 127.0.0.1 --port 8765
```

Windows Command Prompt: use `venv\Scripts\activate.bat` instead of the `Activate.ps1` line. More Windows notes are under "Windows" below.

| URL | What |
| --- | --- |
| http://127.0.0.1:8765/demo/ | Mock AU page with the widget embedded and test scenarios |
| http://127.0.0.1:8765/admin/ | Admin console (key `demo-admin`, set `ADMIN_KEY` to change) |
| http://127.0.0.1:8765/snapshot/ | Snapshot of real au.bank.in pages that gets crawled (default) |
| http://127.0.0.1:8765/site/ | Invented sample AU site (only with `CORPUS=sample`) |
| http://127.0.0.1:8765/docs | OpenAPI |

Use `127.0.0.1`, not `localhost`: on some machines another process already listens on that port for IPv6.
On first start the server crawls the snapshot (about a second) and the index goes live as version 1.

### Windows

The run commands are in "Run it" above. If PowerShell blocks the activate script, run `Set-ExecutionPolicy -Scope Process RemoteSigned` once in that window.
Python 3.10 or newer is needed (the Docker image uses 3.12). Open the same URLs as above (`http://127.0.0.1:8765/demo/`, `/admin/`).
Set options per window before starting: `$env:LLM_ENABLED="0"` (PowerShell) or `set LLM_ENABLED=0` (Command Prompt). The same applies to `CORPUS`, `ADMIN_KEY` and the other variables under "Environment".
Keys can also go in a `.env` file at the project root, which works the same on every system.

Tests and benchmarks (from `backend\`, with the venv active):

```powershell
python -m pytest
python -m eval.run
python -m eval.run --real
python scripts\loadtest.py --users 200      # server must be running in another window
```

Add pages from saved sitemaps (adjust the paths):

```powershell
python scripts\import_sitemap.py "$HOME\Downloads\sitemap.xml" "$HOME\Downloads\blog-sitemap.xml"
```

To reset the index before a restart: `Remove-Item -Recurse -Force data\indexes, data\state.json` (PowerShell) or `rmdir /s /q data\indexes & del data\state.json` (Command Prompt).

### Real website content

`backend/real_snapshot/` holds 14 pages of https://www.au.bank.in captured on 2026-12-13 (personal, home and car loans,
savings account and rates, fixed deposits and rates, credit cards, service fees, contact, complaint, safe banking). Each
page keeps its real canonical URL, so every Proof Card and answer link goes to the live au.bank.in page. `manifest.json`
lists the pages. The snapshot is served locally at `/snapshot/` and crawled like any site.

Why a snapshot: the real site answers scripted requests with a Cloudflare challenge (HTTP 403), which this project does not
bypass. For live crawling, the bank would allow-list the crawler and set `CRAWL_SEEDS=https://www.au.bank.in/sitemap.xml`.
Known gaps in the capture: no personal-loan document list, no home-loan rate or fees, thin pages for service fees (the
charge tables are PDFs), contact, car loan, FD and credit-card fees. Those questions abstain and link to the closest page.

`CORPUS=real` (default) uses the snapshot; `CORPUS=sample` uses the invented demo site that the tests and the 300-question
regression benchmark are written against.

To add a page that you are allowed to use (a browser save, an approved export, or content from the bank), put its text in a
Markdown file and run `python scripts/import_page.py <https://www.au.bank.in/...> <file.md> --type product --product <id>`
from `backend/`. Then delete `data/indexes` and `data/state.json` and restart, or use "Refresh now" in `/admin/`.

### Links to every official page

Answers are written only from the captured pages, but the assistant can point to any real au.bank.in page.
`backend/real_snapshot/site_directory.json` lists real pages (title and URL; 133 from the homepage navigation and footer).
`app/directory.py` matches a question against those titles and URLs, and the response carries `related_pages`
(and, when nothing was verified, a better `closest_page`). The directory never supplies facts.

To add every page of the site, save https://www.au.bank.in/sitemap.xml and https://www.au.bank.in/blog-sitemap.xml
from a normal browser (scripted downloads get the Cloudflare 403), then run:

```bash
cd backend && python scripts/import_sitemap.py ~/Downloads/sitemap.xml ~/Downloads/blog-sitemap.xml
```

On Windows, see the commands in the Windows section above.

## Embed

```html
<script src="http://127.0.0.1:8765/widget/widget.js" data-site="au-demo" data-theme="light"
        data-position="bottom-right" data-lang="auto" defer></script>
```

`widget.js` is a small launcher. The chat bundle (`chat.js`) loads only when the visitor opens it. The UI lives in a
Shadow DOM, so the host page's CSS cannot affect it. Keyboard accessible, WCAG 2.1 AA focus and contrast, reduced-motion
aware, voice input via the browser's Web Speech API. JavaScript API: `AUSahayak.open()`, `.ask("...")`, `.close()`.

## Pipeline

```
question -> Guard -> Understand -> Retrieve -> Generate -> Verify -> answer + Proof Card
```

| Step | Module | What it does |
| --- | --- | --- |
| Guard | `app/guard.py` | PII masking, prompt-injection refusal, routing (fraud to the emergency channel, account/balance to the AU 0101 app) |
| Understand | `app/understand.py`, `lexicon.py`, `textutil.py` | Language detection, Hinglish/Devanagari normalisation, spelling repair, product/topic detection, follow-ups |
| Retrieve | `app/retrieval.py` | BM25 + vector similarity, reciprocal-rank fusion, authority-aware rerank |
| Generate | `app/generate.py` | Citation-forced draft: each claim is a fact copied from one chunk with its quote |
| Verify | `app/verify.py` | Source exists, quote is on the page, numbers match, date valid, link valid, account named, no conflict. Retry once, then supported facts only, then abstain |

Authority: 1 charges/rates, 2 product pages, 3 policy, 4 FAQ, 4.5 blog, 5 archived (excluded). A lower-authority source
never overrides a higher one. Same-rank disagreement shows both values with dates and is queued for admin review.

### Ingestion (`app/ingest/`)
robots.txt and sitemaps, deny-list, canonical URLs and aliases, ETag/Last-Modified, SimHash near-duplicates, heading-based
chunking, expiry and stale-review flags, injection quarantine, smoke tests before the version swap, one-click rollback.
Refreshes every 24 h or via **Refresh now**. A failing or shrunken crawl never replaces the live index.

### API
| Method | Path | Auth |
| --- | --- | --- |
| POST | `/v1/session` | none (site id), returns a short-lived signed token |
| POST | `/v1/chat` | `Authorization: Bearer <token>` |
| POST | `/v1/feedback` | bearer token |
| POST | `/v1/lead` | bearer token; name, mobile, email, optional call-time preference and an explicit `consent: true`; stored in `data/leads.jsonl` |
| POST | `/v1/admin/login` | admin key in the body; returns a short-lived signed token (the console sends it as `Authorization: Bearer`) |
| GET | `/v1/admin/leads` | admin; per-day counts and the latest leads with masked contact details (logged in the audit log) |
| GET | `/v1/admin/status`, `/v1/admin/metrics` | admin token or `X-Admin-Key`; status also returns unanswered questions and the admin audit log |
| POST | `/v1/admin/crawl` (`refresh` / `rollback` / `status`), `/v1/admin/eval` | admin token or `X-Admin-Key` |
| PUT | `/v1/admin/config` (search-only switch, rate limits, refresh interval, deny patterns) | admin token or `X-Admin-Key` |

Security: per-IP and per-session rate limits, input size limits, HMAC tokens, read-only (no account access), PII-masked
logs, search-only circuit breaker (manual, plus automatic when too many requests are in flight).

### Environment
`PORT` (8765), `CORPUS` (`real` | `sample`), `DATA_DIR`, `CRAWL_SEEDS`, `ADMIN_KEY`, `SESSION_SECRET`, `CRAWL_INTERVAL_HOURS`, `SITE_ID`, `ALLOWED_ORIGINS`, `LEAD_RETENTION_DAYS` (180; older leads are deleted), `LEAD_ENCRYPTION_KEY` (a Fernet key; encrypts contact details at rest), `ADMIN_TOKEN_TTL_S` (28800).

Admin sign-in tokens are signed with `SESSION_SECRET`. Leave it unset and a random one is used per process, so admins sign in again after a restart.

Answer writing: with `AWS_BEARER_TOKEN_BEDROCK` (Amazon Bedrock API key; also `AWS_REGION`, `BEDROCK_MODEL_ID`, optional `BEDROCK_FALLBACK_MODEL_ID`), `GEMINI_API_KEY` or `OPENAI_API_KEY` in `.env` or `backend/.env`, an LLM (Bedrock is preferred, then Gemini, then OpenAI; `LLM_MODEL` for the last two) rewrites the already verified facts into a clear reply in the user's language. Retrieval and verification are unchanged; a reply that adds a number or link, or names no account, is discarded in favour of the extractive answer. `LLM_ENABLED=0` turns it off (tests and `eval.run` run with it off).

## Verify

macOS and Linux (on Windows, activate with `venv\Scripts\Activate.ps1` and use `\` in script paths, see the Windows section above):

```bash
cd backend && source venv/bin/activate
python -m pytest                              # 40 tests (pinned to the sample corpus): guard, ingest, pipeline, verifier, API
python -m eval.run                            # 300-question sample-site benchmark (100 per language) and scorecard
python -m eval.run --real                     # 51 questions written from the real au.bank.in snapshot
python -m eval.adversarial                    # 49 attack cases against the running server (live LLM path)
python scripts/loadtest.py --users 200        # needs the server running; p95 and error rate
```

Container: `docker build -t au-sahayak .` then `docker run -p 8765:8765 -e ADMIN_KEY=... -e SESSION_SECRET=... -e GEMINI_API_KEY=... -v sahayak-data:/data au-sahayak` (written but not built in the development environment).

Latest local results: 40/40 tests; benchmark 100% correctness, citation accuracy and recall@5, 0% unsupported claims,
0-point language gap; load test 200 concurrent users x 4 turns, p95 about 0.5 s, 0 errors.
The benchmark's phrasings were written alongside the lexicon, so treat it as a regression gate rather than a measure of
real-world accuracy; grow it with real visitor questions. It is also available in the admin console (**Run benchmark**).

## Stand-ins and limits (prototype)

| Production design | Here |
| --- | --- |
| LLM generation and embeddings (e.g. Bedrock) | Deterministic extractive generator for the facts, an optional Gemini rewrite of verified facts (`app/llm.py`), and hashed n-gram vectors instead of embeddings. Plug embeddings in at `Retriever._dense_vec` |
| S3 / DynamoDB / OpenSearch aliases | File-backed `IndexStore` in `DATA_DIR` with versioned indexes |
| EventBridge schedule | Scheduler thread |
| Amazon Transcribe | Browser Web Speech API |

Content is the 14-page real snapshot (or the invented sample site, about 20 pages) rather than the bank's 3,000+ live URLs, because the real site blocks scripted access. No PDF/OCR or JavaScript-rendered pages. Questions outside the indexed content abstain by
design, including phrasings the lexicon does not yet know. No human evaluation, systematic LLM-on benchmark or cloud deployment has been done; see [docs/EVALUATION.md](docs/EVALUATION.md).
