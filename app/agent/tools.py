import json
from typing import Any, Dict, List, Type
from pydantic import BaseModel

from app.schemas.models import (
    EnvironmentParams,
    TradeOffParams,
    FailureModeParams,
    SysMLRequest,
    DecisionLogParams,
    SensitivityParams,
    DecisionReportParams,
    RFLPTraceabilityParams,
)
from app.schemas.universal_models import (
    AuditVerificationParams,
    BenchmarkRunParams,
    CausalProofParams,
    ClosedLoopVModelParams,
    CompileSysMLParams,
    CustomPLMBOMParams,
    DomainDiscoveryParams,
    DomainPackEvaluateParams,
    ExecutePhysicsLawParams,
    FirstPrinciplesQueryParams,
    MonteCarloParams,
    SystemSynthesisParams,
    UniversalFMECAParams,
    UniversalMCDAParams,
    UniversalPhysicsParams,
    VisualCockpitParams,
    WeightStabilityParams,
)
from app.core.causal_reasoner import reason_and_prove_universe
from app.core.plm_bom_engine import evaluate_custom_plm_bom
from app.core.weight_stability_engine import audit_mcda_weight_stability
from app.core.vmodel_orchestrator import generate_visual_mbse_cockpit, run_closed_loop_mbse_vmodel
from app.core.physics_engine import evaluate_compatibility
from app.core.mcda_engine import run_mcda_tradeoff
from app.core.failure_engine import analyze_failure_modes
from app.core.sysml_engine import generate_sysml, compile_and_verify_sysml
from app.core.decision_log import record_decision, get_decision_log, verify_audit_chain
from app.core.sensitivity_engine import run_sensitivity_analysis
from app.core.report_engine import generate_decision_report, generate_rflp_traceability_matrix
from app.core.universal_solver import solve_universal_physics
from app.core.first_principles import query_first_principles, execute_physics_law
from app.domains.registry import discover_domains
from app.core.domain_engine import evaluate_domain_pack
from app.core.universal_mcda import run_universal_mcda, synthesize_system_architecture
from app.core.universal_fmeca import run_universal_fmeca
from app.core.uncertainty_engine import run_monte_carlo_uncertainty
from app.core.benchmark_engine import run_empirical_proof_suite


def compare_deterministic_vs_llm(params: EnvironmentParams) -> Dict[str, Any]:
    """Runs deterministic IEC 62548 compatibility calculation and contrasts it with unverified LLM inference."""
    result = evaluate_compatibility(params)
    pv = params.pv_module
    return {
        "question": f"What is the cold string voltage for {params.panel_count} panels at {params.min_temp_c}C?",
        "syspilot_voltage": result.calculated_string_voltage,
        "v_mpp_min": result.v_mpp_min,
        "formula": f"V = {params.panel_count} x {pv.voc_stc} x (1 + ({params.min_temp_c} - 25) x {pv.temp_coef_voc})",
        "standard": "IEC 62548",
        "viable_inverters": len(result.viable_candidates),
        "syspilot_deterministic": {
            "voltage": result.calculated_string_voltage,
            "v_mpp_min": result.v_mpp_min,
            "formula": f"V = {params.panel_count} x {pv.voc_stc} x (1 + ({params.min_temp_c} - 25) x {pv.temp_coef_voc})",
            "standard": "IEC 62548",
            "constants_used": {
                "pv_module": pv.model_name,
                "Voc_STC": pv.voc_stc,
                "Vmp_STC": pv.vmp_stc,
                "temp_coef_voc": pv.temp_coef_voc,
                "temp_coef_vmp": pv.temp_coef_vmp,
                "T_STC": 25.0,
            },
            "viable_inverters": len(result.viable_candidates),
            "rejected_inverters": result.rejected_count,
            "reproducible": True,
            "traceable": True,
            "auditable": True,
        },
        "llm_risks": [
            "Wrong Voc value",
            "Wrong temperature coefficient",
            "Arithmetic errors",
            "No PLM catalog",
            "No audit trail",
        ],
        "llm_without_plugin": {
            "would_need_to": "Guess or approximate the voltage from training data",
            "risks": [
                "Wrong Voc value (varies by panel manufacturer)",
                "Wrong or missing temperature coefficient",
                "Arithmetic errors in multiplication",
                "No PLM catalog access — cannot verify inverter compatibility",
                "No audit trail — impossible to trace how the number was derived",
                "Different answer each time — not reproducible",
            ],
            "reproducible": False,
            "traceable": False,
            "auditable": False,
        },
        "verdict": (
            f"SysPilot computed {result.calculated_string_voltage}V using IEC 62548 with verified constants. "
            f"An LLM without this plugin would guess with no traceability."
        ),
    }


def _generate_report_dict(params: DecisionReportParams) -> Dict[str, Any]:
    report = generate_decision_report(params.limit)
    return {
        "report_text": report.report_text,
        "total_decisions": report.total_decisions,
        "rflp_summary": report.rflp_summary,
    }


TOOL_REGISTRY: Dict[str, Dict[str, Any]] = {
    # =========================================================================
    # UNIVERSAL NEURO-SYMBOLIC MBSE v3.5 TOOLS (ALL ENGINEERING DOMAINS)
    # =========================================================================
    "run_closed_loop_mbse_vmodel": {
        "model": ClosedLoopVModelParams,
        "description": (
            "MASTER CLOSED-LOOP MBSE V-MODEL TOOL: Call this FIRST whenever designing, sizing, selecting, or verifying "
            "an engineered system in any of the 8 certified domains ('solar_pv', 'battery_ess', 'ev_robotics_drive', "
            "'structural_mech', 'thermal_fluid', 'aerospace_orbital', 'uav_aerospace_drone', 'green_h2_electrolyzer'). "
            "Executes the complete Systems Engineering V-Model: (1) Pint/SymPy Requirements & Physics, (2) PLM Compatibility "
            "Analysis, (3) TOPSIS/Pareto Trade-Off + Stakeholder Weight-Stability & Rank-Reversal Audit, (4) AIAG-VDA FMECA + "
            "3,000-Trial Monte Carlo Reliability, (5) AUTOMATED SELF-HEALING V-MODEL ITERATION if safety/margin gates fail, "
            "and (6) 5-Package OMG SysML v2 + Live Mermaid RFLP Diagram."
        ),
        "handler": run_closed_loop_mbse_vmodel,
        "audit": {
            "action": "Closed-Loop MBSE V-Model",
            "domain": lambda p, r: p.domain_id,
            "summary": lambda p, r: (
                f"[{p.domain_id}] Converged={r.converged} in {r.total_iterations_run} iter(s) (Self-healed={r.self_healing_triggered}) "
                f"-> Selected='{r.final_selected_component}'"
            ),
            "basis": lambda p, r: f"Closed-Loop INCOSE/Fraunhofer V-Model ({r.standard})",
        },
    },
    "evaluate_custom_plm_bom": {
        "model": CustomPLMBOMParams,
        "description": (
            "MANDATORY ENTERPRISE PLM & MODULAR SCALING TOOL: Ingests live CSV datasheet tables or JSON vendor BOMs "
            "pasted by the user, synthesizes N-parallel modular multi-unit arrays when plant demand exceeds single-unit "
            "capacity, and runs AST-sandboxed Compatibility, TOPSIS + Weight-Stability, FMECA, Monte Carlo, and SysML v2."
        ),
        "handler": evaluate_custom_plm_bom,
        "audit": {
            "action": "Enterprise PLM & Modular Scaling",
            "domain": lambda p, r: "enterprise_plm",
            "summary": lambda p, r: (
                f"Ingested {r.total_ingested_rows} SKUs -> Selected '{r.selected_modular_architecture}' "
                f"(N={r.n_parallel_units_selected}, Total Cap={r.array_total_capacity}, Margin={r.capacity_margin_pct}%)"
            ),
            "basis": lambda p, r: "CSV/JSON PLM Ingestion + N-Parallel Modular Scaling + TOPSIS/FMECA/Monte Carlo",
        },
    },
    "generate_visual_mbse_cockpit": {
        "model": VisualCockpitParams,
        "description": (
            "MANDATORY VISUALIZATION TOOL FOR CLAUDE ARTIFACTS & PRESENTATIONS: Generates a 100% deterministic, "
            "zero-CDN Interactive HTML + Pure Vector SVG MBSE Visual Cockpit (2D Pareto Frontier Scatter Plot, "
            "Weight-Stability Tornado Bars, AIAG-VDA 10x10 Risk Heatmap, and 3,000-Trial Monte Carlo Histogram) plus "
            "Mermaid RFLP & SysML v2 IBD diagrams. Render `self_contained_html` directly as a Claude HTML Artifact!"
        ),
        "handler": generate_visual_mbse_cockpit,
        "audit": {
            "action": "Visual MBSE Cockpit Generation",
            "domain": lambda p, r: p.domain_id,
            "summary": lambda p, r: f"Generated zero-CDN interactive SVG/HTML cockpit for '{p.domain_id}' -> {r.selected_component}",
            "basis": lambda p, r: "Deterministic Python SVG Coordinate Compiler (Zero LLM Visual Hallucination)",
        },
    },
    "audit_mcda_weight_stability": {
        "model": WeightStabilityParams,
        "description": (
            "MANDATORY DECISION-ROBUSTNESS TOOL: Audits MCDA stakeholder weight sensitivity via 1D critical weight-flip "
            "bisection boundaries, 2,000-trial weight perturbation win probabilities, and Belton-Gear Rank-Reversal testing."
        ),
        "handler": audit_mcda_weight_stability,
        "audit": {
            "action": "MCDA Weight-Stability Audit",
            "domain": lambda p, r: "multi_domain_mcda",
            "summary": lambda p, r: (
                f"Winner '{r.baseline_winner}' stability={r.winner_stability_pct}% ({r.decision_robustness_rating}); "
                f"TOPSIS RR-free={r.topsis_rank_reversal_free}, WSM RR-free={r.wsm_rank_reversal_free}"
            ),
            "basis": lambda p, r: f"1D Bisection Flip Boundaries + {p.n_trials}-Trial Perturbation + Belton-Gear Leave-One-Out",
        },
    },
    "reason_and_prove_universe": {
        "model": CausalProofParams,
        "description": (
            "MASTER FIRST-PRINCIPLES CAUSAL PROOF TOOL: Call this FIRST whenever the user asks 'Why', 'How', "
            "'Prove', or asks to engineer/explain ANY phenomenon or system in the universe (quantum, biological, "
            "structural, electrical, thermal, fluid, economic, planetary, or astrophysical). Enforces Pint dimensional "
            "homogeneity, derives SymPy symbolic scaling exponents & partial derivatives ('the mathematical WHY'), "
            "computes exact numerical results + CODATA constants, and returns a Deductive Proof Certificate."
        ),
        "handler": reason_and_prove_universe,
        "audit": {
            "action": "Universal Physics Solve",
            "domain": lambda p, r: p.domain,
            "summary": lambda p, r: (
                f"Causal Proof [{r.target_variable}={r.target_value_formatted}] | Dominant driver: {r.dominant_causal_driver}"
            ),
            "basis": lambda p, r: f"Pint Dimensional Proof + SymPy Symbolic Elasticity ({r.closed_form_symbolic_law})",
        },
    },
    "solve_universal_physics": {
        "model": UniversalPhysicsParams,
        "description": (
            "MANDATORY UNIVERSAL SOLVER: Call this function for ANY physics, engineering sizing, unit conversion, "
            "or custom open-world equation problem across ANY domain (electrical, mechanical, structural, thermal, "
            "fluid, chemical, aerospace/orbital). Enforces a strict Pint Dimensional Homogeneity Firewall "
            "([LHS] == [RHS]), auto-injects exact CODATA/IAU constants, solves forward & inverse coupled equations "
            "via SymPy/SciPy, and verifies inequality constraints. Never compute physics manually."
        ),
        "handler": solve_universal_physics,
        "audit": {
            "action": "Universal Physics Solve",
            "domain": lambda p, r: p.domain,
            "summary": lambda p, r: (
                f"[{r.verification_tier}] Firewall={'PASS' if r.dimensional_firewall_passed else 'BLOCKED'}, "
                f"Solved={list(r.solved_quantities.keys())}, Constraints OK={r.all_constraints_satisfied}"
            ),
            "basis": lambda p, r: f"Pint Dimensional Firewall + SymPy/SciPy Solver ({len(r.dimensional_checks)} dimensional checks)",
        },
    },
    "query_first_principles_laws": {
        "model": FirstPrinciplesQueryParams,
        "description": (
            "Searches or lists the 26 canonical unit-verified First-Principles Physics Laws across "
            "electromagnetism, mechanics, structures, thermodynamics, fluids, and astrodynamics."
        ),
        "handler": query_first_principles,
    },
    "execute_first_principles_law": {
        "model": ExecutePhysicsLawParams,
        "description": (
            "MANDATORY TOOL: Executes a canonical First-Principles Physics Law (e.g., 'tsiolkovsky_rocket', "
            "'vis_viva_orbit', 'planetary_solar_irradiance', 'euler_buckling', 'beam_deflection_simply_supported', "
            "'stefan_boltzmann', 'darcy_weisbach', 'vehicle_tractive_power') forward OR inverted to solve for ANY "
            "missing variable with full Pint unit safety."
        ),
        "handler": execute_physics_law,
        "audit": {
            "action": "First-Principles Physics Law",
            "domain": lambda p, r: r.domain,
            "summary": lambda p, r: (
                f"Law '{p.law_id}': " + ", ".join(f"{k}={v.value} {v.unit}" for k, v in r.solved_quantities.items())
            ),
            "basis": lambda p, r: r.verification_tier,
        },
    },
    "discover_engineering_domains": {
        "model": DomainDiscoveryParams,
        "description": (
            "Lists all certified multi-domain MBSE engineering packs ('solar_pv', 'battery_ess', "
            "'ev_robotics_drive', 'structural_mech', 'thermal_fluid', 'aerospace_orbital'), their governing "
            "standards, default parameters, and PLM component catalogs."
        ),
        "handler": discover_domains,
    },
    "evaluate_domain_pack": {
        "model": DomainPackEvaluateParams,
        "description": (
            "MANDATORY END-TO-END MBSE TOOL: Runs a complete deterministic engineering workflow for ANY certified "
            "domain pack ('solar_pv', 'battery_ess', 'ev_robotics_drive', 'structural_mech', 'thermal_fluid', "
            "'aerospace_orbital') — executing unit-checked physics, PLM catalog constraint filtering, TOPSIS + Pareto "
            "multi-objective ranking, quantitative FMECA + AIAG-VDA Action Priority, executable SysML v2, and an RFLP matrix."
        ),
        "handler": evaluate_domain_pack,
        "audit": {
            "action": "Domain Pack MBSE Evaluation",
            "domain": lambda p, r: p.domain_id,
            "summary": lambda p, r: (
                f"Domain '{p.domain_id}': {r['catalog_filtering']['viable_count']} viable parts, "
                f"Selected='{r['rflp_traceability']['selected_physical_component']}'"
            ),
            "basis": lambda p, r: f"Certified Standard {r['standard']} + TOPSIS/Pareto + AIAG-VDA FMECA",
        },
    },
    "run_universal_mcda": {
        "model": UniversalMCDAParams,
        "description": (
            "MANDATORY TOOL: Domain-agnostic multi-objective trade-off optimizer supporting TOPSIS, Weighted Sum (WSM), "
            "hard constraint pruning, and exact Pareto Frontier identification for ANY set of engineering candidates."
        ),
        "handler": run_universal_mcda,
        "audit": {
            "action": "Universal TOPSIS/Pareto MCDA",
            "domain": lambda p, r: "multi_domain",
            "summary": lambda p, r: (
                f"Winner: {r.ranked_candidates[0].name} ({r.method_used}={r.ranked_candidates[0].primary_score}/10), "
                f"Pareto size={len(r.pareto_frontier)}"
            ),
            "basis": lambda p, r: f"{r.method_used} + Exact Pareto Dominance with weights {r.normalized_weights}",
        },
    },
    "synthesize_system_architecture": {
        "model": SystemSynthesisParams,
        "description": (
            "MANDATORY TOOL: Combinatorial System-of-Systems Architecture Synthesis. Evaluates Cartesian combinations "
            "across multiple connected subsystems (e.g. Motor x Gearbox x Battery), prunes interface-incompatible "
            "combinations, aggregates system-level metrics, and ranks Pareto-optimal system architectures via TOPSIS."
        ),
        "handler": synthesize_system_architecture,
        "audit": {
            "action": "System Architecture Synthesis",
            "domain": lambda p, r: "system_of_systems",
            "summary": lambda p, r: (
                f"{r.feasible_combinations_count}/{r.total_cartesian_combinations} feasible architectures; "
                f"Top='{r.top_architectures[0].name}'"
            ),
            "basis": lambda p, r: "Cartesian Interface Constraint Pruning + Pareto + TOPSIS",
        },
    },
    "run_universal_fmeca": {
        "model": UniversalFMECAParams,
        "description": (
            "MANDATORY TOOL: Universal quantitative stress-vs-strength margin FMECA with ISO/AIAG-VDA Action Priority "
            "(detecting High-Severity Low-RPN safety blind spots) and multi-hop SysML port cascading fault propagation."
        ),
        "handler": run_universal_fmeca,
        "audit": {
            "action": "Universal Margin FMECA",
            "domain": lambda p, r: "multi_domain_safety",
            "summary": lambda p, r: (
                f"Risk={r.overall_risk} (Max RPN={r.max_rpn}, High AP={r.high_action_priority_count}, "
                f"Blind-spots caught={r.blind_spots_caught})"
            ),
            "basis": lambda p, r: f"Physics Stress-Strength Margin + AIAG-VDA Action Priority ({r.system_name})",
        },
    },
    "run_monte_carlo_uncertainty": {
        "model": MonteCarloParams,
        "description": (
            "MANDATORY TOOL: Vectorized deterministic-seeded Monte Carlo Uncertainty Quantification and Spearman "
            "global sensitivity analysis over any symbolic equation chain. Computes P5/P50/P95/P99, Probability of "
            "Failure (Pf), engineering reliability %, and dominant tolerance drivers."
        ),
        "handler": run_monte_carlo_uncertainty,
        "audit": {
            "action": "Monte Carlo Uncertainty",
            "domain": lambda p, r: "probabilistic_uq",
            "summary": lambda p, r: (
                f"{r.target_output}: mean={r.mean}, std={r.std_dev}, P95={r.p95}, "
                f"Pf={round(r.probability_of_failure * 100, 3)}% ({r.n_trials} trials, seed={r.seed})"
            ),
            "basis": lambda p, r: f"Seeded Monte Carlo ({r.n_trials} trials) + Spearman Variance Share",
        },
    },
    "compile_and_verify_sysml": {
        "model": CompileSysMLParams,
        "description": (
            "MANDATORY TOOL: Executable SysML v2 Compiler. Parses SysML v2 `part def`, `attribute`, `port`, `allocate`, "
            "and `constraint { ... }` blocks and evaluates all engineering constraints deterministically."
        ),
        "handler": compile_and_verify_sysml,
        "audit": {
            "action": "Executable SysML Verification",
            "domain": lambda p, r: "sysml_v2",
            "summary": lambda p, r: (
                f"Compiled {len(r.evaluated_constraints)} SysML constraints -> All satisfied={r.all_constraints_satisfied}"
            ),
            "basis": lambda p, r: "Deterministic AST Constraint Evaluation over SysML v2 Model",
        },
    },
    "verify_audit_chain_integrity": {
        "model": AuditVerificationParams,
        "description": (
            "Cryptographically verifies the SHA-256 tamper-evident hash chain across all logged SysPilot engineering decisions."
        ),
        "handler": lambda params: verify_audit_chain(params.limit),
    },
    "run_hallucination_proof_benchmark": {
        "model": BenchmarkRunParams,
        "description": (
            "MANDATORY TOOL: Executes the 6-Trap Empirical Hallucination & Multi-Domain Proof Benchmark demonstrating "
            "deterministic exactness, dimensional firewall blocking of invalid formulas, AIAG-VDA blind-spot safety "
            "detection, and Monte Carlo tail-risk quantification vs raw LLM inference."
        ),
        "handler": run_empirical_proof_suite,
        "audit": {
            "action": "Hallucination Trap Benchmark",
            "domain": lambda p, r: "verification_benchmark",
            "summary": lambda p, r: f"Passed {r['traps_passed']}/{r['total_traps_evaluated']} empirical verification traps ({r['pass_rate_pct']}%)",
            "basis": lambda p, r: "Multi-Domain Neuro-Symbolic Verification Suite",
        },
    },

    # =========================================================================
    # PRESERVED v2.0 SOLAR PV SPECIALIZED TOOLS (100% BACKWARD COMPATIBLE)
    # =========================================================================
    "evaluate_sysml_compatibility": {
        "model": EnvironmentParams,
        "description": (
            "MANDATORY TOOL: You MUST call this function for any solar compatibility, string voltage, or sizing query. "
            "Do NOT calculate voltages or filter inverters manually. "
            "Calculates cold string voltage (IEC 62548) and hot MPPT voltage (70°C), and filters the PLM catalog "
            "for voltage limits, MPPT range, and array capacity sizing."
        ),
        "handler": evaluate_compatibility,
        "audit": {
            "action": "Compatibility Analysis",
            "summary": lambda p, r: (
                f"Cold Voc: {r.calculated_string_voltage}V, Hot Vmpp(70C): {r.v_mpp_min}V, "
                f"Array: {r.array_power_kw}kW, {len(r.viable_candidates)} viable, {r.rejected_count} rejected"
            ),
            "basis": lambda p, r: (
                f"IEC 62548 ({p.pv_module.model_name}): "
                f"Voc_cold = {p.panel_count} x {p.pv_module.voc_stc} x (1 + ({p.min_temp_c} - 25) x {p.pv_module.temp_coef_voc}); "
                f"Vmpp_hot = {p.panel_count} x {p.pv_module.vmp_stc} x (1 + (70 - 25) x {p.pv_module.temp_coef_vmp})"
            ),
        },
    },
    "run_mcda_tradeoff": {
        "model": TradeOffParams,
        "description": (
            "MANDATORY TOOL: You MUST call this function for any solar inverter multi-criteria trade-off, ranking, or selection query. "
            "Do NOT score or rank candidates manually."
        ),
        "handler": run_mcda_tradeoff,
        "audit": {
            "action": "MCDA Trade-Off",
            "summary": lambda p, r: (
                f"Top ranked: {r.ranked_architectures[0].model_name} "
                f"(score {r.ranked_architectures[0].composite_score})"
            ),
            "basis": lambda p, r: f"Dynamic Min-Max WSM with normalized weights: {r.normalized_weights}",
        },
    },
    "analyze_failure_modes": {
        "model": FailureModeParams,
        "description": (
            "MANDATORY TOOL: You MUST call this function for solar inverter failure mode, FMECA, RPN, or risk assessment queries."
        ),
        "handler": analyze_failure_modes,
        "audit": {
            "action": "Failure Mode Analysis",
            "summary": lambda p, r: f"Overall risk: {r.overall_risk} (max RPN {r.max_rpn}), {len(r.failure_modes)} modes identified",
            "basis": lambda p, r: f"Deterministic FMECA checks against {p.inverter_model} specifications",
        },
    },
    "generate_sysml_notation": {
        "model": SysMLRequest,
        "description": (
            "MANDATORY TOOL: Generates SysML v2 textual notation with explicit ports, item flows, and RFLP allocations."
        ),
        "handler": generate_sysml,
    },
    "get_decision_audit_log": {
        "model": DecisionLogParams,
        "description": (
            "MANDATORY TOOL: Retrieves the SHA-256 hash-chained decision audit trail showing all deterministic computations performed."
        ),
        "handler": lambda params: get_decision_log(params.limit),
    },
    "sensitivity_analysis": {
        "model": SensitivityParams,
        "description": (
            "MANDATORY TOOL: Varies PV panel count or temperature across scenarios and computes viable inverter counts."
        ),
        "handler": run_sensitivity_analysis,
        "audit": {
            "action": "Sensitivity Analysis",
            "summary": lambda p, r: f"Varied {p.vary}: {len(r.scenarios)} scenarios",
            "basis": lambda p, r: f"IEC 62548 applied across {p.vary} range",
        },
    },
    "generate_decision_report": {
        "model": DecisionReportParams,
        "description": (
            "MANDATORY TOOL: Generates a decision report and RFLP phase distribution summary from the audit trail."
        ),
        "handler": _generate_report_dict,
    },
    "generate_rflp_traceability_matrix": {
        "model": RFLPTraceabilityParams,
        "description": (
            "MANDATORY TOOL: Dynamically executes solar PV compatibility, MCDA trade-off, and FMECA to return a live RFLP traceability matrix."
        ),
        "handler": generate_rflp_traceability_matrix,
    },
    "compare_deterministic_vs_llm": {
        "model": EnvironmentParams,
        "description": (
            "MANDATORY TOOL: Compares SysPilot's deterministic IEC 62548 computation against unverified LLM inference."
        ),
        "handler": compare_deterministic_vs_llm,
    },
}


def build_tool_schema(name: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    """Dynamically generates an OpenAI/Claude function-calling schema from a Pydantic model via model_json_schema()."""
    model_cls: Type[BaseModel] = spec["model"]
    raw_schema = model_cls.model_json_schema()
    parameters: Dict[str, Any] = {
        "type": "object",
        "properties": raw_schema.get("properties", {}),
    }
    if "required" in raw_schema:
        parameters["required"] = raw_schema["required"]
    if "$defs" in raw_schema:
        parameters["$defs"] = raw_schema["$defs"]

    return {
        "type": "function",
        "function": {
            "name": name,
            "description": spec.get("description") or raw_schema.get("description") or (model_cls.__doc__ or "").strip(),
            "parameters": parameters,
        },
    }


TOOL_DEFINITIONS: List[Dict[str, Any]] = [
    build_tool_schema(name, spec) for name, spec in TOOL_REGISTRY.items()
]


def execute_tool(tool_name: str, arguments_json: str | Dict[str, Any]) -> Dict[str, Any]:
    """Validates inputs via Pydantic, dispatches to the deterministic engine, and records a SHA-256 hash-chained audit entry."""
    spec = TOOL_REGISTRY.get(tool_name)
    if not spec:
        raise ValueError(f"Unknown tool: {tool_name}")

    raw_args = json.loads(arguments_json) if isinstance(arguments_json, str) else arguments_json
    model_cls: Type[BaseModel] = spec["model"]
    params = model_cls.model_validate(raw_args)

    result = spec["handler"](params)

    audit_cfg = spec.get("audit")
    if audit_cfg:
        domain_fn = audit_cfg.get("domain")
        domain_tag = domain_fn(params, result) if callable(domain_fn) else (domain_fn or "solar_pv")
        record_decision(
            action=audit_cfg["action"],
            inputs=params.model_dump(exclude_none=True),
            result_summary=audit_cfg["summary"](params, result),
            decision_basis=audit_cfg["basis"](params, result),
            domain=str(domain_tag),
        )

    out_dict = result.model_dump() if isinstance(result, BaseModel) else result
    if isinstance(out_dict, dict) and "audit_chain_verification" in out_dict:
        out_dict["audit_chain_verification"] = verify_audit_chain(100)
    return out_dict
