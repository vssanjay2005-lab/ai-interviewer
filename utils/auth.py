import hashlib
import hmac
import re
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Optional


DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "users.db"
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PBKDF2_ITERATIONS = 260_000


@contextmanager
def _connect(db_path: Path = DEFAULT_DB_PATH) -> Iterator[sqlite3.Connection]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_auth_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create the users table if it does not exist."""
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations_str, salt_hex, expected_hex = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(expected_hex)
    except (ValueError, TypeError):
        return False

    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(derived, expected)


def validate_signup_inputs(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
) -> Optional[str]:
    clean_name = (full_name or "").strip()
    clean_email = normalize_email(email)

    if len(clean_name) < 2:
        return "Please enter your full name (at least 2 characters)."
    if not clean_email or not EMAIL_PATTERN.match(clean_email):
        return "Please enter a valid email address."
    if not password or len(password) < 8:
        return "Password must be at least 8 characters long."
    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        return "Password must include at least one letter and one number."
    if password != confirm_password:
        return "Passwords do not match."
    return None


def create_account(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> tuple[bool, str, Optional[dict]]:
    """Validate inputs and register a new user account."""
    validation_error = validate_signup_inputs(full_name, email, password, confirm_password)
    if validation_error:
        return False, validation_error, None

    init_auth_db(db_path)
    clean_name = full_name.strip()
    clean_email = normalize_email(email)
    pw_hash = hash_password(password)
    created_at = datetime.now(timezone.utc).isoformat()

    try:
        with _connect(db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (full_name, email, password_hash, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (clean_name, clean_email, pw_hash, created_at),
            )
            conn.commit()
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        return (
            False,
            "An account with this email already exists. Please log in instead.",
            None,
        )

    user = {
        "id": user_id,
        "full_name": clean_name,
        "email": clean_email,
        "is_demo": False,
    }
    return True, "Account created successfully! Please log in with your email and password.", user


def authenticate_user(
    email: str,
    password: str,
    db_path: Path = DEFAULT_DB_PATH,
) -> tuple[bool, str, Optional[dict]]:
    """Verify email and password against stored accounts."""
    clean_email = normalize_email(email)
    if not clean_email or not password:
        return False, "Please enter both your email address and password.", None

    init_auth_db(db_path)
    with _connect(db_path) as conn:
        row = conn.execute(
            "SELECT id, full_name, email, password_hash FROM users WHERE email = ?",
            (clean_email,),
        ).fetchone()

    if row is None or not verify_password(password, row["password_hash"]):
        return False, "Invalid email or password. Please check your credentials and try again.", None

    user = {
        "id": row["id"],
        "full_name": row["full_name"],
        "email": row["email"],
        "is_demo": False,
    }
    return True, f"Welcome back, {row['full_name']}!", user


def build_demo_user() -> dict:
    """Return a temporary guest demo profile for one-click HR/reviewer access."""
    return {
        "id": None,
        "full_name": "Guest Reviewer (Demo)",
        "email": "demo@hiremind.ai",
        "is_demo": True,
    }
