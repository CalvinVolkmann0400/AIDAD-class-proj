"""Tests for sign-in: turning a Google email address into a view, and the two demo accounts."""

import auth

OWNERS = ["Maya@example.com"]
CLOSERS = ["jordan@example.com", " second.closer@example.com "]


def test_owner_and_closer_addresses_get_their_workspace():
    assert auth.role_for("maya@example.com", OWNERS, CLOSERS) == "owner"
    assert auth.role_for("jordan@example.com", OWNERS, CLOSERS) == "closer"


def test_capital_letters_and_spaces_do_not_matter():
    assert auth.role_for("  MAYA@Example.com ", OWNERS, CLOSERS) == "owner"
    assert auth.role_for("second.closer@example.com", OWNERS, CLOSERS) == "closer"


def test_unknown_or_missing_addresses_get_no_access():
    assert auth.role_for("stranger@example.com", OWNERS, CLOSERS) is None
    assert auth.role_for("", OWNERS, CLOSERS) is None
    assert auth.role_for(None, OWNERS, CLOSERS) is None


def test_someone_on_both_lists_is_an_owner():
    assert auth.role_for("both@example.com", ["both@example.com"], ["both@example.com"]) == "owner"


def test_sign_in_is_off_when_there_is_no_secrets_file():
    assert auth.is_configured() is False
    assert auth.secret("anything", "fallback") == "fallback"


# ---------- The demo accounts (used while Google sign-in is off) ----------

def _demo_app():
    """A tiny script that signs in with a demo account when a button is pressed, then shows the role."""
    import streamlit as st

    import auth

    st.button("owner", key="as_owner", on_click=auth.sign_in_demo, args=("owner",))
    st.button("closer", key="as_closer", on_click=auth.sign_in_demo, args=("closer",))
    st.button("out", key="out", on_click=auth.sign_out)
    st.text(f"role={auth.account_role()} who={auth.signed_in_as()}")


def _shown(at) -> str:
    return at.text[0].value


def test_nobody_is_signed_in_at_first():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_function(_demo_app).run()
    assert _shown(at) == "role=None who="


def test_a_demo_account_signs_in_and_out():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_function(_demo_app).run()
    at.button(key="as_closer").click().run()
    assert _shown(at) == "role=closer who=Closer demo account"
    at.button(key="out").click().run()
    assert _shown(at) == "role=None who="
    at.button(key="as_owner").click().run()
    assert _shown(at) == "role=owner who=Owner demo account"


def test_an_unknown_demo_role_is_ignored():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_function(_demo_app)
    at.session_state["demo_role"] = "lead"
    at.run()
    assert _shown(at) == "role=None who="
