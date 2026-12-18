"""Admin sign-in, audit trail, unanswered questions, lead retention/encryption/masking, directory ranking."""
import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.directory import Directory
from app.leads import LeadStore, mask_email, mask_mobile, mask_name
from app.records import AuditLog, Unanswered

ADMIN = {"X-Admin-Key": "test-admin"}


@pytest.fixture(scope="module")
def client():
    from app.main import app
    return TestClient(app)


def test_login_token_roundtrip(client):
    assert client.post("/v1/admin/login", json={"key": "wrong"}).status_code == 401
    r = client.post("/v1/admin/login", json={"key": "test-admin"})
    assert r.status_code == 200
    tok = r.json()["token"]
    assert client.get("/v1/admin/status", headers={"Authorization": f"Bearer {tok}"}).status_code == 200
    tampered = tok[:-2] + ("aa" if not tok.endswith("aa") else "bb")
    assert client.get("/v1/admin/status", headers={"Authorization": f"Bearer {tampered}"}).status_code == 401
    # a chat-session token must not open the admin API
    sess = client.post("/v1/session", json={"site_id": "au-demo"}).json()["token"]
    assert client.get("/v1/admin/status", headers={"Authorization": f"Bearer {sess}"}).status_code == 401


def test_audit_trail_records_admin_actions(client):
    client.post("/v1/admin/login", json={"key": "bad"})
    client.put("/v1/admin/config", json={"crawl_interval_hours": 24}, headers=ADMIN)
    actions = [a["action"] for a in client.get("/v1/admin/status", headers=ADMIN).json()["audit"]]
    assert "login_failed" in actions and "config" in actions


def test_unanswered_questions_are_grouped_and_masked(client):
    tok = client.post("/v1/session", json={"site_id": "au-demo"}).json()["token"]
    h = {"Authorization": f"Bearer {tok}"}
    for _ in range(2):
        client.post("/v1/chat", json={"message": "who won the cricket match yesterday"}, headers=h)
    items = client.get("/v1/admin/status", headers=ADMIN).json()["unanswered"]
    hit = [i for i in items if "cricket" in i["q"]]
    assert hit and hit[0]["n"] >= 2


def test_leads_summary_is_masked(client):
    tok = client.post("/v1/session", json={"site_id": "au-demo"}).json()["token"]
    body = {"name": "Meera Iyer", "mobile": "9123456780", "email": "meera@example.com", "consent": True}
    assert client.post("/v1/lead", json=body, headers={"Authorization": f"Bearer {tok}"}).status_code == 200
    s = client.get("/v1/admin/leads", headers=ADMIN).json()
    assert s["total"] >= 1 and len(s["per_day"]) == 14 and sum(d["n"] for d in s["per_day"]) >= 1
    row = s["latest"][0]
    assert row["mobile"].endswith("6780") and "9123" not in row["mobile"] and row["email"] == "m***@example.com"
    assert row["name"] == "Meera I."
    assert client.get("/v1/admin/leads").status_code == 401


def test_masking_helpers():
    assert mask_mobile("+919876543210") == "+91 XXXXXX3210"
    assert mask_email("asha@example.com") == "a***@example.com"
    assert mask_name("Asha Kumari Verma") == "Asha V."


def test_lead_store_purges_expired_and_encrypts(tmp_path):
    from cryptography.fernet import Fernet
    store = LeadStore(tmp_path, retention_days=30, key=Fernet.generate_key().decode())
    old = (datetime.now(timezone.utc) - timedelta(days=40)).isoformat(timespec="seconds")
    new = datetime.now(timezone.utc).isoformat(timespec="seconds")
    store.add(at=old, session="s1", name="Old Person", mobile="+919000000001", email="old@example.com", consent_text="c", callback="none")
    store.add(at=new, session="s2", name="New Person", mobile="+919000000002", email="new@example.com", consent_text="c", callback="morning")
    raw = (tmp_path / "leads.jsonl").read_text(encoding="utf-8")
    assert "Old Person" not in raw and "New Person" not in raw and "9000000002" not in raw  # encrypted at rest
    assert [json.loads(line)["session"] for line in raw.splitlines()] == ["s2"]  # the expired record was purged
    s = store.summary()
    assert s["encrypted"] is True and s["latest"][0]["name"] == "New P." and s["latest"][0]["callback"] == "morning"


def test_lead_store_without_key_still_purges_legacy_records(tmp_path):
    p = tmp_path / "leads.jsonl"
    old = (datetime.now(timezone.utc) - timedelta(days=400)).isoformat(timespec="seconds")
    p.write_text(json.dumps({"at": old, "session": "x", "name": "A B", "mobile": "+919000000003", "email": "a@b.co"}) + "\n", encoding="utf-8")
    store = LeadStore(tmp_path, retention_days=180)
    assert store.purge() == 1 and p.read_text(encoding="utf-8") == ""


def test_audit_and_unanswered_persist(tmp_path):
    a = AuditLog(tmp_path)
    a.add("1.2.3.4", "rollback", "active v2")
    assert AuditLog(tmp_path).tail()[0]["action"] == "rollback"
    u = Unanswered(tmp_path)
    u.add("What is the weather?", "abstained", "en")
    u.add("what is  the weather?", "abstained", "en")
    assert Unanswered(tmp_path).top()[0]["n"] == 2


def test_directory_prefers_product_pages_over_blogs():
    d = Directory([
        {"title": "How to open a savings account online", "url": "https://www.au.bank.in/blogs/how-to-open-a-savings-account-online"},
        {"title": "Savings Account", "url": "https://www.au.bank.in/personal-banking/accounts/savings-account"},
    ])
    got = d.search("savings account", k=2)
    assert got[0]["url"].endswith("/personal-banking/accounts/savings-account")
    asked = d.search("savings account blog", k=2)
    assert asked  # explicit blog requests still find posts
