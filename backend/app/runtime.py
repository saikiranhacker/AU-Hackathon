"""Runtime services: signed session tokens, sessions, rate limits, answer cache, metrics, circuit breaker."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import threading
import time
from collections import OrderedDict, deque
from dataclasses import dataclass, field

from .understand import SessionContext

TOKEN_TTL_SECONDS = 30 * 60
DEFAULT_CONFIG = {
    "search_only": False,          # manual circuit-breaker: serve source cards only, no generation
    "max_in_flight": 40,           # automatic circuit-breaker threshold
    "rate_session_per_min": 30,
    "rate_ip_per_min": 120,
    "rate_new_sessions_per_min": 30,
    "crawl_interval_hours": 24,
    "deny_patterns": [],
}


@dataclass
class Session:
    id: str
    ctx: SessionContext = field(default_factory=SessionContext)
    created: float = field(default_factory=time.time)
    last_seen: float = field(default_factory=time.time)
    turns: int = 0


class TokenError(Exception):
    pass


class SessionManager:
    """Short-lived HMAC session tokens: the widget never holds a permanent key."""

    def __init__(self, secret: str | None = None, max_sessions: int = 5000):
        self.secret = (secret or secrets.token_hex(32)).encode()
        self.sessions: OrderedDict[str, Session] = OrderedDict()
        self.max_sessions = max_sessions
        self.lock = threading.Lock()

    def _sign(self, msg: str) -> str:
        return base64.urlsafe_b64encode(hmac.new(self.secret, msg.encode(), hashlib.sha256).digest()).decode().rstrip("=")

    def issue(self, site_id: str) -> tuple[str, Session, int]:
        sid = secrets.token_urlsafe(12)
        exp = int(time.time()) + TOKEN_TTL_SECONDS
        msg = f"{sid}.{exp}.{site_id}"
        token = f"{msg}.{self._sign(msg)}"
        sess = Session(sid)
        with self.lock:
            self.sessions[sid] = sess
            while len(self.sessions) > self.max_sessions:
                self.sessions.popitem(last=False)
        return token, sess, exp

    def issue_admin(self, ttl_s: int) -> tuple[str, int]:
        """Signed, expiring admin token: the console holds this instead of the admin key."""
        exp = int(time.time()) + ttl_s
        msg = f"admin.{exp}"
        return f"{msg}.{self._sign(msg)}", exp

    def admin_ok(self, token: str) -> bool:
        try:
            tag, exp, sig = token.split(".", 2)
            return tag == "admin" and int(exp) >= time.time() and hmac.compare_digest(sig, self._sign(f"{tag}.{exp}"))
        except ValueError:
            return False

    def resolve(self, token: str) -> Session:
        try:
            sid, exp, site, sig = token.split(".", 3)
        except ValueError:
            raise TokenError("malformed token")
        if not hmac.compare_digest(sig, self._sign(f"{sid}.{exp}.{site}")):
            raise TokenError("bad signature")
        if int(exp) < time.time():
            raise TokenError("token expired")
        with self.lock:
            sess = self.sessions.get(sid)
            if sess is None:  # server restarted: recreate an empty session for a still-valid token
                sess = Session(sid)
                self.sessions[sid] = sess
            sess.last_seen = time.time()
        return sess


class RateLimiter:
    def __init__(self):
        self.hits: dict[str, deque] = {}
        self.lock = threading.Lock()

    def allow(self, key: str, limit: int, window: float = 60.0) -> bool:
        now = time.time()
        with self.lock:
            q = self.hits.setdefault(key, deque())
            while q and q[0] < now - window:
                q.popleft()
            if len(q) >= limit:
                return False
            q.append(now)
            if len(self.hits) > 20000:
                self.hits.clear()
            return True


class AnswerCache:
    """Cache keyed by index version: a new index version never serves stale answers."""

    def __init__(self, size: int = 500):
        self.size, self.d = size, OrderedDict()
        self.lock = threading.Lock()
        self.hits = self.misses = 0

    def get(self, key):
        with self.lock:
            if key in self.d:
                self.d.move_to_end(key)
                self.hits += 1
                return self.d[key]
            self.misses += 1
            return None

    def put(self, key, value):
        with self.lock:
            self.d[key] = value
            self.d.move_to_end(key)
            while len(self.d) > self.size:
                self.d.popitem(last=False)

    def clear(self):
        with self.lock:
            self.d.clear()


class Metrics:
    def __init__(self):
        self.lock = threading.Lock()
        self.latencies: deque = deque(maxlen=2000)
        self.status: dict[str, int] = {}
        self.lang: dict[str, int] = {}
        self.total = 0
        self.cached = 0
        self.errors = 0
        self.est_tokens = 0
        self.feedback = {"up": 0, "down": 0}
        self.started = time.time()
        self.events: deque = deque(maxlen=20000)  # (epoch seconds, latency ms, status) for the trend charts
        self._tl = threading.local()

    def mute(self, on: bool = True) -> None:
        """Stop recording for the calling thread only (benchmark runs must not pollute live metrics)."""
        self._tl.muted = on

    def record(self, status: str, lang: str, latency_ms: float, cached: bool, tokens: int = 0) -> None:
        if getattr(self._tl, "muted", False):
            return
        with self.lock:
            self.total += 1
            self.events.append((time.time(), latency_ms, status))
            self.latencies.append(latency_ms)
            self.status[status] = self.status.get(status, 0) + 1
            self.lang[lang] = self.lang.get(lang, 0) + 1
            self.cached += int(cached)
            self.errors += int(status == "error")
            self.est_tokens += 0 if cached else tokens

    def timeline(self, bucket_s: int = 60, n: int = 30, now: float | None = None) -> list[dict]:
        """Per-bucket request count, latency percentiles and refusal/error rates for the last n buckets."""
        now = time.time() if now is None else now
        end = int(now // bucket_s) * bucket_s + bucket_s
        start = end - n * bucket_s
        lats: list[list[float]] = [[] for _ in range(n)]
        refused = [0] * n
        errors = [0] * n
        with self.lock:
            events = list(self.events)
        for ts, lat, status in events:
            if start <= ts < end:
                i = int((ts - start) // bucket_s)
                lats[i].append(lat)
                refused[i] += int(status in ("refused", "abstained"))
                errors[i] += int(status == "error")
        out = []
        for i in range(n):
            ls = sorted(lats[i])
            c = len(ls)
            out.append({"t": start + i * bucket_s, "n": c,
                        "p50": round(ls[int(c * 0.5)], 1) if c else None,
                        "p95": round(ls[min(c - 1, int(c * 0.95))], 1) if c else None,
                        "refusal_rate": round(refused[i] / c, 3) if c else None, "errors": errors[i]})
        return out

    def snapshot(self) -> dict:
        with self.lock:
            lat = sorted(self.latencies)

            def pct(p):
                return round(lat[min(len(lat) - 1, int(len(lat) * p))], 1) if lat else 0.0

            total = max(1, self.total)
            refusals = self.status.get("refused", 0) + self.status.get("abstained", 0)
            return {
                "total_requests": self.total, "p50_ms": pct(0.5), "p95_ms": pct(0.95),
                "error_rate": round(self.errors / total, 4), "refusal_or_abstain_rate": round(refusals / total, 4),
                "cache_hit_rate": round(self.cached / total, 4), "by_status": dict(self.status),
                "by_language": dict(self.lang), "feedback": dict(self.feedback),
                "uptime_s": int(time.time() - self.started),
                "est_llm_tokens_if_hosted_model": self.est_tokens,
            }


class CircuitBreaker:
    """Search-only fallback when manually enabled or when in-flight requests exceed the threshold."""

    def __init__(self):
        self.in_flight = 0
        self.lock = threading.Lock()

    def enter(self) -> None:
        with self.lock:
            self.in_flight += 1

    def leave(self) -> None:
        with self.lock:
            self.in_flight -= 1
