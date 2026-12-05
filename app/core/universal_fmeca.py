"""
Universal Physics-Margin FMECA, AIAG-VDA Action Priority &
System-Graph Cascading Fault Propagation Engine (SysPilot v3.0).
"""
from __future__ import annotations

from collections import deque
from typing import Dict, List, Literal, Tuple

from app.schemas.universal_models import (
    PortConnectionSpec,
    StressRuleSpec,
    UniversalFailureModeOut,
    UniversalFMECAParams,
    UniversalFMECAResult,
)


def compute_margin_occurrence(stress: float, limit: float, mode: Literal["upper_limit", "lower_limit"]) -> Tuple[float, int]:
    """
    Maps physical stress-vs-strength margin deterministically to FMECA Occurrence (1-10).
    - upper_limit: margin = (limit - stress) / |limit|
    - lower_limit: margin = (stress - limit) / |limit|
    """
    denom = abs(limit) if abs(limit) > 1e-12 else 1.0
    if mode == "upper_limit":
        margin_frac = (limit - stress) / denom
    else:
        margin_frac = (stress - limit) / denom

    margin_pct = margin_frac * 100.0

    if margin_frac <= 0.0:
        occ = 10  # Active limit exceedance
    elif margin_frac < 0.02:
        occ = 8   # < 2% safety margin
    elif margin_frac < 0.05:
        occ = 7   # < 5% safety margin
    elif margin_frac < 0.10:
        occ = 5   # < 10% safety margin
    elif margin_frac < 0.20:
        occ = 4   # < 20% safety margin
    elif margin_frac < 0.35:
        occ = 3
    else:
        occ = 2   # >= 35% safety margin

    return round(margin_pct, 2), occ


def compute_aiag_vda_action_priority(sev: int, occ: int, det: int, rpn: int) -> Literal["HIGH", "MEDIUM", "LOW"]:
    """
    Implements the published AIAG & VDA FMEA (1st Ed.) Action Priority (AP) table:
    - Severity 9-10:
        * O >= 6                  -> HIGH
        * O in (4, 5) and D >= 2  -> HIGH  (catches RPN=72..100 < 120 blind spots!)
        * O in (2, 3) and D >= 5  -> HIGH  (catches RPN=90..100 < 120 low-detectability blind spots!)
        * O in (2, 3) and D >= 2  -> MEDIUM (rewarding >35% safety margin + automated D=2..4 detection!)
        * D == 1 and O <= 3       -> LOW    (hardware fail-safe / physical interlock)
    """
    if sev >= 9:
        if occ >= 6:
            return "HIGH"
        if occ in (4, 5):
            return "HIGH" if det >= 2 else "MEDIUM"
        if occ in (2, 3):
            if det >= 5:
                return "HIGH"
            if det >= 2:
                return "MEDIUM"
            return "LOW"
        return "MEDIUM" if det >= 7 else "LOW"

    if sev in (7, 8):
        if occ >= 6:
            return "HIGH"
        if occ >= 4 and det >= 3:
            return "HIGH"
        if occ >= 2 and det >= 5:
            return "MEDIUM"
        if rpn >= 80:
            return "MEDIUM"
        return "LOW"

    if sev in (4, 5, 6):
        if occ >= 8 and det >= 4:
            return "HIGH"
        if occ >= 5 and det >= 4:
            return "MEDIUM"
        if rpn >= 120:
            return "HIGH"
        if rpn >= 80:
            return "MEDIUM"
        return "LOW"

    if rpn >= 120:
        return "HIGH"
    if rpn >= 80:
        return "MEDIUM"
    return "LOW"


def _trace_cascading_faults(
    start_comp: str,
    start_port: str | None,
    connections: List[PortConnectionSpec],
) -> List[str]:
    """Traces multi-hop failure propagation across connected SysML component ports."""
    if not connections:
        return []

    adj: Dict[str, List[PortConnectionSpec]] = {}
    for c in connections:
        adj.setdefault(c.from_component, []).append(c)

    visited = set()
    q = deque([(start_comp, start_port)])
    chains: List[str] = []

    while q:
        comp, port = q.popleft()
        for edge in adj.get(comp, []):
            if port and edge.from_port != port and comp == start_comp:
                continue
            hop_key = (edge.from_component, edge.from_port, edge.to_component, edge.to_port)
            if hop_key in visited:
                continue
            visited.add(hop_key)
            chains.append(
                f"{edge.from_component}.{edge.from_port} -> {edge.to_component}.{edge.to_port}: {edge.propagation_effect}"
            )
            q.append((edge.to_component, None))

    return chains


def run_universal_fmeca(params: UniversalFMECAParams) -> UniversalFMECAResult:
    """Executes physics-margin FMECA, AIAG-VDA Action Priority, blind-spot detection, and port fault propagation."""
    modes_out: List[UniversalFailureModeOut] = []
    all_cascades: List[str] = []
    blind_spots = 0

    for rule in params.rules:
        margin_pct, occ = compute_margin_occurrence(rule.stress_value, rule.limit_value, rule.mode)
        sev = rule.base_severity
        # Escalate severity by +1 (max 10) if active physical limit is already breached
        if margin_pct < 0 and sev < 10:
            sev = min(10, sev + 1)
        det = rule.detection
        rpn = sev * occ * det
        ap = compute_aiag_vda_action_priority(sev, occ, det, rpn)
        blind_spot = (ap == "HIGH") and (rpn < 120)
        if blind_spot:
            blind_spots += 1

        cascades = _trace_cascading_faults(rule.source_component, rule.affected_port, params.connections)
        for ch in cascades:
            tagged = f"[{rule.failure_mode_name}] {ch}"
            if tagged not in all_cascades:
                all_cascades.append(tagged)

        modes_out.append(UniversalFailureModeOut(
            failure_mode_name=rule.failure_mode_name,
            source_component=rule.source_component,
            margin_pct=margin_pct,
            severity=sev,
            occurrence=occ,
            detection=det,
            rpn=rpn,
            action_priority=ap,
            rpn_blind_spot_detected=blind_spot,
            cascading_effects=cascades,
            mitigation_strategy=rule.mitigation_strategy,
        ))

    # Sort by Action Priority first (HIGH > MEDIUM > LOW), then RPN descending
    ap_rank = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}
    modes_out.sort(key=lambda m: (ap_rank[m.action_priority], m.rpn), reverse=True)

    max_rpn = max((m.rpn for m in modes_out), default=0)
    high_ap_count = sum(1 for m in modes_out if m.action_priority == "HIGH")
    med_ap_count = sum(1 for m in modes_out if m.action_priority == "MEDIUM")

    if high_ap_count > 0 or max_rpn >= 120:
        overall: Literal["HIGH", "MEDIUM", "LOW"] = "HIGH"
    elif med_ap_count > 0 or max_rpn >= 80:
        overall = "MEDIUM"
    else:
        overall = "LOW"

    recs: List[str] = []
    for m in modes_out:
        if m.action_priority == "HIGH" or m.rpn >= 120:
            blind_note = " [AIAG-VDA BLIND SPOT CAUGHT: S>=9 despite RPN<120]" if m.rpn_blind_spot_detected else ""
            recs.append(
                f"[AP={m.action_priority} | RPN={m.rpn} | Margin={m.margin_pct}%]{blind_note} "
                f"{m.failure_mode_name}: {m.mitigation_strategy}"
            )

    sysml_lines = [f"constraint def {params.system_name.replace(' ', '_')}_SafetyEnvelope {{"]
    for idx, rule in enumerate(params.rules):
        op = "<=" if rule.mode == "upper_limit" else ">="
        u_comment = f" [{rule.unit}]" if rule.unit else ""
        sysml_lines.append(
            f"  constraint {{ {rule.source_component}.stress_{idx + 1} {op} {rule.limit_value} }} //{u_comment} {rule.failure_mode_name}"
        )
    sysml_lines.append("}")

    return UniversalFMECAResult(
        system_name=params.system_name,
        overall_risk=overall,
        max_rpn=max_rpn,
        high_action_priority_count=high_ap_count,
        blind_spots_caught=blind_spots,
        failure_modes=modes_out,
        cascading_chains=all_cascades,
        mitigation_recommendations=recs,
        sysml_safety_constraints="\n".join(sysml_lines),
    )
