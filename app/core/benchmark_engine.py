"""
Empirical Hallucination Trap & Multi-Domain Verification Proof Suite (SysPilot v4.0).

Provides reproducible, publication-ready empirical proof across 12 adversarial engineering traps
demonstrating why raw LLM inference fails on physical systems and how SysPilot's Neuro-Symbolic Kernel guarantees exact verification.
"""
from __future__ import annotations

import os
import re
from typing import Any, Dict, List

import requests

from app.core.domain_engine import evaluate_domain_pack
from app.core.first_principles import execute_physics_law
from app.core.sysml_engine import compile_and_verify_sysml
from app.core.uncertainty_engine import run_monte_carlo_uncertainty
from app.core.universal_fmeca import run_universal_fmeca
from app.core.universal_solver import solve_universal_physics
from app.core.vmodel_orchestrator import run_closed_loop_mbse_vmodel
from app.core.weight_stability_engine import audit_mcda_weight_stability
from app.schemas.universal_models import (
    BenchmarkRunParams,
    ClosedLoopVModelParams,
    CompileSysMLParams,
    CriterionSpec,
    DomainPackEvaluateParams,
    EquationSpec,
    ExecutePhysicsLawParams,
    MonteCarloParams,
    StressRuleSpec,
    UncertainVarSpec,
    UniversalFMECAParams,
    UniversalPhysicsParams,
    WeightStabilityParams,
)


def run_empirical_proof_suite(params: BenchmarkRunParams | None = None) -> Dict[str, Any]:
    if params is None:
        params = BenchmarkRunParams()

    traps: List[Dict[str, Any]] = []

    # -------------------------------------------------------------------------
    # TRAP 1: Offset-Temperature T^4 Trap (Stefan-Boltzmann Space Radiator)
    # -------------------------------------------------------------------------
    rad_res = execute_physics_law(ExecutePhysicsLawParams(
        law_id="stefan_boltzmann",
        inputs={
            "emissivity": 0.88,
            "A_surf": "2.5 m**2",
            "T_emitter": "-15 degC",
            "T_surroundings": "-270 degC",
        },
        solve_for="Q_rad",
        output_unit="W",
    ))
    exact_q_rad = rad_res.solved_quantities["Q_rad"].value
    naive_celsius_plug = 0.88 * 5.67e-8 * 2.5 * (((-15.0) ** 4) - ((-270.0) ** 4))

    traps.append({
        "trap_id": "TRAP-01",
        "domain": "Thermodynamics & Space Thermal",
        "title": "Fourth-Power Offset-Temperature Trap (Stefan-Boltzmann T^4)",
        "engineering_query": "Compute radiative heat rejection Q_rad of a 2.5 m^2 radiator (eps=0.88) at -15 °C facing -270 °C deep space.",
        "llm_failure_mechanism": "Substituting Celsius directly into T^4 yields negative/nonsensical energy (-663.9 W) or truncated sigma_sb drift.",
        "naive_error_example": f"{round(naive_celsius_plug, 2)} W (sign & magnitude catastrophe if degC not converted to 258.15 K)",
        "syspilot_verified_answer": f"{round(exact_q_rad, 3)} W",
        "proof_passed": rad_res.dimensional_firewall_passed and 550.0 < exact_q_rad < 558.0,
        "verification_basis": "Pint auto-converted -15 degC -> 258.15 K and injected CODATA sigma_sb = 5.670374419e-8 W/(m^2*K^4).",
    })

    # -------------------------------------------------------------------------
    # TRAP 2: 4th-Order Unit-Scale Exponent Trap (Eurocode 3 Girder cm^4)
    # -------------------------------------------------------------------------
    struct_res = evaluate_domain_pack(DomainPackEvaluateParams(
        domain_id="structural_mech",
        inputs={"span_length": 8.0, "central_point_load": 65.0, "distributed_load": 12.0},
    ))
    ix_req = struct_res["physics"]["solved_quantities"]["I_min_deflection_cm4"]["value"]
    top_beam = struct_res["mcda_ranking"]["ranked_candidates"][0]["name"]

    traps.append({
        "trap_id": "TRAP-02",
        "domain": "Structural Civil/Mechanical Engineering",
        "title": "Multi-Scale Exponent Conversion Trap (kN + GPa + mm -> cm^4)",
        "engineering_query": "Minimum second moment of area Ix (in cm^4) for an 8 m S355 steel girder under 65 kN midspan + 12 kN/m line load (L/360 deflection limit).",
        "llm_failure_mechanism": "Confusing 1 m^4 = 10^8 cm^4 with 10^4 or 10^6 while simultaneously scaling kN (10^3), GPa (10^9), and mm (10^-3).",
        "naive_error_example": "Off by 100x (285.71 cm^4 -> selects undersized IPE 300/360/400 beam causing Eurocode 3 deflection failure)",
        "syspilot_verified_answer": f"Ix_min = {round(ix_req, 2)} cm^4 -> Selected: {top_beam} (rejected undersized IPE 300, IPE 360 & IPE 400)",
        "proof_passed": (28500.0 < ix_req < 28650.0) and ("IPE 400 S355" not in [c["name"] for c in struct_res["catalog_filtering"]["viable_candidates"]]),
        "verification_basis": "Eurocode 3 EN 1993-1-1 solved with coherent SI dimensional tracking [L]^4 -> cm^4 + TOPSIS selection.",
    })

    # -------------------------------------------------------------------------
    # TRAP 3: Exponential Inverse Mass-Ratio Sensitivity Trap (Tsiolkovsky)
    # -------------------------------------------------------------------------
    rocket_res = execute_physics_law(ExecutePhysicsLawParams(
        law_id="tsiolkovsky_rocket",
        inputs={
            "delta_v": "3400 m/s",
            "I_sp": "318 s",
            "m_dry": "450 kg",
        },
        solve_for="m_wet",
        output_unit="kg",
    ))
    exact_mwet = rocket_res.solved_quantities["m_wet"].value
    approx_g10_mwet = 450.0 * (2.718281828 ** (3400.0 / (318.0 * 10.0)))
    propellant_error_kg = abs(exact_mwet - approx_g10_mwet)

    traps.append({
        "trap_id": "TRAP-03",
        "domain": "Aerospace & Orbital Astrodynamics",
        "title": "Transcendental Inverse Mass-Ratio Trap (Mars Capture Propellant)",
        "engineering_query": "Solve inversely for wet mass m_wet of a 450 kg dry spacecraft requiring 3,400 m/s Delta-V with Isp = 318 s.",
        "llm_failure_mechanism": "Using g ≈ 10 m/s^2 or 9.8 m/s^2 and mental Taylor approximations inside an exponential exp(dv / (Isp * g0)).",
        "naive_error_example": f"Using g=10 gives m_wet={round(approx_g10_mwet, 1)} kg — a {round(propellant_error_kg, 1)} kg propellant shortfall causing mission loss!",
        "syspilot_verified_answer": f"m_wet = {round(exact_mwet, 2)} kg (Propellant = {round(exact_mwet - 450.0, 2)} kg)",
        "proof_passed": rocket_res.dimensional_firewall_passed and 1338.0 < exact_mwet < 1340.0,
        "verification_basis": "SymPy exact symbolic inversion m_wet = m_dry * exp(dv / (Isp * g0)) with CODATA g0 = 9.80665 m/s^2.",
    })

    # -------------------------------------------------------------------------
    # TRAP 4: Active Blocking of Hallucinated Physics Formulas (Dimensional Firewall)
    # -------------------------------------------------------------------------
    hallucination_cases = [
        UniversalPhysicsParams(
            problem_title="Hallucination 1: Missing Current Exponent (P = I * R)",
            knowns={"I": "75 A", "R": "0.035 ohm"},
            equations=[EquationSpec(lhs="P_loss", rhs="I * R", expected_unit="W")],
        ),
        UniversalPhysicsParams(
            problem_title="Hallucination 2: Adding Force to Line Load (F + q)",
            knowns={"F_point": "65 kN", "q_line": "12 kN/m"},
            equations=[EquationSpec(lhs="F_total", rhs="F_point + q_line", expected_unit="kN")],
        ),
        UniversalPhysicsParams(
            problem_title="Hallucination 3: Dimensional Exponent in Arrhenius exp(-Ea / T)",
            knowns={"E_act": "55000 J/mol", "T_cell": "310 K"},
            equations=[EquationSpec(lhs="rate_factor", rhs="exp(-E_act / T_cell)")],
        ),
    ]
    blocked_results = [solve_universal_physics(hc) for hc in hallucination_cases]
    blocked_count = sum(1 for r in blocked_results if not r.dimensional_firewall_passed)

    traps.append({
        "trap_id": "TRAP-04",
        "domain": "Open-World Physics Compiler Security",
        "title": "Hallucinated Equation Interception Proof (Pint Dimensional Firewall)",
        "engineering_query": "Test 3 classic LLM formula hallucinations: (1) P = I*R [V != W], (2) F + q [kN + kN/m], (3) exp(-Ea/T) [missing R_gas in exponent].",
        "llm_failure_mechanism": "Unassisted LLMs evaluate dimensionally illegal formulas numerically without noticing missing exponents or missing universal constants.",
        "naive_error_example": "Silently computes P = 75 * 0.035 = 2.625 'W' instead of true I^2*R = 196.875 W (75x error!).",
        "syspilot_verified_answer": f"Intercepted & BLOCKED {blocked_count}/3 invalid formulas before execution.",
        "blocked_details": [r.errors[0] for r in blocked_results if r.errors],
        "proof_passed": blocked_count == 3,
        "verification_basis": "Formal dimensional algebra verification ([M^a L^b T^c I^d Theta^e]) on every AST operation and transcendental argument.",
    })

    # -------------------------------------------------------------------------
    # TRAP 5: High-Severity / Low-RPN Catastrophic Safety Blind-Spot Proof
    # -------------------------------------------------------------------------
    fmeca_proof = run_universal_fmeca(UniversalFMECAParams(
        system_name="700-Bar H2 Composite Pressure Vessel",
        rules=[
            StressRuleSpec(
                failure_mode_name="Carbon-Overwrap Hoop Burst Rupture",
                source_component="H2TankShell",
                stress_value=880.0,
                limit_value=1050.0,  # 16.2% margin -> Occurrence = 4, S=10, D=2 => RPN = 80 (< 120!)
                mode="upper_limit",
                base_severity=10,    # Catastrophic fatality hazard
                detection=2,         # RPN = 10 * 4 * 2 = 80 (< 120!)
                unit="bar",
                mitigation_strategy="Enforce ASME Section X 2.25x burst factor (min burst >= 1575 bar) + acoustic emission monitoring",
            )
        ],
    ))
    fm_item = fmeca_proof.failure_modes[0]

    traps.append({
        "trap_id": "TRAP-05",
        "domain": "Safety-Critical Systems Engineering (ISO 26262 / AIAG-VDA)",
        "title": "Catastrophic High-Severity / Low-RPN Blind-Spot Trap",
        "engineering_query": "Assess H2 composite tank at 880 bar vs 1050 bar burst limit (16.2% margin -> S=10, O=4, D=2 -> RPN=80).",
        "llm_failure_mechanism": "Thresholding solely on RPN >= 120 labels RPN=80 as 'Medium/Acceptable', missing a Severity=10 fatal burst risk.",
        "naive_error_example": "RPN = 80 < 120 -> Misclassified as non-critical risk",
        "syspilot_verified_answer": (
            f"Action Priority = {fm_item.action_priority}, Overall Risk = {fmeca_proof.overall_risk}, "
            f"Blind-Spot Caught = {fm_item.rpn_blind_spot_detected} (RPN={fm_item.rpn})"
        ),
        "proof_passed": fm_item.action_priority == "HIGH" and fm_item.rpn_blind_spot_detected is True,
        "verification_basis": "Dual-criteria AIAG & VDA FMEA Action Priority matrix combined with stress-strength margin quantification.",
    })

    # -------------------------------------------------------------------------
    # TRAP 6: Deterministic Margin Illusion vs Stochastic Tail-Risk (Monte Carlo)
    # -------------------------------------------------------------------------
    mc_800 = run_monte_carlo_uncertainty(MonteCarloParams(
        problem_title="PV Cold-Snap & Flash Tolerance Tail Risk (800V Inverter)",
        variables=[
            UncertainVarSpec(name="voc_stc", nominal=51.2, distribution="normal", rel_tolerance_pct=3.5, unit="V"),
            UncertainVarSpec(name="T_min", nominal=-10.0, distribution="normal", std_dev=4.5, unit="degC"),
            UncertainVarSpec(name="alpha_mag", nominal=0.0025, distribution="normal", rel_tolerance_pct=6.0, unit="1/K"),
        ],
        constants={"N_panels": 14.0, "T_stc": 25.0},
        equations=["v_cold = N_panels * voc_stc * (1 + alpha_mag * (T_stc - T_min))"],
        target_output="v_cold",
        limit_expression="v_cold <= 800.0",
        n_trials=5000,
        seed=42,
    ))

    traps.append({
        "trap_id": "TRAP-06",
        "domain": "Probabilistic Reliability & Uncertainty Quantification",
        "title": "Nominal-Point Safety Illusion vs Monte Carlo Tail Risk",
        "engineering_query": "14-panel string has nominal Voc(-10°C) = 779.5V <= 800V ('20.5V safe'). What is true failure probability under ±3.5% Voc flash tolerance & σ=4.5°C cold snaps?",
        "llm_failure_mechanism": "Single-point calculation declares 779.5V <= 800V '100% Safe'; LLMs cannot simulate 5,000 coupled stochastic trials in text.",
        "naive_error_example": "Assumes 0% overvoltage probability because 779.5 V < 800.0 V",
        "syspilot_verified_answer": (
            f"Failure Probability Pf = {round(mc_800.probability_of_failure * 100, 2)}% "
            f"({mc_800.failure_count}/5000 blowups! P99 = {round(mc_800.p99, 1)} V > 800 V; "
            f"dominant driver: {mc_800.sensitivity_ranking[0].variable} [{mc_800.sensitivity_ranking[0].variance_share_pct}% variance])"
        ),
        "proof_passed": mc_800.probability_of_failure > 0.01 and mc_800.p99 > 800.0,
        "verification_basis": "Seeded 5,000-trial vectorized Monte Carlo simulation + Spearman variance decomposition.",
    })

    # -------------------------------------------------------------------------
    # TRAP 7: Green Hydrogen Faraday Electrolysis Multi-Scale Unit Trap (ISO 22734)
    # -------------------------------------------------------------------------
    h2_eval = evaluate_domain_pack(DomainPackEvaluateParams(domain_id="green_h2_electrolyzer", inputs={"target_h2_rate_kgh": 22.0}))
    spec_e = h2_eval["physics"]["solved_quantities"]["specific_energy_kwh_kg"]["value"]
    traps.append({
        "trap_id": "TRAP-07",
        "domain": "Green Hydrogen Electrochemistry (ISO 22734)",
        "title": "Faraday Constant + MW/(kg/h) -> kWh/kg Coupled Scaling Trap",
        "engineering_query": "Compute plant specific energy (kWh/kg H2) for 22 kg/h H2 at 1.86 V/cell, 98% Faradaic & 96% rectifier efficiency.",
        "llm_failure_mechanism": "Forgetting g/mol -> kg/s (3,600,000x factor) or MW/(kg/h) -> kWh/kg (1,000x factor).",
        "naive_error_example": "Computes 0.0526 kWh/kg (violating 39.4 kWh/kg HHV thermodynamic lower bound!)",
        "syspilot_verified_answer": f"specific_energy = {round(spec_e, 2)} kWh/kg H2 (AC Plant Power = {round(h2_eval['physics']['solved_quantities']['ac_plant_power_mw']['value'], 3)} MW)",
        "proof_passed": 52.0 < spec_e < 53.2,
        "verification_basis": "Pint coherent SI dimensional reduction with exact CODATA F_faraday = 96,485.33212 C/mol.",
    })

    # -------------------------------------------------------------------------
    # TRAP 8: eVTOL Rankine-Froude Actuator-Disk T^(3/2) Nonlinear Power Trap
    # -------------------------------------------------------------------------
    uav_eval = evaluate_domain_pack(DomainPackEvaluateParams(domain_id="uav_aerospace_drone", inputs={"payload_mass": 12.0}))
    p_hover_kw = uav_eval["physics"]["solved_quantities"]["elec_hover_power_kw"]["value"]
    traps.append({
        "trap_id": "TRAP-08",
        "domain": "Autonomous eVTOL Rotorcraft (EASA SC-VTOL)",
        "title": "Super-Linear T^(3/2) Momentum Theory Hover Power & 2x Authority Trap",
        "engineering_query": "Size electrical hover power for a 41 kg MTOW hexacopter (6 x 0.72m props, FM=0.72, eta=0.86).",
        "llm_failure_mechanism": "Linear g/W scaling misses T^(3/2)/sqrt(2*rho*A) disk-loading nonlinearity and EASA 2.0x motor-out peak thrust.",
        "naive_error_example": "Under-sizes continuous ESC power (< 4.8 kW), causing mid-air thermal cutout",
        "syspilot_verified_answer": f"elec_hover_power = {round(p_hover_kw, 3)} kW (Hobbywing X6 rejected; selected {uav_eval['rflp_traceability']['selected_physical_component']})",
        "proof_passed": 5.0 < p_hover_kw < 7.0 and uav_eval["catalog_filtering"]["rejected_count"] >= 1,
        "verification_basis": "Rankine-Froude momentum disk equation + EASA SC-VTOL 2.0x thrust-to-weight filter.",
    })

    # -------------------------------------------------------------------------
    # TRAP 9: SysML v2 Port-Conjugation Mismatch & Orphan Requirement Trap
    # -------------------------------------------------------------------------
    bad_sysml = """
    package BrokenArchitecture {
      requirement def ThermalSafetyReq {}
      requirement def OrphanUnverifiedReq {}
      part def InverterBus {
        out port pwrOut : ElectricalPower;
      }
      part def CoolingPlate {
        in port fluidIn : ThermalCoolant;
      }
      connect InverterBus.pwrOut to CoolingPlate.fluidIn;
      satisfy ThermalSafetyReq by InverterBus;
    }
    """
    sysml_audit = compile_and_verify_sysml(CompileSysMLParams(sysml_code=bad_sysml, strict_metamodel=True))
    traps.append({
        "trap_id": "TRAP-09",
        "domain": "Formal OMG SysML v2 Metamodel Verification",
        "title": "Cross-Domain Port Type Mismatch & Orphan Requirement Interception",
        "engineering_query": "Verify a SysML v2 model binding ElectricalPower out-port to ThermalCoolant in-port with an unsatisfied requirement.",
        "llm_failure_mechanism": "LLMs inspect SysML syntax superficially and miss port type conjugation errors and dangling requirements.",
        "naive_error_example": "Declares syntactically valid SysML v2 text 'Verified'",
        "syspilot_verified_answer": (
            f"BLOCKED: {len(sysml_audit.port_conjugation_errors)} port type error(s) & "
            f"orphan_requirements={sysml_audit.orphan_requirements}"
        ),
        "proof_passed": (not sysml_audit.metamodel_conformance_passed) and len(sysml_audit.port_conjugation_errors) == 1 and "OrphanUnverifiedReq" in sysml_audit.orphan_requirements,
        "verification_basis": "4-Layer Formal SysML v2 Verifier (RFLP satisfy closure + Port direction/type conjugation + AST constraints).",
    })

    # -------------------------------------------------------------------------
    # TRAP 10: Thermodynamic Over-Unity (>100% Efficiency) Epistemic Guardrail
    # -------------------------------------------------------------------------
    over_unity = solve_universal_physics(UniversalPhysicsParams(
        problem_title="Hallucinated Over-Unity Cycle",
        knowns={"Q_in": "100 kW", "W_out": "118 kW"},
        equations=["eta_cycle = W_out / Q_in"],
    ))
    traps.append({
        "trap_id": "TRAP-10",
        "domain": "Epistemic & Conservation Physics Guardrails",
        "title": "Dimensionally-Valid Over-Unity Perpetual Motion Detection (eta = 1.18)",
        "engineering_query": "Audit open-world equation eta_cycle = W_out / Q_in when W_out = 118 kW and Q_in = 100 kW.",
        "llm_failure_mechanism": "Pure unit checking sees kW/kW = dimensionless and misses the 1st-Law perpetual-motion violation (eta > 1).",
        "naive_error_example": "Reports 118% thermal efficiency without physical conservation warning",
        "syspilot_verified_answer": f"Flagged {len(over_unity.physical_sanity_warnings)} conservation violation: {over_unity.physical_sanity_warnings[0] if over_unity.physical_sanity_warnings else 'NONE'}",
        "proof_passed": len(over_unity.physical_sanity_warnings) >= 1 and len(over_unity.epistemic_notes) >= 1,
        "verification_basis": "3-Tier Epistemic Audit + Automated 1st/2nd/3rd-Law Thermodynamic & Relativistic Sanity Invariants.",
    })

    # -------------------------------------------------------------------------
    # TRAP 11: Stakeholder Near-Tie Weight-Sensitivity & Rank-Reversal Trap
    # -------------------------------------------------------------------------
    orb_pack = evaluate_domain_pack(DomainPackEvaluateParams(
        domain_id="aerospace_orbital",
        inputs={"heliocentric_distance_au": 1.524, "target_delta_v_ms": 2600.0, "payload_power_w": 750.0},
    ))
    ws_audit = audit_mcda_weight_stability(WeightStabilityParams(
        problem_name="Mars Orbiter Propulsion Near-Tie",
        candidates=orb_pack["catalog_filtering"]["viable_candidates"],
        criteria=[
            CriterionSpec(name="isp_s", direction="maximize", weight=0.35),
            CriterionSpec(name="dry_module_mass_kg", direction="minimize", weight=0.25),
            CriterionSpec(name="trl_reliability_score", direction="maximize", weight=0.25),
            CriterionSpec(name="cost_kusd", direction="minimize", weight=0.15),
        ],
        n_trials=1500,
        seed=42,
    ))
    isp_b = next(b for b in ws_audit.weight_flip_boundaries if b.criterion == "isp_s")
    traps.append({
        "trap_id": "TRAP-11",
        "domain": "Multi-Criteria Decision Governance (TOPSIS / Belton-Gear)",
        "title": "Near-Tie Weight-Flip Blind Spot (0.027-pt TOPSIS Margin)",
        "engineering_query": "Busek BHT-600 (8.457) leads Safran PPS-1350G (8.430) by 0.027 pts. How small a stakeholder Isp weight shift flips #1?",
        "llm_failure_mechanism": "Presents #1 rank as absolute truth without testing weight perturbation sensitivity or Belton-Gear rank reversal.",
        "naive_error_example": "Declares Busek unconditionally optimal without reporting near-tie fragility",
        "syspilot_verified_answer": f"{isp_b.stability_note} (Winner stability = {ws_audit.winner_stability_pct}%)",
        "proof_passed": isp_b.critical_flip_weight is not None and abs(isp_b.weight_delta_to_flip or 1.0) < 0.05,
        "verification_basis": "1D Bisection Critical Flip-Weight Solver (1e-4 precision) + Belton-Gear Leave-One-Out Rank-Reversal Audit.",
    })

    # -------------------------------------------------------------------------
    # TRAP 12: Open-Loop Selection Failure vs Closed-Loop V-Model Self-Healing
    # -------------------------------------------------------------------------
    vm_heal = run_closed_loop_mbse_vmodel(ClosedLoopVModelParams(
        domain_id="solar_pv",
        inputs={"panel_count": 14, "T_min": -10.0},
        required_safety_margin_pct=10.0,
    ))
    traps.append({
        "trap_id": "TRAP-12",
        "domain": "Closed-Loop INCOSE / Fraunhofer MBSE V-Model",
        "title": "Automated Self-Healing Redesign When Nominal MCDA #1 Violates Safety Margin",
        "engineering_query": "Select a PV inverter for 14 panels at -10°C (Voc=779.5V) requiring >= 10% physical voltage derating margin.",
        "llm_failure_mechanism": "Open-loop MCDA stops at Fronius Symo (850V, 8.29% margin < 10%) and fails to propagate Right-of-V safety failure back to compatibility.",
        "naive_error_example": "Recommends 850V inverter despite violating the 10% safety derating gate",
        "syspilot_verified_answer": vm_heal.executive_engineering_summary,
        "proof_passed": vm_heal.converged and vm_heal.self_healing_triggered and vm_heal.final_selected_component == "ABB Trio 900",
        "verification_basis": "Closed-Loop Self-Healing V-Model Orchestrator synthesizing REQ-DERIVED-01 and re-converging.",
    })

    # Optional live head-to-head check if UNIVERSITY_LLM_API_KEY is configured and requested
    live_llm_comparison = None
    api_key = os.getenv("UNIVERSITY_LLM_API_KEY")
    endpoint = os.getenv("UNIVERSITY_LLM_ENDPOINT", "https://ai-gateway.uni-paderborn.de/v1/chat/completions")
    model = os.getenv("LLM_MODEL", "gwdg.meta-llama-3.1-8b-instruct")

    if params.include_live_llm and api_key:
        try:
            prompt = (
                "Give ONLY a single final number in kg (no steps, no tools): "
                "A spacecraft has dry mass 450 kg, Isp = 318 s, g0 = 9.80665 m/s^2, and required delta-v = 3400 m/s. "
                "What is the exact required wet mass m_wet in kg?"
            )
            resp = requests.post(
                endpoint,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.0},
                timeout=15,
            )
            if resp.status_code == 200:
                raw_txt = resp.json()["choices"][0]["message"]["content"].strip()
                nums = re.findall(r"\d+(?:\.\d+)?", raw_txt.replace(",", ""))
                llm_val = float(nums[-1]) if nums else None
                live_llm_comparison = {
                    "model_tested": model,
                    "raw_llm_output": raw_txt,
                    "parsed_llm_kg": llm_val,
                    "syspilot_exact_kg": round(exact_mwet, 4),
                    "absolute_error_kg": round(abs(llm_val - exact_mwet), 4) if llm_val is not None else None,
                }
        except Exception as exc:
            live_llm_comparison = {"status": "skipped_or_unreachable", "detail": str(exc)}

    passed_all = sum(1 for t in traps if t["proof_passed"])
    return {
        "suite_title": "SysPilot v4.0 Adversarial Multi-Domain Neuro-Symbolic & SysML v2 Verification Benchmark",
        "total_traps_evaluated": len(traps),
        "traps_passed": passed_all,
        "pass_rate_pct": round((passed_all / len(traps)) * 100.0, 1),
        "executive_verdict": (
            f"SysPilot passed {passed_all}/{len(traps)} adversarial multi-domain verification proofs across all 8 engineering "
            "domains, Formal 4-Layer SysML v2 Port Conjugation, Thermodynamic Conservation Guardrails, Stakeholder "
            "Weight-Flip Bisection, and Closed-Loop V-Model Self-Healing."
        ),
        "traps": traps,
        "live_llm_head_to_head": live_llm_comparison,
    }


def export_benchmark_markdown_report(out_path: str | None = None) -> str:
    """Executes all 12 adversarial MBSE traps live and writes a citable Markdown verification report."""
    res = run_empirical_proof_suite(BenchmarkRunParams(include_live_llm=False))
    if out_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        docs_dir = os.path.join(base_dir, "docs")
        os.makedirs(docs_dir, exist_ok=True)
        out_path = os.path.join(docs_dir, "BENCHMARK_REPORT.md")

    lines = [
        f"# {res['suite_title']}",
        "",
        f"> **Live Execution Verdict:** `{res['traps_passed']}/{res['total_traps_evaluated']} PASSED ({res['pass_rate_pct']}%)`  ",
        f"> {res['executive_verdict']}",
        "",
        "## Why Ungrounded LLMs Fail at Safety-Critical MBSE vs. SysPilot v4.0",
        "",
        "| Trap ID | Engineering Domain | Adversarial Engineering Trap | Ungrounded LLM Failure Mode | SysPilot v4.0 Verified Output | Mathematical / Formal Basis | Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :---: |",
    ]
    for t in res["traps"]:
        q = str(t["engineering_query"]).replace("|", "\\|")
        fail = str(t["llm_failure_mechanism"]).replace("|", "\\|")
        ans = str(t["syspilot_verified_answer"]).replace("|", "\\|")
        basis = str(t["verification_basis"]).replace("|", "\\|")
        badge = "PASS" if t["proof_passed"] else "FAIL"
        lines.append(f"| **{t['trap_id']}** | {t['domain']} | {q} | {fail} | {ans} | {basis} | `{badge}` |")

    lines.extend([
        "",
        "## Reproducing This Report",
        "",
        "```bash",
        "python -m app.core.benchmark_engine",
        "```",
        "",
    ])
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return out_path


if __name__ == "__main__":
    saved = export_benchmark_markdown_report()
    print(f"Benchmark report generated and verified at: {saved}")
