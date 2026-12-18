"""Load test: N concurrent users, each opens a session and asks several questions (en / hi / hinglish mix).

Usage (server must be running):  python scripts/loadtest.py [--users 200] [--turns 4] [--url http://127.0.0.1:8765]
It temporarily lifts the per-IP rate limits (they would otherwise throttle a single-machine test) and restores them.
Targets: p95 <= 6000 ms, error rate < 1 %.
"""
from __future__ import annotations

import argparse
import statistics
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

QUESTIONS = [
    "What is the minimum balance for AU Digital Savings Account?",
    "savng acount ka intrest kitna h",
    "AU जीरो सेविंग्स अकाउंट का न्यूनतम बैलेंस",
    "Compare AU Digital and AU Royale savings account",
    "credit card joining fee",
    "personal loan ke liye eligibility kya hai?",
    "What is NEFT?",
    "मेरा खाता खुल नहीं पा रहा",
    "Latest schedule of charges",
    "What documents are required for AU Royale Savings Account?",
    "What is the home loan interest rate?",
    "I lost my debit card",
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8765")
    ap.add_argument("--users", type=int, default=200)
    ap.add_argument("--turns", type=int, default=4)
    ap.add_argument("--admin-key", default="demo-admin")
    ap.add_argument("--site-id", default="au-demo")
    a = ap.parse_args()

    admin = {"X-Admin-Key": a.admin_key}
    with httpx.Client(base_url=a.url, timeout=10) as c:
        cfg = c.get("/v1/admin/status", headers=admin).json()["config"]
        c.put("/v1/admin/config", headers=admin, json={"rate_ip_per_min": 100000, "rate_new_sessions_per_min": 100000,
                                                      "rate_session_per_min": 1000, "max_in_flight": 1000})
    latencies: list[float] = []
    errors: list[str] = []
    by_status: dict[str, int] = {}
    lock = threading.Lock()
    barrier = threading.Barrier(a.users)

    def user(i: int) -> None:
        try:
            with httpx.Client(base_url=a.url, timeout=20) as c:
                barrier.wait(timeout=30)
                tok = c.post("/v1/session", json={"site_id": a.site_id}).json()["token"]
                for k in range(a.turns):
                    q = QUESTIONS[(i + k * 5) % len(QUESTIONS)]
                    t0 = time.perf_counter()
                    r = c.post("/v1/chat", json={"message": q}, headers={"Authorization": f"Bearer {tok}"})
                    ms = (time.perf_counter() - t0) * 1000
                    with lock:
                        latencies.append(ms)
                        if r.status_code == 200:
                            st = r.json().get("status", "?")
                            by_status[st] = by_status.get(st, 0) + 1
                            if st == "error":
                                errors.append("pipeline error")
                        else:
                            errors.append(f"HTTP {r.status_code}")
        except Exception as e:
            with lock:
                errors.append(type(e).__name__)

    t0 = time.perf_counter()
    try:
        with ThreadPoolExecutor(max_workers=a.users) as ex:
            list(ex.map(user, range(a.users)))
    finally:
        with httpx.Client(base_url=a.url, timeout=10) as c:
            c.put("/v1/admin/config", headers=admin, json={
                "rate_ip_per_min": cfg["rate_ip_per_min"], "rate_new_sessions_per_min": cfg.get("rate_new_sessions_per_min", 30),
                "rate_session_per_min": cfg["rate_session_per_min"], "max_in_flight": cfg["max_in_flight"]})
    wall = time.perf_counter() - t0

    total = a.users * a.turns
    lat = sorted(latencies) or [0]
    p = lambda q: lat[min(len(lat) - 1, int(len(lat) * q))]
    err_rate = 100 * len(errors) / total
    print(f"{a.users} concurrent users x {a.turns} turns = {total} requests in {wall:.1f}s ({total / wall:.0f} req/s)")
    print(f"latency ms: p50={statistics.median(lat):.0f} p95={p(0.95):.0f} p99={p(0.99):.0f} max={lat[-1]:.0f}")
    print(f"answers by status: {by_status}")
    print(f"errors: {len(errors)} ({err_rate:.2f}%) {sorted(set(errors))}")
    ok = p(0.95) <= 6000 and err_rate < 1
    print("PASS" if ok else "FAIL", "(targets: p95 <= 6000 ms, errors < 1%)")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
