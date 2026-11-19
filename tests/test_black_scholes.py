import math
import warnings

import numpy as np
import pytest

from pricing import bs_price

# Hull, Options, Futures, and Other Derivatives, Example 15.6
HULL = dict(S=42, K=40, T=0.5, r=0.10, sigma=0.20)
# Hull Example 17.1: European call on an index with a continuous dividend yield
HULL_DIV = dict(S=930, K=900, T=2 / 12, r=0.08, sigma=0.20, q=0.03)


# ---------- Textbook values ----------

def test_hull_textbook_example():
    assert bs_price(**HULL, option_type="call") == pytest.approx(4.76, abs=0.005)
    assert bs_price(**HULL, option_type="put") == pytest.approx(0.81, abs=0.005)


def test_hull_dividend_yield_example():
    assert bs_price(**HULL_DIV, option_type="call") == pytest.approx(51.83, abs=0.005)


def test_q_defaults_to_zero():
    assert bs_price(**HULL, option_type="call") == bs_price(**HULL, option_type="call", q=0.0)


# ---------- No-arbitrage relations ----------

@pytest.mark.parametrize("S", [20, 40, 42, 60, 100])
@pytest.mark.parametrize("sigma", [0.05, 0.2, 0.6])
@pytest.mark.parametrize("T", [0.1, 0.5, 2.0])
@pytest.mark.parametrize("q", [0.0, 0.03, 0.08])
def test_put_call_parity(S, sigma, T, q):
    # With a dividend yield: C − P = S e^(−qT) − K e^(−rT)
    K, r = 40, 0.05
    C = bs_price(S, K, T, r, sigma, "call", q=q)
    P = bs_price(S, K, T, r, sigma, "put", q=q)
    assert C - P == pytest.approx(S * math.exp(-q * T) - K * math.exp(-r * T), abs=1e-10)


@pytest.mark.parametrize("q", [0.0, 0.05])
def test_call_within_bounds(q):
    S, K, T, r = 50, np.linspace(20, 90, 15), 1.0, 0.04
    C = bs_price(S, K, T, r, 0.3, "call", q=q)
    lower = np.maximum(S * math.exp(-q * T) - K * math.exp(-r * T), 0)
    upper = S * math.exp(-q * T)
    assert np.all(C >= lower) and np.all(C <= upper)


def test_dividend_lowers_call_raises_put():
    assert bs_price(**HULL, option_type="call", q=0.05) < bs_price(**HULL, option_type="call")
    assert bs_price(**HULL, option_type="put", q=0.05) > bs_price(**HULL, option_type="put")


# ---------- Vectorization ----------

def test_scalar_input_returns_float():
    assert isinstance(bs_price(**HULL), float)


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_array_of_strikes_matches_scalar_calls(option_type):
    K = np.array([30.0, 35.0, 40.0, 45.0, 50.0])
    prices = bs_price(42, K, 0.5, 0.10, 0.20, option_type)
    assert isinstance(prices, np.ndarray) and prices.shape == K.shape
    expected = [bs_price(42, k, 0.5, 0.10, 0.20, option_type) for k in K]
    assert prices == pytest.approx(expected, abs=1e-12)


def test_arrays_broadcast():
    # A 3 × 4 grid: strikes along rows, maturities along columns
    K = np.array([[35.0], [40.0], [45.0]])
    T = np.array([0.25, 0.5, 1.0, 2.0])
    prices = bs_price(42, K, T, 0.10, 0.20)
    assert prices.shape == (3, 4)
    assert prices[1, 1] == pytest.approx(bs_price(42, 40, 0.5, 0.10, 0.20), abs=1e-12)


# ---------- Edge cases: T = 0 and σ = 0 ----------

@pytest.mark.parametrize("S", [30, 40, 50])
def test_at_expiry_price_is_intrinsic_value(S):
    K = 40
    assert bs_price(S, K, 0.0, 0.05, 0.2, "call") == pytest.approx(max(S - K, 0), abs=1e-12)
    assert bs_price(S, K, 0.0, 0.05, 0.2, "put") == pytest.approx(max(K - S, 0), abs=1e-12)


@pytest.mark.parametrize("option_type", ["call", "put"])
def test_zero_volatility_is_discounted_forward_payoff(option_type):
    # σ = 0: the stock grows deterministically, so the option is worth its payoff on the
    # forward, discounted: call = max(S e^(−qT) − K e^(−rT), 0)
    S, K, T, r, q = 42, 40, 0.5, 0.10, 0.02
    F_disc, K_disc = S * math.exp(-q * T), K * math.exp(-r * T)
    sign = 1 if option_type == "call" else -1
    expected = max(sign * (F_disc - K_disc), 0)
    assert bs_price(S, K, T, r, 0.0, option_type, q=q) == pytest.approx(expected, abs=1e-12)


def test_edge_cases_inside_an_array_raise_no_warnings():
    # One expired option in a chain must not produce divide-by-zero warnings or NaNs
    T = np.array([0.0, 0.25, 0.5])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        prices = bs_price(42, 40, T, 0.10, 0.20, "call")
    assert not np.any(np.isnan(prices))
    assert prices[0] == pytest.approx(2.0, abs=1e-12)


# ---------- Input checking ----------

def test_rejects_unknown_option_type():
    with pytest.raises(ValueError):
        bs_price(**HULL, option_type="straddle")
