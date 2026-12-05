"""
Vectorized Monte Carlo Uncertainty Quantification & Global Sensitivity Engine (SysPilot v3.0).

Propagates manufacturing tolerances, environmental variability, and load uncertainty
across arbitrary symbolic equation chains using deterministic PRNG seeding.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List

import numpy as np
from scipy.stats import spearmanr

from app.core.safe_expr import safe_eval_expr
from app.schemas.universal_models import (
    MonteCarloParams,
    MonteCarloResult,
    SensitivityContribution,
    UncertainVarSpec,
)


def _sample_variable(v: UncertainVarSpec, rng: np.random.Generator, n: int) -> np.ndarray:
    tol_abs = abs(v.nominal) * (v.rel_tolerance_pct / 100.0)
    if tol_abs == 0 and v.std_dev is None and v.min_val is None:
        return np.full(n, v.nominal, dtype=float)

    if v.distribution == "normal":
        sigma = v.std_dev if v.std_dev is not None else (tol_abs / 3.0 if tol_abs > 0 else 1e-9)
        return rng.normal(loc=v.nominal, scale=sigma, size=n)

    low = v.min_val if v.min_val is not None else (v.nominal - tol_abs)
    high = v.max_val if v.max_val is not None else (v.nominal + tol_abs)
    if high <= low:
        return np.full(n, v.nominal, dtype=float)

    if v.distribution == "uniform":
        return rng.uniform(low=low, high=high, size=n)

    mode = min(max(v.nominal, low), high)
    return rng.triangular(left=low, mode=mode, right=high, size=n)


def run_monte_carlo_uncertainty(params: MonteCarloParams) -> MonteCarloResult:
    """
    Executes vectorized Monte Carlo propagation over symbolic equations, computing percentiles,
    Probability of Failure (Pf), and Spearman global sensitivity shares.
    """
    rng = np.random.default_rng(params.seed)
    n = params.n_trials

    env: Dict[str, Any] = {
        "__builtins__": {},
        "pi": math.pi,
        "g0": 9.80665,
        "R_gas": 8.314462618,
        "sigma_sb": 5.670374419e-8,
        "sqrt": np.sqrt,
        "sin": np.sin,
        "cos": np.cos,
        "tan": np.tan,
        "exp": np.exp,
        "ln": np.log,
        "log": np.log,
        "log10": np.log10,
        "abs": np.abs,
        "minimum": np.minimum,
        "maximum": np.maximum,
    }
    for k, val in params.constants.items():
        env[k] = float(val)

    sampled_inputs: Dict[str, np.ndarray] = {}
    for v_spec in params.variables:
        arr = _sample_variable(v_spec, rng, n)
        sampled_inputs[v_spec.name] = arr
        env[v_spec.name] = arr

    for eq in params.equations:
        if "=" not in eq:
            raise ValueError(f"Equation '{eq}' must be of the form 'target = expression'.")
        lhs, rhs = eq.split("=", 1)
        lhs_name = lhs.strip()
        rhs_expr = rhs.strip().replace("^", "**")
        res_val = safe_eval_expr(rhs_expr, env)
        if np.ndim(res_val) == 0:
            res_val = np.full(n, float(res_val), dtype=float)
        env[lhs_name] = np.asarray(res_val, dtype=float)

    if params.target_output not in env:
        raise ValueError(
            f"target_output '{params.target_output}' was not produced by equations."
        )

    y = np.asarray(env[params.target_output], dtype=float)

    failure_count = 0
    pf = 0.0
    if params.limit_expression:
        lim_expr = params.limit_expression.strip().replace("^", "**")
        safe_mask = np.asarray(safe_eval_expr(lim_expr, env), dtype=bool)
        failure_count = int(np.sum(~safe_mask))
        pf = failure_count / float(n)

    # Compute Spearman rank correlations & variance contribution shares
    corrs: List[tuple[str, float]] = []
    for v_spec in params.variables:
        x_arr = sampled_inputs[v_spec.name]
        if np.std(x_arr) < 1e-15 or np.std(y) < 1e-15:
            rho = 0.0
        else:
            r_res = spearmanr(x_arr, y)
            rho = float(r_res.statistic) if not np.isnan(r_res.statistic) else 0.0
        corrs.append((v_spec.name, rho))

    sq_total = sum(r * r for _, r in corrs) or 1.0
    sens_list: List[SensitivityContribution] = []
    for var_name, rho in sorted(corrs, key=lambda item: abs(item[1]), reverse=True):
        share = (rho * rho / sq_total) * 100.0
        sens_list.append(SensitivityContribution(
            variable=var_name,
            rank_correlation=round(rho, 4),
            variance_share_pct=round(share, 2),
            direction="positive (+)" if rho >= 0 else "negative (-)",
        ))

    counts, bin_edges = np.histogram(y, bins=20)

    return MonteCarloResult(
        problem_title=params.problem_title,
        target_output=params.target_output,
        n_trials=n,
        seed=params.seed,
        mean=round(float(np.mean(y)), 5),
        std_dev=round(float(np.std(y)), 5),
        p05=round(float(np.percentile(y, 5)), 5),
        p50_median=round(float(np.percentile(y, 50)), 5),
        p95=round(float(np.percentile(y, 95)), 5),
        p99=round(float(np.percentile(y, 99)), 5),
        min_observed=round(float(np.min(y)), 5),
        max_observed=round(float(np.max(y)), 5),
        limit_expression=params.limit_expression,
        failure_count=failure_count,
        probability_of_failure=round(pf, 5),
        reliability_pct=round((1.0 - pf) * 100.0, 3),
        sensitivity_ranking=sens_list,
        histogram_bins=[round(float(b), 4) for b in bin_edges],
        histogram_counts=[int(c) for c in counts],
    )
