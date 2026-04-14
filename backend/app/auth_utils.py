import base64
import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional


PBKDF2_ITERATIONS = 120_000


def normalize_role(role: Optional[str]) -> str:
    normalized = (role or "").strip().lower()
    return normalized if normalized in {"admin", "viewer"} else "viewer"


def hash_password(password: str, *, salt: Optional[str] = None) -> str:
    actual_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        (password or "").encode("utf-8"),
        actual_salt.encode("utf-8"),
        PBKDF2_ITERATIONS,
    )
    return "pbkdf2_sha256${}${}${}".format(
        PBKDF2_ITERATIONS,
        actual_salt,
        base64.urlsafe_b64encode(digest).decode("utf-8"),
    )


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iteration_text, salt, digest = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iteration_text)
    except ValueError:
        return False

    candidate = hashlib.pbkdf2_hmac(
        "sha256",
        (password or "").encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    )
    candidate_digest = base64.urlsafe_b64encode(candidate).decode("utf-8")
    return hmac.compare_digest(candidate_digest, digest)


def build_permissions(role: str) -> list[str]:
    normalized = normalize_role(role)
    if normalized == "admin":
        return ["read", "edit", "delete", "run"]
    return ["read"]


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")


def _b64url_decode(raw: str) -> bytes:
    padding = "=" * (-len(raw) % 4)
    return base64.urlsafe_b64decode(raw + padding)


def create_auth_token(username: str, role: str, *, secret: Optional[str] = None, ttl_hours: int = 24) -> str:
    auth_secret = secret or os.getenv("APP_AUTH_SECRET", "evecert-dev-secret-change-me")
    expires_at = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)
    payload = {
        "sub": username,
        "role": normalize_role(role),
        "exp": int(expires_at.timestamp()),
    }
    payload_part = _b64url_encode(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    signature = hmac.new(auth_secret.encode("utf-8"), payload_part.encode("utf-8"), hashlib.sha256).digest()
    return f"{payload_part}.{_b64url_encode(signature)}"


def parse_auth_token(token: str, *, secret: Optional[str] = None) -> Optional[dict]:
    if not token or "." not in token:
        return None

    auth_secret = secret or os.getenv("APP_AUTH_SECRET", "evecert-dev-secret-change-me")

    try:
        payload_part, signature_part = token.split(".", 1)
        expected_signature = hmac.new(
            auth_secret.encode("utf-8"),
            payload_part.encode("utf-8"),
            hashlib.sha256,
        ).digest()
        if not hmac.compare_digest(_b64url_encode(expected_signature), signature_part):
            return None

        payload = json.loads(_b64url_decode(payload_part).decode("utf-8"))
        expires_at = int(payload.get("exp", 0))
        if expires_at <= int(datetime.now(timezone.utc).timestamp()):
            return None

        username = (payload.get("sub") or "").strip()
        role = normalize_role(payload.get("role"))
        if not username:
            return None

        return {"username": username, "role": role, "exp": expires_at}
    except Exception:
        return None
