#!/usr/bin/env python3
"""Functional smoke: CRUD + auth flows + checkout stub + webhook.
Run: python3 scaffolds/adapters/test_adapters.py"""
import json, os, sys, threading, urllib.request, urllib.error, hmac, hashlib
os.environ.setdefault("SESSION_SECRET", "test-only-secret")
os.environ.setdefault("PAYMENT_WEBHOOK_SECRET", "test-only-webhook")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))
import app as backend
from http.server import ThreadingHTTPServer
srv = ThreadingHTTPServer(("127.0.0.1", 0), backend.H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
def call(method, path, body=None, cookie=None):
    req = urllib.request.Request(base+path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **({"Cookie": cookie} if cookie else {})})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read()), r.headers.get("Set-Cookie", "")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read()), ""
assert call("GET", "/healthz")[1]["ok"]
assert call("GET", "/api/items")[0] == 401
s, b, cookie = call("POST", "/api/auth/register", {"email": "a@b.co", "password": "longenough"})
assert s == 200 and "session=" in cookie, (s, b)
cookie = cookie.split(";")[0]
assert call("POST", "/api/auth/login", {"email": "a@b.co", "password": "wrongwrong"})[0] == 401
assert call("GET", "/api/me", cookie=cookie)[1]["email"] == "a@b.co"
s, item, _ = call("POST", "/api/items", {"title": "first"}, cookie); assert s == 201
assert call("GET", "/api/items", cookie=cookie)[1]["items"][0]["title"] == "first"
assert call("PATCH", f"/api/items/{item['id']}", {"done": True}, cookie)[1]["done"] is True
s, order, _ = call("POST", "/api/checkout", {"plan": "basic", "amount": 1}, cookie)
assert s == 201 and order["amount"] == 4900, order  # client amount ignored
payload = json.dumps({"id": "evt_1", "type": "payment.succeeded", "order_id": order["order_id"]}).encode()
sig = hmac.new(b"test-only-webhook", payload, hashlib.sha256).hexdigest()
assert backend.process_webhook(payload, "bad") == "bad_signature"
assert backend.process_webhook(payload, sig) == "processed"
assert backend.process_webhook(payload, sig) == "duplicate"
assert call("DELETE", f"/api/items/{item['id']}", cookie=cookie)[1]["deleted"] == 1
assert call("POST", "/api/auth/logout", {}, cookie)[0] == 200
# depth: RBAC role, rate limit, reset token single-use, jobs, audit
me=call("GET","/api/me",cookie=cookie)[1]; assert me["role"]=="member",me
tok=backend.issue_reset(me["id"]); assert backend.consume_reset(tok)==me["id"]; assert backend.consume_reset(tok) is None
jid=backend.enqueue("email",{"to":"a@b.co"}); seen=[]
assert backend.process_jobs(lambda k,p: seen.append((k,p)))>=1 and seen[0][0]=="email"
assert backend._db.execute("SELECT COUNT(*) c FROM audit").fetchone()["c"]>=1
assert all(backend.rate_limit("t",limit=3) for _ in range(3)) and not backend.rate_limit("t",limit=3)
print("adapter smoke PASS: health/auth/CRUD/checkout/webhook/rbac/reset/jobs/audit/ratelimit")
