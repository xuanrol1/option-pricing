"""Black–Scholes prices for European options on a stock with a continuous dividend yield q."""
import numpy as np
from scipy.stats import norm


def d1_d2(S, K, T, r, sigma, q=0.0): # q=0.0 is default value
    """Return (d1, d2) for T > 0 and sigma > 0.

    d1 = [ln(S/K) + (r − q + σ²/2) T] / (σ √T),   d2 = d1 − σ √T

    Must accept NumPy arrays as well as scalars (use np.log / np.sqrt, not math).
    The Greeks module imports this function, so keep the name and argument order.
    """
    d1 = (np.log(S / K) + (r - q + (1/2) * sigma**2 )*T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    return d1, d2


def bs_price(S, K, T, r, sigma, option_type="call", q=0.0):
    """Black–Scholes price of a European call or put.

    Call = S e^(−qT) N(d1) − K e^(−rT) N(d2)
    Put  = K e^(−rT) N(−d2) − S e^(−qT) N(−d1)

    Requirements (each one has a test in tests/test_black_scholes.py):
    - q is optional and defaults to 0, so every old call still works.
    - S, K, T, sigma may be scalars or NumPy arrays that broadcast together.
      Scalar inputs return a Python float; array inputs return an array.
    - T = 0 or sigma = 0 must not divide by zero; the price is then
      max(±(S e^(−qT) − K e^(−rT)), 0)   (+ for calls, − for puts).
      An array mixing T = 0 with T > 0 must give no warnings and no NaNs.
    - Any option_type other than "call" or "put" raises ValueError.
    """
    if option_type not in ("call", "put"):
        raise ValueError("option_type must be 'call' or 'put'")
    if option_type == "call":
        intrinsic_value = np.maximum(S * np.exp(-q * T) - K * np.exp(-r * T), 0)
    if option_type == "put":
        intrinsic_value = np.maximum(K * np.exp(-r * T) - S * np.exp(-q * T), 0)
    
    ok = (T >0) & (sigma >0)
    safe_T = np.where(ok, T, 1.0)
    safe_sigma = np.where(ok, sigma, 1.0)
    d1, d2 = d1_d2(S, K, safe_T, r, safe_sigma, q=q)
    call = S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    put = K * np.exp(-r * T) * norm.cdf(-d2) - S * np.exp(-q * T) * norm.cdf(-d1)
    
    if option_type == "call":
        price = call
    else:
        price = put

    price = np.where(ok, price, intrinsic_value)

    if price.ndim == 0:
        return float(price)

    return price

    
        
