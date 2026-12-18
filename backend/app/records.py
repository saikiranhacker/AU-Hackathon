"""Operational records: admin audit trail and the questions the assistant could not answer (PII already masked)."""
from __future__ import annotations

import json
import re
import threading
import time
from collections import deque
from pathlib import Path


def _append(path: Path, rec: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = not path.exists()
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    if fresh:
        path.chmod(0o600)


def _tail(path: Path, n: int) -> list[dict]:
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines()[-n:]:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


class AuditLog:
    """Who did what in the admin console. Append-only file plus an in-memory tail for the console."""

    def __init__(self, directory: Path):
        self.path = Path(directory) / "audit.jsonl"
        self.lock = threading.Lock()
        self.recent: deque = deque(_tail(self.path, 200), maxlen=200)

    def add(self, ip: str, action: str, detail: str = "") -> None:
        rec = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "ip": ip, "action": action, "detail": detail[:300]}
        with self.lock:
            self.recent.append(rec)
            try:
                _append(self.path, rec)
            except OSError:
                pass  # the audit trail must never break the action being audited

    def tail(self, n: int = 40) -> list[dict]:
        with self.lock:
            return list(self.recent)[-n:][::-1]


_WS = re.compile(r"\s+")


class Unanswered:
    """Questions that ended in abstain or refusal, grouped by wording, so content gaps are visible."""

    def __init__(self, directory: Path, keep: int = 3000):
        self.path = Path(directory) / "unanswered.jsonl"
        self.lock = threading.Lock()
        self.items: dict[str, dict] = {}
        for r in _tail(self.path, keep):
            self._bump(r["q"], r.get("status", "abstained"), r.get("lang", "en"), r.get("at", 0))

    def _bump(self, q: str, status: str, lang: str, at: float) -> None:
        k = _WS.sub(" ", q.lower()).strip()[:160]
        if not k:
            return
        it = self.items.setdefault(k, {"q": q[:160], "n": 0, "status": status, "lang": lang, "last": at})
        it["n"] += 1
        it["status"], it["last"] = status, max(it["last"], at)
        if len(self.items) > 2000:  # drop the oldest groups
            for old in sorted(self.items, key=lambda x: self.items[x]["last"])[:200]:
                self.items.pop(old, None)

    def add(self, masked_question: str, status: str, lang: str) -> None:
        now = time.time()
        with self.lock:
            self._bump(masked_question, status, lang, now)
            try:
                _append(self.path, {"at": now, "q": masked_question[:300], "status": status, "lang": lang})
            except OSError:
                pass

    def top(self, n: int = 25) -> list[dict]:
        with self.lock:
            return sorted(self.items.values(), key=lambda x: (-x["n"], -x["last"]))[:n]
