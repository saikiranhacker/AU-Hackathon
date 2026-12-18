# Architecture, data flow and deployment

## 1. Data flow (one question)

```mermaid
flowchart LR
  V[Visitor browser<br/>widget in Shadow DOM] -->|POST /v1/session site id| S[Session service<br/>short-lived HMAC token]
  V -->|POST /v1/chat bearer token| API[FastAPI]
  API --> RL[Rate limits and size limits]
  RL --> G[Guard<br/>PII masking, injection refusal, routing]
  G -->|fraud, account, scope, greeting| R1[Fixed safe reply and official channel]
  G --> U[Understand<br/>language, spelling, product, topic, follow-up]
  U --> C{Answer cache}
  C -->|miss| RT[Retrieve<br/>BM25 + vector + RRF + authority rerank]
  RT --> GEN[Generate<br/>citation-forced facts]
  GEN --> VER[Verify<br/>quote on page, numbers, dates, links, conflicts]
  VER -->|verified facts| LLM[LLM writer<br/>rewrites only verified facts]
  LLM -->|adds a number or link? discard| VER2[Acceptance check]
  VER -->|not enough evidence| AB[Abstain + closest official page]
  VER2 --> OUT[Answer + Proof Card + related pages]
  AB --> OUT
  OUT --> V
```

The model never decides what is true. Retrieval and the verifier decide; the LLM only phrases facts that already passed.
If the LLM is down, slow or breaks a rule, the extractive answer is returned.

## 2. Content ingestion and refresh

```mermaid
flowchart LR
  SM[sitemap.xml and robots.txt] --> CR[Crawler<br/>ETag, redirects, canonical URLs, deny-list]
  CR --> DD[Near-duplicate removal<br/>SimHash]
  DD --> CH[Heading-based chunking<br/>authority rank, dates, expiry]
  CH --> Q[Injection quarantine]
  Q --> IDX[New index version]
  IDX --> SMK[Smoke tests]
  SMK -->|pass| LIVE[Swap live version]
  SMK -->|fail or shrunk| KEEP[Keep previous version, raise alert]
  LIVE --> RB[One-click rollback]
```

- Refresh every 24 h (`CRAWL_INTERVAL_HOURS`) and on demand (`POST /v1/admin/crawl`, "Refresh now" in `/admin/`).
- Admin status shows last success, failures, page counts, conflicts and stale pages.
- A failed or much smaller crawl never replaces the live index.
- Conflicting same-authority values are shown with dates and queued for admin review; lower authority never overrides higher.

### Data sourcing: prototype versus production

| | Prototype (this repository) | Production |
| --- | --- | --- |
| Source | Saved copies of real au.bank.in pages in `backend/real_snapshot/`, each with its real canonical URL | Live sitemaps (`sitemap-index.xml`, `sitemap.xml`, `blog-sitemap.xml`) or a content feed from the bank's CMS |
| Why | The site answers scripted requests with HTTP 403 (bot protection). This project does not work around that, so the demo does not depend on the live site | AU allows the crawler user agent `AU-Sahayak-Crawler/1.0`, or supplies the content directly |
| Pipeline | Same crawler, chunker, verifier and versioned index as production, run against the saved copies | Unchanged; set `CORPUS=live` |
| Adding pages | `python scripts/import_page.py <url> <file.md> --type product --product <id>`, then refresh in `/admin/` | Automatic, every 24 h |

The crawler identifies itself, follows `robots.txt`, skips login, calculator and net-banking paths, honours `Retry-After` on HTTP 429 and 503, waits 2 s between requests in live mode, and stops after 25 consecutive 403 or 401 responses so that it never hammers a site that refuses it. A failed or blocked crawl keeps the previous index live.

## 3. What runs in this repository

| Component | Where | Notes |
| --- | --- | --- |
| Widget | `widget/` | `widget.js` launcher (small), `chat.js` loads on open. No keys in the browser, only a short-lived token. npm package metadata in `widget/package.json` |
| API | `backend/app/main.py` | FastAPI, `/v1/*`, `/healthz`, OpenAPI at `/docs` |
| Index store | `backend/app/ingest/indexer.py` | Versioned files in `DATA_DIR` |
| Admin | `admin/` | Crawl status, refresh, rollback, search-only switch, limits, benchmark |
| LLM writer | `backend/app/llm.py` | Amazon Bedrock (Converse API, AU inference profile) when configured; otherwise Gemini 2.5 Flash or OpenAI through an OpenAI-compatible endpoint |
| Container | `Dockerfile` | Non-root, secrets from the environment, health check. Not built or tested in this environment |

## 4. Target production architecture (AWS, as offered in the brief)

This is a design. It has not been deployed.

```mermaid
flowchart TB
  U[Visitors] --> CF[CloudFront + WAF<br/>bot control, rate rules]
  CF --> ALB[Application Load Balancer<br/>multi-AZ]
  ALB --> ECS[ECS Fargate service<br/>chat API, autoscaled on CPU and in-flight requests]
  ECS --> RC[(ElastiCache Redis<br/>sessions, rate limits, answer cache)]
  ECS --> OS[(OpenSearch<br/>text + vector index, alias per version)]
  ECS --> BR[Amazon Bedrock<br/>answer writer, embeddings]
  ECS --> DDB[(DynamoDB<br/>feedback, unanswered questions, audit)]
  EB[EventBridge schedule 24 h + manual] --> SQS[SQS crawl queue]
  SQS --> W[Crawler workers<br/>Fargate or Lambda]
  W --> S3[(S3<br/>raw pages, versions)]
  W --> OS
  ECS --> CW[CloudWatch logs, metrics, alarms, dashboards]
  SM2[Secrets Manager] --> ECS
```

| Concern | Design |
| --- | --- |
| Horizontal scaling and load balancing | Stateless API tasks behind an ALB; state moved to Redis; autoscaling on CPU and in-flight requests |
| Queue / pub-sub | SQS for crawl and re-index jobs; SNS for failure alerts |
| Caching | Answer cache keyed by index version, language, normalised question; widget bundle on CloudFront |
| Rate limits, timeouts, retries | WAF rules at the edge, per-IP and per-session limits in the API, LLM timeout with fallback to the extractive answer, one retry |
| Graceful failure | Search-only circuit breaker (manual and automatic) returns source cards without generation |
| Monitoring | Request, latency, abstain, refusal, cache-hit, LLM-error and crawl metrics; alarms on error rate, p95, crawl failure, LLM cost |
| HA and DR | Multi-AZ; S3 versioned index copies; rollback to the previous index version; cross-region copy of S3 for DR |
| Environments | Separate AWS accounts or sandboxes for dev, test, prod; config and secrets per environment |
| Secrets | Secrets Manager; nothing sensitive in the image, the repository or the browser (`backend/.env` is git-ignored) |
| Index scale | 3,000+ URLs is small: roughly tens of thousands of chunks. OpenSearch or pgvector handles this on one small cluster |

## 5. Cost per interaction

The metrics endpoint reports estimated LLM tokens (`est_llm_tokens_if_hosted_model`). A typical verified answer uses
about 1,000 to 1,500 tokens (facts in, reply out); cached and abstained answers use none.

$$\text{cost per answered question} \approx \frac{T_{in}\,p_{in} + T_{out}\,p_{out}}{10^6}\,(1-h)$$

where $T$ are tokens, $p$ the model's price per million tokens (check the current price list for the chosen model) and
$h$ the cache hit rate. Fixed costs (Fargate, OpenSearch, Redis, CloudFront) dominate at low traffic and should be
estimated from the provisioned sizes. No dollar figure is claimed here because none was measured.

## 6. Versioning and rollback

- Index: every crawl creates a new version; roll back from the admin console or `POST /v1/admin/crawl` with `rollback`.
- Widget: serve `widget.js` from a versioned path in production (for example `/widget/v1/widget.js`) so the bank can pin and
  roll back. The prototype serves a single unversioned path.
