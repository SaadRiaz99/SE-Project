"""Password hashing, credential checks and brute-force lockout.

Passwords are stored as salted PBKDF2-HMAC-SHA256 digests.  The format is
``pbkdf2_sha256$<iterations>$<salt-hex>$<digest-hex>`` and contains no secret
that can be replayed.  Verification uses :func:`hmac.compare_digest` so it does
not leak timing information.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from ..data_access import CsvStore, Database
from ..models.user import User

PBKDF2_ITERATIONS = 600_000
LOCKOUT_THRESHOLD = 5
LOCKOUT_MINUTES = 15
INVALID_CREDENTIALS = "Invalid username or password."

_state_lock = threading.Lock()


def hash_password(password: str) -> str:
    """Hash a plaintext password for storage in ``users.csv``."""
    if not password:
        raise ValueError("Password cannot be empty.")
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), PBKDF2_ITERATIONS
    )
    return (
        f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt}${digest.hex()}"
    )


def verify_password(password: str, stored: str) -> bool:
    """Return True when ``password`` matches the stored hash."""
    if not password or not stored:
        return False
    try:
        algorithm, iterations, salt, expected = stored.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            int(iterations),
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), expected)


# ---------------------------------------------------------------------------
# Credential lookup
# ---------------------------------------------------------------------------
def find_user(data_dir, username: str) -> dict | None:
    """Find a user by username (case-insensitive) across the whole platform."""
    wanted = (username or "").strip().casefold()
    if not wanted:
        return None
    for row in Database(data_dir).users.all():
        if str(row.get("username", "")).strip().casefold() == wanted:
            return row
    return None


def ensure_password_hashes(data_dir, default_password: str) -> None:
    """Give every legacy/sample account a usable password.

    Sample data (and databases created before the web edition) have no
    password hash.  On startup those accounts receive the documented demo
    password so the application is immediately usable.  The function only
    fills *blank* hashes and never overwrites a real one.
    """
    database = Database(data_dir)
    rows = database.users.all()
    if not rows:
        return
    replacement = hash_password(default_password)
    changed = False
    for row in rows:
        if not (row.get("password_hash") or "").strip():
            row["password_hash"] = replacement
            changed = True
    if changed:
        database.users.save(rows)


def create_user_row(
    data_dir,
    *,
    name: str,
    username: str,
    password: str,
    role: str = "Admin",
    region: str = "",
    organization_id: int = 1,
) -> dict:
    """Create a user directly, used only for first-run bootstrapping."""
    store = CsvStore(Path(data_dir) / "users.csv", User.FIELDS)
    rows = store.all()
    row = {
        "id": store.next_id(),
        "name": name,
        "username": username,
        "password_hash": hash_password(password),
        "role": role,
        "region": region,
        "status": "Active",
        "organization_id": organization_id,
    }
    rows.append(row)
    store.save(rows)
    return row


# ---------------------------------------------------------------------------
# Failed-attempt state (kept beside the CSV tables, never inside a cookie)
# ---------------------------------------------------------------------------
def _state_path(data_dir) -> Path:
    return Path(data_dir) / "auth_state.json"


def _read_state(data_dir) -> dict:
    path = _state_path(data_dir)
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def _write_state(data_dir, state: dict) -> None:
    path = _state_path(data_dir)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2), encoding="utf-8")
    temporary.replace(path)


def _lock_remaining(state: dict, username: str) -> int:
    entry = state.get(username.casefold()) or {}
    locked_until = entry.get("locked_until")
    if not locked_until:
        return 0
    try:
        when = datetime.fromisoformat(locked_until)
    except ValueError:
        return 0
    seconds = int((when - datetime.now(timezone.utc)).total_seconds())
    return max(seconds, 0)


def _record_failure(data_dir, username: str) -> None:
    key = username.casefold()
    with _state_lock:
        state = _read_state(data_dir)
        entry = state.setdefault(key, {"failures": 0, "locked_until": None})
        entry["failures"] = int(entry.get("failures") or 0) + 1
        if entry["failures"] >= LOCKOUT_THRESHOLD:
            until = datetime.now(timezone.utc) + timedelta(minutes=LOCKOUT_MINUTES)
            entry["locked_until"] = until.isoformat()
            entry["failures"] = 0
        _write_state(data_dir, state)


def _clear_failures(data_dir, username: str) -> None:
    key = username.casefold()
    with _state_lock:
        state = _read_state(data_dir)
        if key in state:
            state[key] = {"failures": 0, "locked_until": None}
            _write_state(data_dir, state)


def authenticate(data_dir, username: str, password: str) -> tuple[dict | None, str]:
    """Validate credentials and return ``(user_row, error_message)``.

    Failure messages deliberately do not reveal whether the username or the
    password was wrong.
    """
    row = find_user(data_dir, username)
    if row is None:
        return None, INVALID_CREDENTIALS

    state = _read_state(data_dir)
    remaining = _lock_remaining(state, username)
    if remaining:
        minutes = max(1, (remaining + 59) // 60)
        return None, (
            f"Account temporarily locked after too many failed attempts. "
            f"Try again in {minutes} minute(s)."
        )

    if str(row.get("status", "")).strip() != "Active":
        return None, "Account is inactive. Contact an administrator."

    if not verify_password(password, str(row.get("password_hash", ""))):
        _record_failure(data_dir, username)
        return None, INVALID_CREDENTIALS

    _clear_failures(data_dir, username)
    return row, ""
