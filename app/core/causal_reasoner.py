"""
Universal First-Principles Causal Reasoning & Symbolic Elasticity Engine (SysPilot v3.0).

Designed specifically to give Claude Desktop (MCP) and ChatGPT (OpenAPI Actions) mathematically
irrefutable causal explanations ("THE WHY") for any phenomenon or system in the universe:
  1. Verifies dimensional homogeneity across every equation via Pint ([M^a L^b T^c I^d Theta^e]).
  2. Composes intermediate equations into a single closed-form symbolic law via SymPy.
  3. Symbolically differentiates the target variable wrt every fundamental input to derive exact
     logarithmic scaling exponents (e.g., P ~ v^3, Q ~ T^4, S ~ r^-2, F_grav ~ M*m/r^2).
  4. Evaluates exact +10% perturbation responses & checks physical feasibility limits.
  5. Emits a human- and LLM-readable Deductive Proof Certificate.
"""
from __future__ import annotations

from typing import Dict, List

import sympy as sp

from app.core.universal_solver import (
    PHYSICAL_CONSTANTS,
    Q_,
    _extract_symbols,
    _normalize_expr_syntax,
    parse_quantity,
    solve_universal_physics,
)
from app.schemas.universal_models import (
    CausalFactorElasticity,
    CausalProofParams,
    CausalProofResult,
    EquationSpec,
    UniversalPhysicsParams,
)


def reason_and_prove_universe(params: CausalProofParams) -> CausalProofResult:
    # 1. Build EquationSpec list with expected_units and run Pint + numerical solver
    eq_specs: List[EquationSpec] = []
    ordered_lhs: List[str] = []
    raw_pairs: List[tuple[str, str]] = []

    for eq_str in params.equations:
        if "=" not in eq_str:
            raise ValueError(f"Equation '{eq_str}' must have 'lhs = rhs' format.")
        lhs, rhs = eq_str.split("=", 1)
        lhs_c, rhs_c = lhs.strip(), rhs.strip()
        ordered_lhs.append(lhs_c)
        raw_pairs.append((lhs_c, rhs_c))
        eq_specs.append(EquationSpec(
            lhs=lhs_c,
            rhs=rhs_c,
            expected_unit=params.expected_units.get(lhs_c),
        ))

    phys = solve_universal_physics(
        UniversalPhysicsParams(
            problem_title=params.question_or_hypothesis,
            domain=params.domain,
            knowns=params.knowns,
            equations=eq_specs,
            constraints=params.constraints,
        ),
        tier_label="Universal Causal & Symbolic Proof Verified",
    )

    target_var = params.target_variable or ordered_lhs[-1]

    if not phys.dimensional_firewall_passed or target_var not in phys.solved_quantities:
        return CausalProofResult(
            question_or_hypothesis=params.question_or_hypothesis,
            domain=params.domain,
            dimensional_firewall_passed=phys.dimensional_firewall_passed,
            closed_form_symbolic_law="BLOCKED BY DIMENSIONAL FIREWALL",
            target_variable=target_var,
            target_value_formatted="INVALID (Dimensional Mismatch)",
            dominant_causal_driver="NONE — Fix dimensional error in equation",
            causal_elasticities=[],
            solved_quantities=phys.solved_quantities,
            constraint_results=phys.constraint_results,
            constants_injected=phys.constants_injected,
            deductive_proof_certificate=(
                "DEDUCTIVE PROOF ABORTED — DIMENSIONAL FIREWALL VIOLATION:\n"
                + "\n".join(f"  - {e}" for e in phys.errors)
            ),
            errors=phys.errors,
        )

    # 2. Construct closed-form symbolic expression in SymPy by substituting upstream equations
    all_syms_names = set(params.knowns.keys()) | set(ordered_lhs)
    for l_s, r_s in raw_pairs:
        all_syms_names.update(_extract_symbols(r_s))

    sym_table: Dict[str, sp.Symbol] = {
        name: sp.Symbol(name, positive=True, real=True) for name in all_syms_names
    }
    sympy_locals = {
        **sym_table,
        "sqrt": sp.sqrt,
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "asin": sp.asin,
        "acos": sp.acos,
        "atan": sp.atan,
        "exp": sp.exp,
        "ln": sp.log,
        "log": sp.log,
        "log10": lambda x: sp.log(x, 10),
        "abs": sp.Abs,
    }

    expr_by_lhs: Dict[str, sp.Expr] = {}
    for l_s, r_s in raw_pairs:
        parsed_rhs = sp.sympify(_normalize_expr_syntax(r_s), locals=sympy_locals)
        # Substitute any already-defined intermediate LHS expressions
        if expr_by_lhs:
            parsed_rhs = parsed_rhs.subs({sym_table[k]: v for k, v in expr_by_lhs.items()})
        expr_by_lhs[l_s] = sp.simplify(parsed_rhs)

    closed_target_expr = expr_by_lhs.get(target_var, sym_table[target_var])
    closed_law_str = f"{target_var} = {closed_target_expr}"

    # 3. Build SI base-unit numerical map for all fundamental inputs + injected constants
    si_subs: Dict[sp.Symbol, float] = {}
    user_input_vars: List[str] = []

    for k_name, raw_v in params.knowns.items():
        q = parse_quantity(raw_v)
        si_mag = float(q.to_base_units().magnitude)
        if k_name in sym_table:
            si_subs[sym_table[k_name]] = si_mag
            user_input_vars.append(k_name)

    for sym_name, sym_obj in sym_table.items():
        if sym_obj not in si_subs and sym_name in PHYSICAL_CONSTANTS:
            mag, u_str, _ = PHYSICAL_CONSTANTS[sym_name]
            si_subs[sym_obj] = float(Q_(mag, u_str).to_base_units().magnitude)

    target_si_val = float(closed_target_expr.subs(si_subs).evalf())

    # 4. Derive Symbolic Partial Derivatives & Logarithmic Scaling Elasticities wrt each user input
    elasticities: List[CausalFactorElasticity] = []
    free_syms_in_target = {s.name for s in closed_target_expr.free_symbols}

    for var_name in user_input_vars:
        if var_name not in free_syms_in_target:
            continue
        x_sym = sym_table[var_name]
        x_val = si_subs[x_sym]

        d_ydx = sp.simplify(sp.diff(closed_target_expr, x_sym))
        sym_elasticity_expr = sp.simplify((d_ydx * x_sym) / closed_target_expr)
        num_elast = float(sym_elasticity_expr.subs(si_subs).evalf()) if abs(target_si_val) > 1e-30 else 0.0

        # Exact +10% perturbation impact in SI
        perturbed_subs = dict(si_subs)
        perturbed_subs[x_sym] = x_val * 1.10
        y_plus10 = float(closed_target_expr.subs(perturbed_subs).evalf())
        pct_change_10 = ((y_plus10 - target_si_val) / abs(target_si_val) * 100.0) if abs(target_si_val) > 1e-30 else 0.0

        direction_word = "increases" if num_elast >= 0 else "decreases"
        interp = (
            f"Scaling elasticity = {round(num_elast, 3)} (symbolic exponent: {sym_elasticity_expr}): "
            f"a +10% increase in '{var_name}' {direction_word} '{target_var}' by {round(pct_change_10, 2)}%."
        )

        elasticities.append(CausalFactorElasticity(
            input_variable=var_name,
            symbolic_partial_derivative=str(d_ydx),
            symbolic_scaling_exponent=str(sym_elasticity_expr),
            numerical_elasticity=round(num_elast, 4),
            plus_10pct_impact_pct=round(pct_change_10, 2),
            causal_interpretation=interp,
        ))

    elasticities.sort(key=lambda e: abs(e.numerical_elasticity), reverse=True)
    dominant = (
        f"{elasticities[0].input_variable} (elasticity {elasticities[0].numerical_elasticity}, "
        f"symbolic scaling: {elasticities[0].symbolic_scaling_exponent})"
        if elasticities
        else "Constant / Invariant Expression"
    )

    sq_target = phys.solved_quantities[target_var]
    formatted_ans = f"{sq_target.value} {sq_target.unit} (SI: {sq_target.si_value} {sq_target.si_unit})"

    # 5. Assemble Deductive Proof Certificate for Claude / ChatGPT
    cert = [
        "================================================================",
        "SYSPILOT DEDUCTIVE FIRST-PRINCIPLES PROOF CERTIFICATE",
        "================================================================",
        f"1. QUESTION / HYPOTHESIS: {params.question_or_hypothesis}",
        f"2. DIMENSIONAL FIREWALL:  PASSED ({len(phys.dimensional_checks)} equations dimensionally homogeneous)",
        f"3. CLOSED-FORM LAW:       {closed_law_str}",
        f"4. EXACT RESULT:          {target_var} = {formatted_ans}",
        f"5. DOMINANT CAUSAL CAUSE: {dominant}",
        "6. SYMBOLIC SCALING & SENSITIVITY BREAKDOWN (THE MATHEMATICAL 'WHY'):",
    ]
    for idx, el in enumerate(elasticities, 1):
        cert.append(f"   [{idx}] {el.causal_interpretation}")
    if phys.constants_injected:
        cert.append("7. UNIVERSAL CODATA/IAU CONSTANTS INJECTED:")
        for c_str in phys.constants_injected:
            cert.append(f"   - {c_str}")
    if phys.constraint_results:
        cert.append("8. PHYSICAL FEASIBILITY & LIMIT CHECKS:")
        for cr in phys.constraint_results:
            cert.append(f"   - {cr.detail}")
    cert.append("================================================================")

    return CausalProofResult(
        question_or_hypothesis=params.question_or_hypothesis,
        domain=params.domain,
        dimensional_firewall_passed=True,
        closed_form_symbolic_law=closed_law_str,
        target_variable=target_var,
        target_value_formatted=formatted_ans,
        dominant_causal_driver=dominant,
        causal_elasticities=elasticities,
        solved_quantities=phys.solved_quantities,
        constraint_results=phys.constraint_results,
        constants_injected=phys.constants_injected,
        deductive_proof_certificate="\n".join(cert),
    )
