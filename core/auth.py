import re
import sqlite3

from core.security import hash_password, verify_password
from database.db import connection


def authenticate(email, password):
    if not email or not password:
        return None
    with connection() as conn:
        user = conn.execute(
            "SELECT id, name, email, password_hash, role FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()
    if user and verify_password(password, user["password_hash"]):
        return {key: user[key] for key in ("id", "name", "email", "role")}
    return None


def register_user(name, email, password):
    name, email = (name or "").strip(), (email or "").strip().lower()
    if len(name) < 2 or len(name) > 80:
        return False, "Name must be between 2 and 80 characters."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "Enter a valid email address."
    if len(password or "") < 8:
        return False, "Use a password with at least 8 characters."
    try:
        with connection() as conn:
            conn.execute(
                "INSERT INTO users(name, email, password_hash, role) VALUES (?, ?, ?, 'student')",
                (name, email, hash_password(password)),
            )
        return True, "Your student account is ready."
    except sqlite3.IntegrityError as exc:
        if "UNIQUE constraint failed" in str(exc):
            return False, "An account with that email already exists."
        raise
