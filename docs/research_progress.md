# Research Progress

Last updated: 2026-12-02. Read this first before changing anything.

## Where things stand

- `main` (on GitHub): the original project, 283 tests passing. European/American pricing with no dividends.
- `rewrite` (branch): a rewrite for interview preparation, written by me with an AI assistant giving hints and reviews. 465 tests passing with `pytest -W error`.

### Rewrite plan

| Step | Module | Status |
| --- | --- | --- |
| 1 | `pricing/black_scholes.py`: dividend yield `q`, vectorized inputs, T = 0 and σ = 0 return the discounted forward payoff | Done (commit d93febb) |
| 2 | `pricing/greeks.py`: Greeks with `q`, vectorized, shared `_check_option_type` helper | Done (commit 7b0c826) |
| 3 | `pricing/implied_vol.py`: add `q`; correct no-arbitrage bounds for `q`; safeguarded Newton | Not started |
| 4 | `pricing/binomial.py`: CRR tree with `q`; one tree routine instead of two duplicated ones; American call early exercise when q > 0 | Not started (main focus for interviews) |
| 5 | `pricing/monte_carlo.py`: add `q`; simulate paths once for price and standard error; antithetic variates | Not started |
| 6 | Update `examples/` and `README.md`, merge `rewrite` into `main`, update CV | Not started |

### Conventions used in the rewrite (keep them)

- Every pricing function takes `q=0.0` as its last keyword argument, so all old calls still work.
- Inputs may be scalars or NumPy arrays that broadcast. Scalar input returns a Python `float`.
- Use `np.*` (not `math.*`) so arrays work.
- Check `option_type` on the first line of the function (fail fast).
- Old tests are kept as the regression suite. New behaviour gets new tests first; the implementation is then written to pass them.

## Audit findings (2026-12-02)

### Mathematical

1. **IV, tree and Monte Carlo ignore `q`.** This is inconsistent with the new `bs_price`. `_check_bounds` uses the q = 0 bounds. With a dividend yield the call price must lie in (max(S e^(−qT) − K e^(−rT), 0), S e^(−qT)).
2. **Newton overshoots and relies on its fallback.** For out-of-the-money options the price is convex in σ at low σ. For example, S = 100, K = 130, T = 0.05, true σ = 30%, started at σ = 20%: the first Newton step jumps to σ ≈ 236. Vega then falls below 1e-8 and bisection takes over, so the final answer is correct. No negative σ was found in testing; an earlier worry that Newton could return a negative σ was not confirmed. Fix: keep a bracket [σ_lo, σ_hi] and take a bisection step whenever the Newton step leaves it.
3. **Time convention.**
   - `examples/vol_smile*.py` uses `T = days / 365` counted from `Timestamp.today()`, so results depend on the run date and ignore the 4 pm expiry. A 0DTE option gives T = 0, which breaks the IV solver.
   - `^IRX` is a bank-discount yield but is used as a continuous rate. This may explain part of the 1–2 vol-point gap to Yahoo; not verified.
4. **American put IV precision.** Bisection uses `tol=1e-6`, but the tree's own price error at n = 500 is around 1e-3, so the σ accuracy is much worse than the tolerance suggests.
5. **Greeks at T = 0.** `bs_price` handles T = 0 but the Greeks divide by zero. At-the-money Gamma grows like 1/√T, which is real behaviour and not a bug, so a convention is needed for T = 0.

### Code and reproducibility

- Market data is fetched live and never saved, so the AMZN figures and numbers in the README cannot be regenerated. Save a snapshot (CSV) of the chain used for each figure.
- `yfinance` and `pandas` are missing from `requirements.txt`.
- `binomial_price` and `american_put_boundary` build the same tree twice. `mc_price` and `mc_standard_error` simulate the same paths twice.
- No CI.
- On the `rewrite` branch the README still says "non-dividend-paying" and "283 tests".

## After the rewrite: research extension (not started)

Suggested by my UC Irvine PDE instructor: finite-difference methods for the Black–Scholes PDE, and the Feynman–Kac link.

    ∂V/∂t + ½σ²S² ∂²V/∂S² + (r − q) S ∂V/∂S − rV = 0
    ⇔ (Feynman–Kac)
    V = e^(−rT) E^Q[payoff(S_T)]

Plan: price the same option four ways — closed form, PDE finite differences (explicit, implicit, Crank–Nicolson), Monte Carlo and the binomial tree — and compare them.
- Compare convergence orders.
- Study the stability condition of the explicit scheme.
- Look at Crank–Nicolson oscillations near the payoff kink.

Not to be mixed with the separate Hyperliquid project.

## How I want to work on this

- I write the code. The assistant gives hints, reviews my code, and explains errors. It does not write the solutions for me.
- Explanations in Chinese with the English technical terms. Math as typeset formulas.
- Small steps: derive the formula first, then implement, then run the tests.
- Do not delete or restructure existing work without asking me.
