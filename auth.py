"""Who is signed in, and which view they get.

There are two ways to sign in, and the rest of the app does not care which one is used:

- Google sign-in (Streamlit's st.login). It switches on by itself once the secrets file has an
  [auth] section. The secrets file then also lists who is who:
      [roles]
      owner_emails = ["owner@example.com"]
      closer_emails = ["closer@example.com"]
- Demo accounts, until Google sign-in is set up. The sign-in screen offers two buttons, one for
  the owner and one for the closer, and the choice is kept in st.session_state.demo_role.

The lead never signs in: they open the simulation link (...?lead=new).
"""

import streamlit as st

ROLES = ("owner", "closer")
# Session-state keys that belong to one signed-in person, cleared on sign-out.
PERSONAL_KEYS = ("demo_role", "role", "selected_lead", "lead_view")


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
    """The view of whoever is signed in right now: "owner", "closer", or None (nobody, or no access).

    With Google sign-in this comes from the email lists in the secrets file; otherwise from the
    demo account picked on the sign-in screen.
    """
    if is_configured():
        if not st.user.is_logged_in:
            return None
        roles = secret("roles", {})
        return role_for(st.user.email, list(roles.get("owner_emails", [])), list(roles.get("closer_emails", [])))
    role = st.session_state.get("demo_role")
    return role if role in ROLES else None


def signed_in_as() -> str:
    """Who is signed in, in words for the sidebar: an email address, or the demo account's name."""
    if is_configured() and st.user.is_logged_in:
        return st.user.email or "Signed in"
    return {"owner": "Owner demo account", "closer": "Closer demo account"}.get(account_role(), "")


def sign_in_demo(role: str) -> None:
    """Sign in with one of the two demo accounts (only offered while Google sign-in is off)."""
    if role in ROLES and not is_configured():
        st.session_state.demo_role = role
        st.session_state.role = role


def sign_out() -> None:
    """Sign out and go back to the sign-in screen. Works as a button's on_click."""
    for key in PERSONAL_KEYS:
        st.session_state.pop(key, None)
    st.query_params.clear()
    if is_configured() and st.user.is_logged_in:
        st.logout()
