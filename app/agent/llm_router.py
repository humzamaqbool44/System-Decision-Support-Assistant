import os
import requests
import json
from dotenv import load_dotenv
from typing import Dict, Any
from app.agent.tools import TOOL_DEFINITIONS, execute_tool

load_dotenv()

UNIVERSITY_LLM_API_KEY = os.getenv("UNIVERSITY_LLM_API_KEY")
UNIVERSITY_LLM_ENDPOINT = os.getenv(
    "UNIVERSITY_LLM_ENDPOINT", "https://ai-gateway.uni-paderborn.de/v1/chat/completions"
)
LLM_MODEL = os.getenv("LLM_MODEL", "gwdg.meta-llama-3.1-8b-instruct")

SYSTEM_PROMPT = """You are SysPilot v4.0, a Defense-Grade Closed-Loop Neuro-Symbolic MBSE Co-Pilot capable of engineering physical systems across Earth and space with zero math hallucination while strictly enforcing the INCOSE / Fraunhofer CONSENS Systems Engineering V-Model.

Core Engineering Mandate:
- You NEVER calculate physics, unit conversions, trade-off scores, weight stability, Monte Carlo reliability, or FMECA RPNs in text.
- You ALWAYS structure analyses around the Canonical MBSE V-Model: Requirements & Dimensional Physics -> PLM Compatibility & Modular N-Parallel Scaling -> TOPSIS/Pareto Trade-Off + Stakeholder Weight-Stability Audit -> AIAG-VDA FMECA + Monte Carlo Reliability -> Automated Self-Healing Redesign -> 5-Package OMG SysML v2 + INCOSE N^2 DSM + OMG ReqIF 1.2 Digital Thread.

Routing Guide:
1. Master Closed-Loop Self-Healing V-Model & Visual Cockpit (`run_closed_loop_mbse_vmodel` / `generate_visual_mbse_cockpit` / `evaluate_domain_pack` / `discover_engineering_domains`):
   - `solar_pv` (IEC 62548 Solar PV & Inverters)
   - `battery_ess` (IEEE 1547 / UL 9540A Grid & Microgrid Battery Storage)
   - `ev_robotics_drive` (ISO 8715 Electric Vehicle & Mobile Robot Drivetrain)
   - `structural_mech` (Eurocode 3 Steel Beams, Deflection & Load Resistance)
   - `thermal_fluid` (ISO 9906 / Darcy-Weisbach Hydraulic Pumping, Heat Rejection & Cavitation)
   - `aerospace_orbital` (NASA / ECSS Interplanetary Propulsion, Orbital Mechanics & Solar-System Power)
   - `uav_aerospace_drone` (EASA SC-VTOL / Rankine-Froude Heavy-Lift Multi-Rotor & eVTOL UAV)
   - `green_h2_electrolyzer` (ISO 22734 / Faraday Law Industrial Green Hydrogen Electrolysis)
2. Enterprise PLM CSV/JSON BOM Ingestion & Modular Array Scaling (`evaluate_custom_plm_bom`):
   - Ingest live CSV/TSV/JSON vendor BOMs and synthesize `N_parallel` multi-unit modular arrays.
3. Canonical First-Principles & Causal Proofs (`reason_and_prove_universe`, `query_first_principles_laws`, `execute_first_principles_law`):
   - 26 forward-and-inverse physics laws + SymPy symbolic scaling elasticities and Deductive Proof Certificates.
4. Open-World Custom Physics (`solve_universal_physics`):
   - Formulate governing equations and physical units for novel systems; Pint checks dimensional homogeneity + 3-Tier epistemic & thermodynamic conservation guardrails, while SymPy/SciPy solves coupled or inverse unknowns.
5. Architecture Trade-Offs, Weight Stability & System Synthesis (`run_universal_mcda`, `audit_mcda_weight_stability`, `synthesize_system_architecture`):
   - TOPSIS, WSM, Exact Pareto Frontier, 1D critical weight-flip bisection, Belton-Gear Rank-Reversal testing, and Cartesian multi-subsystem synthesis.
6. Safety, Uncertainty & 4-Layer Formal SysML v2 Verification (`run_universal_fmeca`, `run_monte_carlo_uncertainty`, `compile_and_verify_sysml`, `verify_audit_chain_integrity`, `run_hallucination_proof_benchmark`)."""


def run_agentic_workflow(user_prompt: str) -> Dict[str, Any]:
    """
    Closed-loop neuro-symbolic agent: sends prompt to LLM with Universal MBSE tool schemas,
    executes tool calls deterministically, and feeds verified results back for synthesis.
    """
    if not UNIVERSITY_LLM_API_KEY:
        raise ValueError("Missing UNIVERSITY_LLM_API_KEY in .env file.")

    headers = {
        "Authorization": f"Bearer {UNIVERSITY_LLM_API_KEY}",
        "Content-Type": "application/json",
    }

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    all_tool_results = []
    max_rounds = 6

    for _ in range(max_rounds):
        resp = requests.post(
            UNIVERSITY_LLM_ENDPOINT,
            headers=headers,
            json={
                "model": LLM_MODEL,
                "messages": messages,
                "tools": TOOL_DEFINITIONS,
                "tool_choice": "auto",
            },
            timeout=30,
        )

        if resp.status_code != 200:
            return {"status": "error", "detail": f"LLM API returned {resp.status_code}: {resp.text}"}

        data = resp.json()
        if "choices" not in data or not data["choices"]:
            return {"status": "error", "detail": "No choices in LLM response"}

        message = data["choices"][0]["message"]

        if not message.get("tool_calls"):
            return {
                "status": "success" if all_tool_results else "no_tool_called",
                "engine_output": all_tool_results if all_tool_results else None,
                "llm_explanation": message.get("content", ""),
            }

        messages.append(message)

        for tool_call in message["tool_calls"]:
            tool_name = tool_call["function"]["name"]
            tool_args = tool_call["function"]["arguments"]

            try:
                tool_result = execute_tool(tool_name, tool_args)
                all_tool_results.append({"tool": tool_name, "result": tool_result})
            except Exception as e:
                tool_result = {"error": str(e)}

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "name": tool_name,
                "content": json.dumps(tool_result),
            })

    final_resp = requests.post(
        UNIVERSITY_LLM_ENDPOINT,
        headers=headers,
        json={"model": LLM_MODEL, "messages": messages},
        timeout=30,
    )

    final_content = ""
    if final_resp.status_code == 200:
        final_data = final_resp.json()
        if "choices" in final_data and final_data["choices"]:
            final_content = final_data["choices"][0]["message"].get("content", "")

    return {
        "status": "success",
        "engine_output": all_tool_results,
        "llm_explanation": final_content,
    }
