"""Visitor details collected before the chat opens: consent, retention, optional encryption at rest, masked reporting."""
from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

CALLBACK_SLOTS = ("none", "morning", "afternoon", "evening")


def _parse(iso: str | None) -> datetime | None:
    try:
        d = datetime.fromisoformat(iso) if iso else None
    except ValueError:
        return None
    if d is not None and d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d


def mask_mobile(m: str) -> str:
    return "+91 XXXXXX" + m[-4:] if len(m) >= 4 else "XXXX"


def mask_email(e: str) -> str:
    user, _, host = e.partition("@")
    return (user[:1] + "***@" + host) if host else "***"


def mask_name(n: str) -> str:
    parts = n.split()
    return (parts[0] + (" " + parts[-1][:1] + "." if len(parts) > 1 else "")) if parts else ""


class LeadStore:
    """JSON-lines file (0600). Contact fields are Fernet-encrypted when a key is configured; records older than the
    retention period are deleted on every write and on a schedule."""

    def __init__(self, directory: Path, retention_days: int, key: str = ""):
        self.path = Path(directory) / "leads.jsonl"
        self.retention_days = retention_days
        self.lock = threading.Lock()
        self.fernet = None
        if key:
            from cryptography.fernet import Fernet  # imported lazily: only needed when encryption is on
            self.fernet = Fernet(key.encode())

    @property
    def encrypted(self) -> bool:
        return self.fernet is not None

    def add(self, *, at: str, session: str, name: str, mobile: str, email: str, consent_text: str, callback: str) -> dict:
        d = _parse(at) or datetime.now(timezone.utc)
        rec = {"at": at, "session": session, "consent": True, "consent_text": consent_text, "callback": callback,
               "delete_after": (d + timedelta(days=self.retention_days)).isoformat(timespec="seconds")}
        contact = {"name": name, "mobile": mobile, "email": email}
        if self.fernet:
            rec["enc"] = self.fernet.encrypt(json.dumps(contact).encode()).decode()
        else:
            rec.update(contact)
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fresh = not self.path.exists()
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            if fresh:
                self.path.chmod(0o600)
            self._purge_locked()
        return rec

    def _read_locked(self) -> list[dict]:
        if not self.path.is_file():
            return []
        out = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
        return out

    def _expiry(self, rec: dict) -> datetime | None:
        d = _parse(rec.get("delete_after"))
        if d is None:  # records written before retention existed: count from the capture time
            at = _parse(rec.get("at"))
            d = at + timedelta(days=self.retention_days) if at else None
        return d

    def _purge_locked(self) -> int:
        recs = self._read_locked()
        now = datetime.now(timezone.utc)
        keep = [r for r in recs if (self._expiry(r) or now + timedelta(days=1)) > now]
        if len(keep) == len(recs):
            return 0
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in keep), encoding="utf-8")
        tmp.chmod(0o600)
        tmp.replace(self.path)
        return len(recs) - len(keep)

    def purge(self) -> int:
        with self.lock:
            return self._purge_locked()

    def _contact(self, rec: dict) -> dict:
        if "enc" in rec:
            if not self.fernet:
                return {"name": "", "mobile": "", "email": ""}  # encrypted with a key that is not configured now
            try:
                return json.loads(self.fernet.decrypt(rec["enc"].encode()))
            except Exception:
                return {"name": "", "mobile": "", "email": ""}
        return {"name": rec.get("name", ""), "mobile": rec.get("mobile", ""), "email": rec.get("email", "")}

    def summary(self, days: int = 14, recent: int = 25) -> dict:
        """Counts per day and the latest records with masked contact details (never the raw values)."""
        with self.lock:
            recs = self._read_locked()
        today = datetime.now().astimezone().date()
        per_day = {(today - timedelta(days=i)).isoformat(): 0 for i in range(days - 1, -1, -1)}
        for r in recs:
            d = _parse(r.get("at"))
            if d:
                k = d.astimezone().date().isoformat()
                if k in per_day:
                    per_day[k] += 1
        latest = []
        for r in recs[-recent:][::-1]:
            c = self._contact(r)
            exp = self._expiry(r)
            latest.append({"at": r.get("at"), "name": mask_name(c["name"]), "mobile": mask_mobile(c["mobile"]),
                           "email": mask_email(c["email"]), "callback": r.get("callback") or "none",
                           "delete_after": exp.isoformat(timespec="seconds") if exp else None})
        return {"total": len(recs), "per_day": [{"date": k, "n": v} for k, v in per_day.items()],
                "retention_days": self.retention_days, "encrypted": self.encrypted, "latest": latest}
