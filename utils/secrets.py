import os
from collections.abc import Mapping
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


SECRET_ALIASES: dict[str, tuple[str, ...]] = {
    "GROQ_API_KEY": (
        "GROQ_API_KEY",
        "GROQ_KEY",
        "GROQ_API",
    ),
    "BEYOND_PRESENCE_API_KEY": (
        "BEYOND_PRESENCE_API_KEY",
        "BEY_API_KEY",
        "BEYONDPRESENCE_API_KEY",
        "BEYOND_PRESENCE_KEY",
        "BEYOND_API_KEY",
    ),
    "BEYOND_PRESENCE_API_URL": (
        "BEYOND_PRESENCE_API_URL",
        "BEY_API_URL",
        "BEYONDPRESENCE_API_URL",
    ),
}

PLACEHOLDER_VALUES = {
    "your_groq_api_key",
    "your-groq-api-key",
    "your_beyond_presence_api_key",
    "your-beyond-presence-api-key",
    "your-api-key",
    "your_api_key",
}


def clean_secret_value(value: object) -> Optional[str]:
    """Normalize a secret value by stripping whitespace and accidental outer quotes."""
    if value is None or not isinstance(value, str):
        return None
    cleaned = value.strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ("'", '"'):
        cleaned = cleaned[1:-1].strip()
    if not cleaned:
        return None
    lowered = cleaned.lower()
    if lowered in PLACEHOLDER_VALUES or (
        lowered.startswith("<") and lowered.endswith(">")
    ):
        return None
    return cleaned


def _lookup_mapping_recursive(
    mapping: Mapping,
    normalized_targets: set[str],
) -> Optional[str]:
    """Search a mapping (e.g., st.secrets) at top level first, then nested sections."""
    nested_sections = []
    try:
        items = list(mapping.items())
    except Exception:
        return None

    for key, val in items:
        if isinstance(val, Mapping):
            nested_sections.append(val)
            continue
        if isinstance(key, str) and key.strip().upper() in normalized_targets:
            cleaned = clean_secret_value(val)
            if cleaned:
                return cleaned

    for section in nested_sections:
        found = _lookup_mapping_recursive(section, normalized_targets)
        if found:
            return found

    return None


def _get_session_override(name: str) -> Optional[str]:
    try:
        import streamlit as st

        overrides = st.session_state.get("api_key_overrides", {})
        if isinstance(overrides, Mapping):
            return clean_secret_value(overrides.get(name))
    except Exception:
        return None
    return None


def _get_from_streamlit_secrets(aliases: tuple[str, ...]) -> Optional[str]:
    try:
        import streamlit as st

        secrets = st.secrets
        # Try direct top-level lookup first for speed.
        for alias in aliases:
            try:
                if alias in secrets:
                    cleaned = clean_secret_value(secrets[alias])
                    if cleaned:
                        return cleaned
            except Exception:
                continue

        # Fall back to case-insensitive + nested TOML section lookup.
        normalized = {alias.upper() for alias in aliases}
        return _lookup_mapping_recursive(secrets, normalized)
    except Exception:
        return None


def _get_from_env(aliases: tuple[str, ...]) -> Optional[str]:
    for alias in aliases:
        cleaned = clean_secret_value(os.getenv(alias))
        if cleaned:
            return cleaned

    normalized = {alias.upper() for alias in aliases}
    for key, value in os.environ.items():
        if key.strip().upper() in normalized:
            cleaned = clean_secret_value(value)
            if cleaned:
                return cleaned
    return None


def get_secret(name: str, explicit: Optional[str] = None) -> Optional[str]:
    """Resolve a secret from explicit arg, session override, env/.env, or st.secrets."""
    cleaned_explicit = clean_secret_value(explicit)
    if cleaned_explicit:
        return cleaned_explicit

    session_val = _get_session_override(name)
    if session_val:
        return session_val

    aliases = SECRET_ALIASES.get(name, (name,))

    env_val = _get_from_env(aliases)
    if env_val:
        return env_val

    secret_val = _get_from_streamlit_secrets(aliases)
    if secret_val:
        os.environ[name] = secret_val
        return secret_val

    return None


def get_secret_source(name: str) -> str:
    """Return where a secret is loaded from (never returns the secret value)."""
    if _get_session_override(name):
        return "session"

    aliases = SECRET_ALIASES.get(name, (name,))
    if _get_from_env(aliases):
        return "environment / Streamlit secrets"
    if _get_from_streamlit_secrets(aliases):
        return "Streamlit secrets"
    return "missing"


def sync_secrets_to_env(env_path: Optional[Path] = None) -> None:
    """Load .env (if present) and sync all supported Streamlit secrets into os.environ."""
    if env_path is not None:
        load_dotenv(env_path)
    else:
        load_dotenv()

    for canonical_name in SECRET_ALIASES:
        value = get_secret(canonical_name)
        if value:
            os.environ[canonical_name] = value
