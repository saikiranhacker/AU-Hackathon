"""AU Sahayak API: /v1/session, /v1/chat, /v1/feedback, /v1/admin/*, plus static demo, widget and sample site."""
from __future__ import annotations

import hmac
import json
import logging
import re
import threading
import time
import urllib.request
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import config
from .guard import mask_pii
from .i18n import t
from .ingest.indexer import IndexStore, now_iso, run_crawl
from .leads import CALLBACK_SLOTS, LeadStore
from .pipeline import JOURNEYS, Pipeline
from .records import AuditLog, Unanswered
from .runtime import DEFAULT_CONFIG, RateLimiter, SessionManager, TokenError

log = logging.getLogger("au-sahayak")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

store = IndexStore(config.DATA_DIR)
pipeline = Pipeline(store)
sessions = SessionManager(config.SESSION_SECRET)
limiter = RateLimiter()
leads = LeadStore(config.DATA_DIR, config.LEAD_RETENTION_DAYS, config.LEAD_ENCRYPTION_KEY)
audit = AuditLog(config.DATA_DIR)
unanswered = Unanswered(config.DATA_DIR)
crawl_lock = threading.Lock()
feedback_log: list[dict] = []
_stop = threading.Event()


# ---- crawling ------------------------------------------------------------------------------------
def _crawl_job(force: bool, trigger: str) -> None:
    if not crawl_lock.acquire(blocking=False):
        return
    try:
        cfg = pipeline.config()
        res = run_crawl(store, config.CRAWL_SEEDS, force=force, trigger=trigger, deny_patterns=cfg.get("deny_patterns") or [])
        log.info("crawl %s: %s", res.get("state"), res.get("message"))
    finally:
        crawl_lock.release()


def start_crawl(force: bool = False, trigger: str = "manual") -> bool:
    if crawl_lock.locked():
        return False
    threading.Thread(target=_crawl_job, args=(force, trigger), daemon=True).start()
    return True


def _wait_for_self() -> bool:
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"{config.PUBLIC_BASE_URL}/healthz", timeout=1):
                return True
        except Exception:
            time.sleep(0.5)
    return False


def _interval_hours() -> float:
    return float(pipeline.config().get("crawl_interval_hours") or config.CRAWL_INTERVAL_HOURS)


def _last_run_ts() -> float | None:
    s = store.state
    iso = s.get("last_run_at") or (s.get("crawl") or {}).get("finished_at")
    try:
        return datetime.fromisoformat(iso).timestamp() if iso else None
    except ValueError:
        return None


def next_run_ts() -> float | None:
    """Next scheduled crawl, derived from the persisted last run so it survives a restart."""
    last = _last_run_ts()
    return last + _interval_hours() * 3600 if last else None


def _scheduler() -> None:
    """Stands in for the EventBridge schedule: initial crawl, then one every crawl_interval_hours."""
    if not _wait_for_self():
        log.warning("server did not become reachable; skipping the startup crawl")
        return
    if store.state.get("active") is None:
        _crawl_job(False, "startup")
    while not _stop.wait(30):
        try:
            leads.purge()
        except OSError:
            log.warning("could not purge expired visitor details")
        nxt = next_run_ts()
        if nxt is None:  # state from before the schedule was persisted: start counting from now
            with store.lock:
                store.state["last_run_at"] = now_iso()
                store.save_state()
        elif time.time() >= nxt and not crawl_lock.locked():
            _crawl_job(False, "scheduled")


@asynccontextmanager
async def lifespan(_: FastAPI):
    threading.Thread(target=_scheduler, daemon=True).start()
    yield
    _stop.set()


app = FastAPI(title="AU Sahayak", version="1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=config.ALLOWED_ORIGINS, allow_methods=["GET", "POST", "PUT", "OPTIONS"],
                   allow_headers=["Authorization", "Content-Type", "X-Admin-Key"], max_age=600)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    if request.url.path.startswith("/v1/"):
        resp.headers["Cache-Control"] = "no-store"
    elif request.url.path.startswith(("/widget/", "/demo/", "/admin/")):
        resp.headers.setdefault("Cache-Control", "no-cache")  # always revalidate, so widget updates show up at once
    return resp


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


# ---- models ---------------------------------------------------------------------------------------
class SessionIn(BaseModel):
    site_id: str = Field(default=config.SITE_ID, max_length=64)
    lang: str | None = Field(default=None, max_length=10)


class ChatIn(BaseModel):
    message: str = Field(max_length=1000)
    lang: str | None = Field(default=None, max_length=10)


class FeedbackIn(BaseModel):
    rating: str = Field(pattern="^(up|down)$")
    comment: str | None = Field(default=None, max_length=500)
    status: str | None = Field(default=None, max_length=32)


class LeadIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    mobile: str = Field(max_length=20)
    email: str = Field(max_length=120)
    consent: bool = False
    callback: str = Field(default="none", max_length=12)


class LoginIn(BaseModel):
    key: str = Field(max_length=200)


class CrawlIn(BaseModel):
    action: str = Field(default="refresh", pattern="^(refresh|rollback|status)$")
    force: bool = False


class ConflictReviewIn(BaseModel):
    id: str = Field(max_length=400)
    status: str = Field(pattern="^(needs_review|acknowledged|resolved)$")
    note: str | None = Field(default=None, max_length=500)


class ConfigIn(BaseModel):
    search_only: bool | None = None
    max_in_flight: int | None = Field(default=None, ge=1, le=1000)
    rate_session_per_min: int | None = Field(default=None, ge=1, le=1000)
    rate_ip_per_min: int | None = Field(default=None, ge=1, le=100000)
    rate_new_sessions_per_min: int | None = Field(default=None, ge=1, le=100000)
    crawl_interval_hours: float | None = Field(default=None, gt=0, le=720)
    deny_patterns: list[str] | None = None


# ---- auth -----------------------------------------------------------------------------------------
def session_from(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "missing token")
    try:
        return sessions.resolve(authorization[7:].strip())
    except TokenError as e:
        raise HTTPException(401, str(e))


def admin_only(x_admin_key: str | None = Header(default=None), authorization: str | None = Header(default=None)) -> None:
    if authorization and authorization.lower().startswith("bearer ") and sessions.admin_ok(authorization[7:].strip()):
        return
    if not x_admin_key or not hmac.compare_digest(x_admin_key.encode(), config.ADMIN_KEY.encode()):
        raise HTTPException(401, "admin sign-in required")


# ---- public API -----------------------------------------------------------------------------------
@app.get("/healthz")
def healthz():
    st = pipeline.st
    return {"ok": True, "index_version": st.version if st else None, "chunks": len(st.idx["chunks"]) if st else 0}


@app.post("/v1/session")
def create_session(body: SessionIn, request: Request):
    if body.site_id != config.SITE_ID:
        raise HTTPException(403, "unknown site")
    if not limiter.allow(f"sess:{client_ip(request)}", pipeline.config()["rate_new_sessions_per_min"]):
        raise HTTPException(429, "too many sessions")
    token, sess, exp = sessions.issue(body.site_id)
    lang = body.lang if body.lang in ("en", "hi", "hinglish") else "en"
    return {"token": token, "session_id": sess.id, "expires_at": exp, "language": lang,
            "greeting": t("greeting", lang), "lead_retention_days": config.LEAD_RETENTION_DAYS,
            "journeys": [{"id": j["id"], "label": j["label"], "query": j["query"]} for j in JOURNEYS]}


@app.post("/v1/chat")
def chat(body: ChatIn, request: Request, sess=Depends(session_from)):
    cfg = pipeline.config()
    if not limiter.allow(f"ip:{client_ip(request)}", cfg["rate_ip_per_min"]) or \
            not limiter.allow(f"s:{sess.id}", cfg["rate_session_per_min"]):
        return JSONResponse({"detail": t("overloaded", "en"), "status": "rate_limited"}, status_code=429,
                            headers={"Retry-After": "20"})
    resp = pipeline.answer(sess, body.message, body.lang if body.lang in ("en", "hi", "hinglish") else None)
    masked, _ = mask_pii(body.message[:300])
    if resp["status"] in ("abstained", "refused"):
        unanswered.add(masked, resp["status"], resp["language"])
    log.info("chat sid=%s status=%s lang=%s ms=%s q=%r", sess.id[:6], resp["status"], resp["language"],
             resp["latency_ms"], masked)
    return resp


@app.post("/v1/feedback")
def feedback(body: FeedbackIn, sess=Depends(session_from)):
    comment = mask_pii(body.comment)[0] if body.comment else None
    pipeline.metrics.feedback[body.rating] += 1
    feedback_log.append({"session": sess.id[:6], "rating": body.rating, "comment": comment, "status": body.status,
                         "at": time.time()})
    del feedback_log[:-500]
    return {"ok": True}


_MOBILE = re.compile(r"^(?:\+?91[\s-]?|0)?([6-9]\d{9})$")
_EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")
CONSENT_TEXT = ("I agree that AU Sahayak may store my name, mobile number and email to help with my request. "
                "They are deleted after {days} days.")


@app.post("/v1/lead")
def lead(body: LeadIn, request: Request, sess=Depends(session_from)):
    """Visitor details collected before the chat opens, with explicit consent. Validated here as well as in the widget;
    stored with a retention date (encrypted when a key is set) and never written to the application log."""
    if not limiter.allow(f"lead:{client_ip(request)}", 20):
        raise HTTPException(429, "too many requests")
    if not body.consent:
        raise HTTPException(422, "consent is required")
    name = " ".join(body.name.split())
    m = _MOBILE.match(re.sub(r"[\s-]", "", body.mobile))
    email = body.email.strip().lower()
    if len(name) < 2 or not re.fullmatch(r"[^\W\d_][^\d_!@#$%^&*()+=\[\]{}<>/\\|?~`]*", name):
        raise HTTPException(422, "invalid name")
    if not m:
        raise HTTPException(422, "invalid mobile number")
    if not _EMAIL.match(email):
        raise HTTPException(422, "invalid email")
    callback = body.callback if body.callback in CALLBACK_SLOTS else "none"
    leads.add(at=now_iso(), session=sess.id, name=name, mobile="+91" + m.group(1), email=email,
              consent_text=CONSENT_TEXT.format(days=config.LEAD_RETENTION_DAYS), callback=callback)
    return {"ok": True, "callback": callback, "retention_days": config.LEAD_RETENTION_DAYS}


# ---- admin API ------------------------------------------------------------------------------------
def _feedback_timeline(bucket_s: int = 60, n: int = 30) -> list[dict]:
    now = time.time()
    end = int(now // bucket_s) * bucket_s + bucket_s
    start = end - n * bucket_s
    out = [{"t": start + i * bucket_s, "up": 0, "down": 0} for i in range(n)]
    for f in list(feedback_log):
        if start <= f["at"] < end:
            out[int((f["at"] - start) // bucket_s)][f["rating"]] += 1
    return out


@app.post("/v1/admin/login")
def admin_login(body: LoginIn, request: Request):
    """Exchange the admin key for a short-lived signed token so the console never stores the key itself."""
    ip = client_ip(request)
    if not limiter.allow(f"login:{ip}", 10):
        raise HTTPException(429, "too many sign-in attempts, wait a minute")
    if not hmac.compare_digest(body.key.encode(), config.ADMIN_KEY.encode()):
        audit.add(ip, "login_failed")
        raise HTTPException(401, "wrong admin key")
    token, exp = sessions.issue_admin(config.ADMIN_TOKEN_TTL_S)
    audit.add(ip, "login")
    return {"token": token, "expires_at": exp}


@app.get("/v1/admin/leads", dependencies=[Depends(admin_only)])
def admin_leads(request: Request):
    audit.add(client_ip(request), "view_leads", "masked")
    return leads.summary()


@app.get("/v1/admin/status", dependencies=[Depends(admin_only)])
def admin_status():
    s = store.state
    idx = store.active_index()
    crawl = dict(s.get("crawl") or {})
    crawl["log"] = list(crawl.get("log", []))
    reviews = s.get("conflict_reviews", {})
    conflicts = [{**c, "review": reviews.get(c.get("id"), {"status": "needs_review"})} for c in list(s.get("conflicts", []))]
    last_success = s.get("last_success_at") or (crawl.get("finished_at") if crawl.get("state") == "completed" else None)
    nxt = next_run_ts()
    return {
        "active_version": s.get("active"), "previous_version": s.get("previous"),
        "last_update": idx["built_at"] if idx else None, "stats": idx["stats"] if idx else None,
        "crawl": crawl, "crawling": crawl_lock.locked(),
        "last_success_at": last_success, "last_run_at": s.get("last_run_at") or crawl.get("finished_at"),
        "next_run_at": datetime.fromtimestamp(nxt).astimezone().isoformat(timespec="seconds") if nxt else None,
        "failed_urls": s.get("failed_urls", []), "excluded_urls": s.get("excluded_urls", []),
        "conflicts": conflicts, "stale_pages": s.get("stale_pages", []),
        "versions": s.get("versions", []), "history": s.get("history", [])[-15:],
        "aliases": idx.get("aliases", {}) if idx else {},
        "config": pipeline.config(), "metrics": pipeline.metrics.snapshot(), "feedback": feedback_log[-20:],
        "timeline": pipeline.metrics.timeline(), "feedback_timeline": _feedback_timeline(), "bucket_s": 60,
        "unanswered": unanswered.top(), "audit": audit.tail(),
        "pages": [{"url": u, "title": p["title"], "type": p.get("page_type"), "rank": p["rank"], "flags": p.get("flags", [])}
                  for u, p in (idx["pages"].items() if idx else [])],
    }


@app.post("/v1/admin/conflicts/review", dependencies=[Depends(admin_only)])
def admin_conflict_review(body: ConflictReviewIn, request: Request):
    with store.lock:
        if not any(c.get("id") == body.id for c in store.state.get("conflicts", [])):
            raise HTTPException(404, "unknown conflict")
        reviews = store.state.setdefault("conflict_reviews", {})
        note = mask_pii(body.note)[0] if body.note else None
        if body.status == "needs_review":
            reviews.pop(body.id, None)
        else:
            reviews[body.id] = {"status": body.status, "note": note, "at": now_iso()}
        store.state["history"].append({"at": now_iso(), "event": "conflict_review",
                                       "detail": f"{body.id} -> {body.status}" + (f" ({note})" if note else "")})
        store.state["history"] = store.state["history"][-50:]
        store.save_state()
    audit.add(client_ip(request), "conflict_review", f"{body.id[:120]} -> {body.status}")
    return {"ok": True, "review": reviews.get(body.id, {"status": "needs_review"})}


@app.post("/v1/admin/crawl", dependencies=[Depends(admin_only)])
def admin_crawl(body: CrawlIn, request: Request):
    if body.action == "rollback":
        if crawl_lock.locked():
            raise HTTPException(409, "a crawl is running")
        v = store.rollback()
        if v is None:
            raise HTTPException(409, "no previous version to roll back to")
        audit.add(client_ip(request), "rollback", f"active v{v}")
        return {"ok": True, "active_version": v}
    if body.action == "refresh":
        started = start_crawl(force=body.force, trigger="admin")
        audit.add(client_ip(request), "crawl_refresh", ("forced " if body.force else "") + ("started" if started else "already running"))
        return {"ok": started, "message": "crawl started" if started else "a crawl is already running"}
    return {"ok": True, "crawl": store.state.get("crawl")}


@app.put("/v1/admin/config", dependencies=[Depends(admin_only)])
def admin_config(body: ConfigIn, request: Request):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    with store.lock:
        store.state.setdefault("config", {}).update(updates)
        store.save_state()
    audit.add(client_ip(request), "config", ", ".join(f"{k}={v}" for k, v in updates.items())[:250])
    return {"ok": True, "config": {**DEFAULT_CONFIG, **store.state["config"]}}


@app.get("/v1/admin/metrics", dependencies=[Depends(admin_only)])
def admin_metrics():
    return pipeline.metrics.snapshot()


@app.post("/v1/admin/eval", dependencies=[Depends(admin_only)])
def admin_eval():
    from eval.run import run_benchmark
    return run_benchmark(pipeline)


eval_lock = threading.Lock()
eval_state: dict = {"state": "idle", "done": 0, "total": 0, "failures": 0, "started_at": None, "finished_at": None,
                    "error": None}


def _eval_job() -> None:
    from eval.run import run_benchmark
    pipeline.metrics.mute()  # keep benchmark traffic out of the live latency/refusal charts
    try:
        def progress(done: int, total: int, failures: int) -> None:
            eval_state.update(done=done, total=total, failures=failures)
        rep = run_benchmark(pipeline, progress=progress)
        rep = {**rep, "at": now_iso(), "failures": rep["failures"][:80]}
        with store.lock:
            store.state["last_eval"] = rep
            store.save_state()
        eval_state.update(state="completed", finished_at=now_iso())
    except Exception as e:
        eval_state.update(state="failed", finished_at=now_iso(), error=f"{type(e).__name__}: {e}")
    finally:
        pipeline.metrics.mute(False)
        eval_lock.release()


@app.post("/v1/admin/eval/start", dependencies=[Depends(admin_only)])
def admin_eval_start(request: Request):
    if not eval_lock.acquire(blocking=False):
        return {"ok": False, "message": "a benchmark is already running"}
    audit.add(client_ip(request), "benchmark_start")
    eval_state.update(state="running", done=0, total=0, failures=0, started_at=now_iso(), finished_at=None, error=None)
    threading.Thread(target=_eval_job, daemon=True).start()
    return {"ok": True, "message": "benchmark started"}


@app.get("/v1/admin/eval", dependencies=[Depends(admin_only)])
def admin_eval_status():
    return {**eval_state, "result": store.state.get("last_eval")}


# ---- static ---------------------------------------------------------------------------------------
@app.get("/robots.txt", include_in_schema=False)
def robots():
    return PlainTextResponse((config.SAMPLE_SITE_DIR / "robots.txt").read_text("utf-8"))


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/demo/")


for mount, path in (("/site", config.SAMPLE_SITE_DIR), ("/snapshot", config.SNAPSHOT_DIR), ("/widget", config.WIDGET_DIR),
                    ("/demo", config.DEMO_DIR), ("/admin", config.ADMIN_DIR)):
    if path.exists():
        app.mount(mount, StaticFiles(directory=str(path), html=True), name=mount.strip("/"))
