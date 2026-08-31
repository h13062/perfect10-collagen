"""Sprint 3: the shared marginal commission schedule (pure math)."""
from __future__ import annotations

import pytest

from app.services.commission import describe_tiers, marginal_commission

# Schedule under test: boxes 1-15 @ 10%, 16-49 @ 15%, 50+ @ 22%.
# Use unit_price = 100 so "rate" and "$ per box" line up: 10% -> $10/box.


@pytest.mark.parametrize(
    "prior, boxes, expected",
    [
        (0, 0, 0.0),
        (0, 1, 10.0),
        (0, 15, 150.0),                       # all in tier 1
        (0, 16, 150.0 + 15.0),                # 15 @ $10, 1 @ $15
        (0, 49, 15 * 10 + 34 * 15),           # fills tiers 1 and 2
        (0, 50, 15 * 10 + 34 * 15 + 1 * 22),  # one box into tier 3
        (12, 10, 3 * 10 + 7 * 15),            # boxes 13-15 @ $10, 16-22 @ $15
        (15, 10, 10 * 15),                    # entirely in tier 2
        (45, 10, 4 * 15 + 6 * 22),            # boxes 46-49 @ $15, 50-55 @ $22
        (50, 5, 5 * 22),                      # entirely in tier 3
        (100, 3, 3 * 22),                     # well past the top break
    ],
)
def test_marginal_commission(prior, boxes, expected):
    assert marginal_commission(prior, boxes, 100.0) == pytest.approx(expected)


def test_marginal_commission_rounds_to_cents():
    # 34.99 * 10% = 3.499 -> 3.50
    assert marginal_commission(0, 1, 34.99) == 3.50


def test_marginal_commission_ignores_nonsense_inputs():
    assert marginal_commission(0, -3, 100.0) == 0.0
    assert marginal_commission(0, 5, 0.0) == 0.0


def test_describe_tiers_is_contiguous():
    rows = describe_tiers()
    assert rows[0] == {"from_box": 1, "to_box": 15, "rate_pct": 10.0}
    assert rows[1] == {"from_box": 16, "to_box": 49, "rate_pct": 15.0}
    assert rows[2] == {"from_box": 50, "to_box": None, "rate_pct": 22.0}


def test_tiers_endpoint_requires_auth(client):
    assert client.get("/api/commission/tiers").status_code == 401


def test_tiers_endpoint_returns_the_schedule(client, admin_token, auth_header):
    resp = client.get("/api/commission/tiers", headers=auth_header(admin_token))
    assert resp.status_code == 200
    assert resp.json() == describe_tiers()
