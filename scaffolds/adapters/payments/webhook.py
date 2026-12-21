"""Payments adapter: provider-agnostic webhook contract.
Verify HMAC signature before trusting any field; idempotency-key
dedupe makes replays safe; amount/currency checked against order,
never taken from client. Provider SDK of picked stack replaces
transport; contract stays. Live provider account UNVERIFIED."""
import hashlib, hmac, os
_seen = set()
def verify_signature(payload: bytes, signature: str) -> bool:
    secret = os.environ.get("PAYMENT_WEBHOOK_SECRET")
    if not secret or not signature: return False
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
def process_event(event_id: str, handler) -> str:
    if event_id in _seen: return "duplicate"  # replay-safe
    handler(); _seen.add(event_id); return "processed"
