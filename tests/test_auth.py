"""Tests for turning a signed-in email address into a workspace."""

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
