"""Black–Scholes Greeks for European options on a stock with a continuous dividend yield q."""
from scipy.stats import norm
from .black_scholes import d1_d2
import numpy as np

def _check_option_type(option_type):
    if option_type not in ("call", "put"):
        raise ValueError("option_type must be 'call' or 'put'")

def delta(S, K, T, r, sigma, option_type="call", q=0.0):
    _check_option_type(option_type)
    d1, d2 = d1_d2(S, K, T, r, sigma,q=q)
    delta_call = np.exp(-q * T) * norm.cdf(d1)
    delta_put = np.exp(-q * T) *((norm.cdf(d1)) - 1)
    if option_type == "call":
        return delta_call
    else:
        return delta_put


def gamma(S, K, T, r, sigma,q=0.0):
    d1, d2 = d1_d2(S, K, T, r, sigma, q=q)
    return (np.exp(-q * T) * norm.pdf(d1)) / (S * sigma * np.sqrt(T))

def vega(S, K, T, r, sigma, q=0.0):
    d1, d2 = d1_d2(S, K, T, r, sigma, q=q)
    return S * np.exp(-q * T) * norm.pdf(d1) * (np.sqrt(T))

def theta(S, K, T, r, sigma, option_type="call", q=0.0):
    _check_option_type(option_type)
    d1, d2 = d1_d2(S, K, T, r, sigma, q=q)
    first = - (S * np.exp(-q * T) * norm.pdf(d1) * sigma) / (2 * np.sqrt(T))
    theta_call = first + q* S* np.exp(-q * T) * norm.cdf(d1) - r * K * np.exp(-r * T) * norm.cdf(d2)
    theta_put  = first- q* S* np.exp(-q * T) * norm.cdf(-d1) + r * K * np.exp(-r * T) * norm.cdf(-d2)
    if option_type == "call":
        return theta_call
    else:
        return theta_put

def rho(S, K, T, r, sigma, option_type="call", q=0.0):
    _check_option_type(option_type)
    d1, d2 = d1_d2(S, K, T, r, sigma, q=q)
    rho_call = K * T * np.exp(-r * T) * norm.cdf(d2)
    rho_put = - (K * T * np.exp(-r * T) * norm.cdf(-d2))
    if option_type == "call":
        return rho_call
    else:
        return rho_put

