import math

import numpy as np
import pytest

from pricing import bs_price, delta, gamma, rho, theta, vega

# Hull, Options, Futures, and Other Derivatives, Example 15.6 parameters
HULL = dict(S=42, K=40, T=0.5, r=0.10, sigma=0.20)
GRID = [dict(S=S, K=40, T=T, r=0.05, sigma=sigma, q=q)
        for S in (25, 40, 55) for T in (0.1, 1.0) for sigma in (0.1, 0.4) for q in (0.0, 0.04)]


def _id(p):
    return "S{S}-T{T}-sig{sigma}-q{q}".format(**p)


# ---------- Textbook values (q = 0) ----------

def test_hull_values():
    assert delta(**HULL, option_type="call") == pytest.approx(0.7791, abs=1e-4)
    assert delta(**HULL, option_type="put") == pytest.approx(-0.2209, abs=1e-4)
    assert gamma(**HULL) == pytest.approx(0.0500, abs=1e-4)
    assert vega(**HULL) == pytest.approx(8.813, abs=1e-3)
    assert theta(**HULL, option_type="call") == pytest.approx(-4.559, abs=1e-3)
    assert theta(**HULL, option_type="put") == pytest.approx(-0.754, abs=1e-3)
    assert rho(**HULL, option_type="call") == pytest.approx(13.982, abs=1e-3)
    assert rho(**HULL, option_type="put") == pytest.approx(-5.043, abs=1e-3)


# ---------- Independent check: finite differences of bs_price ----------

def _bump(p, name, h):
    up, down = dict(p), dict(p)
    up[name] += h
    down[name] -= h
    return up, down


@pytest.mark.parametrize("p", GRID, ids=_id)
@pytest.mark.parametrize("option_type", ["call", "put"])
def test_greeks_match_finite_differences(p, option_type):
    """Analytical Greeks must agree with central differences of the price, with and without q."""
    price = lambda x: bs_price(**x, option_type=option_type)
    h = 1e-4
    up, down = _bump(p, "S", h)
    assert delta(**p, option_type=option_type) == pytest.approx((price(up) - price(down)) / (2 * h), abs=1e-6)
    assert gamma(**p) == pytest.approx((price(up) - 2 * price(p) + price(down)) / h**2, abs=1e-4)
    up, down = _bump(p, "sigma", h)
    assert vega(**p) == pytest.approx((price(up) - price(down)) / (2 * h), abs=1e-5)
    up, down = _bump(p, "r", h)
    assert rho(**p, option_type=option_type) == pytest.approx((price(up) - price(down)) / (2 * h), abs=1e-5)
    # Theta is the change in value as calendar time passes, i.e. as T falls.
    up, down = _bump(p, "T", h)
    assert theta(**p, option_type=option_type) == pytest.approx(-(price(up) - price(down)) / (2 * h), abs=1e-5)


# ---------- Relations from differentiating put-call parity ----------

@pytest.mark.parametrize("p", GRID, ids=_id)
def test_call_put_relations(p):
    # C − P = S e^(−qT) − K e^(−rT), so d/dS gives Δ_call − Δ_put = e^(−qT)
    assert delta(**p, option_type="call") - delta(**p, option_type="put") == pytest.approx(math.exp(-p["q"] * p["T"]))
    assert gamma(**p) > 0 and vega(**p) > 0
    assert rho(**p, option_type="call") > 0 > rho(**p, option_type="put")


@pytest.mark.parametrize("p", GRID, ids=_id)
def test_theta_parity(p):
    # d/dt of C − P = S e^(−qT) − K e^(−rT) as T falls: Θ_call − Θ_put = q S e^(−qT) − r K e^(−rT)
    S, K, T, r, q = p["S"], p["K"], p["T"], p["r"], p["q"]
    diff = theta(**p, option_type="call") - theta(**p, option_type="put")
    assert diff == pytest.approx(q * S * math.exp(-q * T) - r * K * math.exp(-r * T), abs=1e-10)


def test_dividend_lowers_call_delta():
    assert delta(**HULL, option_type="call", q=0.05) < delta(**HULL, option_type="call")


# ---------- Vectorization ----------

GREEKS = [
    ("delta", lambda **k: delta(**k, option_type="call")),
    ("delta_put", lambda **k: delta(**k, option_type="put")),
    ("gamma", gamma),
    ("vega", vega),
    ("theta", lambda **k: theta(**k, option_type="call")),
    ("theta_put", lambda **k: theta(**k, option_type="put")),
    ("rho", lambda **k: rho(**k, option_type="call")),
    ("rho_put", lambda **k: rho(**k, option_type="put")),
]


@pytest.mark.parametrize("name,greek", GREEKS)
def test_scalar_input_returns_float(name, greek):
    assert isinstance(greek(**HULL, q=0.02), float)


@pytest.mark.parametrize("name,greek", GREEKS)
def test_array_of_strikes_matches_scalar_calls(name, greek):
    K = np.array([30.0, 35.0, 40.0, 45.0, 50.0])
    values = greek(S=42, K=K, T=0.5, r=0.10, sigma=0.20, q=0.02)
    assert isinstance(values, np.ndarray) and values.shape == K.shape
    expected = [greek(S=42, K=k, T=0.5, r=0.10, sigma=0.20, q=0.02) for k in K]
    assert values == pytest.approx(expected, abs=1e-12)


# ---------- Input checking ----------

@pytest.mark.parametrize("greek", [delta, theta, rho])
def test_rejects_unknown_option_type(greek):
    with pytest.raises(ValueError):
        greek(**HULL, option_type="straddle")
