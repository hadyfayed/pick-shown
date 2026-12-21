"""Auth adapter: library KDF (PBKDF2-HMAC-SHA256) + HMAC session.
Never handroll primitives; picked stack uses its auth library with
the same contract: salted KDF, constant-time compare, expiring
signed session, secret from env only."""
import base64, hashlib, hmac, os, secrets, time
def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 600_000)
    return base64.b64encode(salt + dk).decode()
def verify_password(pw: str, stored: str) -> bool:
    raw = base64.b64decode(stored); salt, dk = raw[:16], raw[16:]
    return hmac.compare_digest(hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 600_000), dk)
def _secret() -> bytes:
    s = os.environ.get("SESSION_SECRET")
    if not s: raise RuntimeError("SESSION_SECRET env required (never in code/repo)")
    return s.encode()
def issue_session(user_id: str, ttl=3600) -> str:
    payload = f"{user_id}.{int(time.time()) + ttl}"
    sig = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"
def verify_session(token: str):
    try:
        user_id, exp, sig = token.rsplit(".", 2)
        good = hmac.new(_secret(), f"{user_id}.{exp}".encode(), hashlib.sha256).hexdigest()
        if hmac.compare_digest(sig, good) and int(exp) > time.time(): return user_id
    except (ValueError, RuntimeError): return None
    return None
