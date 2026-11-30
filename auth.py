"""Who is signed in, and which workspace they get.

Sign-in uses Streamlit's built-in login (st.login) with Google. It switches on by
itself once the secrets file has an [auth] section; until then the app runs in
local mode, where the start screen lets you open any workspace.

The secrets file also lists who is who:
    [roles]
    owner_emails = ["owner@example.com"]
    closer_emails = ["closer@example.com"]
"""

import streamlit as st


def secret(name: str, default=None):
    """Read one value from the secrets file, or the default when there is no secrets file."""
    try:
        return st.secrets.get(name, default)
    except Exception:  # Streamlit raises an error when no secrets file exists at all
        return default


def is_configured() -> bool:
    """True once Google sign-in has been set up in the secrets file."""
    return secret("auth") is not None


def role_for(email: str | None, owner_emails: list[str], closer_emails: list[str]) -> str | None:
    """Turn a signed-in email address into "owner", "closer", or None for no access."""
    email = (email or "").strip().lower()
    if email and email in [address.strip().lower() for address in owner_emails]:
        return "owner"
    if email and email in [address.strip().lower() for address in closer_emails]:
        return "closer"
    return None


def account_role() -> str | None:
    """The workspace of whoever is signed in right now (None if nobody is, or they have no access)."""
    if not st.user.is_logged_in:
        return None
    roles = secret("roles", {})
    return role_for(st.user.email, list(roles.get("owner_emails", [])), list(roles.get("closer_emails", [])))
