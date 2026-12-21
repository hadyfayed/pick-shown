#!/usr/bin/env python3
"""Backend adapter (fuller runnable reference): stdlib HTTP + SQLite.
Contracts any picked stack must meet: /healthz, JSON errors with
request-id, CRUD with validation + pagination, auth register/login/
logout/me (PBKDF2 + HMAC session, secret from env), checkout stub
(order created server-side, amount never from client), webhook
verify + idempotency. Picked framework replaces transport/storage;
contracts stay. Provider/host UNVERIFIED until human provides them.
Run: SESSION_SECRET=... PAYMENT_WEBHOOK_SECRET=... python3 app.py
"""
import base64, hashlib, hmac, json, os, secrets, sqlite3, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

DB = os.environ.get("DATABASE_PATH", ":memory:")
_db = sqlite3.connect(DB, check_same_thread=False)
_db.row_factory = sqlite3.Row
_db.executescript("""
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE, pw TEXT);
CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY, owner INTEGER, title TEXT, done INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER, amount INTEGER, currency TEXT, status TEXT DEFAULT 'pending');
CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, kind TEXT, payload TEXT, status TEXT DEFAULT 'queued', attempts INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, user_id INTEGER, action TEXT, at INTEGER);
CREATE TABLE IF NOT EXISTS resets(token_hash TEXT PRIMARY KEY, user_id INTEGER, exp INTEGER);
CREATE TABLE IF NOT EXISTS schema_version(v INTEGER);
INSERT INTO schema_version SELECT 2 WHERE NOT EXISTS (SELECT 1 FROM schema_version);
""")
# migration v2: role column (RBAC) idempotent
if "role" not in [r[1] for r in _db.execute("PRAGMA table_info(users)")]:
    _db.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'member'"); _db.commit()
_hits={}
def rate_limit(key, limit=60, window=60):
    now=int(time.time()); _hits[key]=[t for t in _hits.get(key,[]) if now-t<window]
    if len(_hits[key])>=limit: return False
    _hits[key].append(now); return True
def audit(uid,action):
    _db.execute("INSERT INTO audit(user_id,action,at) VALUES(?,?,?)",(uid,action,int(time.time()))); _db.commit()
def enqueue(kind,payload):
    cur=_db.execute("INSERT INTO jobs(kind,payload) VALUES(?,?)",(kind,json.dumps(payload))); _db.commit(); return cur.lastrowid
def process_jobs(handler):
    done=0
    for r in _db.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY id").fetchall():
        try: handler(r["kind"],json.loads(r["payload"])); st="done"
        except Exception: st="failed"
        _db.execute("UPDATE jobs SET status=?,attempts=attempts+1 WHERE id=?",(st,r["id"])); done+=1
    _db.commit(); return done
def issue_reset(uid,ttl=900):
    tok=secrets.token_urlsafe(32)
    _db.execute("INSERT INTO resets VALUES(?,?,?)",(hashlib.sha256(tok.encode()).hexdigest(),uid,int(time.time())+ttl)); _db.commit(); return tok
def consume_reset(tok):
    h=hashlib.sha256(tok.encode()).hexdigest()
    r=_db.execute("SELECT user_id,exp FROM resets WHERE token_hash=?",(h,)).fetchone()
    if not r or r["exp"]<time.time(): return None
    _db.execute("DELETE FROM resets WHERE token_hash=?",(h,)); _db.commit(); return r["user_id"]


def hash_password(pw):
    salt = secrets.token_bytes(16)
    return base64.b64encode(salt + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 600_000)).decode()
def verify_password(pw, stored):
    raw = base64.b64decode(stored)
    return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256", pw.encode(), raw[:16], 600_000), raw[16:])
def _secret(name):
    s = os.environ.get(name)
    if not s: raise RuntimeError(f"{name} env required (never in code/repo)")
    return s.encode()
def issue_session(uid, ttl=3600):
    p = f"{uid}.{int(time.time())+ttl}"
    return f"{p}.{hmac.new(_secret('SESSION_SECRET'), p.encode(), hashlib.sha256).hexdigest()}"
def verify_session(token):
    try:
        uid, exp, sig = token.rsplit(".", 2)
        good = hmac.new(_secret("SESSION_SECRET"), f"{uid}.{exp}".encode(), hashlib.sha256).hexdigest()
        if hmac.compare_digest(sig, good) and int(exp) > time.time(): return int(uid)
    except (ValueError, RuntimeError): return None
    return None
# Server-side catalogue: price authority, never client-supplied amount.
CATALOGUE = {"basic": (4900, "SAR")}  # minor units; placeholder price, human sets real

class H(BaseHTTPRequestHandler):
    def _send(self, code, obj, cookie=None):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("X-Request-Id", secrets.token_hex(8))
        if cookie: self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)
    def _err(self, code, c, m): self._send(code, {"error": {"code": c, "message": m}})
    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        try: return json.loads(self.rfile.read(n) or b"{}")
        except json.JSONDecodeError: return None
    def _user(self):
        for part in (self.headers.get("Cookie") or "").split(";"):
            if part.strip().startswith("session="):
                return verify_session(part.strip()[8:])
        return None
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == "/healthz": return self._send(200, {"ok": True})
        if u.path == "/api/me":
            uid = self._user()
            if not uid: return self._err(401, "unauthorized", "Sign in required")
            r = _db.execute("SELECT id,email,role FROM users WHERE id=?", (uid,)).fetchone()
            return self._send(200, dict(r)) if r else self._err(401, "unauthorized", "Sign in required")
        if u.path == "/api/items":
            uid = self._user()
            if not uid: return self._err(401, "unauthorized", "Sign in required")
            page = max(1, int(q.get("page", ["1"])[0])); per = min(100, max(1, int(q.get("per", ["20"])[0])))
            rows = _db.execute("SELECT * FROM items WHERE owner=? ORDER BY id LIMIT ? OFFSET ?",
                               (uid, per, (page-1)*per)).fetchall()
            return self._send(200, {"items": [dict(r) for r in rows], "page": page, "per": per})
        return self._err(404, "not_found", "Not found")
    def do_POST(self):
        u = urlparse(self.path); b = self._body()
        if b is None: return self._err(400, "bad_json", "Invalid JSON")
        if u.path in ("/api/auth/register", "/api/auth/login"):
            if not rate_limit("auth:"+str(self.client_address[0]), limit=30):
                return self._err(429, "rate_limited", "Too many attempts")
            email, pw = str(b.get("email", "")).strip().lower(), str(b.get("password", ""))
            if "@" not in email or len(pw) < 8:
                return self._err(422, "validation", "Email and 8+ char password required")
            if u.path.endswith("register"):
                try:
                    cur = _db.execute("INSERT INTO users(email,pw) VALUES(?,?)", (email, hash_password(pw)))
                    _db.commit(); uid = cur.lastrowid
                except sqlite3.IntegrityError:
                    return self._err(409, "exists", "Account exists")
            else:
                r = _db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
                if not r or not verify_password(pw, r["pw"]):
                    return self._err(401, "bad_credentials", "Invalid email or password")
                uid = r["id"]
            cookie = f"session={issue_session(uid)}; HttpOnly; Path=/; SameSite=Lax; Max-Age=3600"
            return self._send(200, {"id": uid, "email": email}, cookie)
        if u.path == "/api/auth/logout":
            return self._send(200, {"ok": True}, "session=; HttpOnly; Path=/; Max-Age=0")
        uid = self._user()
        if not uid: return self._err(401, "unauthorized", "Sign in required")
        if u.path == "/api/items":
            title = str(b.get("title", "")).strip()
            if not title: return self._err(422, "validation", "title required")
            cur = _db.execute("INSERT INTO items(owner,title) VALUES(?,?)", (uid, title)); _db.commit(); audit(uid,"item.create")
            return self._send(201, {"id": cur.lastrowid, "title": title, "done": 0})
        if u.path == "/api/checkout":
            plan = str(b.get("plan", ""))
            if plan not in CATALOGUE: return self._err(422, "validation", "unknown plan")
            amount, currency = CATALOGUE[plan]
            cur = _db.execute("INSERT INTO orders(user_id,amount,currency) VALUES(?,?,?)",
                              (uid, amount, currency)); _db.commit()
            # Stub: real provider session created here with provider SDK;
            # return its hosted URL. No card data ever touches this server.
            return self._send(201, {"order_id": cur.lastrowid, "amount": amount,
                                    "currency": currency, "checkout_url": None,
                                    "status": "pending_provider"})
        return self._err(404, "not_found", "Not found")
    def do_PATCH(self): return self._item_mutate()
    def do_DELETE(self): return self._item_mutate()
    def _item_mutate(self):
        u = urlparse(self.path); uid = self._user()
        if not uid: return self._err(401, "unauthorized", "Sign in required")
        if not u.path.startswith("/api/items/"): return self._err(404, "not_found", "Not found")
        iid = u.path.rsplit("/", 1)[1]
        if self.command == "DELETE":
            cur = _db.execute("DELETE FROM items WHERE id=? AND owner=?", (iid, uid)); _db.commit()
            return self._send(200, {"deleted": cur.rowcount}) if cur.rowcount else self._err(404, "not_found", "Not found")
        b = self._body() or {}
        cur = _db.execute("UPDATE items SET done=? WHERE id=? AND owner=?",
                          (1 if b.get("done") else 0, iid, uid)); _db.commit()
        return self._send(200, {"id": int(iid), "done": bool(b.get("done"))}) if cur.rowcount else self._err(404, "not_found", "Not found")
    def log_message(self, *a): pass

def process_webhook(payload: bytes, signature: str) -> str:
    """Verify HMAC before trusting any field; dedupe by event id."""
    try: secret = _secret("PAYMENT_WEBHOOK_SECRET")
    except RuntimeError: return "unconfigured"
    expected = hmac.new(secret, payload, hashlib.sha256).hexdigest()
    if not signature or not hmac.compare_digest(expected, signature): return "bad_signature"
    ev = json.loads(payload)
    try:
        _db.execute("INSERT INTO events(id) VALUES(?)", (str(ev["id"]),))
    except sqlite3.IntegrityError:
        return "duplicate"
    if ev.get("type") == "payment.succeeded":
        _db.execute("UPDATE orders SET status='paid' WHERE id=?", (ev.get("order_id"),))
    _db.commit(); return "processed"

if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), H).serve_forever()
