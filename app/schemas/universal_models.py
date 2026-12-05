from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, Field


# ============================================================================
# 1. Universal Unit-Firewall & Symbolic Physics Solver Schemas
# ============================================================================

class QuantityInput(BaseModel):
    """Physical quantity with explicit numerical value and physical unit (e.g., 500.0, 'W')."""
    value: float = Field(..., description="Numerical magnitude of the physical quantity")
    unit: str = Field("dimensionless", description="Pint-compatible physical unit (e.g., 'V', 'kW', 'degC', 'MPa', 'm/s', 'km/s', 'N*m')")
    description: Optional[str] = Field(None, description="Optional engineering description")


class EquationSpec(BaseModel):
    """Governing symbolic physics equation with optional expected unit and engineering standard reference."""
    lhs: str = Field(..., description="Target variable or left-hand side expression (e.g., 'P_loss' or 'F_drag')")
    rhs: str = Field(..., description="Right-hand side symbolic formula (e.g., 'I**2 * R' or '0.5 * rho * v**2 * Cd * A')")
    expected_unit: Optional[str] = Field(None, description="Optional target output unit for unit conversion (e.g., 'kW', 'MPa', 'mm')")
    standard_ref: Optional[str] = Field(None, description="Engineering standard or physics law citation (e.g., 'IEC 62548', 'Eurocode 3')")


class ConstraintCheckSpec(BaseModel):
    """Deterministic engineering inequality constraint (e.g., 'sigma_max <= sigma_yield / 1.5')."""
    name: str = Field(..., description="Short identifier for the constraint (e.g., 'Yield Safety Margin')")
    expression: str = Field(..., description="Inequality expression using <=, >=, <, > (e.g., 'v_cold <= v_max')")
    severity_if_violated: int = Field(8, ge=1, le=10, description="FMECA severity (1-10) if this constraint is violated")


class DimensionalCheckResult(BaseModel):
    equation: str
    lhs_dimensionality: str
    rhs_dimensionality: str
    is_homogeneous: bool
    error_detail: Optional[str] = None


class SolvedQuantityOut(BaseModel):
    value: float
    unit: str
    si_value: float
    si_unit: str
    dimensionality: str
    formula_used: str
    standard_ref: Optional[str] = None


class ConstraintEvalResult(BaseModel):
    name: str
    expression: str
    satisfied: bool
    lhs_value: float
    rhs_value: float
    comparison_unit: str
    margin_pct: float
    detail: str


class UniversalPhysicsParams(BaseModel):
    """MANDATORY TOOL: Call this universal unit-aware symbolic & numerical solver for ANY physics, engineering sizing, or open-world formula calculation across any domain (electrical, mechanical, structural, thermal, fluid, chemical, aerospace/orbital). Never compute engineering equations manually."""
    problem_title: str = Field("Engineering Physics Analysis", description="Descriptive title of the engineering problem")
    domain: str = Field("open_world", description="Engineering domain tag (e.g., 'structural', 'thermal', 'orbital', 'electrical', 'open_world')")
    knowns: Dict[str, Union[QuantityInput, float, int, str]] = Field(
        ...,
        description="Known input variables mapped to QuantityInput {'value': 10, 'unit': 'm'}, unit strings like '10 m' / '-10 degC', or dimensionless floats",
    )
    equations: List[Union[EquationSpec, str]] = Field(
        ...,
        description="Governing equations either as EquationSpec objects or strings like 'F = m * a' or 'delta_v = Isp * g0 * ln(m0 / mf)'",
    )
    solve_for: List[str] = Field(
        default_factory=list,
        description="Optional list of unknown variables to solve for algebraically/numerically (inverse solving when target is not isolated on LHS)",
    )
    unknown_units: Dict[str, str] = Field(
        default_factory=dict,
        description="Units of unknown variables when using inverse root-finding in solve_for (e.g., {'I_min': 'm**4'})",
    )
    expected_units: Dict[str, str] = Field(
        default_factory=dict,
        description="Optional map of LHS output variable -> expected physical unit to enforce dimensional homogeneity (e.g., {'P_loss': 'W', 'm_wet': 'kg'})",
    )
    constraints: List[Union[ConstraintCheckSpec, str]] = Field(
        default_factory=list,
        description="Optional inequality constraints (e.g., 'sigma_bending <= 250 MPa' or ConstraintCheckSpec)",
    )


class UniversalPhysicsResult(BaseModel):
    problem_title: str
    domain: str
    verification_tier: str
    dimensional_firewall_passed: bool
    dimensional_checks: List[DimensionalCheckResult]
    solved_quantities: Dict[str, SolvedQuantityOut]
    constraint_results: List[ConstraintEvalResult]
    all_constraints_satisfied: bool
    constants_injected: List[str] = Field(default_factory=list)
    epistemic_notes: List[str] = Field(default_factory=list)
    physical_sanity_warnings: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    sysml_v2_constraints: str = ""


# ============================================================================
# 2. First-Principles Physics Law Library Schemas
# ============================================================================

class FirstPrinciplesQueryParams(BaseModel):
    """Search or list canonical unit-verified fundamental physics laws across all engineering branches."""
    search_query: Optional[str] = Field(None, description="Keyword to search (e.g., 'bernoulli', 'buckling', 'rocket', 'heat', 'ohm', 'orbit')")
    branch: Optional[str] = Field(None, description="Optional branch filter ('mechanics', 'electromagnetism', 'thermodynamics', 'fluids', 'structures', 'astrodynamics')")


class ExecutePhysicsLawParams(BaseModel):
    """MANDATORY TOOL: Execute a canonical First-Principles Physics Law forward or in reverse (solving for ANY variable in the law) with full Pint dimensional verification."""
    law_id: str = Field(..., description="Identifier of the physics law (e.g., 'tsiolkovsky_rocket', 'euler_buckling', 'darcy_weisbach', 'stefan_boltzmann', 'vis_viva_orbit', 'beam_deflection_simply_supported')")
    inputs: Dict[str, Union[QuantityInput, float, int, str]] = Field(
        ...,
        description="Known variable values with units (leave out the single unknown variable you want to solve for)",
    )
    solve_for: Optional[str] = Field(None, description="Variable symbol to solve for (defaults to the law's primary output variable)")
    output_unit: Optional[str] = Field(None, description="Optional desired unit for the solved variable")


# ============================================================================
# 3. Pluggable Multi-Domain Engineering Pack Schemas
# ============================================================================

class DomainDiscoveryParams(BaseModel):
    """Lists all certified multi-domain engineering packs, their standards, inputs, and component catalogs."""
    domain_id: Optional[str] = Field(None, description="Optional specific domain_id to inspect in full detail (e.g., 'solar_pv', 'battery_ess', 'ev_robotics_drive', 'structural_mech', 'thermal_fluid', 'aerospace_orbital')")


class DomainPackEvaluateParams(BaseModel):
    """MANDATORY TOOL: Executes a complete end-to-end MBSE analysis for ANY certified engineering domain pack (physics solving, unit verification, catalog constraint filtering, TOPSIS/Pareto trade-off ranking, quantitative FMECA, SysML v2 generation, and dynamic RFLP traceability)."""
    domain_id: str = Field(
        ...,
        description="Domain pack ID ('solar_pv', 'battery_ess', 'ev_robotics_drive', 'structural_mech', 'thermal_fluid', 'aerospace_orbital')",
    )
    inputs: Dict[str, Union[float, int, str]] = Field(
        default_factory=dict,
        description="Operating & requirement parameters overriding domain defaults",
    )
    weights: Optional[Dict[str, float]] = Field(
        None,
        description="Optional custom MCDA criterion weights (uses domain default weights if omitted)",
    )
    mcda_method: Literal["topsis", "wsm"] = Field("topsis", description="Ranking algorithm: 'topsis' (Ideal-Solution Euclidean distance) or 'wsm'")


# ============================================================================
# 4. Universal Multi-Objective MCDA, TOPSIS, Pareto & System Synthesis Schemas
# ============================================================================

class CriterionSpec(BaseModel):
    """Criterion definition for domain-agnostic multi-objective optimization."""
    name: str = Field(..., description="Attribute key in candidate dictionaries (e.g., 'mass_kg', 'efficiency_pct', 'cost_usd')")
    direction: Literal["minimize", "maximize"] = Field("maximize", description="'minimize' for cost/mass/risk or 'maximize' for efficiency/thrust/lifetime")
    weight: float = Field(1.0, gt=0, description="Relative importance weight (> 0)")
    unit: str = Field("", description="Display unit")
    hard_min: Optional[float] = Field(None, description="Optional hard minimum threshold; candidates below are excluded")
    hard_max: Optional[float] = Field(None, description="Optional hard maximum threshold; candidates above are excluded")


class UniversalScoredCandidate(BaseModel):
    rank: int
    name: str
    topsis_score: float = Field(..., description="TOPSIS closeness coefficient (0.0 to 10.0 scale)")
    wsm_score: float = Field(..., description="Weighted Sum Model score (0.0 to 10.0 scale)")
    primary_score: float
    is_pareto_optimal: bool
    dominated_by: List[str] = Field(default_factory=list)
    normalized_scores: Dict[str, float]
    raw_metrics: Dict[str, Any]


class UniversalMCDAParams(BaseModel):
    """MANDATORY TOOL: Domain-agnostic multi-objective decision analysis supporting TOPSIS, Weighted Sum Model (WSM), hard constraint pruning, and exact Pareto Frontier extraction for ANY engineering candidates."""
    problem_name: str = Field("Multi-Objective Architecture Trade-Off", description="Title of trade-off study")
    candidates: List[Dict[str, Any]] = Field(..., min_length=1, description="List of candidate dicts, each containing 'name' (or 'model_name') and numeric criterion attributes")
    criteria: List[CriterionSpec] = Field(..., min_length=1, description="List of optimization criteria with direction ('minimize'/'maximize') and weights")
    method: Literal["topsis", "wsm"] = Field("topsis", description="Primary ranking method ('topsis' recommended)")


class UniversalMCDAResult(BaseModel):
    problem_name: str
    method_used: str
    normalized_weights: Dict[str, float]
    pareto_frontier: List[str]
    excluded_candidates: List[str]
    ideal_best: Dict[str, float]
    ideal_worst: Dict[str, float]
    ranked_candidates: List[UniversalScoredCandidate]
    wsm_winner: str = ""
    method_divergence_detected: bool = False
    cross_method_governance_note: str = ""
    recommendation: str


class SubsystemSlot(BaseModel):
    """A subsystem slot (e.g., 'motor', 'gearbox', 'battery') with candidate options."""
    slot_name: str = Field(..., description="Identifier used in compatibility_rules and aggregation_expressions (e.g., 'motor', 'battery')")
    candidates: List[Dict[str, Any]] = Field(..., min_length=1, description="Candidate components for this slot, each having 'name' and numeric specs")


class SystemSynthesisParams(BaseModel):
    """MANDATORY TOOL: Combinatorial System-of-Systems Architecture Synthesis. Evaluates Cartesian combinations across multiple subsystems, prunes interface-incompatible architectures, aggregates system-level metrics, and extracts Pareto-optimal TOPSIS-ranked system architectures."""
    system_name: str = Field(..., description="Name of the multi-subsystem architecture (e.g., 'EV Powertrain Architecture')")
    subsystems: List[SubsystemSlot] = Field(..., min_length=2, description="List of subsystem slots and their candidate parts")
    compatibility_rules: List[str] = Field(
        default_factory=list,
        description="Cross-subsystem compatibility expressions (e.g., 'battery.voltage_v == motor.voltage_v', 'battery.max_discharge_kw >= motor.peak_power_kw * 1.1')",
    )
    aggregation_expressions: Dict[str, str] = Field(
        ...,
        description="System-level metric formulas across slots (e.g., {'total_mass_kg': 'motor.mass_kg + battery.mass_kg', 'total_cost_usd': 'motor.cost_usd + battery.cost_usd'})",
    )
    criteria: List[CriterionSpec] = Field(..., min_length=1, description="Optimization criteria over the aggregated system metrics")
    max_results: int = Field(10, ge=1, le=50)


class SystemSynthesisResult(BaseModel):
    system_name: str
    total_cartesian_combinations: int
    feasible_combinations_count: int
    rejected_combinations_count: int
    rejection_Breakdown: Dict[str, int]
    pareto_optimal_architectures: List[str]
    top_architectures: List[UniversalScoredCandidate]
    recommendation: str


# ============================================================================
# 5. Universal Stress-Margin FMECA, AIAG-VDA AP & Fault Propagation Schemas
# ============================================================================

class StressRuleSpec(BaseModel):
    """Physics-driven stress-vs-strength margin rule for universal quantitative FMECA."""
    failure_mode_name: str = Field(..., description="Failure mode title (e.g., 'Column Buckling Instability', 'Pump Cavitation', 'Thermal Runaway')")
    source_component: str = Field("System", description="Originating physical/logical component")
    affected_port: Optional[str] = Field(None, description="Optional outgoing port through which failure propagates")
    stress_value: float = Field(..., description="Actual operating stress, load, temperature, voltage, or demand")
    limit_value: float = Field(..., description="Rated strength, limit, or minimum required threshold")
    mode: Literal["upper_limit", "lower_limit"] = Field(
        "upper_limit",
        description="'upper_limit' fails when stress_value approaches/exceeds limit_value; 'lower_limit' fails when stress_value drops toward/below limit_value",
    )
    base_severity: int = Field(8, ge=1, le=10, description="Intrinsic consequence severity (1-10, 9-10 = safety/catastrophic)")
    detection: int = Field(3, ge=1, le=10, description="Detection difficulty rating (1=certain automated trip, 10=undetectable)")
    unit: str = Field("", description="Physical unit of stress/limit")
    mitigation_strategy: str = Field("Increase safety factor, derate operating envelope, or add redundant protection", description="Recommended engineering mitigation")


class PortConnectionSpec(BaseModel):
    """Directed connection between two subsystem ports for cascading failure propagation."""
    from_component: str
    from_port: str
    to_component: str
    to_port: str
    propagation_effect: str = Field(..., description="Effect induced on downstream component if upstream port fails")


class UniversalFailureModeOut(BaseModel):
    failure_mode_name: str
    source_component: str
    margin_pct: float
    severity: int
    occurrence: int
    detection: int
    rpn: int
    action_priority: Literal["HIGH", "MEDIUM", "LOW"]
    rpn_blind_spot_detected: bool = Field(
        False,
        description="True when classic RPN < 120 looks 'acceptable' despite HIGH AIAG-VDA Action Priority (e.g. catastrophic S=9..10)",
    )
    cascading_effects: List[str] = Field(default_factory=list)
    mitigation_strategy: str


class UniversalFMECAParams(BaseModel):
    """MANDATORY TOOL: Universal quantitative physics-margin FMECA with ISO/AIAG-VDA Action Priority and system-graph cascading fault propagation for ANY physical system."""
    system_name: str = Field(..., description="Name of the engineered system")
    rules: List[StressRuleSpec] = Field(..., min_length=1, description="List of stress-vs-strength margin rules")
    connections: List[PortConnectionSpec] = Field(default_factory=list, description="Optional system port connections for cascading fault propagation")


class UniversalFMECAResult(BaseModel):
    system_name: str
    overall_risk: Literal["HIGH", "MEDIUM", "LOW"]
    max_rpn: int
    high_action_priority_count: int
    blind_spots_caught: int
    failure_modes: List[UniversalFailureModeOut]
    cascading_chains: List[str]
    mitigation_recommendations: List[str]
    sysml_safety_constraints: str


# ============================================================================
# 6. Monte Carlo Uncertainty Quantification & Global Sensitivity Schemas
# ============================================================================

class UncertainVarSpec(BaseModel):
    """Stochastic input parameter specification for Monte Carlo propagation."""
    name: str = Field(..., description="Variable symbol used in equations")
    nominal: float = Field(..., description="Nominal design value")
    distribution: Literal["normal", "uniform", "triangular"] = Field("normal", description="Probability distribution family")
    std_dev: Optional[float] = Field(None, description="Standard deviation for normal distribution (if omitted, computed from rel_tolerance_pct)")
    rel_tolerance_pct: float = Field(5.0, ge=0.0, le=100.0, description="Relative +/- tolerance percentage (e.g., 5.0 means +/-5%; for normal, 3*sigma = tolerance)")
    min_val: Optional[float] = Field(None, description="Explicit lower bound for uniform/triangular")
    max_val: Optional[float] = Field(None, description="Explicit upper bound for uniform/triangular")
    unit: str = Field("dimensionless", description="Physical unit")


class SensitivityContribution(BaseModel):
    variable: str
    rank_correlation: float
    variance_share_pct: float
    direction: str


class MonteCarloParams(BaseModel):
    """MANDATORY TOOL: Runs deterministic-seeded Monte Carlo Uncertainty Quantification and global variance/correlation sensitivity analysis over ANY engineering equation system to compute Probability of Failure (Pf) and dominant risk drivers."""
    problem_title: str = Field("Monte Carlo Reliability & Uncertainty Analysis", description="Analysis title")
    variables: List[UncertainVarSpec] = Field(..., min_length=1, description="Uncertain / toleranced input variables")
    constants: Dict[str, float] = Field(default_factory=dict, description="Fixed deterministic parameters")
    equations: List[str] = Field(..., min_length=1, description="Ordered symbolic equations (e.g., ['stress = F / A', 'safety_factor = yield_strength / stress'])")
    target_output: str = Field(..., description="Output variable symbol to statistically characterize")
    limit_expression: Optional[str] = Field(None, description="Safe operating condition (e.g., 'safety_factor >= 1.5' or 'v_cold <= 800'); violations count toward Probability of Failure")
    n_trials: int = Field(2000, ge=100, le=20000, description="Number of Monte Carlo samples")
    seed: int = Field(42, description="Deterministic PRNG seed for 100% reproducibility")


class MonteCarloResult(BaseModel):
    problem_title: str
    target_output: str
    n_trials: int
    seed: int
    mean: float
    std_dev: float
    p05: float
    p50_median: float
    p95: float
    p99: float
    min_observed: float
    max_observed: float
    limit_expression: Optional[str] = None
    failure_count: int = 0
    probability_of_failure: float = 0.0
    reliability_pct: float = 100.0
    sensitivity_ranking: List[SensitivityContribution]
    histogram_bins: List[float] = Field(default_factory=list)
    histogram_counts: List[int] = Field(default_factory=list)


# ============================================================================
# 7. Executable SysML v2 Compiler & Integrity Benchmark Schemas
# ============================================================================

class CompileSysMLParams(BaseModel):
    """MANDATORY TOOL: 4-Layer Formal SysML v2 Metamodel & Constraint Verifier. Parses `requirement def`, `part def`, `attribute`, typed `port`, `connect` bindings, `satisfy`, `allocate`, and `constraint { ... }` blocks, verifying RFLP traceability closure, port direction/type conjugation, and AST-sandboxed parametric constraints."""
    sysml_code: str = Field(..., description="SysML v2 textual model containing packages, parts, ports, connections, requirements, allocations, and constraints")
    override_attributes: Dict[str, float] = Field(default_factory=dict, description="Optional parameter overrides for what-if execution")
    strict_metamodel: bool = Field(False, description="If True, fails all_constraints_satisfied when orphan requirements or port conjugation errors exist")


class CompileSysMLResult(BaseModel):
    package_or_parts: List[str]
    extracted_attributes: Dict[str, Any]
    extracted_ports: List[str]
    extracted_allocations: List[str]
    extracted_requirements: List[str] = Field(default_factory=list)
    satisfy_links: List[str] = Field(default_factory=list)
    port_connections_verified: List[Dict[str, Any]] = Field(default_factory=list)
    orphan_requirements: List[str] = Field(default_factory=list)
    unallocated_logical_parts: List[str] = Field(default_factory=list)
    port_conjugation_errors: List[str] = Field(default_factory=list)
    undefined_references: List[str] = Field(default_factory=list)
    referential_integrity_passed: bool = True
    metamodel_conformance_passed: bool = True
    evaluated_constraints: List[Dict[str, Any]]
    all_constraints_satisfied: bool


class AuditVerificationParams(BaseModel):
    """Verifies the cryptographic SHA-256 hash chain of the SysPilot engineering audit log."""
    limit: int = Field(200, ge=1, le=2000)


class BenchmarkRunParams(BaseModel):
    """MANDATORY TOOL: Executes the Empirical Hallucination Trap & Multi-Domain Verification Benchmark proving why deterministic neuro-symbolic tools outperform raw LLM math/engineering inference."""
    include_live_llm: bool = Field(False, description="If True and UNIVERSITY_LLM_API_KEY is configured, also benchmarks live unassisted LLM responses head-to-head")


# ============================================================================
# 8. Universal First-Principles Causal Reasoning & Symbolic Elasticity Engine
# ============================================================================

class CausalFactorElasticity(BaseModel):
    input_variable: str
    symbolic_partial_derivative: str
    symbolic_scaling_exponent: str = Field(..., description="Simplified d(ln y)/d(ln x) scaling exponent (e.g., '3' means y scales as x^3)")
    numerical_elasticity: float = Field(..., description="Exact elasticity at operating point: a +1% change in x causes numerical_elasticity% change in target")
    plus_10pct_impact_pct: float = Field(..., description="Exact % change in target when this input increases by +10%")
    causal_interpretation: str


class CausalProofParams(BaseModel):
    """MASTER CAUSAL REASONING TOOL: Call this inside Claude or ChatGPT to prove WHY any physical, engineering, biological, economic, quantum, or astrophysical system behaves the way it does. Verifies dimensional laws (Pint), derives exact symbolic scaling exponents & partial derivatives (SymPy), solves exact magnitudes, checks physical limits, and emits a Deductive Proof Certificate."""
    question_or_hypothesis: str = Field(..., description="The 'Why / How / Design / Prove' question being answered")
    domain: str = Field("universal_physics", description="Domain (e.g., 'astrophysics', 'quantum', 'biomechanics', 'energy', 'structures', 'thermodynamics')")
    knowns: Dict[str, Union[QuantityInput, float, int, str]] = Field(
        ...,
        description="Input parameters with physical units (e.g., {'v_wind': '12 m/s', 'A_rotor': '15000 m**2', 'C_p': 0.47})",
    )
    equations: List[str] = Field(
        ...,
        min_length=1,
        description="Ordered governing equations in 'lhs = rhs' form (auto-injects CODATA/IAU constants like g0, G_grav, c_light, h_planck, sigma_sb, R_gas, mu_earth, M_sun, AU)",
    )
    expected_units: Dict[str, str] = Field(
        default_factory=dict,
        description="Optional desired output units for solved variables (e.g., {'P_wind': 'MW'})",
    )
    target_variable: Optional[str] = Field(
        None,
        description="Primary output variable whose causal drivers & scaling laws should be symbolically differentiated (defaults to last equation LHS)",
    )
    constraints: List[str] = Field(
        default_factory=list,
        description="Optional physical feasibility / breakdown limits (e.g., ['sigma_bone <= 180 MPa'])",
    )


class CausalProofResult(BaseModel):
    question_or_hypothesis: str
    domain: str
    dimensional_firewall_passed: bool
    closed_form_symbolic_law: str
    target_variable: str
    target_value_formatted: str
    dominant_causal_driver: str
    causal_elasticities: List[CausalFactorElasticity]
    solved_quantities: Dict[str, SolvedQuantityOut]
    constraint_results: List[ConstraintEvalResult]
    constants_injected: List[str]
    deductive_proof_certificate: str
    errors: List[str] = Field(default_factory=list)


# ============================================================================
# 9. MCDA Weight-Sensitivity, Flip-Threshold & Belton-Gear Rank-Reversal Schemas
# ============================================================================

class WeightFlipBoundary(BaseModel):
    criterion: str
    baseline_weight: float
    critical_flip_weight: Optional[float] = Field(None, description="Exact normalized weight in [0,1] where #1 candidate loses rank 1 (None if #1 wins across all weights)")
    weight_delta_to_flip: Optional[float] = None
    new_winner_at_flip: Optional[str] = None
    stability_note: str


class CandidateStabilityStat(BaseModel):
    name: str
    baseline_rank: int
    win_probability_pct: float
    top2_probability_pct: float
    mean_rank: float


class RankReversalCheck(BaseModel):
    removed_candidate: str
    topsis_winner_preserved: bool
    topsis_new_winner: str
    wsm_winner_preserved: bool
    wsm_new_winner: str


class WeightStabilityParams(BaseModel):
    """MANDATORY DECISION-ROBUSTNESS TOOL: Audits MCDA trade-off stability via 1D critical weight-flip boundaries, 2,000-trial stakeholder weight perturbation, and Belton-Gear leave-one-out Rank-Reversal testing."""
    problem_name: str = Field("MCDA Stakeholder Weight-Stability & Rank-Reversal Audit", description="Audit title")
    candidates: List[Dict[str, Any]] = Field(..., min_length=1, description="Viable candidate dicts with 'name' and metric values")
    criteria: List[CriterionSpec] = Field(..., min_length=1, description="Criteria with baseline stakeholder weights and directions")
    method: Literal["topsis", "wsm"] = Field("topsis", description="Primary MCDA method to audit")
    perturbation_pct: float = Field(30.0, ge=5.0, le=80.0, description="Stakeholder weight uncertainty +/- percentage for Monte Carlo stability")
    n_trials: int = Field(2000, ge=200, le=10000)
    seed: int = Field(42)


class WeightStabilityResult(BaseModel):
    problem_name: str
    method_audited: str
    baseline_winner: str
    baseline_runner_up: str
    score_gap: float
    decision_robustness_rating: Literal["ROBUST", "MODERATE", "FRAGILE (NEAR-TIE)"]
    winner_stability_pct: float
    weight_flip_boundaries: List[WeightFlipBoundary]
    candidate_win_probabilities: List[CandidateStabilityStat]
    topsis_rank_reversal_free: bool
    wsm_rank_reversal_free: bool
    rank_reversal_checks: List[RankReversalCheck]
    governance_recommendation: str


# ============================================================================
# 10. Automated Closed-Loop Self-Healing MBSE V-Model Orchestrator Schemas
# ============================================================================

class VModelIterationRecord(BaseModel):
    iteration: int
    active_safety_margin_req_pct: float
    viable_count: int
    rejected_count: int
    selected_component: str
    mcda_topsis_score: float
    mcda_winner_stability_pct: float
    fmeca_overall_risk: str
    fmeca_max_rpn: int
    fmeca_high_ap_count: int
    min_observed_margin_pct: float
    monte_carlo_pf_pct: float
    verification_passed: bool
    gate_violations: List[str] = Field(default_factory=list)
    derived_requirement_triggered: Optional[str] = None


class ClosedLoopVModelParams(BaseModel):
    """MASTER MBSE V-MODEL ORCHESTRATOR: Executes the complete Systems Engineering V-Model loop (1. Requirements & Physics -> 2. PLM Compatibility & Optional Custom BOM / N-Parallel Scaling -> 3. TOPSIS/Pareto Trade-Off & Weight-Stability -> 4. FMECA & Monte Carlo Verification -> 5. Automated Self-Healing Design Iteration -> 6. 5-Package OMG SysML v2 + Multi-View Mermaid Diagrams + Deterministic Interactive Visual HTML/SVG Cockpit) across any of the 8 certified engineering domains."""
    domain_id: str = Field(
        "solar_pv",
        description="Certified engineering domain ('solar_pv', 'battery_ess', 'ev_robotics_drive', 'structural_mech', 'thermal_fluid', 'aerospace_orbital', 'uav_aerospace_drone', 'green_h2_electrolyzer')",
    )
    inputs: Dict[str, Union[float, int, str]] = Field(
        default_factory=dict,
        description=(
            "Operating & requirement parameters overriding domain defaults. EXACT DOMAIN KEYS: "
            "solar_pv={panel_count, voc_stc, vmp_stc, alpha_voc, alpha_vmp, power_stc, T_min, T_stc, T_hot_cell}; "
            "aerospace_orbital={dry_mass_kg, max_wet_mass_kg, target_delta_v_ms, heliocentric_distance_au, payload_power_w, solar_cell_eff, solar_derating, orbit_altitude_km}; "
            "structural_mech={span_length, central_point_load, distributed_load, youngs_modulus, yield_strength, safety_factor_req, deflection_ratio_limit}; "
            "battery_ess={backup_power_kw, backup_duration_h, depth_of_discharge, round_trip_eff, bus_voltage_v, pack_internal_res_mohm}; "
            "ev_robotics_drive={vehicle_mass, cruise_speed, grade_angle, rolling_coeff, drag_coeff, frontal_area, wheel_radius, gear_ratio, drivetrain_eff}; "
            "thermal_fluid={flow_rate_m3h, pipe_diameter_mm, pipe_length_m, darcy_friction, static_head_m, heat_load_kw, npsh_available_m}; "
            "uav_aerospace_drone={payload_mass, frame_avionics_mass, battery_mass, num_rotors, prop_diameter, figure_of_merit, motor_esc_eff, flight_time_req_min, battery_specific_energy}; "
            "green_h2_electrolyzer={target_h2_rate_kgh, faradaic_eff, cell_operating_voltage, rectifier_eff, cooling_water_dt} (use evaluate_custom_plm_bom_tool for multi-skid MW plant scaling)."
        ),
    )
    weights: Optional[Dict[str, float]] = Field(None, description="Optional stakeholder MCDA weights")
    custom_catalog: Optional[Union[str, List[Dict[str, Any]]]] = Field(
        None,
        description="Optional live PLM vendor BOM (either CSV text with header row OR list of component dicts). IMPORTANT: Whenever the user attaches or pastes a CSV/JSON datasheet, pass that CSV text here AND set include_builtin_catalog=False so you evaluate the user's exact uploaded datasheet!",
    )
    include_builtin_catalog: bool = Field(
        True,
        description="When custom_catalog is supplied, set False to evaluate ONLY the user-supplied PLM BOM, or True to merge with built-in catalog",
    )
    severity_overrides: Optional[Dict[str, int]] = Field(
        None,
        description="Optional FMECA base_severity (1-10) overrides matched by keyword against failure mode name (e.g. {'overvoltage': 10})",
    )
    required_safety_margin_pct: float = Field(
        10.0,
        ge=0.0,
        le=50.0,
        description="Minimum physical stress-vs-strength derating margin (%) required to pass Right-of-V verification without triggering self-healing redesign",
    )
    max_acceptable_pf_pct: float = Field(
        0.5,
        ge=0.0,
        le=20.0,
        description="Maximum acceptable Monte Carlo tail Probability of Failure (%) under +/-8% physical stress uncertainty",
    )
    max_acceptable_rpn: int = Field(119, ge=20, le=500, description="Maximum allowable FMECA RPN before mandatory redesign")


class ClosedLoopVModelResult(BaseModel):
    domain_id: str
    domain_name: str
    standard: str
    converged: bool
    total_iterations_run: int
    self_healing_triggered: bool
    iterations: List[VModelIterationRecord]
    final_selected_component: str
    catalog_source: str = ""
    solved_physics: Dict[str, Any]
    final_compatibility: Dict[str, Any]
    final_mcda_and_stability: Dict[str, Any]
    final_fmeca_and_reliability: Dict[str, Any]
    derived_requirements_synthesized: List[str]
    rflp_markdown_table: str
    mermaid_rflp_diagram: str
    mermaid_sysml_ibd_diagram: str = ""
    incose_n2_interface_matrix: Dict[str, Any] = Field(default_factory=dict)
    omg_sysml_v2_full_model: str
    sysml_compiler_verification: Dict[str, Any] = Field(default_factory=dict)
    audit_chain_verification: Dict[str, Any] = Field(default_factory=dict)
    visual_cockpit_html_path: str = ""
    self_contained_html: str = ""
    claude_visual_overview_mandate: str = ""
    sysml_export_path: str = ""
    reqif_export_path: str = ""
    rflp_csv_export_path: str = ""
    trace_notebook_path: Optional[str] = None
    executive_engineering_summary: str


# ============================================================================
# 11. Live Enterprise PLM CSV/JSON Ingestion & Modular N-Parallel Scaling
# ============================================================================

class CustomPLMBOMParams(BaseModel):
    """MANDATORY ENTERPRISE PLM & MODULAR SCALING TOOL: Ingests any live CSV datasheet table or JSON vendor BOM directly from the user, optionally scales modular `N_parallel` unit arrays to meet large plant capacities (e.g., 50 MW H2 plant -> N parallel skids), and runs Compatibility, TOPSIS + Weight-Stability, Stress-Margin FMECA, and Monte Carlo verification."""
    system_name: str = Field("Enterprise PLM Modular Architecture Study", description="Name of the engineering study")
    bom_data: Union[str, List[Dict[str, Any]]] = Field(
        ...,
        description="Live vendor BOM either as CSV text (first line headers, e.g. 'name,unit_power_kw,capex_usd,eff_pct') OR a JSON list of component dicts",
    )
    total_required_capacity: float = Field(
        ...,
        gt=0,
        description="Total system capacity/load requirement to satisfy (e.g., 45.0 for 45 MW plant, or 250.0 for 250 kW solar/battery)",
    )
    unit_capacity_column: str = Field(
        ...,
        description="Column name in bom_data representing a single module's rated capacity (e.g., 'rated_power_mw', 'unit_power_kw')",
    )
    unit_cost_column: Optional[str] = Field(
        None,
        description="Optional column name for single-unit cost; total array CAPEX = N_parallel * unit_cost is automatically synthesized",
    )
    allow_modular_parallel_scaling: bool = Field(
        True,
        description="If True, automatically computes N_parallel = ceil((total_required_capacity * (1 + min_margin_pct/100)) / unit_capacity) when single units are smaller than plant demand",
    )
    max_parallel_units: int = Field(24, ge=1, le=200, description="Maximum allowed modular units in parallel")
    compatibility_constraints: List[str] = Field(
        default_factory=list,
        description="Optional AST-sandboxed filter rules on each candidate/array (e.g., 'eff_pct >= 64.0', 'voltage_v >= 800')",
    )
    criteria: List[CriterionSpec] = Field(
        ...,
        min_length=2,
        description="MCDA trade-off criteria (can reference raw BOM columns OR synthesized 'n_parallel_units', 'array_total_capacity', 'array_total_cost')",
    )
    required_safety_margin_pct: float = Field(12.0, ge=0.0, le=50.0, description="Required capacity safety margin (%)")


class CustomPLMBOMResult(BaseModel):
    system_name: str
    total_ingested_rows: int
    viable_architectures_count: int
    rejected_architectures: List[Dict[str, Any]]
    selected_modular_architecture: str
    n_parallel_units_selected: int
    array_total_capacity: float
    capacity_margin_pct: float
    mcda_ranking: Dict[str, Any]
    weight_stability_audit: Dict[str, Any]
    fmeca_and_monte_carlo: Dict[str, Any]
    sysml_v2_modular_package: str
    sysml_compiler_verification: Dict[str, Any] = Field(default_factory=dict)
    audit_chain_verification: Dict[str, Any] = Field(default_factory=dict)
    visual_cockpit_html_path: str = ""
    self_contained_html: str = ""
    claude_visual_overview_mandate: str = ""


# ============================================================================
# 12. Deterministic Zero-CDN Visual MBSE Cockpit Artifact Generator
# ============================================================================

class VisualCockpitParams(BaseModel):
    """MANDATORY VISUALIZATION TOOL FOR CLAUDE ARTIFACTS & PRESENTATIONS: Generates a 100% deterministic, zero-CDN Interactive HTML + Pure Vector SVG MBSE Visual Cockpit (Pareto Frontier Scatter Plot, V-Model Self-Healing Flow, Weight-Stability Tornado Chart, AIAG-VDA 10x10 Risk Heatmap, and 3,000-Trial Monte Carlo Histogram) for any certified domain. When presenting to the user in Claude Desktop, copy `self_contained_html` into an HTML Artifact so the interactive charts render directly in the side panel!"""
    domain_id: str = Field(
        "solar_pv",
        description="Certified engineering domain ('solar_pv', 'battery_ess', 'ev_robotics_drive', 'structural_mech', 'thermal_fluid', 'aerospace_orbital', 'uav_aerospace_drone', 'green_h2_electrolyzer')",
    )
    inputs: Dict[str, Union[float, int, str]] = Field(default_factory=dict, description="Domain operating parameters")
    weights: Optional[Dict[str, float]] = Field(None, description="Optional stakeholder MCDA weights")
    required_safety_margin_pct: float = Field(10.0, ge=0.0, le=50.0)
    max_acceptable_pf_pct: float = Field(0.5, ge=0.0, le=20.0)


class VisualCockpitResult(BaseModel):
    domain_id: str
    selected_component: str
    converged: bool
    self_healing_triggered: bool
    html_export_path: str
    sysml_export_path: str = ""
    reqif_export_path: str = ""
    rflp_csv_export_path: str = ""
    incose_n2_markdown_table: str = ""
    mermaid_rflp_diagram: str
    mermaid_sysml_ibd_diagram: str
    claude_artifact_instruction: str
    self_contained_html: str
