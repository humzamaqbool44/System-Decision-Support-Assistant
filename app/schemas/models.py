from pydantic import BaseModel, Field, model_validator
from typing import List, Dict, Optional, Literal
from datetime import datetime


class PVModuleSpec(BaseModel):
    """Photovoltaic module electrical and thermal specifications at STC (25°C)."""
    model_name: str = Field("Standard 500W Bifacial", description="PV panel model name")
    voc_stc: float = Field(51.2, description="Open-circuit voltage at STC (V)", gt=0)
    vmp_stc: float = Field(42.8, description="Maximum power point voltage at STC (V)", gt=0)
    temp_coef_voc: float = Field(-0.0025, description="Temperature coefficient of Voc (1/°C)")
    temp_coef_vmp: float = Field(-0.0025, description="Temperature coefficient of Vmp (1/°C)")
    power_stc_w: float = Field(500.0, description="Rated module power at STC in Watts (default 500W)", gt=0)


class EnvironmentParams(BaseModel):
    """MANDATORY TOOL: You MUST call this function for any solar compatibility, string voltage, or sizing query. Do NOT calculate voltages or filter inverters manually."""
    panel_count: int = Field(..., description="Number of solar panels in the string array", ge=1)
    min_temp_c: float = Field(..., description="Minimum expected ambient temperature in Celsius", le=50.0)
    pv_module: Optional[PVModuleSpec] = Field(
        default_factory=PVModuleSpec,
        description="Optional PV module specification (defaults to Standard 500W Bifacial: Voc=51.2V, Vmp=42.8V, alpha=-0.0025)",
    )

    @model_validator(mode="after")
    def _ensure_default_pv_module(self):
        if self.pv_module is None:
            self.pv_module = PVModuleSpec()
        return self


class InverterComponent(BaseModel):
    model_name: str
    v_limit: float
    mppt_min: float = 200.0
    rated_power_kw: float = 10.0
    cost: float
    lcoe: float
    efficiency: float
    risk_level: str


class RejectedComponent(BaseModel):
    model_name: str
    v_limit: float
    mppt_min: float = 200.0
    rated_power_kw: float = 10.0
    rejection_type: Literal[
        "Overvoltage (Cold)",
        "Under-voltage (Hot MPPT)",
        "Capacity Mismatch (Sizing)",
    ] = "Overvoltage (Cold)"
    reason: str


class CompatibilityResult(BaseModel):
    calculated_string_voltage: float
    v_mpp_min: float = 0.0
    array_power_kw: float = 0.0
    pv_module_used: str = "Standard 500W Bifacial"
    viable_candidates: List[InverterComponent]
    rejected_candidates: List[RejectedComponent]
    rejected_count: int
    sysml_notation: str = ""


class TradeOffParams(BaseModel):
    """MANDATORY TOOL: You MUST call this function for any multi-criteria trade-off, ranking, or inverter architecture selection query. Do NOT score or rank candidates manually."""
    selected_models: List[str] = Field(..., description="List of candidate model names to evaluate")
    weights: Dict[str, float] = Field(
        ...,
        description="Criteria names ('Capital Cost', 'Efficiency', '20-Yr LCOE', 'Supply Risk') to numeric weights"
    )
    array_power_kw: Optional[float] = Field(
        8.0,
        description="Target PV array DC power in kW used to automatically filter out grossly oversized industrial inverters (defaults to 8.0 kW)",
        gt=0,
    )


class ScoredCandidate(BaseModel):
    rank: int
    model_name: str
    composite_score: float
    normalized_scores: Dict[str, float] = Field(
        default_factory=dict,
        description="Dynamic Min-Max normalized score (0.0-10.0) per criterion",
    )
    metrics: Dict[str, float | str]


class TradeOffResult(BaseModel):
    normalization_method: str = "Dynamic Min-Max (0-10 scale)"
    normalized_weights: Dict[str, float]
    criteria_bounds: Dict[str, Dict[str, float]] = Field(
        default_factory=dict,
        description="Observed min and max values per criterion across evaluated candidates",
    )
    excluded_models: List[str] = Field(
        default_factory=list,
        description="Candidate models automatically rejected due to capacity/sizing mismatch or voltage incompatibility",
    )
    ranked_architectures: List[ScoredCandidate]
    recommendation: str = ""


class FailureModeParams(BaseModel):
    """MANDATORY TOOL: You MUST call this function for any failure mode, FMECA, RPN, or inverter risk assessment query. Do NOT estimate Severity, Occurrence, Detection, or RPN manually."""
    inverter_model: str = Field(..., description="Inverter model name to analyze")
    operating_voltage: float = Field(..., description="Actual operating string voltage in V")
    ambient_temp_c: float = Field(25.0, description="Ambient temperature in Celsius")
    load_factor: float = Field(1.0, description="Load factor (0.0 to 1.5)", ge=0.0, le=1.5)
    min_temp_c: Optional[float] = Field(
        None,
        description="Minimum expected temperature in Celsius (defaults to ambient_temp_c if omitted)",
        ge=-90.0, le=60.0,
    )


class FailureMode(BaseModel):
    """FMECA entry. rpn is always recomputed as severity * occurrence * detection."""
    failure_mode_name: str
    severity: int = Field(..., ge=1, le=10)
    occurrence: int = Field(..., ge=1, le=10)
    detection: int = Field(..., ge=1, le=10)
    rpn: int = 0
    mitigation_strategy: str

    @model_validator(mode="after")
    def _compute_rpn(self):
        self.rpn = self.severity * self.occurrence * self.detection
        return self


class FailureModeResult(BaseModel):
    inverter_model: str
    operating_conditions: Dict[str, float]
    failure_modes: List[FailureMode]
    overall_risk: str  # "HIGH" if any rpn >= 120, else "MEDIUM" (>= 80) or "LOW"
    max_rpn: int = 0
    mitigation_recommendations: List[str] = Field(default_factory=list)
    sysml_constraint: str = ""


class SysMLPortSpec(BaseModel):
    """Explicit SysML v2 port definition with optional item flow."""
    direction: Literal["in", "out", "inout"] = Field("in", description="Port direction: in, out, or inout")
    port_name: str = Field(..., description="Port identifier (e.g., dcPower, gridPower)")
    port_type: str = Field(..., description="Port or item type (e.g., ElectricalPower, ACInterconnection)")
    item_flow: Optional[str] = Field(None, description="Optional explicit item flow name within the port")


class SysMLAllocationSpec(BaseModel):
    """Explicit RFLP allocation connecting a source element (e.g. FunctionalDef) to a target element (e.g. LogicalDef)."""
    source: str = Field(..., description="Source RFLP element (e.g., FunctionalDef.ConvertDCPower)")
    target: str = Field(..., description="Target RFLP element (e.g., LogicalDef.InverterSubsystem)")


class SysMLRequest(BaseModel):
    """Generates SysML v2 textual notation for a system component with ports, item flows, and RFLP allocations."""
    component_name: str = Field(..., description="Name of the component to model")
    component_type: Literal["part", "port", "constraint", "requirement", "action", "allocation"] = Field(
        "part",
        description="SysML element type: part, port, constraint, requirement, action, allocation"
    )
    properties: Dict[str, str] = Field(default_factory=dict, description="Key-value properties for the component")
    connections: List[str] = Field(default_factory=list, description="List of connected component names")
    ports: List[SysMLPortSpec] = Field(
        default_factory=list,
        description="Explicit port definitions with item flows (defaults to standard DC/AC power ports for parts if omitted)"
    )
    allocations: List[SysMLAllocationSpec] = Field(
        default_factory=list,
        description="Explicit RFLP phase allocations (e.g., allocate FunctionalDef to LogicalDef)"
    )


class SysMLResult(BaseModel):
    notation: str
    element_type: str
    component_name: str
    ports_generated: List[str] = Field(default_factory=list)
    allocations_generated: List[str] = Field(default_factory=list)


class DecisionLogEntry(BaseModel):
    timestamp: str
    action: str
    rflp_phase: str = ""
    domain: str = "solar_pv"
    inputs: Dict
    result_summary: str
    decision_basis: str
    prev_hash: str = ""
    record_hash: str = ""


class DecisionLogParams(BaseModel):
    """Retrieves the decision audit trail showing all deterministic computations performed, their inputs, results, and decision basis."""
    limit: int = Field(50, description="Max entries to return (default 50)", ge=1, le=500)


class DecisionLogResponse(BaseModel):
    total_entries: int
    entries: List[DecisionLogEntry]


class SensitivityParams(BaseModel):
    """What-if sensitivity analysis: varies panel count or temperature to show how string voltage and inverter compatibility change."""
    base_panel_count: int = Field(..., description="Base number of solar panels in the string array", ge=1)
    base_min_temp: float = Field(..., description="Base minimum ambient temperature in Celsius", le=50.0)
    vary: Literal["panel_count", "temperature"] = Field(
        "panel_count",
        description="Which parameter to vary ('panel_count' or 'temperature')"
    )


class SensitivityCase(BaseModel):
    panel_count: int
    min_temp_c: float
    calculated_voltage: float
    viable_count: int
    rejected_count: int


class SensitivityResult(BaseModel):
    parameter_varied: str
    base_case: SensitivityCase
    scenarios: List[SensitivityCase]


class DecisionReportParams(BaseModel):
    """Generates a full decision report with RFLP phase distribution and complete audit trail."""
    limit: int = Field(100, description="Max entries to include (default 100)", ge=1, le=500)


class DecisionReport(BaseModel):
    generated_at: str
    total_decisions: int
    rflp_summary: Dict[str, int]
    entries: List[DecisionLogEntry]
    report_text: str


class RFLPTraceabilityParams(BaseModel):
    """MANDATORY TOOL: You MUST call this function whenever an RFLP traceability matrix or Requirements-Functional-Logical-Physical mapping is requested. Do NOT construct traceability tables or RPN values manually."""
    selected_inverter: Optional[str] = Field(
        None,
        description="Selected physical inverter model (e.g., 'SMA Hybrid 800'); inferred from audit log or defaults to 'SMA Hybrid 800' if omitted"
    )
    panel_count: Optional[int] = Field(
        None,
        description="Number of solar panels in the string array; inferred from audit log or defaults to 14 if omitted",
        ge=1
    )
    min_temp_c: Optional[float] = Field(
        None,
        description="Minimum ambient temperature in Celsius; inferred from audit log or defaults to -10.0 if omitted",
        le=50.0
    )
    target_capacity_kw: float = Field(
        7.0,
        description="Target PV system capacity in kW",
        gt=0
    )
    limit: int = Field(50, description="Max audit log entries to inspect for RFLP traceability", ge=1, le=500)


class RFLPTraceabilityRow(BaseModel):
    trace_id: str
    requirement: str
    functional: str
    logical: str
    physical: str
    verification_status: str = "Verified (Deterministic)"


class RFLPTraceabilityMatrix(BaseModel):
    generated_at: str
    selected_inverter: str
    pv_module: str
    fmeca_overall_risk: str = "LOW"
    fmeca_max_rpn: int = 0
    rows: List[RFLPTraceabilityRow]
    sysml_allocations: str
    markdown_table: str


class NaturalLanguageQuery(BaseModel):
    prompt: str
