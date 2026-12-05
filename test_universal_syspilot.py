"""
Comprehensive Verification Suite for SysPilot v3.0 — Universal Neuro-Symbolic MBSE Kernel.
Tests all 6 physical engineering domains, Open-World Symbolic/Inverse Solving, Pint Dimensional Firewall,
TOPSIS/Pareto Synthesis, AIAG-VDA FMECA + Cascading Faults, Monte Carlo UQ, Executable SysML v2,
SHA-256 Audit Chain Integrity, FastAPI/MCP schemas, and the 6-Trap Empirical Proof Benchmark.
"""
import math
import os
import re
import pytest
from fastapi.testclient import TestClient

import mcp_server
from app.main import app
from app.agent.tools import TOOL_DEFINITIONS, execute_tool
from app.core.decision_log import clear_decision_log, verify_audit_chain
from app.core.safe_expr import safe_eval_expr


def test_all_eight_certified_domain_packs():
    domains = [
        ("solar_pv", {}),
        ("battery_ess", {"backup_power_kw": 60.0, "backup_duration_h": 4.0}),
        ("ev_robotics_drive", {"vehicle_mass": 1950.0, "cruise_speed": 33.33}),
        ("structural_mech", {"span_length": 8.0, "central_point_load": 65.0}),
        ("thermal_fluid", {"flow_rate_m3h": 50.0, "heat_load_kw": 220.0}),
        ("aerospace_orbital", {"heliocentric_distance_au": 1.524, "target_delta_v_ms": 2200.0}),
        ("uav_aerospace_drone", {"payload_mass": 12.0, "flight_time_req_min": 32.0}),
        ("green_h2_electrolyzer", {"target_h2_rate_kgh": 22.0}),
    ]
    for domain_id, overrides in domains:
        res = execute_tool("evaluate_domain_pack", {"domain_id": domain_id, "inputs": overrides})
        assert res["physics"]["dimensional_firewall_passed"] is True, f"Firewall failed on {domain_id}"
        assert res["catalog_filtering"]["viable_count"] >= 1, f"No viable parts in {domain_id}"
        assert res["mcda_ranking"] is not None
        assert len(res["mcda_ranking"]["pareto_frontier"]) >= 1
        assert res["fmeca_safety"] is not None
        assert len(res["rflp_traceability"]["rows"]) >= 2
        assert "package SysPilot_" in res["sysml_v2_package"]


def test_geostationary_orbit_inverse_first_principles_solve():
    """Solves Kepler's 3rd Law INVERSELY for Earth's Geostationary Orbit semi-major axis (~42,164 km) from sidereal day!"""
    res = execute_tool(
        "execute_first_principles_law",
        {
            "law_id": "kepler_orbital_period",
            "inputs": {
                "T_orbit": "86164.0905 s",
                "mu_body": {"value": 3.986004418e14, "unit": "m**3 / s**2"},
            },
            "solve_for": "a_semi",
            "output_unit": "km",
        },
    )
    assert res["dimensional_firewall_passed"] is True
    a_geo_km = res["solved_quantities"]["a_semi"]["value"]
    assert abs(a_geo_km - 42164.17) < 1.0, f"Expected ~42164.17 km GEO radius, got {a_geo_km}"


def test_open_world_submarine_hull_and_dimensional_firewall_blocking():
    # 1. Valid custom open-world system: Deep-sea titanium submarine pressure hull at 3,800m depth
    valid = execute_tool(
        "solve_universal_physics",
        {
            "problem_title": "Deep-Sea Titanium Submarine Hull",
            "domain": "ocean_engineering",
            "knowns": {
                "depth": "3800 m",
                "r_hull": "1.6 m",
                "t_wall": "0.085 m",
                "sigma_yield": "880 MPa",
            },
            "equations": [
                {"lhs": "P_hydro", "rhs": "rho_water * g0 * depth", "expected_unit": "MPa"},
                {"lhs": "sigma_hoop", "rhs": "(P_hydro * r_hull) / t_wall", "expected_unit": "MPa"},
            ],
            "constraints": ["sigma_hoop <= sigma_yield / 1.25"],
        },
    )
    assert valid["dimensional_firewall_passed"] is True
    assert valid["all_constraints_satisfied"] is True
    assert 695.0 < valid["solved_quantities"]["sigma_hoop"]["value"] < 705.0

    # 2. Invalid hallucinated formula: P = I * R expecting Watts -> MUST BE BLOCKED!
    blocked = execute_tool(
        "solve_universal_physics",
        {
            "problem_title": "Hallucinated Ohmic Loss",
            "knowns": {"I": "100 A", "R": "0.05 ohm"},
            "equations": [{"lhs": "P_loss", "rhs": "I * R", "expected_unit": "W"}],
        },
    )
    assert blocked["dimensional_firewall_passed"] is False
    assert "BLOCKED" in blocked["verification_tier"]


def test_combinatorial_system_synthesis_and_pareto():
    syn = execute_tool(
        "synthesize_system_architecture",
        {
            "system_name": "Autonomous Rover Powertrain",
            "subsystems": [
                {
                    "slot_name": "motor",
                    "candidates": [
                        {"name": "M48V_Light", "v": 48, "kw": 5.0, "mass": 4.2, "cost": 420},
                        {"name": "M96V_Heavy", "v": 96, "kw": 12.0, "mass": 7.8, "cost": 790},
                    ],
                },
                {
                    "slot_name": "battery",
                    "candidates": [
                        {"name": "B48V_Pack", "v": 48, "max_kw": 6.5, "mass": 14.0, "cost": 950},
                        {"name": "B96V_Undersized", "v": 96, "max_kw": 8.0, "mass": 16.0, "cost": 1100},
                        {"name": "B96V_HighRate", "v": 96, "max_kw": 15.0, "mass": 21.0, "cost": 1550},
                    ],
                },
            ],
            "compatibility_rules": [
                "motor.v == battery.v",
                "battery.max_kw >= motor.kw * 1.1",
            ],
            "aggregation_expressions": {
                "sys_mass": "motor.mass + battery.mass",
                "sys_cost": "motor.cost + battery.cost",
                "sys_power": "motor.kw",
            },
            "criteria": [
                {"name": "sys_mass", "direction": "minimize", "weight": 0.35},
                {"name": "sys_cost", "direction": "minimize", "weight": 0.30},
                {"name": "sys_power", "direction": "maximize", "weight": 0.35},
            ],
        },
    )
    assert syn["total_cartesian_combinations"] == 6
    assert syn["feasible_combinations_count"] == 2  # M48V+B48V and M96V+B96V_HighRate
    assert len(syn["pareto_optimal_architectures"]) == 2


def test_universal_fmeca_blind_spot_and_cascading_faults():
    fmeca = execute_tool(
        "run_universal_fmeca",
        {
            "system_name": "Liquid-Cooled Fuel Cell Stack",
            "rules": [
                {
                    "failure_mode_name": "H2 Manifold Overpressure Leak",
                    "source_component": "H2Regulator",
                    "affected_port": "h2FeedOut",
                    "stress_value": 21.0,
                    "limit_value": 25.0,  # 16% margin -> O=4, S=10, D=2 => RPN=80 (<120!)
                    "mode": "upper_limit",
                    "base_severity": 10,
                    "detection": 2,
                    "unit": "bar",
                }
            ],
            "connections": [
                {
                    "from_component": "H2Regulator",
                    "from_port": "h2FeedOut",
                    "to_component": "PEMStackAnode",
                    "to_port": "anodeIn",
                    "propagation_effect": "Membrane cross-leak & enclosure H2 concentration > LEL",
                },
                {
                    "from_component": "PEMStackAnode",
                    "from_port": "powerBusOut",
                    "to_component": "DCBus",
                    "to_port": "fcIn",
                    "propagation_effect": "Emergency safety relay shutdown",
                },
            ],
        },
    )
    assert fmeca["overall_risk"] == "HIGH"
    assert fmeca["blind_spots_caught"] == 1
    assert len(fmeca["cascading_chains"]) == 2


def test_monte_carlo_reproducibility_and_executable_sysml():
    mc1 = execute_tool(
        "run_monte_carlo_uncertainty",
        {
            "problem_title": "Bolt Tensile Safety Factor",
            "variables": [
                {"name": "F_axial", "nominal": 42000.0, "distribution": "normal", "rel_tolerance_pct": 12.0},
                {"name": "sigma_y", "nominal": 640e6, "distribution": "normal", "rel_tolerance_pct": 6.0},
            ],
            "constants": {"A_tensile": 84.3e-6},
            "equations": ["sigma = F_axial / A_tensile", "sf = sigma_y / sigma"],
            "target_output": "sf",
            "limit_expression": "sf >= 1.15",
            "n_trials": 3000,
            "seed": 99,
        },
    )
    mc2 = execute_tool(
        "run_monte_carlo_uncertainty",
        {
            "problem_title": "Bolt Tensile Safety Factor",
            "variables": [
                {"name": "F_axial", "nominal": 42000.0, "distribution": "normal", "rel_tolerance_pct": 12.0},
                {"name": "sigma_y", "nominal": 640e6, "distribution": "normal", "rel_tolerance_pct": 6.0},
            ],
            "constants": {"A_tensile": 84.3e-6},
            "equations": ["sigma = F_axial / A_tensile", "sf = sigma_y / sigma"],
            "target_output": "sf",
            "limit_expression": "sf >= 1.15",
            "n_trials": 3000,
            "seed": 99,
        },
    )
    assert mc1["mean"] == mc2["mean"]
    assert mc1["probability_of_failure"] == mc2["probability_of_failure"]

    # Executable SysML v2 check
    sysml_model = """
    package DronePowerCheck {
      part def Battery {
        attribute maxPowerW : Real = 2400.0;
      }
      part def RotorSystem {
        attribute hoverPowerW : Real = 1750.0;
      }
      constraint def HoverMargin {
        constraint { Battery.maxPowerW >= RotorSystem.hoverPowerW * 1.25 }
      }
    }
    """
    comp_pass = execute_tool("compile_and_verify_sysml", {"sysml_code": sysml_model})
    assert comp_pass["all_constraints_satisfied"] is True

    comp_fail = execute_tool(
        "compile_and_verify_sysml",
        {"sysml_code": sysml_model, "override_attributes": {"RotorSystem.hoverPowerW": 2100.0}},
    )
    assert comp_fail["all_constraints_satisfied"] is False


def test_empirical_proof_benchmark_and_sha256_audit_chain():
    clear_decision_log()
    proof = execute_tool("run_hallucination_proof_benchmark", {"include_live_llm": False})
    assert proof["pass_rate_pct"] == 100.0
    assert proof["traps_passed"] == 12

    chain = verify_audit_chain(100)
    assert chain["integrity_verified"] is True
    assert chain["cryptographically_verified_entries"] >= 1


def test_fastapi_and_mcp_registration():
    assert len(TOOL_DEFINITIONS) >= 26
    client = TestClient(app)
    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["version"] == "4.0.0"

    r_dom = client.get("/api/v3/domains")
    assert r_dom.status_code == 200
    assert r_dom.json()["total_certified_domains"] == 8

    r_gpt = client.get("/chatgpt-openapi.json?public_url=https://syspilot-demo.example.com")
    assert r_gpt.status_code == 200
    assert r_gpt.json()["servers"][0]["url"] == "https://syspilot-demo.example.com"


def test_mcda_weight_stability_and_belton_gear_rank_reversal():
    """Audits the Mars Orbiter near-tie (Busek BHT-600 vs Safran PPS-1350G) for exact weight-flip boundaries & Rank Reversal."""
    orb = execute_tool(
        "evaluate_domain_pack",
        {"domain_id": "aerospace_orbital", "inputs": {"heliocentric_distance_au": 1.524, "target_delta_v_ms": 2600.0, "payload_power_w": 750.0}},
    )
    viable = orb["catalog_filtering"]["viable_candidates"]
    stab = execute_tool(
        "audit_mcda_weight_stability",
        {
            "problem_name": "Mars Orbiter Propulsion Near-Tie Audit",
            "candidates": viable,
            "criteria": [
                {"name": "isp_s", "direction": "maximize", "weight": 0.35, "unit": "s"},
                {"name": "dry_module_mass_kg", "direction": "minimize", "weight": 0.25, "unit": "kg"},
                {"name": "trl_reliability_score", "direction": "maximize", "weight": 0.25, "unit": "TRL"},
                {"name": "cost_kusd", "direction": "minimize", "weight": 0.15, "unit": "kUSD"},
            ],
            "perturbation_pct": 30.0,
            "n_trials": 2000,
            "seed": 42,
        },
    )
    assert "Busek BHT-600" in stab["baseline_winner"]
    assert "Safran PPS-1350G" in stab["baseline_runner_up"]
    assert stab["score_gap"] < 0.05  # Near-tie!
    isp_flip = next(b for b in stab["weight_flip_boundaries"] if b["criterion"] == "isp_s")
    assert isp_flip["critical_flip_weight"] is not None
    assert abs(isp_flip["weight_delta_to_flip"]) < 0.05  # Tiny <5% Isp weight shift flips rank #1!
    assert len(stab["rank_reversal_checks"]) >= 1


def test_closed_loop_self_healing_vmodel_and_executable_sysml_roundtrip():
    """Verifies Closed-Loop V-Model self-healing convergence + round-trip 5-package OMG SysML v2 compilation."""
    vmodel = execute_tool(
        "run_closed_loop_mbse_vmodel",
        {
            "domain_id": "solar_pv",
            "inputs": {"panel_count": 14, "T_min": -10.0},
            "required_safety_margin_pct": 10.0,
            "max_acceptable_pf_pct": 0.5,
            "max_acceptable_rpn": 100,
        },
    )
    assert vmodel["converged"] is True
    assert vmodel["self_healing_triggered"] is True
    assert vmodel["total_iterations_run"] >= 2
    assert len(vmodel["derived_requirements_synthesized"]) >= 1
    assert "flowchart LR" in vmodel["mermaid_rflp_diagram"]
    for pkg_name in ("RequirementsPkg", "FunctionalPkg", "LogicalPkg", "PhysicalPkg", "VerificationAndAllocationsPkg"):
        assert pkg_name in vmodel["omg_sysml_v2_full_model"]

    # Round-trip compile the emitted 5-package SysML v2 model with strict_metamodel=True!
    compiled = execute_tool(
        "compile_and_verify_sysml",
        {"sysml_code": vmodel["omg_sysml_v2_full_model"], "strict_metamodel": True},
    )
    assert compiled["all_constraints_satisfied"] is True
    assert compiled["metamodel_conformance_passed"] is True
    assert compiled["orphan_requirements"] == []
    assert compiled["unallocated_logical_parts"] == []
    assert compiled["port_conjugation_errors"] == []
    assert len(compiled["satisfy_links"]) >= 4
    assert len(compiled["port_connections_verified"]) >= 2
    assert len(compiled["extracted_ports"]) >= 2
    assert len(compiled["extracted_allocations"]) >= 2
    assert "SysML v2 Internal Block" in vmodel["mermaid_sysml_ibd_diagram"]
    assert os.path.exists(vmodel["visual_cockpit_html_path"])

    # Also verify FastAPI endpoint on the new Green Hydrogen domain pack
    client = TestClient(app)
    r_h2 = client.post(
        "/api/v3/closed-loop-vmodel",
        json={"domain_id": "green_h2_electrolyzer", "inputs": {"target_h2_rate_kgh": 22.0}},
    )
    assert r_h2.status_code == 200
    assert r_h2.json()["converged"] is True


def test_universal_causal_proof_engine():
    # Prove biomechanical scaling law: why bone compressive stress grows linearly with animal size L!
    res = execute_tool(
        "reason_and_prove_universe",
        {
            "question_or_hypothesis": "Why cannot terrestrial animals scale isometrically to 10x size without bone fracture?",
            "domain": "biophysics_scaling",
            "knowns": {"rho_body": "1050 kg/m**3", "L_size": "4.0 m", "k_bone_area": 0.04},
            "equations": [
                "mass = rho_body * L_size**3",
                "weight = mass * g0",
                "A_bone = k_bone_area * L_size**2",
                "sigma_bone = weight / A_bone",
            ],
            "expected_units": {"sigma_bone": "MPa"},
            "constraints": ["sigma_bone <= 150 MPa"],
        },
    )
    assert res["dimensional_firewall_passed"] is True
    assert res["causal_elasticities"][0]["input_variable"] in ("L_size", "rho_body", "k_bone_area")
    l_el = next(e for e in res["causal_elasticities"] if e["input_variable"] == "L_size")
    assert abs(l_el["numerical_elasticity"] - 1.0) < 1e-6  # sigma_bone scales as L^3 / L^2 = L^1!
    assert "DEDUCTIVE FIRST-PRINCIPLES PROOF CERTIFICATE" in res["deductive_proof_certificate"]


def test_enterprise_csv_plm_ingestion_and_n_parallel_scaling():
    """Ingests a live 5-row CSV vendor BOM for a 45 MW Green H2 plant and verifies automatic N-parallel modular array synthesis."""
    csv_bom = (
        "name,rated_power_mw,capex_musd,eff_lhv_pct,lifetime_kh\n"
        "VendorA_2.5MW_Skid,2.5,2.2,65.0,70\n"
        "VendorB_10MW_PEM,10.0,8.4,66.5,80\n"
        "VendorC_15MW_Alk,15.0,11.2,65.8,90\n"
        "VendorD_12.5MW_PEM,12.5,9.9,67.4,82\n"
        "VendorE_LowEff_15MW,15.0,9.5,58.0,65\n"
    )
    res = execute_tool(
        "evaluate_custom_plm_bom",
        {
            "system_name": "45 MW Industrial Green Hydrogen Modular Plant",
            "bom_data": csv_bom,
            "total_required_capacity": 45.0,
            "unit_capacity_column": "rated_power_mw",
            "unit_cost_column": "capex_musd",
            "allow_modular_parallel_scaling": True,
            "max_parallel_units": 12,
            "compatibility_constraints": ["eff_lhv_pct >= 62.0"],
            "criteria": [
                {"name": "array_total_cost", "direction": "minimize", "weight": 0.35, "unit": "MUSD"},
                {"name": "eff_lhv_pct", "direction": "maximize", "weight": 0.35, "unit": "%"},
                {"name": "lifetime_kh", "direction": "maximize", "weight": 0.30, "unit": "khr"},
            ],
            "required_safety_margin_pct": 12.0,
        },
    )
    assert res["total_ingested_rows"] == 5
    assert res["viable_architectures_count"] == 3  # 2.5MW (>12 units) & LowEff (<62%) rejected!
    assert res["n_parallel_units_selected"] >= 4
    assert res["capacity_margin_pct"] >= 12.0
    mod_sysml = execute_tool(
        "compile_and_verify_sysml",
        {"sysml_code": res["sysml_v2_modular_package"], "strict_metamodel": True},
    )
    assert mod_sysml["all_constraints_satisfied"] is True


def test_zero_eval_security_and_deterministic_visual_cockpit():
    """Proves 0 raw Python eval() calls exist anywhere in app/ and verifies zero-CDN Interactive SVG/HTML Cockpit."""
    app_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app")
    offending_files = []
    for root, _, files in os.walk(app_root):
        for fn in files:
            if fn.endswith(".py"):
                fpath = os.path.join(root, fn)
                with open(fpath, "r", encoding="utf-8") as f:
                    src = f.read()
                # Strip comments and docstrings roughly via AST or check raw token `eval(`
                if re.search(r"(?<![A-Za-z0-9_.])eval\s*\(", src):
                    # Ensure it's not inside a comment/docstring by checking AST Call nodes
                    import ast as _ast
                    tree = _ast.parse(src)
                    for node in _ast.walk(tree):
                        if isinstance(node, _ast.Call) and isinstance(node.func, _ast.Name) and node.func.id == "eval":
                            offending_files.append(fpath)
    assert offending_files == [], f"Found forbidden eval() calls in: {offending_files}"

    # Verify AST sandbox actively blocks code-injection attempts
    with pytest.raises(ValueError):
        safe_eval_expr("__import__('os').system('echo blocked')", {})
    with pytest.raises(ValueError):
        safe_eval_expr("(1).__class__", {})

    # Verify deterministic zero-CDN Visual Cockpit tool & FastAPI HTML endpoint
    vis = execute_tool(
        "generate_visual_mbse_cockpit",
        {"domain_id": "solar_pv", "inputs": {"panel_count": 14, "T_min": -10.0}, "required_safety_margin_pct": 10.0},
    )
    html_doc = vis["self_contained_html"]
    assert "<svg" in html_doc
    assert "Ideal Utopia (10,10)" in html_doc
    assert "AIAG-VDA" in html_doc
    assert '<script src="http' not in html_doc  # 100% zero external CDN -> Claude CSP safe!

    client = TestClient(app)
    r_html = client.get("/api/v3/visual-cockpit/aerospace_orbital.html")
    assert r_html.status_code == 200
    assert "<svg" in r_html.text


def test_mbse_digital_thread_reqif_sysml_and_incose_n2_dsm():
    """Verifies OMG ReqIF 1.2 XML export, .sysml round-trip compilation, ISO 29148 CSV matrix, INCOSE N^2 DSM, and requirements.txt completeness."""
    import csv
    import xml.etree.ElementTree as ET

    vm = execute_tool(
        "run_closed_loop_mbse_vmodel",
        {
            "domain_id": "solar_pv",
            "inputs": {"panel_count": 14, "T_min": -10.0},
            "required_safety_margin_pct": 10.0,
            "max_acceptable_pf_pct": 0.5,
        },
    )
    # 1. Verify INCOSE N^2 DSM
    n2 = vm["incose_n2_interface_matrix"]
    assert n2["interface_couplings_count"] >= 2
    assert "<svg" in n2["svg_n2_dsm"]
    assert "INCOSE N² DSM" in n2["svg_n2_dsm"]
    assert any(c["consens_flow_code"] in ("E", "M", "I", "S") for c in n2["couplings"])

    # 2. Verify exported .sysml file round-trip compiles with strict_metamodel=True
    assert os.path.exists(vm["sysml_export_path"])
    with open(vm["sysml_export_path"], "r", encoding="utf-8") as f_sys:
        sysml_on_disk = f_sys.read()
    comp_disk = execute_tool("compile_and_verify_sysml", {"sysml_code": sysml_on_disk, "strict_metamodel": True})
    assert comp_disk["all_constraints_satisfied"] is True
    assert comp_disk["metamodel_conformance_passed"] is True

    # 3. Verify OMG ReqIF 1.2 XML specification validity & derived requirement inclusion
    assert os.path.exists(vm["reqif_export_path"])
    tree = ET.parse(vm["reqif_export_path"])
    root = tree.getroot()
    ns = {"r": "http://www.omg.org/spec/ReqIF/20110401/reqif.xsd"}
    assert root.tag == "{http://www.omg.org/spec/ReqIF/20110401/reqif.xsd}REQ-IF"
    spec_objs = root.findall(".//r:SPEC-OBJECT", ns)
    assert len(spec_objs) >= 4  # 3 baseline RFLP + 1 synthesized REQ-DERIVED-01
    long_names = [so.attrib.get("LONG-NAME", "") for so in spec_objs]
    assert "REQ-DERIVED-01" in long_names

    # 4. Verify ISO/IEC/IEEE 29148 RFLP CSV Matrix
    assert os.path.exists(vm["rflp_csv_export_path"])
    with open(vm["rflp_csv_export_path"], "r", encoding="utf-8") as f_csv:
        rows = list(csv.DictReader(f_csv))
    assert len(rows) >= 4
    assert all(r["verification_status"] == "VERIFIED" for r in rows)

    # 5. Verify requirements.txt declares httpx so fresh-clone pytest never fails
    req_txt_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")
    with open(req_txt_path, "r", encoding="utf-8") as f_req:
        req_content = f_req.read().lower()
    for pkg in ("fastapi", "httpx", "pint", "sympy", "scipy", "numpy", "pyyaml", "mcp", "pytest"):
        assert pkg in req_content, f"Missing {pkg} in requirements.txt"


def test_v42_single_call_mcp_referential_sysml_and_mars_wet_mass():
    """Verifies SysPilot v4.2: 8 read-only MCP power tools, 5-layer SysML referential integrity, custom_catalog CSV ingestion, cross-method divergence, and Mars 620 kg Tsiolkovsky wet-mass + eclipse physics."""
    import mcp_server

    # 1. All 10 orthogonal MCP tools registered (8 core V-Model/Physics/SysML tools + 2 Glass-Box Notebook & Audit Viewer tools), all read-only
    mcp_tools = mcp_server.mcp._tool_manager.list_tools()
    assert len(mcp_tools) == 10
    for t in mcp_tools:
        ann = t.annotations.model_dump(by_alias=True) if t.annotations else {}
        assert ann.get("readOnlyHint") is True
        assert ann.get("destructiveHint") is False
        assert ann.get("openWorldHint") is False

    # 2. Custom CSV catalog direct ingestion + Cross-Method Divergence + Pre-compiled 0-undefined-ref SysML + Inline HTML
    repo_root = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(repo_root, "benchmarks", "datasheets", "01_solar_inverters_datasheet.csv"), encoding="utf-8") as f1:
        csv_solar = f1.read()
    vm_solar = execute_tool(
        "run_closed_loop_mbse_vmodel",
        {
            "domain_id": "solar_pv",
            "inputs": {"panel_count": 14, "T_min": -10.0},
            "custom_catalog": csv_solar,
            "include_builtin_catalog": False,
            "required_safety_margin_pct": 10.0,
        },
    )
    assert "User-Uploaded Custom Datasheet" in vm_solar["catalog_source"]
    assert vm_solar["final_selected_component"] == "ABB Trio 900"
    assert vm_solar["sysml_compiler_verification"]["referential_integrity_passed"] is True
    assert vm_solar["sysml_compiler_verification"]["undefined_references"] == []
    assert vm_solar["final_mcda_and_stability"]["ranking"]["method_divergence_detected"] is True
    assert vm_solar["audit_chain_verification"]["integrity_verified"] is True
    assert "<svg" in vm_solar["self_contained_html"]

    # 3. Mars 620 kg launch adapter Tsiolkovsky limit rejects Aerojet R-4D (1,036 kg > 620 kg) + solves eclipse budget
    with open(os.path.join(repo_root, "benchmarks", "datasheets", "02_mars_propulsion_datasheet.csv"), encoding="utf-8") as f2:
        csv_mars = f2.read()
    vm_mars = execute_tool(
        "run_closed_loop_mbse_vmodel",
        {
            "domain_id": "aerospace_orbital",
            "inputs": {
                "dry_mass_kg": 450.0,
                "max_wet_mass_kg": 620.0,
                "target_delta_v_ms": 2600.0,
                "payload_power_w": 750.0,
                "heliocentric_distance_au": 1.524,
                "orbit_altitude_km": 400.0,
            },
            "custom_catalog": csv_mars,
            "include_builtin_catalog": False,
        },
    )
    rejected_mars = [r["name"] for r in vm_mars["final_compatibility"]["rejected_candidates"]]
    assert "Aerojet Bipropellant MON-MMH R-4D" in rejected_mars
    assert abs(vm_mars["solved_physics"]["solved_quantities"]["eclipse_duration_min"]["value"] - 41.601) < 0.05
    assert abs(vm_mars["solved_physics"]["solved_quantities"]["eclipse_recharged_solar_area_m2"]["value"] - 8.054) < 0.05


def test_glass_box_jupyter_trace_notebooks_and_audit_viewer():
    """Verifies pre-executed 11-step Glass-Box Jupyter Calculation Trace Notebooks (with circuit/technical SVGs) across all 4 benchmark cases + Audit Log Viewer."""
    import json
    import mcp_server
    from app.schemas.universal_models import ClosedLoopVModelParams, CustomPLMBOMParams

    repo_root = os.path.dirname(os.path.abspath(__file__))

    # 1. Case 1 (Solar PV Self-Healing) -> generate_calculation_trace
    mcp_server.run_closed_loop_mbse_vmodel(
        ClosedLoopVModelParams(
            domain_id="solar_pv",
            inputs={"panel_count": 14, "voc_stc": 51.2, "vmp_stc": 42.8, "alpha_voc": -0.0025, "alpha_vmp": -0.0025, "power_stc": 500.0, "T_min": -10.0},
            required_safety_margin_pct=10.0,
        )
    )
    nb_resp_1 = json.loads(mcp_server.generate_calculation_trace())
    assert os.path.exists(nb_resp_1["notebook_path"])
    with open(nb_resp_1["notebook_path"], encoding="utf-8") as f_nb1:
        nb1 = json.load(f_nb1)
    assert len(nb1["cells"]) == 21
    code_cells_1 = [c for c in nb1["cells"] if c["cell_type"] == "code"]
    assert all(c["execution_count"] is not None and len(c["outputs"]) > 0 for c in code_cells_1)

    # 2. Case 2 (Mars Capture Orbiter with 620 kg limit) -> generate_calculation_trace
    with open(os.path.join(repo_root, "benchmarks", "datasheets", "02_mars_propulsion_datasheet.csv"), encoding="utf-8") as f2:
        csv_mars = f2.read()
    mcp_server.run_closed_loop_mbse_vmodel(
        ClosedLoopVModelParams(
            domain_id="aerospace_orbital",
            inputs={"dry_mass_kg": 450.0, "max_wet_mass_kg": 620.0, "target_delta_v_ms": 2600.0, "payload_power_w": 750.0, "heliocentric_distance_au": 1.524, "orbit_altitude_km": 400.0},
            custom_catalog=csv_mars,
            include_builtin_catalog=False,
        )
    )
    nb_resp_2 = json.loads(mcp_server.generate_calculation_trace())
    assert os.path.exists(nb_resp_2["notebook_path"])

    # 3. Case 3 (45 MW Green H2 Modular N-Parallel Plant) -> generate_calculation_trace
    with open(os.path.join(repo_root, "benchmarks", "datasheets", "03_green_h2_electrolyzer_skids_datasheet.csv"), encoding="utf-8") as f3:
        csv_h2 = f3.read()
    mcp_server.evaluate_custom_plm_bom_tool(
        CustomPLMBOMParams(
            system_name="45 MW Industrial Green Hydrogen Plant",
            bom_data=csv_h2,
            total_required_capacity=45.0,
            unit_capacity_column="rated_power_mw",
            unit_cost_column="capex_musd",
            allow_modular_parallel_scaling=True,
            max_parallel_units=12,
            compatibility_constraints=["eff_lhv_pct >= 62.0"],
            criteria=[
                {"name": "array_total_cost", "direction": "minimize", "weight": 0.45, "unit": "MUSD"},
                {"name": "eff_lhv_pct", "direction": "maximize", "weight": 0.35, "unit": "%"},
                {"name": "lifetime_kh", "direction": "maximize", "weight": 0.20, "unit": "khr"},
            ],
            required_safety_margin_pct=12.0,
        )
    )
    nb_resp_3 = json.loads(mcp_server.generate_calculation_trace())
    assert os.path.exists(nb_resp_3["notebook_path"])
    assert "plm_modular_plant_calculation_trace.ipynb" in nb_resp_3["notebook_path"]

    # 4. Direct domain_id generation for Structural Girder (Case 4), then restore Case 1 (solar_pv) as default latest cache & test Audit Viewer
    nb_resp_4 = json.loads(mcp_server.generate_calculation_trace(domain_id="structural_mech"))
    assert os.path.exists(nb_resp_4["notebook_path"])

    nb_resp_solar_restore = json.loads(mcp_server.generate_calculation_trace(domain_id="solar_pv"))
    assert "solar_pv_calculation_trace.ipynb" in nb_resp_solar_restore["notebook_path"]

    aud_resp = json.loads(mcp_server.generate_audit_log_viewer())
    assert aud_resp["chain_intact"] is True
    assert os.path.exists(aud_resp["viewer_path"])


if __name__ == "__main__":
    test_all_eight_certified_domain_packs()
    test_geostationary_orbit_inverse_first_principles_solve()
    test_open_world_submarine_hull_and_dimensional_firewall_blocking()
    test_combinatorial_system_synthesis_and_pareto()
    test_universal_fmeca_blind_spot_and_cascading_faults()
    test_monte_carlo_reproducibility_and_executable_sysml()
    test_empirical_proof_benchmark_and_sha256_audit_chain()
    test_fastapi_and_mcp_registration()
    test_universal_causal_proof_engine()
    test_mcda_weight_stability_and_belton_gear_rank_reversal()
    test_closed_loop_self_healing_vmodel_and_executable_sysml_roundtrip()
    test_enterprise_csv_plm_ingestion_and_n_parallel_scaling()
    test_zero_eval_security_and_deterministic_visual_cockpit()
    test_mbse_digital_thread_reqif_sysml_and_incose_n2_dsm()
    test_v42_single_call_mcp_referential_sysml_and_mars_wet_mass()
    test_glass_box_jupyter_trace_notebooks_and_audit_viewer()
    print("ALL SYSPILOT v4.2 DEFENSE-GRADE MBSE, JUPYTER TRACE & VISUAL COCKPIT TESTS PASSED 100%!")
