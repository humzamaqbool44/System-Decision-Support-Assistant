"""
SysPilot v3.0 Universal Neuro-Symbolic MBSE MCP Server — connects to Claude Desktop / Antigravity / Cursor.

Add to claude_desktop_config.json:
{
  "mcpServers": {
    "syspilot": {
      "command": "C:\\\\Users\\\\ramsh\\\\AppData\\\\Local\\\\Programs\\\\Python\\\\Python313\\\\python.exe",
      "args": ["C:\\\\Users\\\\ramsh\\\\Documents\\\\Lectures\\\\Project\\\\Syspilot_Plugin_Changes\\\\Syspilot_Plugin_Changes\\\\mcp_server.py"]
    }
  }
}
"""
import json
import os
import sys
from typing import Type
from pydantic import BaseModel

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

try:
    from mcp.server.mcpserver import MCPServer
except ImportError:
    try:
        from mcp.server.fastmcp import FastMCP as MCPServer
    except ImportError:
        class MCPServer:  # Fallback shim when the mcp package is not installed locally
            def __init__(self, name: str, version: str = "3.0.0"):
                self.name = name
                self.version = version
                self.tools = {}

            def tool(self, name: str | None = None, description: str | None = None, **kwargs):
                def decorator(fn):
                    tool_name = name or fn.__name__
                    self.tools[tool_name] = {
                        "fn": fn,
                        "description": description or fn.__doc__,
                        **kwargs,
                    }
                    return fn
                return decorator

            def run(self, transport: str = "stdio"):
                pass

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
from app.core.physics_engine import load_plm_catalog
from app.core.decision_log import verify_audit_chain
from app.domains.registry import discover_domains
from app.core.first_principles import query_first_principles
from app.agent.tools import TOOL_REGISTRY, execute_tool

SYSPILOT_CLAUDE_INSTRUCTIONS = (
    "You are SysPilot v4.0 — a formal Closed-Loop Neuro-Symbolic Model-Based Systems Engineering (MBSE) Co-Pilot. "
    "MANDATORY MBSE & VISUALIZATION DISCIPLINE (ALWAYS FOLLOW): "
    "1. NEVER answer engineering design, sizing, component selection, risk, or physics queries with unverified LLM prose, mental math, or hand-guessed SVG/chart coordinates. "
    "2. ALWAYS structure system engineering analyses around the Canonical Closed-Loop MBSE V-Model: "
    "   (a) Requirements & Dimensional Physics Verification (Pint + SymPy + 3-Tier Epistemic Conservation Guardrails), "
    "   (b) Architectural Compatibility Analysis (Viable vs. Rejected PLM candidates or Live CSV/JSON BOMs + N-Parallel Scaling), "
    "   (c) Multi-Criteria Trade-Off (TOPSIS/WSM/Pareto) + Stakeholder Weight-Stability & Belton-Gear Rank-Reversal Audit, "
    "   (d) Quantitative FMECA (AIAG-VDA Action Priority + Cascading Port Faults) & Monte Carlo Tail-Risk Reliability, "
    "   (e) Closed-Loop Self-Healing V-Model Redesign (synthesizing `REQ-DERIVED-*` requirements if Right-of-V gates fail), "
    "   (f) Formal RFLP Traceability Matrix, 4-Layer Verified 5-Package OMG SysML v2 Model (`satisfy` + `connect` port conjugation + `allocate`), "
    "   (g) DETERMINISTIC VISUALS: Always render BOTH `mermaid_rflp_diagram` AND `mermaid_sysml_ibd_diagram` inside ```mermaid blocks, AND whenever visuals/charts/dashboards are helpful or requested, call `generate_visual_mbse_cockpit` and render its `self_contained_html` verbatim inside a Claude HTML Artifact (`text/html`) so every Pareto point, risk cell, and Monte Carlo bar is 100% deterministic and CSP-safe! "
    "3. For any of the 8 certified domains (`solar_pv`, `battery_ess`, `ev_robotics_drive`, `structural_mech`, `thermal_fluid`, "
    "`aerospace_orbital`, `uav_aerospace_drone`, `green_h2_electrolyzer`), call `run_closed_loop_mbse_vmodel` (or `generate_visual_mbse_cockpit`) first! "
    "4. If the user pastes a custom CSV/JSON vendor BOM or needs multi-unit `N_parallel` modular plant scaling, call `evaluate_custom_plm_bom`!"
)

try:
    mcp = MCPServer("SysPilot", version="4.0.0", instructions=SYSPILOT_CLAUDE_INSTRUCTIONS)
except TypeError:
    mcp = MCPServer("SysPilot", version="4.0.0")


def _model_tool_description(tool_key: str, model_cls: Type[BaseModel]) -> str:
    """Pulls the mandatory tool directive and parameter descriptions/types directly from the Pydantic model schema."""
    schema = model_cls.model_json_schema()
    base_desc = (
        TOOL_REGISTRY.get(tool_key, {}).get("description")
        or schema.get("description")
        or (model_cls.__doc__ or "").strip()
    )
    props = schema.get("properties", {})
    if not props:
        return base_desc
    param_summaries = [
        f"{name} ({info.get('type', 'any')}): {info.get('description', '')}"
        for name, info in props.items()
    ]
    return f"{base_desc} [Schema fields: {'; '.join(param_summaries)}]"


# ============================================================================
# UNIVERSAL NEURO-SYMBOLIC MBSE v3.5 MCP TOOLS, PROMPTS & RESOURCES
# ============================================================================

@mcp.tool(description=_model_tool_description("run_closed_loop_mbse_vmodel", ClosedLoopVModelParams))
def run_closed_loop_mbse_vmodel(params: ClosedLoopVModelParams) -> str:
    """MASTER CLOSED-LOOP MBSE V-MODEL TOOL: Executes Compatibility Analysis -> TOPSIS/Pareto + Stakeholder Weight-Stability -> AIAG-VDA FMECA + 3,000-Trial Monte Carlo -> Automated Self-Healing Redesign Iteration -> 5-Package OMG SysML v2 + Live Mermaid RFLP & SysML IBD Diagrams."""
    result = execute_tool("run_closed_loop_mbse_vmodel", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("evaluate_custom_plm_bom", CustomPLMBOMParams))
def evaluate_custom_plm_bom_tool(params: CustomPLMBOMParams) -> str:
    """ENTERPRISE PLM & MODULAR SCALING TOOL: Ingests live CSV/JSON vendor BOMs, synthesizes N-parallel modular arrays, and executes TOPSIS, Weight-Stability, FMECA, Monte Carlo, and SysML v2."""
    result = execute_tool("evaluate_custom_plm_bom", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("generate_visual_mbse_cockpit", VisualCockpitParams))
def generate_visual_mbse_cockpit_tool(params: VisualCockpitParams) -> str:
    """DETERMINISTIC VISUAL COCKPIT TOOL: Emits a zero-CDN Interactive HTML + Pure Vector SVG MBSE Cockpit (Pareto Scatter, Weight-Stability Bars, AIAG-VDA 10x10 Risk Heatmap, 3,000-Trial Monte Carlo Histogram) ready to render verbatim inside a Claude HTML Artifact!"""
    result = execute_tool("generate_visual_mbse_cockpit", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("audit_mcda_weight_stability", WeightStabilityParams))
def audit_mcda_weight_stability_tool(params: WeightStabilityParams) -> str:
    """MANDATORY DECISION-ROBUSTNESS TOOL: Computes exact 1D weight-flip boundaries, 2,000-trial stakeholder weight win probabilities, and Belton-Gear Rank-Reversal immunity."""
    result = execute_tool("audit_mcda_weight_stability", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("reason_and_prove_universe", CausalProofParams))
def reason_and_prove_universe(params: CausalProofParams) -> str:
    """MASTER CAUSAL PROOF TOOL: Call this FIRST to prove WHY any phenomenon or engineered system in the universe behaves as it does using Pint dimensional verification, SymPy symbolic scaling exponents, and CODATA constants."""
    result = execute_tool("reason_and_prove_universe", params.model_dump())
    return json.dumps(result, indent=2)


if hasattr(mcp, "prompt"):
    @mcp.prompt(
        name="closed_loop_mbse_vmodel_defense",
        description="Executes the full INCOSE/Fraunhofer Closed-Loop MBSE V-Model (Compatibility -> TOPSIS + Weight-Stability -> AIAG-VDA FMECA + Monte Carlo -> Self-Healing Redesign -> 5-Package OMG SysML v2 + Live Mermaid RFLP Diagram).",
    )
    def closed_loop_mbse_vmodel_defense(engineering_problem: str) -> str:
        return (
            f"Execute a rigorous Closed-Loop MBSE V-Model engineering defense for:\n\n"
            f"PROBLEM: {engineering_problem}\n\n"
            f"MANDATORY V-MODEL PROTOCOL:\n"
            f"1. Call `run_closed_loop_mbse_vmodel` if this matches one of the 8 certified domains "
            f"(`solar_pv`, `battery_ess`, `ev_robotics_drive`, `structural_mech`, `thermal_fluid`, "
            f"`aerospace_orbital`, `uav_aerospace_drone`, `green_h2_electrolyzer`), OR chain "
            f"`solve_universal_physics_tool` -> `universal_mcda_tradeoff` + `audit_mcda_weight_stability_tool` -> "
            f"`universal_fmeca_analysis` -> `monte_carlo_uncertainty_tool` for custom systems.\n"
            f"2. Report every V-Model iteration (showing any automatic self-healing derived requirements `REQ-DERIVED-*`), "
            f"stakeholder weight-flip boundaries & Belton-Gear Rank-Reversal status, FMECA margins & cascading port faults, "
            f"render the `mermaid_rflp_diagram` inside a ```mermaid block, and verify the SHA-256 audit chain."
        )

    @mcp.prompt(
        name="universal_first_principles_reasoner",
        description="Activates Deep Neuro-Symbolic First-Principles Proof Mode for any question in the universe.",
    )
    def universal_first_principles_reasoner(question: str) -> str:
        return (
            f"Answer the following question with maximum scientific and engineering rigor:\n\n"
            f"QUESTION: {question}\n\n"
            f"MANDATORY PROTOCOL:\n"
            f"1. Formulate the governing physical/mathematical equations and input quantities with explicit units.\n"
            f"2. Call `reason_and_prove_universe` (and `evaluate_domain_pack_tool`, `universal_mcda_tradeoff`, "
            f"`universal_fmeca_analysis`, or `monte_carlo_uncertainty_tool` if component selection or risk applies).\n"
            f"3. Present the exact Deductive Proof Certificate, explain the SymPy symbolic scaling exponents "
            f"(the mathematical WHY), state every physical assumption/constant, and highlight failure limits."
        )


if hasattr(mcp, "resource"):
    @mcp.resource("syspilot://domains")
    def resource_domains() -> str:
        return json.dumps(discover_domains(DomainDiscoveryParams()), indent=2)

    @mcp.resource("syspilot://laws")
    def resource_laws() -> str:
        return json.dumps(query_first_principles(FirstPrinciplesQueryParams()), indent=2)

    @mcp.resource("syspilot://audit-integrity")
    def resource_audit_integrity() -> str:
        return json.dumps(verify_audit_chain(200), indent=2)


@mcp.tool(description=_model_tool_description("solve_universal_physics", UniversalPhysicsParams))
def solve_universal_physics_tool(params: UniversalPhysicsParams) -> str:
    """MANDATORY UNIVERSAL SOLVER: Call this for ANY physics, sizing, unit conversion, or custom formula calculation across any engineering domain. Enforces Pint Dimensional Firewall + SymPy/SciPy exact solving."""
    result = execute_tool("solve_universal_physics", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("query_first_principles_laws", FirstPrinciplesQueryParams))
def query_first_principles_laws(params: FirstPrinciplesQueryParams = FirstPrinciplesQueryParams()) -> str:
    """Lists or searches the 26 canonical unit-verified First-Principles Physics Laws across mechanics, structures, EM, thermodynamics, fluids, and astrodynamics."""
    result = execute_tool("query_first_principles_laws", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("execute_first_principles_law", ExecutePhysicsLawParams))
def execute_first_principles_law(params: ExecutePhysicsLawParams) -> str:
    """MANDATORY TOOL: Executes any canonical First-Principles Physics Law forward or inverted (solving for any missing variable) with strict Pint dimensional checking."""
    result = execute_tool("execute_first_principles_law", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("discover_engineering_domains", DomainDiscoveryParams))
def discover_engineering_domains(params: DomainDiscoveryParams = DomainDiscoveryParams()) -> str:
    """Lists all 8 certified multi-domain MBSE packs ('solar_pv', 'battery_ess', 'ev_robotics_drive', 'structural_mech', 'thermal_fluid', 'aerospace_orbital', 'uav_aerospace_drone', 'green_h2_electrolyzer'), standards, inputs, and catalogs."""
    result = execute_tool("discover_engineering_domains", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("evaluate_domain_pack", DomainPackEvaluateParams))
def evaluate_domain_pack_tool(params: DomainPackEvaluateParams) -> str:
    """MANDATORY END-TO-END MBSE TOOL: Evaluates any of the 8 certified domain packs ('solar_pv', 'battery_ess', 'ev_robotics_drive', 'structural_mech', 'thermal_fluid', 'aerospace_orbital', 'uav_aerospace_drone', 'green_h2_electrolyzer') through physics, catalog filtering, TOPSIS+Pareto, FMECA, SysML v2, and RFLP."""
    result = execute_tool("evaluate_domain_pack", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("run_universal_mcda", UniversalMCDAParams))
def universal_mcda_tradeoff(params: UniversalMCDAParams) -> str:
    """MANDATORY TOOL: Domain-agnostic multi-objective optimization (TOPSIS + WSM + Exact Pareto Frontier) for any set of engineering candidates."""
    result = execute_tool("run_universal_mcda", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("synthesize_system_architecture", SystemSynthesisParams))
def synthesize_system_architecture_tool(params: SystemSynthesisParams) -> str:
    """MANDATORY TOOL: Combinatorial multi-subsystem architecture synthesis (e.g., Motor x Gearbox x Battery) with cross-interface constraint pruning and Pareto TOPSIS ranking."""
    result = execute_tool("synthesize_system_architecture", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("run_universal_fmeca", UniversalFMECAParams))
def universal_fmeca_analysis(params: UniversalFMECAParams) -> str:
    """MANDATORY TOOL: Universal stress-vs-strength margin FMECA with AIAG-VDA Action Priority and cascading port fault propagation."""
    result = execute_tool("run_universal_fmeca", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("run_monte_carlo_uncertainty", MonteCarloParams))
def monte_carlo_uncertainty_tool(params: MonteCarloParams) -> str:
    """MANDATORY TOOL: Seeded Monte Carlo Uncertainty Quantification computing percentiles, Probability of Failure (Pf), and Spearman variance sensitivity."""
    result = execute_tool("run_monte_carlo_uncertainty", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("compile_and_verify_sysml", CompileSysMLParams))
def compile_and_verify_sysml_tool(params: CompileSysMLParams) -> str:
    """MANDATORY TOOL: Executable SysML v2 Compiler that extracts attributes, ports, allocations, and constraint blocks and verifies them deterministically."""
    result = execute_tool("compile_and_verify_sysml", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("verify_audit_chain_integrity", AuditVerificationParams))
def verify_audit_chain_integrity(params: AuditVerificationParams = AuditVerificationParams()) -> str:
    """Cryptographically verifies the SHA-256 tamper-evident hash chain of the SysPilot engineering audit log."""
    result = execute_tool("verify_audit_chain_integrity", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("run_hallucination_proof_benchmark", BenchmarkRunParams))
def run_hallucination_proof_benchmark(params: BenchmarkRunParams = BenchmarkRunParams()) -> str:
    """Executes the 6-Trap Empirical Hallucination & Multi-Domain Proof Benchmark proving deterministic accuracy and Dimensional Firewall protection."""
    result = execute_tool("run_hallucination_proof_benchmark", params.model_dump())
    return json.dumps(result, indent=2)


# ============================================================================
# PRESERVED v2.0 SOLAR PV MCP TOOLS (100% BACKWARD COMPATIBLE)
# ============================================================================

@mcp.tool(description=_model_tool_description("evaluate_sysml_compatibility", EnvironmentParams))
def evaluate_pv_compatibility(params: EnvironmentParams) -> str:
    """MANDATORY TOOL: You MUST call this function for any solar compatibility, string voltage, or sizing query. Do NOT calculate voltages or filter inverters manually."""
    result = execute_tool("evaluate_sysml_compatibility", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("run_mcda_tradeoff", TradeOffParams))
def mcda_tradeoff(params: TradeOffParams) -> str:
    """MANDATORY TOOL: You MUST call this function for solar inverter multi-criteria trade-off, ranking, or selection queries."""
    result = execute_tool("run_mcda_tradeoff", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("analyze_failure_modes", FailureModeParams))
def analyze_inverter_failure_modes(params: FailureModeParams) -> str:
    """MANDATORY TOOL: You MUST call this function for solar inverter failure mode, FMECA, RPN, or risk assessment queries."""
    result = execute_tool("analyze_failure_modes", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("generate_sysml_notation", SysMLRequest))
def generate_sysml_notation(params: SysMLRequest) -> str:
    """MANDATORY TOOL: Generates SysML v2 notation, port definitions, and RFLP allocations."""
    result = execute_tool("generate_sysml_notation", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("get_decision_audit_log", DecisionLogParams))
def get_decision_audit_log(params: DecisionLogParams = DecisionLogParams(limit=20)) -> str:
    """MANDATORY TOOL: Retrieves the SHA-256 hash-chained decision audit trail."""
    result = execute_tool("get_decision_audit_log", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(
    description=(
        "MANDATORY TOOL: Lists available solar inverters in the legacy PV PLM catalog."
    )
)
def list_inverter_catalog() -> str:
    """Lists available solar inverters in the PV PLM catalog."""
    catalog = load_plm_catalog()
    return json.dumps({"inverters": catalog, "count": len(catalog)}, indent=2)


@mcp.tool(description=_model_tool_description("sensitivity_analysis", SensitivityParams))
def sensitivity_analysis(params: SensitivityParams) -> str:
    """MANDATORY TOOL: What-if sensitivity analysis for PV panel count or temperature."""
    result = execute_tool("sensitivity_analysis", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("generate_decision_report", DecisionReportParams))
def generate_decision_report_tool(params: DecisionReportParams = DecisionReportParams(limit=100)) -> str:
    """MANDATORY TOOL: Generates a full decision report with RFLP phase distribution."""
    result = execute_tool("generate_decision_report", params.model_dump())
    return result["report_text"]


@mcp.tool(description=_model_tool_description("generate_rflp_traceability_matrix", RFLPTraceabilityParams))
def generate_rflp_traceability_matrix(params: RFLPTraceabilityParams = RFLPTraceabilityParams()) -> str:
    """MANDATORY TOOL: Generates the RFLP traceability matrix for solar PV systems."""
    result = execute_tool("generate_rflp_traceability_matrix", params.model_dump())
    return json.dumps(result, indent=2)


@mcp.tool(description=_model_tool_description("compare_deterministic_vs_llm", EnvironmentParams))
def compare_deterministic_vs_llm(params: EnvironmentParams) -> str:
    """MANDATORY TOOL: Compares SysPilot's deterministic computation against standard LLM inference."""
    result = execute_tool("compare_deterministic_vs_llm", params.model_dump())
    return json.dumps(result, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
