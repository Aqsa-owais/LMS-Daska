"""
Authentication helpers: account creation, password hashing, and login.

Passwords are hashed with PBKDF2-HMAC-SHA256 and a per-user random salt.
We never store plaintext passwords.
"""

import hashlib
import os

from lib import storage

ROLES = ["teacher", "student", "parent"]

_ITERATIONS = 200_000


def _hash_password(password: str, salt: bytes) -> str:
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _ITERATIONS)
    return dk.hex()


def create_user(username: str, password: str, role: str, full_name: str) -> tuple[bool, str]:
    """Create a new user. Returns (success, message)."""
    username = username.strip().lower()
    full_name = full_name.strip()

    if not username or not password or not full_name:
        return False, "All fields are required."
    if role not in ROLES:
        return False, "Invalid role."
    if len(password) < 4:
        return False, "Password must be at least 4 characters."
    if storage.find_one("users", username=username):
        return False, "That username is already taken."

    salt = os.urandom(16)
    storage.insert(
        "users",
        {
            "username": username,
            "full_name": full_name,
            "role": role,
            "salt": salt.hex(),
            "password_hash": _hash_password(password, salt),
        },
    )
    return True, "Account created. You can now sign in."


def authenticate(username: str, password: str):
    """Return the user record on success, else None."""
    username = username.strip().lower()
    user = storage.find_one("users", username=username)
    if not user:
        return None
    salt = bytes.fromhex(user["salt"])
    if _hash_password(password, salt) == user["password_hash"]:
        return user
    return None


def user_exists(username: str) -> bool:
    """True if an account with this username exists (case-insensitive)."""
    return storage.find_one("users", username=username.strip().lower()) is not None


def public_user(user: dict) -> dict:
    """Strip sensitive fields before putting a user in session state."""
    return {
        "id": user["id"],
        "username": user["username"],
        "full_name": user["full_name"],
        "role": user["role"],
    }
