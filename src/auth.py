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
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping


ROLES = {"analyst", "annotator", "research_admin"}
PERMISSIONS = {
    "view_reports": {"analyst", "annotator", "research_admin"},
    "export_reports": {"analyst", "annotator", "research_admin"},
    "collect_reviews": {"research_admin"},
    "edit_annotations": {"annotator", "research_admin"},
    "admin_tools": {"research_admin", "annotator"},
    "manage_models": {"research_admin"},
    "manage_collection_files": {"research_admin"},
}
PBKDF2_ITERATIONS = 240_000
_TRUE_VALUES = {"1", "true", "yes", "on"}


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
        raise ValueError("Cấu hình tài khoản phải có username, role hợp lệ và password_hash.")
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
    try:
        configured = bool(load_users())
    except (OSError, ValueError, json.JSONDecodeError):
        configured = True
    explicit = os.getenv("CVA_AUTH_ENABLED", "").strip().lower()
    if explicit:
        return explicit in _TRUE_VALUES
    return configured


def authenticate(username: str, password: str, users: Mapping[str, User] | None = None) -> User | None:
    users = load_users() if users is None else users
    user = users.get(str(username).strip())
    if user is None or not verify_password(password, user.password_hash):
        return None
    return user


def has_permission(role: str, permission: str) -> bool:
    return role in PERMISSIONS.get(permission, set())


def password_hash_for_cli(password: str) -> str:
    """Small explicit alias used by the local account bootstrap script."""
    return hash_password(password)
