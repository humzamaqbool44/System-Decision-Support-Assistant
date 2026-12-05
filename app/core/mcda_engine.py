from app.schemas.models import TradeOffParams, TradeOffResult, ScoredCandidate
from app.core.physics_engine import load_plm_catalog, is_capacity_compatible

RISK_COST_MAP = {"low": 1.0, "med": 2.0, "medium": 2.0, "high": 3.0}


def _min_max_normalize(val: float, min_val: float, max_val: float, is_benefit: bool) -> float:
    """Dynamic Min-Max normalization on a 0.0 to 10.0 scale.
    Returns 10.0 when max_val == min_val to avoid division by zero."""
    if max_val == min_val:
        return 10.0
    if is_benefit:
        return ((val - min_val) / (max_val - min_val)) * 10.0
    return ((max_val - val) / (max_val - min_val)) * 10.0


def _find_weight(norm_weights: dict[str, float], aliases: list[str]) -> float | None:
    for alias in aliases:
        for key, weight in norm_weights.items():
            if alias in key.lower():
                return weight
    return None


def run_mcda_tradeoff(params: TradeOffParams) -> TradeOffResult:
    """Deterministic Weighted Sum Model using Dynamic Min-Max Normalization across viable candidates."""
    raw_catalog = {item["model_name"]: item for item in load_plm_catalog()}

    requested = [raw_catalog[name] for name in params.selected_models if name in raw_catalog]
    if not requested:
        raise ValueError("None of the specified models exist in the component catalog.")

    target_kw = params.array_power_kw if params.array_power_kw is not None else 8.0
    viable_candidates = []
    excluded_models = []

    for comp in requested:
        ok, reason = is_capacity_compatible(target_kw, float(comp.get("rated_power_kw", 10.0)))
        if ok:
            viable_candidates.append(comp)
        else:
            excluded_models.append(f"{comp['model_name']} ({reason})")

    if not viable_candidates:
        raise ValueError(
            f"All selected models were rejected by sizing filter for a {target_kw}kW array: {excluded_models}"
        )

    weight_sum = sum(params.weights.values())
    if weight_sum <= 0:
        raise ValueError("Total sum of criteria weights must be greater than zero.")
    norm_weights = {k: v / weight_sum for k, v in params.weights.items()}

    # Compute dynamic min/max bounds across the active viable_candidates list
    costs = [float(c["cost"]) for c in viable_candidates]
    lcoes = [float(c["lcoe"]) for c in viable_candidates]
    effs = [float(c["efficiency"]) for c in viable_candidates]
    risks = [RISK_COST_MAP.get(str(c["risk_level"]).lower(), 2.0) for c in viable_candidates]

    bounds = {
        "Capital Cost": {"min": min(costs), "max": max(costs)},
        "20-Yr LCOE": {"min": min(lcoes), "max": max(lcoes)},
        "Efficiency": {"min": min(effs), "max": max(effs)},
        "Supply Risk": {"min": min(risks), "max": max(risks)},
    }

    w_cost = _find_weight(norm_weights, ["cost", "capex", "capital", "price"])
    w_lcoe = _find_weight(norm_weights, ["lcoe", "levelized", "20-yr", "energy cost"])
    w_eff = _find_weight(norm_weights, ["effic", "performance"])
    w_risk = _find_weight(norm_weights, ["risk", "supply", "reliability"])

    scored_list = []
    for comp in viable_candidates:
        s_cost = _min_max_normalize(
            float(comp["cost"]), bounds["Capital Cost"]["min"], bounds["Capital Cost"]["max"], is_benefit=False
        )
        s_lcoe = _min_max_normalize(
            float(comp["lcoe"]), bounds["20-Yr LCOE"]["min"], bounds["20-Yr LCOE"]["max"], is_benefit=False
        )
        s_eff = _min_max_normalize(
            float(comp["efficiency"]), bounds["Efficiency"]["min"], bounds["Efficiency"]["max"], is_benefit=True
        )
        risk_val = RISK_COST_MAP.get(str(comp["risk_level"]).lower(), 2.0)
        s_risk = _min_max_normalize(
            risk_val, bounds["Supply Risk"]["min"], bounds["Supply Risk"]["max"], is_benefit=False
        )

        score = 0.0
        if w_cost is not None:
            score += s_cost * w_cost
        if w_lcoe is not None:
            score += s_lcoe * w_lcoe
        if w_eff is not None:
            score += s_eff * w_eff
        if w_risk is not None:
            score += s_risk * w_risk

        scored_list.append({
            "model_name": comp["model_name"],
            "composite_score": round(score, 2),
            "normalized_scores": {
                "Capital Cost": round(s_cost, 2),
                "20-Yr LCOE": round(s_lcoe, 2),
                "Efficiency": round(s_eff, 2),
                "Supply Risk": round(s_risk, 2),
            },
            "metrics": {
                "Capex": comp["cost"],
                "LCOE": comp["lcoe"],
                "Efficiency": f"{comp['efficiency']}%",
                "Rated Power": f"{comp.get('rated_power_kw', 10.0)}kW",
                "Supply Risk": comp["risk_level"],
            },
        })

    scored_list.sort(key=lambda x: x["composite_score"], reverse=True)

    ranked = [
        ScoredCandidate(rank=i + 1, **item)
        for i, item in enumerate(scored_list)
    ]

    top = ranked[0] if ranked else None
    recommendation = ""
    if top:
        recommendation = (
            f"Recommended: {top.model_name} (score {top.composite_score}) — "
            f"best composite across your weighted criteria."
        )
        if excluded_models:
            recommendation += f" Filtered out incompatible/oversized models: {excluded_models}."

    return TradeOffResult(
        normalized_weights={k: round(v, 3) for k, v in norm_weights.items()},
        criteria_bounds=bounds,
        excluded_models=excluded_models,
        ranked_architectures=ranked,
        recommendation=recommendation,
    )
