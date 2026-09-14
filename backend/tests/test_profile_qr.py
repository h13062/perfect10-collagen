"""Sprint 6: rep-attribution QR codes."""
from __future__ import annotations

import pytest

from app.seed import REP_DANA, REP_MILES


@pytest.fixture
def admin_h(admin_token, auth_header):
    return auth_header(admin_token)


@pytest.fixture
def rep_h(rep_token, auth_header):
    return auth_header(rep_token)


def _is_svg(resp) -> bool:
    return resp.headers["content-type"].startswith("image/svg+xml") and b"<svg" in resp.content


# --------------------------------------------------------------------------- #
# /profiles/me/qr.svg - any authenticated user
# --------------------------------------------------------------------------- #
def test_me_requires_auth(client):
    assert client.get("/api/profiles/me/qr.svg").status_code == 401


def test_me_returns_an_svg_for_an_admin(client, admin_h):
    resp = client.get("/api/profiles/me/qr.svg", headers=admin_h)
    assert resp.status_code == 200
    assert _is_svg(resp)
    assert resp.headers["cache-control"] == "public, max-age=86400"


def test_me_returns_an_svg_for_a_rep(client, rep_h):
    # Also proves /me/qr.svg isn't shadowed by the admin-only {profile_id}/qr.svg
    # route (that one would 403 a rep instead of returning 200).
    resp = client.get("/api/profiles/me/qr.svg", headers=rep_h)
    assert resp.status_code == 200
    assert _is_svg(resp)


def test_me_reflects_the_caller(client, db, admin_h, rep_h):
    admin_svg = client.get("/api/profiles/me/qr.svg", headers=admin_h).content
    rep_svg = client.get("/api/profiles/me/qr.svg", headers=rep_h).content
    assert admin_svg != rep_svg

    # Same identity -> byte-identical output (deterministic encode).
    again = client.get("/api/profiles/me/qr.svg", headers=rep_h).content
    assert rep_svg == again

    # Matches what the admin-only route returns for that same profile.
    dana_via_admin = client.get(f"/api/profiles/{REP_DANA}/qr.svg", headers=admin_h).content
    assert rep_svg == dana_via_admin


# --------------------------------------------------------------------------- #
# /profiles/{profile_id}/qr.svg - admin only
# --------------------------------------------------------------------------- #
def test_profile_qr_requires_auth(client):
    assert client.get(f"/api/profiles/{REP_DANA}/qr.svg").status_code == 401


def test_profile_qr_requires_admin(client, rep_h):
    assert client.get(f"/api/profiles/{REP_DANA}/qr.svg", headers=rep_h).status_code == 403


def test_profile_qr_returns_an_svg(client, admin_h):
    resp = client.get(f"/api/profiles/{REP_MILES}/qr.svg", headers=admin_h)
    assert resp.status_code == 200
    assert _is_svg(resp)
    assert resp.headers["cache-control"] == "public, max-age=86400"


def test_profile_qr_404s_for_an_unknown_profile(client, admin_h):
    resp = client.get("/api/profiles/no-such-id/qr.svg", headers=admin_h)
    assert resp.status_code == 404


def test_different_profiles_get_different_qr_codes(client, admin_h):
    dana = client.get(f"/api/profiles/{REP_DANA}/qr.svg", headers=admin_h).content
    miles = client.get(f"/api/profiles/{REP_MILES}/qr.svg", headers=admin_h).content
    assert dana != miles


def test_qr_encodes_the_configured_public_base_url(db, settings):
    from app.services import profile_service

    svg_default = profile_service.qr_svg(db, REP_DANA, settings.public_base_url)
    svg_other = profile_service.qr_svg(db, REP_DANA, "https://example.trycloudflare.com")
    # Different encoded URL -> different QR payload (different module pattern).
    assert svg_default != svg_other
