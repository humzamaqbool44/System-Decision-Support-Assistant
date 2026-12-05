"""
Universal Multi-Objective Optimization, TOPSIS, Pareto Frontier &
Combinatorial System-of-Systems Synthesis Engine (SysPilot v3.0).
"""
from __future__ import annotations

import itertools
import math
from typing import Any, Dict, List

from app.core.safe_expr import safe_eval_expr
from app.schemas.universal_models import (
    CriterionSpec,
    SystemSynthesisParams,
    SystemSynthesisResult,
    UniversalMCDAParams,
    UniversalMCDAResult,
    UniversalScoredCandidate,
)

RISK_STR_MAP = {"low": 1.0, "med": 2.0, "medium": 2.0, "high": 3.0, "critical": 4.0}


def _to_numeric(val: Any) -> float:
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().lower()
    if s in RISK_STR_MAP:
        return RISK_STR_MAP[s]
    s_clean = s.rstrip("%").strip()
    return float(s_clean)


def _dominates(
    cand_a: Dict[str, float],
    cand_b: Dict[str, float],
    criteria: List[CriterionSpec],
) -> bool:
    """Returns True iff candidate A Pareto-dominates candidate B across all criteria."""
    at_least_as_good = True
    strictly_better = False
    for c in criteria:
        va = cand_a[c.name]
        vb = cand_b[c.name]
        if c.direction == "maximize":
            if va < vb - 1e-12:
                at_least_as_good = False
                break
            if va > vb + 1e-12:
                strictly_better = True
        else:
            if va > vb + 1e-12:
                at_least_as_good = False
                break
            if va < vb - 1e-12:
                strictly_better = True
    return at_least_as_good and strictly_better


def run_universal_mcda(params: UniversalMCDAParams) -> UniversalMCDAResult:
    """
    Executes hard-threshold pruning, exact Pareto frontier identification,
    TOPSIS Euclidean ideal-distance ranking, and Dynamic Min-Max WSM scoring.
    """
    total_w = sum(c.weight for c in params.criteria)
    if total_w <= 0:
        raise ValueError("Sum of criterion weights must be > 0.")
    norm_weights = {c.name: c.weight / total_w for c in params.criteria}

    feasible: List[Dict[str, Any]] = []
    numeric_rows: List[Dict[str, float]] = []
    excluded: List[str] = []

    for idx, raw_c in enumerate(params.candidates):
        c_name = str(raw_c.get("name") or raw_c.get("model_name") or f"Candidate_{idx + 1}")
        num_vals: Dict[str, float] = {}
        reject_reasons: List[str] = []

        for crit in params.criteria:
            if crit.name not in raw_c:
                reject_reasons.append(f"missing '{crit.name}'")
                continue
            v = _to_numeric(raw_c[crit.name])
            if crit.hard_min is not None and v < crit.hard_min:
                reject_reasons.append(f"{crit.name}={v} < hard_min {crit.hard_min}")
            if crit.hard_max is not None and v > crit.hard_max:
                reject_reasons.append(f"{crit.name}={v} > hard_max {crit.hard_max}")
            num_vals[crit.name] = v

        if reject_reasons:
            excluded.append(f"{c_name} ({'; '.join(reject_reasons)})")
        else:
            feasible.append({"_resolved_name": c_name, **raw_c})
            numeric_rows.append(num_vals)

    if not feasible:
        raise ValueError(f"All candidates violated hard criteria thresholds: {excluded}")

    n = len(feasible)

    # 1. Min-Max bounds & WSM normalization (0-10 scale)
    min_bounds: Dict[str, float] = {}
    max_bounds: Dict[str, float] = {}
    vec_norms: Dict[str, float] = {}

    for crit in params.criteria:
        col = [row[crit.name] for row in numeric_rows]
        min_bounds[crit.name] = min(col)
        max_bounds[crit.name] = max(col)
        sq_sum = math.sqrt(sum(x * x for x in col))
        vec_norms[crit.name] = sq_sum if sq_sum > 1e-12 else 1.0

    # 2. TOPSIS weighted normalized matrix v_ij
    weighted_vec_rows: List[Dict[str, float]] = []
    for row in numeric_rows:
        v_row: Dict[str, float] = {}
        for crit in params.criteria:
            c_min, c_max = min_bounds[crit.name], max_bounds[crit.name]
            if abs(c_max - c_min) < 1e-12:
                r_ij = 1.0 / math.sqrt(n)
            else:
                r_ij = row[crit.name] / vec_norms[crit.name]
            v_row[crit.name] = r_ij * norm_weights[crit.name]
        weighted_vec_rows.append(v_row)

    ideal_pos: Dict[str, float] = {}
    ideal_neg: Dict[str, float] = {}
    raw_ideal_best: Dict[str, float] = {}
    raw_ideal_worst: Dict[str, float] = {}

    for crit in params.criteria:
        v_col = [vr[crit.name] for vr in weighted_vec_rows]
        if crit.direction == "maximize":
            ideal_pos[crit.name] = max(v_col)
            ideal_neg[crit.name] = min(v_col)
            raw_ideal_best[crit.name] = round(max_bounds[crit.name], 5)
            raw_ideal_worst[crit.name] = round(min_bounds[crit.name], 5)
        else:
            ideal_pos[crit.name] = min(v_col)
            ideal_neg[crit.name] = max(v_col)
            raw_ideal_best[crit.name] = round(min_bounds[crit.name], 5)
            raw_ideal_worst[crit.name] = round(max_bounds[crit.name], 5)

    # 3. Exact Pareto dominance check + TOPSIS + WSM per candidate
    scored_temp: List[Dict[str, Any]] = []
    pareto_names: List[str] = []

    for i in range(n):
        c_name = feasible[i]["_resolved_name"]
        dom_by: List[str] = []
        for j in range(n):
            if i != j and _dominates(numeric_rows[j], numeric_rows[i], params.criteria):
                dom_by.append(feasible[j]["_resolved_name"])
        is_pareto = len(dom_by) == 0
        if is_pareto:
            pareto_names.append(c_name)

        # WSM score (0-10)
        norm_scores: Dict[str, float] = {}
        wsm_total = 0.0
        for crit in params.criteria:
            c_min, c_max = min_bounds[crit.name], max_bounds[crit.name]
            val = numeric_rows[i][crit.name]
            if abs(c_max - c_min) < 1e-12:
                s_val = 10.0
            elif crit.direction == "maximize":
                s_val = ((val - c_min) / (c_max - c_min)) * 10.0
            else:
                s_val = ((c_max - val) / (c_max - c_min)) * 10.0
            norm_scores[crit.name] = round(s_val, 3)
            wsm_total += s_val * norm_weights[crit.name]

        # TOPSIS closeness (0-10)
        d_pos = math.sqrt(sum((weighted_vec_rows[i][c.name] - ideal_pos[c.name]) ** 2 for c in params.criteria))
        d_neg = math.sqrt(sum((weighted_vec_rows[i][c.name] - ideal_neg[c.name]) ** 2 for c in params.criteria))
        if d_pos + d_neg < 1e-12:
            topsis_10 = 10.0
        else:
            topsis_10 = (d_neg / (d_pos + d_neg)) * 10.0

        primary = topsis_10 if params.method == "topsis" else wsm_total
        clean_raw = {k: v for k, v in feasible[i].items() if k != "_resolved_name"}

        scored_temp.append({
            "name": c_name,
            "topsis_score": round(topsis_10, 3),
            "wsm_score": round(wsm_total, 3),
            "primary_score": round(primary, 3),
            "is_pareto_optimal": is_pareto,
            "dominated_by": dom_by,
            "normalized_scores": norm_scores,
            "raw_metrics": clean_raw,
        })

    scored_temp.sort(key=lambda x: x["primary_score"], reverse=True)
    ranked_out = [
        UniversalScoredCandidate(rank=idx + 1, **item)
        for idx, item in enumerate(scored_temp)
    ]

    winner = ranked_out[0]
    topsis_leader = max(ranked_out, key=lambda c: c.topsis_score)
    wsm_leader = max(ranked_out, key=lambda c: c.wsm_score)
    diverged = topsis_leader.name != wsm_leader.name
    if diverged:
        cross_note = (
            f"CROSS-METHOD DIVERGENCE DETECTED: Euclidean Vector TOPSIS selects '{topsis_leader.name}' "
            f"({topsis_leader.topsis_score}/10) because proportional dispersion dominates Euclidean ideal distance, "
            f"whereas Linear Min-Max Utility WSM selects '{wsm_leader.name}' ({wsm_leader.wsm_score}/10). "
            f"Both reside on the Pareto frontier—prefer '{topsis_leader.name}' when relative percentage cost/metric "
            f"spread is paramount, or '{wsm_leader.name}' when unit-range linear utility dominates."
        )
    else:
        cross_note = (
            f"CONVERGENT RANKING: Both Euclidean Vector TOPSIS ({topsis_leader.topsis_score}/10) and "
            f"Linear Min-Max WSM ({wsm_leader.wsm_score}/10) agree on '{topsis_leader.name}' as Rank #1."
        )

    rec = (
        f"Recommended: {winner.name} ({params.method.upper()} score {winner.primary_score}/10.0, "
        f"Pareto-optimal={winner.is_pareto_optimal}). "
        f"Pareto frontier contains {len(pareto_names)}/{n} feasible designs: {pareto_names}. "
        f"{cross_note}"
    )
    if excluded:
        rec += f" Excluded {len(excluded)} hard-violating candidates."

    return UniversalMCDAResult(
        problem_name=params.problem_name,
        method_used=params.method.upper(),
        normalized_weights={k: round(v, 4) for k, v in norm_weights.items()},
        pareto_frontier=pareto_names,
        excluded_candidates=excluded,
        ideal_best=raw_ideal_best,
        ideal_worst=raw_ideal_worst,
        ranked_candidates=ranked_out,
        wsm_winner=wsm_leader.name,
        method_divergence_detected=diverged,
        cross_method_governance_note=cross_note,
        recommendation=rec,
    )


class _AttrDict:
    """Allows dot-access (`motor.peak_power_kw`) inside cross-subsystem compatibility and aggregation expressions."""
    def __init__(self, d: Dict[str, Any]):
        self._d = d

    def __getattr__(self, key: str) -> Any:
        if key in self._d:
            return self._d[key]
        raise AttributeError(f"Subsystem candidate has no attribute '{key}'. Available: {list(self._d.keys())}")


def synthesize_system_architecture(params: SystemSynthesisParams) -> SystemSynthesisResult:
    """
    Evaluates the Cartesian product of multi-subsystem candidates, prunes cross-interface
    incompatibilities deterministically, aggregates system-level metrics, and ranks via TOPSIS + Pareto.
    """
    slot_names = [s.slot_name for s in params.subsystems]
    slot_lists = [s.candidates for s in params.subsystems]

    total_combos = 1
    for lst in slot_lists:
        total_combos *= len(lst)

    safe_builtins = {"abs": abs, "min": min, "max": max, "sqrt": math.sqrt, "round": round}
    rejection_counts: Dict[str, int] = {}
    feasible_architectures: List[Dict[str, Any]] = []

    for combo in itertools.product(*slot_lists):
        ns = {
            "__builtins__": {},
            **safe_builtins,
            **{slot_names[i]: _AttrDict(combo[i]) for i in range(len(slot_names))},
        }

        failed_rule = None
        for rule in params.compatibility_rules:
            ok = bool(safe_eval_expr(rule, ns))
            if not ok:
                failed_rule = rule
                rejection_counts[rule] = rejection_counts.get(rule, 0) + 1
                break

        if failed_rule is not None:
            continue

        arch_label = " + ".join(
            f"{slot_names[i]}:{combo[i].get('name', combo[i].get('model_name', '?'))}"
            for i in range(len(slot_names))
        )
        arch_metrics: Dict[str, Any] = {"name": arch_label}
        for metric_name, expr in params.aggregation_expressions.items():
            val = float(safe_eval_expr(expr, ns))
            arch_metrics[metric_name] = round(val, 5)
            ns[metric_name] = val

        arch_metrics["subsystem_selection"] = {
            slot_names[i]: combo[i].get("name", combo[i].get("model_name", "?"))
            for i in range(len(slot_names))
        }
        feasible_architectures.append(arch_metrics)

    rejected_total = total_combos - len(feasible_architectures)
    if not feasible_architectures:
        raise ValueError(
            f"0 of {total_combos} subsystem combinations satisfied compatibility rules. Breakdown: {rejection_counts}"
        )

    mcda_res = run_universal_mcda(UniversalMCDAParams(
        problem_name=params.system_name,
        candidates=feasible_architectures,
        criteria=params.criteria,
        method="topsis",
    ))

    top_slice = mcda_res.ranked_candidates[: params.max_results]
    return SystemSynthesisResult(
        system_name=params.system_name,
        total_cartesian_combinations=total_combos,
        feasible_combinations_count=len(feasible_architectures),
        rejected_combinations_count=rejected_total,
        rejection_Breakdown=rejection_counts,
        pareto_optimal_architectures=mcda_res.pareto_frontier,
        top_architectures=top_slice,
        recommendation=(
            f"Evaluated {total_combos} combinatorial architectures; {len(feasible_architectures)} passed interface compatibility "
            f"({rejected_total} pruned). {mcda_res.recommendation}"
        ),
    )
