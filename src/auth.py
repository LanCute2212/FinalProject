"""Application authentication and role-based authorization.

Users are configured outside the source tree through ``CVA_USERS_JSON`` or
``CVA_USERS_FILE``. Passwords are stored as PBKDF2 hashes. The module has no
Streamlit dependency so password verification and permission tests stay
deterministic and can run without a database connection.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


# The two actors of the project report: an admin can do everything a user can,
# plus the administration tools.
ROLES = {"user", "admin"}
PERMISSIONS = {
    "view_reports": {"user", "admin"},
    "export_reports": {"user", "admin"},
    "collect_reviews": {"user", "admin"},
    # Follow-up states and notes are shared by everyone reading the same reviews.
    "edit_followups": {"user", "admin"},
    "admin_tools": {"admin"},
    "edit_annotations": {"admin"},
    "manage_models": {"admin"},
    "manage_collection_files": {"admin"},
}
PBKDF2_ITERATIONS = 240_000
_FALSE_VALUES = {"0", "false", "no", "off"}
# Same cost as a real hash and no password matches it, so an unknown username
# takes as long to refuse as a wrong password.
_UNKNOWN_USER_HASH = f"pbkdf2_sha256${PBKDF2_ITERATIONS}${'A' * 22}${'A' * 43}"
MAX_LOGIN_ATTEMPTS = 5
LOGIN_LOCK_SECONDS = 300
LOGIN_IDLE_SECONDS = 8 * 3600


@dataclass(frozen=True)
class User:
    username: str
    role: str
    password_hash: str


def hash_password(password: str, *, salt: bytes | None = None, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Return a portable PBKDF2-SHA256 password hash."""
    if not isinstance(password, str) or not password:
        raise ValueError("Mật khẩu phải là chuỗi không rỗng.")
    if len(password) < 8:
        raise ValueError("Mật khẩu phải có ít nhất 8 ký tự.")
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return "pbkdf2_sha256${}${}${}".format(
        iterations,
        base64.urlsafe_b64encode(salt).decode("ascii").rstrip("="),
        base64.urlsafe_b64encode(digest).decode("ascii").rstrip("="),
    )


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, iteration_text, salt_text, digest_text = encoded.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iteration_text)
        salt = base64.urlsafe_b64decode(salt_text + "=" * (-len(salt_text) % 4))
        expected = base64.urlsafe_b64decode(digest_text + "=" * (-len(digest_text) % 4))
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(actual, expected)
    except (AttributeError, TypeError, ValueError):
        return False


def _user_from_mapping(item: Mapping[str, Any]) -> User:
    username = str(item.get("username", "")).strip()
    role = str(item.get("role", "")).strip().lower()
    password_hash = str(item.get("password_hash", "")).strip()
    if not username or role not in ROLES or not password_hash:
        raise ValueError("Cấu hình tài khoản phải có username, role là user hoặc admin, và password_hash.")
    return User(username=username, role=role, password_hash=password_hash)


def _load_config() -> Any:
    raw = os.getenv("CVA_USERS_JSON", "").strip()
    if raw:
        return json.loads(raw)
    path = os.getenv("CVA_USERS_FILE", "").strip()
    if path:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    return []


def load_users() -> dict[str, User]:
    """Load and validate the configured user registry."""
    config = _load_config()
    if isinstance(config, Mapping):
        config = config.get("users", [])
    if not isinstance(config, list):
        raise ValueError("CVA_USERS_JSON phải là danh sách tài khoản hoặc object có trường users.")
    users: dict[str, User] = {}
    for item in config:
        if not isinstance(item, Mapping):
            raise ValueError("Mỗi tài khoản phải là một object JSON.")
        user = _user_from_mapping(item)
        if user.username in users:
            raise ValueError(f"Tài khoản bị trùng: {user.username}")
        users[user.username] = user
    return users


def authentication_enabled() -> bool:
    """Login is off only when nothing is configured or it is switched off by name.

    A mistyped ``CVA_AUTH_ENABLED`` must not open the application, so any value
    other than an explicit "off" keeps the login page.
    """
    try:
        configured = bool(load_users())
    except (OSError, ValueError, json.JSONDecodeError):
        configured = True
    explicit = os.getenv("CVA_AUTH_ENABLED", "").strip().lower()
    if explicit:
        return explicit not in _FALSE_VALUES
    return configured


def authenticate(username: str, password: str, users: Mapping[str, User] | None = None) -> User | None:
    users = load_users() if users is None else users
    user = users.get(str(username).strip())
    matches = verify_password(password, user.password_hash if user else _UNKNOWN_USER_HASH)
    return user if user is not None and matches else None


class LoginGuard:
    """Pause sign-in for a username after repeated wrong passwords.

    Unknown usernames are counted too, so the pause does not reveal which
    accounts exist. An attempt is counted before the password is checked;
    otherwise parallel sessions could all pass before any of them is counted.
    """

    def __init__(self, *, attempts: int = MAX_LOGIN_ATTEMPTS, lock_seconds: float = LOGIN_LOCK_SECONDS,
                 clock=time.monotonic, max_names: int = 10_000):
        self._attempts, self._lock_seconds = attempts, lock_seconds
        self._clock, self._max_names = clock, max_names
        self._seen: OrderedDict[str, tuple[int, float]] = OrderedDict()
        self._lock = threading.Lock()

    @staticmethod
    def _name(username: str) -> str:
        return str(username).strip().casefold()[:200]

    def start(self, username: str) -> float:
        """Count one attempt; return the seconds left when sign-in is paused."""
        name = self._name(username)
        with self._lock:
            now = self._clock()
            count, last = self._seen.pop(name, (0, now))
            waited = now - last
            if waited >= self._lock_seconds:
                count = 0
            if count >= self._attempts:
                self._seen[name] = (count, last)
                return self._lock_seconds - waited
            self._seen[name] = (count + 1, now)
            while len(self._seen) > self._max_names:
                self._seen.popitem(last=False)
            return 0.0

    def succeeded(self, username: str) -> None:
        with self._lock:
            self._seen.pop(self._name(username), None)


login_guard = LoginGuard()


class LoginSessions:
    """Remember signed-in browsers on the server, so reloading the page keeps them.

    The browser holds only a random code; this table says whose code it is. Each
    sign-in gets its own code, so several people, or one person on two devices,
    can work at the same time without signing each other out. Signing out, a
    changed password or a removed account makes the code useless at once.
    """

    def __init__(self, *, idle_seconds: float = LOGIN_IDLE_SECONDS, clock=time.monotonic, max_sessions: int = 10_000):
        self._idle_seconds, self._clock, self._max_sessions = idle_seconds, clock, max_sessions
        self._open: OrderedDict[str, tuple[str, str, float]] = OrderedDict()
        self._lock = threading.Lock()

    def start(self, user: User) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._open[token] = (user.username, user.password_hash, self._clock())
            while len(self._open) > self._max_sessions:
                self._open.popitem(last=False)
        return token

    def user(self, token: Any, users: Mapping[str, User]) -> User | None:
        """Return the account as configured now, or None when the code is not valid."""
        with self._lock:
            found = self._open.pop(token, None) if isinstance(token, str) else None
            if found is None:
                return None
            username, password_hash, last_used = found
            user = users.get(username)
            now = self._clock()
            if user is None or user.password_hash != password_hash or now - last_used >= self._idle_seconds:
                return None
            self._open[token] = (username, password_hash, now)
            return user

    def end(self, token: Any) -> None:
        with self._lock:
            self._open.pop(token, None)


login_sessions = LoginSessions()


def has_permission(role: str, permission: str) -> bool:
    return role in PERMISSIONS.get(permission, set())


def password_hash_for_cli(password: str) -> str:
    """Small explicit alias used by the local account bootstrap script."""
    return hash_password(password)
