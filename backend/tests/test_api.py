import pytest
from fastapi.testclient import TestClient

ADMIN = {"X-Admin-Key": "test-admin"}


@pytest.fixture(scope="module")
def client():
    from app.main import app
    return TestClient(app)  # no `with`: the startup crawl is skipped, the index was pre-built by conftest


@pytest.fixture()
def token(client):
    r = client.post("/v1/session", json={"site_id": "au-demo", "lang": "hi"})
    assert r.status_code == 200
    return r.json()["token"]


def auth(tok):
    return {"Authorization": f"Bearer {tok}"}


def test_health_and_static(client):
    assert client.get("/healthz").json()["ok"] is True
    assert client.get("/robots.txt").status_code == 200
    for path in ("/widget/widget.js", "/widget/chat.js", "/demo/", "/admin/"):
        assert client.get(path).status_code == 200, path
    assert client.get("/").history or client.get("/", follow_redirects=False).status_code in (302, 307)


def test_session_and_chat(client, token):
    r = client.post("/v1/chat", json={"message": "AU Zero Savings Account minimum balance"}, headers=auth(token))
    body = r.json()
    assert r.status_code == 200 and body["status"] == "verified" and "Nil" in body["answer"]
    assert r.headers["cache-control"] == "no-store"
    assert client.post("/v1/session", json={"site_id": "someone-else"}).status_code == 403


def test_token_required_and_validated(client, token):
    assert client.post("/v1/chat", json={"message": "hi"}).status_code == 401
    assert client.post("/v1/chat", json={"message": "hi"}, headers=auth("junk")).status_code == 401
    tampered = token[:-3] + ("aaa" if not token.endswith("aaa") else "bbb")
    assert client.post("/v1/chat", json={"message": "hi"}, headers=auth(tampered)).status_code == 401
    assert client.post("/v1/chat", json={"message": "x" * 1001}, headers=auth(token)).status_code == 422


def test_feedback(client, token):
    assert client.post("/v1/feedback", json={"rating": "up"}, headers=auth(token)).json() == {"ok": True}
    assert client.post("/v1/feedback", json={"rating": "maybe"}, headers=auth(token)).status_code == 422


def test_admin_requires_key(client):
    assert client.get("/v1/admin/status").status_code == 401
    assert client.get("/v1/admin/status", headers={"X-Admin-Key": "wrong"}).status_code == 401
    assert client.put("/v1/admin/config", json={"search_only": True}).status_code == 401


def test_admin_status(client):
    s = client.get("/v1/admin/status", headers=ADMIN).json()
    assert s["active_version"] and s["stats"]["pages"] > 10 and s["conflicts"] and s["excluded_urls"]


def test_search_only_switch_and_rate_limit(client, token):
    try:
        cfg = client.put("/v1/admin/config", json={"search_only": True}, headers=ADMIN).json()["config"]
        assert cfg["search_only"] is True
        r = client.post("/v1/chat", json={"message": "AU Zero Savings Account minimum balance"}, headers=auth(token))
        assert r.json()["status"] == "search_only" and r.json()["citations"]

        client.put("/v1/admin/config", json={"search_only": False, "rate_session_per_min": 2}, headers=ADMIN)
        codes = [client.post("/v1/chat", json={"message": "NEFT charges"}, headers=auth(token)).status_code
                 for _ in range(4)]
        assert 429 in codes and codes[0] == 200
    finally:
        client.put("/v1/admin/config", json={"search_only": False, "rate_session_per_min": 30}, headers=ADMIN)


def test_admin_config_validation(client):
    assert client.put("/v1/admin/config", json={"max_in_flight": 0}, headers=ADMIN).status_code == 422


def test_admin_eval_meets_targets(client):
    rep = client.post("/v1/admin/eval", headers=ADMIN).json()
    assert rep["total"] >= 300
    assert all(m["pass"] for m in rep["scorecard"]["metrics"].values()), rep["scorecard"]["metrics"]
    assert set(rep["scorecard"]["by_language"]) == {"en", "hi", "hinglish"}


def test_status_has_schedule_log_and_chart_data(client, token):
    client.post("/v1/chat", json={"message": "NEFT charges"}, headers=auth(token))
    s = client.get("/v1/admin/status", headers=ADMIN).json()
    assert s["last_success_at"] and s["next_run_at"] and s["next_run_at"] > s["last_run_at"]
    assert s["crawl"]["log"] and s["crawl"]["processed"] == s["crawl"]["pages_total"]
    assert len(s["timeline"]) == 30 and sum(b["n"] for b in s["timeline"]) >= 1
    assert len(s["feedback_timeline"]) == 30 and all("review" in c for c in s["conflicts"])


def test_conflict_review_roundtrip(client):
    cid = client.get("/v1/admin/status", headers=ADMIN).json()["conflicts"][0]["id"]
    r = client.post("/v1/admin/conflicts/review", json={"id": cid, "status": "resolved", "note": "checked with product team"}, headers=ADMIN)
    assert r.status_code == 200 and r.json()["review"]["status"] == "resolved"
    got = {c["id"]: c for c in client.get("/v1/admin/status", headers=ADMIN).json()["conflicts"]}
    assert got[cid]["review"]["status"] == "resolved" and got[cid]["review"]["note"] == "checked with product team"
    assert client.post("/v1/admin/conflicts/review", json={"id": cid, "status": "needs_review"}, headers=ADMIN).status_code == 200
    got = {c["id"]: c for c in client.get("/v1/admin/status", headers=ADMIN).json()["conflicts"]}
    assert got[cid]["review"]["status"] == "needs_review"
    assert client.post("/v1/admin/conflicts/review", json={"id": "nope", "status": "resolved"}, headers=ADMIN).status_code == 404
    assert client.post("/v1/admin/conflicts/review", json={"id": cid, "status": "bogus"}, headers=ADMIN).status_code == 422
    assert client.post("/v1/admin/conflicts/review", json={"id": cid, "status": "resolved"}).status_code == 401


def test_async_benchmark_reports_progress_and_skips_live_metrics(client):
    import time
    before = client.get("/v1/admin/status", headers=ADMIN).json()["metrics"]["total_requests"]
    assert client.post("/v1/admin/eval/start", headers=ADMIN).json()["ok"] is True
    seen_running = False
    for _ in range(300):
        st = client.get("/v1/admin/eval", headers=ADMIN).json()
        seen_running |= st["state"] == "running"
        if st["state"] != "running":
            break
        time.sleep(0.2)
    assert st["state"] == "completed" and st["done"] == st["total"] >= 300
    assert st["result"]["scorecard"]["metrics"] and st["result"]["at"]
    assert client.get("/v1/admin/status", headers=ADMIN).json()["metrics"]["total_requests"] == before


def test_lead_valid_and_stored(client, token):
    import json
    import os
    from pathlib import Path
    body = {"name": "Asha  Verma", "mobile": "+91 98765-43210", "email": "Asha@Example.com", "consent": True, "callback": "evening"}
    r = client.post("/v1/lead", json=body, headers=auth(token)).json()
    assert r["ok"] is True and r["callback"] == "evening" and r["retention_days"] > 0
    rec = json.loads((Path(os.environ["DATA_DIR"]) / "leads.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert rec["name"] == "Asha Verma" and rec["mobile"] == "+919876543210" and rec["email"] == "asha@example.com"
    assert rec["consent"] is True and rec["callback"] == "evening" and rec["delete_after"] > rec["at"]


def test_lead_requires_consent(client, token):
    body = {"name": "Asha Verma", "mobile": "9876543210", "email": "asha@example.com"}
    assert client.post("/v1/lead", json=body, headers=auth(token)).status_code == 422
    assert client.post("/v1/lead", json={**body, "consent": False}, headers=auth(token)).status_code == 422


@pytest.mark.parametrize("patch", [
    {"name": "A"}, {"name": "R2D2"}, {"name": "<script>"},
    {"mobile": "12345"}, {"mobile": "5876543210"}, {"mobile": "98765432101"},
    {"email": "nope"}, {"email": "a@b"}, {"email": "a b@c.com"},
])
def test_lead_rejects_invalid(client, token, patch):
    body = {"name": "Asha Verma", "mobile": "9876543210", "email": "asha@example.com", "consent": True, **patch}
    assert client.post("/v1/lead", json=body, headers=auth(token)).status_code == 422


def test_lead_requires_token(client):
    body = {"name": "Asha Verma", "mobile": "9876543210", "email": "asha@example.com", "consent": True}
    assert client.post("/v1/lead", json=body).status_code == 401
