"""
MCDA Stakeholder Weight-Stability, Critical Flip-Threshold &
Belton-Gear Rank-Reversal Audit Engine (SysPilot v3.5).

Answers the classic Systems Engineering defense questions:
  1. "How sensitive is your #1 ranked architecture to subjective stakeholder weights?"
  2. "At what exact weight does #2 overtake #1?"
  3. "Does adding or removing a non-optimal candidate trigger Rank Reversal?"
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
import numpy as np

from app.core.universal_mcda import run_universal_mcda
from app.schemas.universal_models import (
    CandidateStabilityStat,
    CriterionSpec,
    RankReversalCheck,
    UniversalMCDAParams,
    WeightFlipBoundary,
    WeightStabilityParams,
    WeightStabilityResult,
)


def _winner_for_weights(
    candidates: List[Dict[str, Any]],
    base_criteria: List[CriterionSpec],
    weights_vec: List[float],
    method: Literal["topsis", "wsm"],
) -> List[str]:
    updated_crit = [
        CriterionSpec(
            name=c.name,
            direction=c.direction,
            weight=max(1e-6, float(weights_vec[i])),
            unit=c.unit,
        )
        for i, c in enumerate(base_criteria)
    ]
    res = run_universal_mcda(UniversalMCDAParams(
        problem_name="Sweep",
        candidates=candidates,
        criteria=updated_crit,
        method=method,
    ))
    return [r.name for r in res.ranked_candidates]


def audit_mcda_weight_stability(params: WeightStabilityParams) -> WeightStabilityResult:
    # 1. Baseline evaluation
    total_w = sum(c.weight for c in params.criteria)
    norm_base = [c.weight / total_w for c in params.criteria]

    base_res = run_universal_mcda(UniversalMCDAParams(
        problem_name=params.problem_name,
        candidates=params.candidates,
        criteria=params.criteria,
        method=params.method,
    ))
    ranked = base_res.ranked_candidates
    if len(ranked) < 2:
        winner_only = ranked[0].name if ranked else "NONE"
        return WeightStabilityResult(
            problem_name=params.problem_name,
            method_audited=params.method.upper(),
            baseline_winner=winner_only,
            baseline_runner_up="NONE (Single Viable Candidate)",
            score_gap=10.0,
            decision_robustness_rating="ROBUST",
            winner_stability_pct=100.0,
            weight_flip_boundaries=[],
            candidate_win_probabilities=[
                CandidateStabilityStat(
                    name=winner_only,
                    baseline_rank=1,
                    win_probability_pct=100.0,
                    top2_probability_pct=100.0,
                    mean_rank=1.0,
                )
            ],
            topsis_rank_reversal_free=True,
            wsm_rank_reversal_free=True,
            rank_reversal_checks=[],
            governance_recommendation=f"Single viable candidate '{winner_only}' dominates trivially (100% stability).",
        )

    baseline_winner = ranked[0].name
    baseline_runner_up = ranked[1].name
    score_gap = round(ranked[0].primary_score - ranked[1].primary_score, 4)

    # Filter candidates down to feasible ones that survived baseline hard limits
    feasible_names = {r.name for r in ranked}
    feasible_cands = [
        c for c in params.candidates
        if str(c.get("name") or c.get("model_name")) in feasible_names
    ]

    # 2. Exact 1D Weight-Flip Sweep + Bisection per Criterion
    k = len(params.criteria)
    flip_boundaries: List[WeightFlipBoundary] = []
    grid = np.linspace(0.01, 0.99, 50)

    for j, crit in enumerate(params.criteria):
        w0 = norm_base[j]
        other_sum = 1.0 - w0

        def _build_vec(wj_val: float) -> List[float]:
            rem = max(0.0, 1.0 - wj_val)
            vec = []
            for idx in range(k):
                if idx == j:
                    vec.append(wj_val)
                elif other_sum > 1e-9:
                    vec.append(norm_base[idx] * (rem / other_sum))
                else:
                    vec.append(rem / max(1, k - 1))
            return vec

        closest_flip_w: Optional[float] = None
        challenger_at_flip: Optional[str] = None
        prev_w = float(grid[0])
        prev_order = _winner_for_weights(feasible_cands, params.criteria, _build_vec(prev_w), params.method)

        for g_w in grid[1:]:
            cur_w = float(g_w)
            cur_order = _winner_for_weights(feasible_cands, params.criteria, _build_vec(cur_w), params.method)
            prev_is_base = prev_order[0] == baseline_winner
            cur_is_base = cur_order[0] == baseline_winner

            if prev_is_base != cur_is_base:
                # Bisect to 1e-4 precision
                lo, hi = prev_w, cur_w
                for _ in range(14):
                    mid = 0.5 * (lo + hi)
                    mid_order = _winner_for_weights(feasible_cands, params.criteria, _build_vec(mid), params.method)
                    if (mid_order[0] == baseline_winner) == prev_is_base:
                        lo = mid
                    else:
                        hi = mid
                exact_flip = 0.5 * (lo + hi)
                challenger = cur_order[0] if not cur_is_base else prev_order[0]
                if closest_flip_w is None or abs(exact_flip - w0) < abs(closest_flip_w - w0):
                    closest_flip_w = round(exact_flip, 4)
                    challenger_at_flip = challenger

            prev_w = cur_w
            prev_order = cur_order

        if closest_flip_w is None:
            flip_boundaries.append(WeightFlipBoundary(
                criterion=crit.name,
                baseline_weight=round(w0, 4),
                critical_flip_weight=None,
                weight_delta_to_flip=None,
                new_winner_at_flip=None,
                stability_note=f"'{baseline_winner}' remains #1 across ALL '{crit.name}' weights [0.01..0.99].",
            ))
        else:
            delta_w = round(closest_flip_w - w0, 4)
            sign_s = "+" if delta_w >= 0 else ""
            flip_boundaries.append(WeightFlipBoundary(
                criterion=crit.name,
                baseline_weight=round(w0, 4),
                critical_flip_weight=closest_flip_w,
                weight_delta_to_flip=delta_w,
                new_winner_at_flip=challenger_at_flip,
                stability_note=(
                    f"Rank #1 flips to '{challenger_at_flip}' at w({crit.name}) = {closest_flip_w} "
                    f"({sign_s}{round(delta_w * 100, 2)}% shift from baseline {round(w0, 3)})."
                ),
            ))

    # 3. Vectorized/Seeded Monte Carlo Stakeholder Weight Perturbation
    rng = np.random.default_rng(params.seed)
    frac = params.perturbation_pct / 100.0
    win_counts: Dict[str, int] = {r.name: 0 for r in ranked}
    top2_counts: Dict[str, int] = {r.name: 0 for r in ranked}
    rank_sums: Dict[str, float] = {r.name: 0.0 for r in ranked}

    # Pre-run fast vectorized TOPSIS/WSM across n_trials weight vectors!
    cand_names = [str(c.get("name") or c.get("model_name")) for c in feasible_cands]
    n_cands = len(feasible_cands)
    raw_mat = np.zeros((n_cands, k), dtype=float)
    from app.core.universal_mcda import _to_numeric

    for i_c, cand in enumerate(feasible_cands):
        for j_k, crit in enumerate(params.criteria):
            raw_mat[i_c, j_k] = _to_numeric(cand[crit.name])

    is_max = np.array([c.direction == "maximize" for c in params.criteria], dtype=bool)
    col_min = raw_mat.min(axis=0)
    col_max = raw_mat.max(axis=0)
    col_span = col_max - col_min

    # Precompute WSM normalized matrix (n_cands, k)
    wsm_norm = np.full((n_cands, k), 10.0, dtype=float)
    for j_k in range(k):
        if col_span[j_k] > 1e-12:
            if is_max[j_k]:
                wsm_norm[:, j_k] = ((raw_mat[:, j_k] - col_min[j_k]) / col_span[j_k]) * 10.0
            else:
                wsm_norm[:, j_k] = ((col_max[j_k] - raw_mat[:, j_k]) / col_span[j_k]) * 10.0

    # Precompute TOPSIS vector-normalized matrix r_ij (n_cands, k)
    topsis_r = np.zeros((n_cands, k), dtype=float)
    for j_k in range(k):
        if col_span[j_k] < 1e-12:
            topsis_r[:, j_k] = 1.0 / np.sqrt(n_cands)
        else:
            denom = np.sqrt(np.sum(raw_mat[:, j_k] ** 2))
            topsis_r[:, j_k] = raw_mat[:, j_k] / (denom if denom > 1e-12 else 1.0)

    base_w_arr = np.array(norm_base, dtype=float)
    mult = rng.uniform(max(0.05, 1.0 - frac), 1.0 + frac, size=(params.n_trials, k))
    w_samples = base_w_arr * mult
    w_samples /= w_samples.sum(axis=1, keepdims=True)

    for t_idx in range(params.n_trials):
        wv = w_samples[t_idx]
        if params.method == "wsm":
            scores = wsm_norm @ wv
        else:
            v_mat = topsis_r * wv
            ideal_p = np.where(is_max, v_mat.max(axis=0), v_mat.min(axis=0))
            ideal_n = np.where(is_max, v_mat.min(axis=0), v_mat.max(axis=0))
            d_p = np.sqrt(np.sum((v_mat - ideal_p) ** 2, axis=1))
            d_n = np.sqrt(np.sum((v_mat - ideal_n) ** 2, axis=1))
            tot_d = d_p + d_n
            scores = np.where(tot_d > 1e-12, (d_n / tot_d) * 10.0, 10.0)

        order_idx = np.argsort(-scores)
        win_counts[cand_names[order_idx[0]]] += 1
        top2_counts[cand_names[order_idx[0]]] += 1
        if n_cands >= 2:
            top2_counts[cand_names[order_idx[1]]] += 1
        for r_pos, c_idx in enumerate(order_idx):
            rank_sums[cand_names[c_idx]] += float(r_pos + 1)

    base_rank_lookup = {r.name: r.rank for r in ranked}
    prob_stats: List[CandidateStabilityStat] = []
    for r in ranked:
        nm = r.name
        prob_stats.append(CandidateStabilityStat(
            name=nm,
            baseline_rank=base_rank_lookup[nm],
            win_probability_pct=round((win_counts[nm] / params.n_trials) * 100.0, 2),
            top2_probability_pct=round((top2_counts[nm] / params.n_trials) * 100.0, 2),
            mean_rank=round(rank_sums[nm] / params.n_trials, 3),
        ))

    winner_stab = prob_stats[0].win_probability_pct
    if winner_stab >= 80.0:
        robustness: Literal["ROBUST", "MODERATE", "FRAGILE (NEAR-TIE)"] = "ROBUST"
    elif winner_stab >= 55.0:
        robustness = "MODERATE"
    else:
        robustness = "FRAGILE (NEAR-TIE)"

    # 4. Belton-Gear Leave-One-Out Rank-Reversal Audit (only meaningful when n_cands >= 3)
    rr_checks: List[RankReversalCheck] = []
    topsis_rr_free = True
    wsm_rr_free = True

    if n_cands >= 3:
        base_topsis_winner = _winner_for_weights(feasible_cands, params.criteria, norm_base, "topsis")[0]
        base_wsm_winner = _winner_for_weights(feasible_cands, params.criteria, norm_base, "wsm")[0]

        for idx_rem, cand in enumerate(feasible_cands):
            c_nm = cand_names[idx_rem]
            if c_nm in (base_topsis_winner, base_wsm_winner):
                continue
            subset = [feasible_cands[i] for i in range(n_cands) if i != idx_rem]
            t_win = _winner_for_weights(subset, params.criteria, norm_base, "topsis")[0]
            w_win = _winner_for_weights(subset, params.criteria, norm_base, "wsm")[0]
            t_ok = t_win == base_topsis_winner
            w_ok = w_win == base_wsm_winner
            if not t_ok:
                topsis_rr_free = False
            if not w_ok:
                wsm_rr_free = False
            rr_checks.append(RankReversalCheck(
                removed_candidate=c_nm,
                topsis_winner_preserved=t_ok,
                topsis_new_winner=t_win,
                wsm_winner_preserved=w_ok,
                wsm_new_winner=w_win,
            ))

    gov_msg = (
        f"Decision '{baseline_winner}' is {robustness} ({winner_stab}% win probability across +/-{params.perturbation_pct}% "
        f"stakeholder weight perturbations; baseline gap over '{baseline_runner_up}' = {score_gap} pts). "
        f"Belton-Gear Rank-Reversal Immunity: TOPSIS={'PASS' if topsis_rr_free else 'REVERSAL DETECTED'}, "
        f"WSM={'PASS' if wsm_rr_free else 'REVERSAL DETECTED'}."
    )

    return WeightStabilityResult(
        problem_name=params.problem_name,
        method_audited=params.method.upper(),
        baseline_winner=baseline_winner,
        baseline_runner_up=baseline_runner_up,
        score_gap=score_gap,
        decision_robustness_rating=robustness,
        winner_stability_pct=winner_stab,
        weight_flip_boundaries=flip_boundaries,
        candidate_win_probabilities=prob_stats,
        topsis_rank_reversal_free=topsis_rr_free,
        wsm_rank_reversal_free=wsm_rr_free,
        rank_reversal_checks=rr_checks,
        governance_recommendation=gov_msg,
    )
