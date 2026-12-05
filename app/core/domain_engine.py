"""
Universal End-to-End MBSE Domain Pack Execution Engine (SysPilot v3.0).

Executes any declarative Domain Pack (`solar_pv`, `battery_ess`, `ev_robotics_drive`,
`structural_mech`, `thermal_fluid`, `aerospace_orbital`, or custom packs) through:
  1. Pint Dimensional Firewall + SymPy/SciPy Physics Solver
  2. Declarative PLM Catalog Constraint Filtering
  3. TOPSIS + WSM + Exact Pareto Frontier Multi-Objective Optimization
  4. Physics-Margin Quantitative FMECA + AIAG-VDA Action Priority + Cascading Faults
  5. Executable SysML v2 Package + Dynamic RFLP Traceability Matrix
"""
from __future__ import annotations

import math
from typing import Any, Dict, List

from app.core.safe_expr import safe_eval_expr
from app.core.universal_fmeca import run_universal_fmeca
from app.core.universal_mcda import run_universal_mcda
from app.core.universal_solver import parse_quantity, solve_universal_physics
from app.domains.registry import get_domain_pack, normalize_domain_inputs
from app.schemas.universal_models import (
    CriterionSpec,
    DomainPackEvaluateParams,
    EquationSpec,
    PortConnectionSpec,
    QuantityInput,
    StressRuleSpec,
    UniversalFMECAParams,
    UniversalMCDAParams,
    UniversalPhysicsParams,
)


class _DotScope:
    def __init__(self, data: Dict[str, Any]):
        self._data = data

    def __getattr__(self, key: str) -> Any:
        if key in self._data:
            return self._data[key]
        raise AttributeError(f"Key '{key}' not found in scope {list(self._data.keys())}")


def _format_template(tpl: str, sys_vals: Dict[str, Any], comp_vals: Dict[str, Any]) -> str:
    return tpl.format(sys=_DotScope(sys_vals), comp=_DotScope(comp_vals))


def evaluate_domain_pack(params: DomainPackEvaluateParams) -> Dict[str, Any]:
    pack = get_domain_pack(params.domain_id)

    # 1. Merge user overrides with pack default_inputs while preserving physical units
    knowns: Dict[str, Any] = {}
    numeric_sys_scope: Dict[str, Any] = {}
    def_inputs = pack.get("default_inputs", {})
    resolved_inputs = normalize_domain_inputs(params.domain_id, params.inputs, def_inputs)

    for k, default_spec in def_inputs.items():
        def_unit = default_spec.get("unit", "dimensionless")
        if k in resolved_inputs:
            raw_override = resolved_inputs[k]
            if isinstance(raw_override, (int, float)):
                knowns[k] = QuantityInput(value=float(raw_override), unit=def_unit)
                numeric_sys_scope[k] = round(float(raw_override), 4)
            else:
                q_parsed = parse_quantity(raw_override)
                q_in_def = q_parsed.to(def_unit)
                knowns[k] = QuantityInput(value=float(q_in_def.magnitude), unit=def_unit)
                numeric_sys_scope[k] = round(float(q_in_def.magnitude), 4)
        else:
            knowns[k] = QuantityInput(value=float(default_spec["value"]), unit=def_unit)
            numeric_sys_scope[k] = round(float(default_spec["value"]), 4)

    # 2. Solve governing physics equations with Pint Dimensional Firewall
    eq_specs = [EquationSpec(**eq) for eq in pack.get("equations", [])]
    phys_res = solve_universal_physics(
        UniversalPhysicsParams(
            problem_title=f"{pack['name']} — Physics Sizing",
            domain=params.domain_id,
            knowns=knowns,
            equations=eq_specs,
        ),
        tier_label=f"Tier-1 Certified Domain Pack ({pack['standard']})",
    )

    if not phys_res.dimensional_firewall_passed:
        raise ValueError(f"Domain pack physics failed dimensional check: {phys_res.errors}")

    for var_name, sq in phys_res.solved_quantities.items():
        numeric_sys_scope[var_name] = round(sq.value, 2)

    # 3. Filter PLM catalog deterministically against all catalog_constraints
    viable_candidates: List[Dict[str, Any]] = []
    rejected_candidates: List[Dict[str, Any]] = []
    safe_eval_base = {
        "__builtins__": {},
        "abs": abs,
        "min": min,
        "max": max,
        "sqrt": math.sqrt,
        "exp": math.exp,
        "log": math.log,
        "pi": math.pi,
    }

    for comp in pack.get("catalog", []):
        eval_ns = {**safe_eval_base, "sys": _DotScope(numeric_sys_scope), "comp": _DotScope(comp)}
        rejected_entry = None
        for c_rule in pack.get("catalog_constraints", []):
            passed = bool(safe_eval_expr(c_rule["expression"], eval_ns))
            if not passed:
                rejected_entry = {
                    "name": comp["name"],
                    "rejection_type": c_rule["rejection_type"],
                    "constraint_failed": c_rule["expression"],
                    "reason": _format_template(c_rule["reason"], numeric_sys_scope, comp),
                    "specs": comp,
                }
                break
        if rejected_entry is not None:
            rejected_candidates.append(rejected_entry)
        else:
            viable_candidates.append(comp)

    # 4. Run TOPSIS + WSM + Pareto Frontier across viable candidates
    mcda_summary = None
    selected_comp = None
    if viable_candidates:
        criteria_specs: List[CriterionSpec] = []
        for c_def in pack.get("mcda_criteria", []):
            w = c_def["weight"]
            if params.weights:
                for user_k, user_w in params.weights.items():
                    if user_k.lower() in c_def["name"].lower() or c_def["name"].lower() in user_k.lower():
                        w = float(user_w)
                        break
            criteria_specs.append(CriterionSpec(
                name=c_def["name"],
                direction=c_def["direction"],
                weight=max(1e-6, float(w)),
                unit=c_def.get("unit", ""),
            ))

        mcda_res = run_universal_mcda(UniversalMCDAParams(
            problem_name=f"{pack['name']} — {pack['component_category']} Trade-Off",
            candidates=viable_candidates,
            criteria=criteria_specs,
            method=params.mcda_method,
        ))
        mcda_summary = mcda_res.model_dump()
        top_name = mcda_res.ranked_candidates[0].name
        selected_comp = next(c for c in viable_candidates if c["name"] == top_name)
    elif pack.get("catalog"):
        selected_comp = pack["catalog"][0]

    # 5. Quantitative Physics-Margin FMECA + AIAG-VDA AP + Cascading Faults on selected architecture
    fmeca_summary = None
    if selected_comp is not None and pack.get("fmeca_rules"):
        eval_ns = {**safe_eval_base, "sys": _DotScope(numeric_sys_scope), "comp": _DotScope(selected_comp)}
        stress_rules: List[StressRuleSpec] = []
        for f_rule in pack["fmeca_rules"]:
            s_val = float(safe_eval_expr(f_rule["stress_expr"], eval_ns))
            l_val = float(safe_eval_expr(f_rule["limit_expr"], eval_ns))
            stress_rules.append(StressRuleSpec(
                failure_mode_name=f_rule["failure_mode_name"],
                source_component=f_rule["source_component"],
                affected_port=f_rule.get("affected_port"),
                stress_value=round(s_val, 4),
                limit_value=round(l_val, 4),
                mode=f_rule["mode"],
                base_severity=int(f_rule["base_severity"]),
                detection=int(f_rule["detection"]),
                unit=f_rule.get("unit", ""),
                mitigation_strategy=f_rule["mitigation"],
            ))
        port_conns = [PortConnectionSpec(**pc) for pc in pack.get("port_connections", [])]
        fmeca_res = run_universal_fmeca(UniversalFMECAParams(
            system_name=f"{pack['name']} ({selected_comp['name']})",
            rules=stress_rules,
            connections=port_conns,
        ))
        fmeca_summary = fmeca_res.model_dump()

    # 6. Dynamic RFLP Traceability Matrix + SysML v2 Package
    rflp_rows: List[Dict[str, str]] = []
    md_lines = [
        "| Trace ID | Requirements (R) | Functional (F) | Logical (L) | Physical (P) | Verification Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    comp_label = selected_comp["name"] if selected_comp else "NONE (0 Viable)"
    status_tag = (
        f"Verified ({params.mcda_method.upper()} #1, FMECA Risk={fmeca_summary['overall_risk']}, Max RPN={fmeca_summary['max_rpn']})"
        if viable_candidates and fmeca_summary
        else ("Verified" if viable_candidates else "UNSATISFIED — 0 Viable Catalog Components")
    )

    for tpl in pack.get("rflp_templates", []):
        req_txt = _format_template(tpl["requirement"], numeric_sys_scope, selected_comp or {})
        phys_txt = (
            _format_template(tpl["physical_template"], numeric_sys_scope, selected_comp or {"name": comp_label})
            if "physical_template" in tpl and selected_comp
            else f"{comp_label} ({pack['component_category']})"
        )
        row = {
            "trace_id": tpl["trace_id"],
            "requirement": req_txt,
            "functional": tpl["functional"],
            "logical": tpl["logical"],
            "physical": phys_txt,
            "verification_status": status_tag,
        }
        rflp_rows.append(row)
        md_lines.append(
            f"| {row['trace_id']} | {row['requirement']} | {row['functional']} | {row['logical']} | {row['physical']} | {row['verification_status']} |"
        )

    safe_comp_id = comp_label.replace(" ", "_").replace("-", "_")
    sysml_pkg = [
        f"package SysPilot_{params.domain_id.upper()}_Architecture {{",
        f"  doc /* Standard: {pack['standard']} | Selected Physical Part: {comp_label} */",
        "  part def EngineeredSystem {",
    ]
    for k_var, sq in phys_res.solved_quantities.items():
        sysml_pkg.append(f"    attribute {k_var} : Real = {round(sq.value, 4)}; // [{sq.unit}]")
    if selected_comp:
        sysml_pkg.append(f'    attribute selectedComponent : String = "{comp_label}";')
    sysml_pkg.append("  }")
    for tpl in pack.get("rflp_templates", []):
        logical_head = tpl["logical"].split("->")[0].split("+")[0].strip().replace(" ", "_")
        sysml_pkg.append(f"  allocate LogicalDef.{logical_head} to PhysicalDef.{safe_comp_id};")
    sysml_pkg.append("}")

    return {
        "domain_id": params.domain_id,
        "domain_name": pack["name"],
        "standard": pack["standard"],
        "physics": phys_res.model_dump(),
        "catalog_filtering": {
            "viable_count": len(viable_candidates),
            "rejected_count": len(rejected_candidates),
            "viable_candidates": viable_candidates,
            "rejected_candidates": rejected_candidates,
        },
        "mcda_ranking": mcda_summary,
        "fmeca_safety": fmeca_summary,
        "rflp_traceability": {
            "selected_physical_component": comp_label,
            "rows": rflp_rows,
            "markdown_table": "\n".join(md_lines),
        },
        "sysml_v2_package": "\n".join(sysml_pkg),
    }
