"""Quick smoke tests for SysPilot plugin — no LLM needed."""
from app.schemas.models import (
    EnvironmentParams, PVModuleSpec, TradeOffParams, FailureModeParams,
    SysMLRequest, SysMLPortSpec, SysMLAllocationSpec, RFLPTraceabilityParams
)
from app.core.physics_engine import evaluate_compatibility
from app.core.mcda_engine import run_mcda_tradeoff
from app.core.failure_engine import analyze_failure_modes
from app.core.sysml_engine import generate_sysml, generate_sysml_allocations
from app.core.decision_log import get_decision_log, clear_decision_log
from app.core.sensitivity_engine import run_sensitivity_analysis
from app.core.report_engine import generate_decision_report, generate_rflp_traceability_matrix


def test_compatibility():
    print("=== Compatibility Analysis ===")
    result = evaluate_compatibility(EnvironmentParams(panel_count=14, min_temp_c=-10))
    print(f"String Voltage (Cold): {result.calculated_string_voltage}V | Hot MPPT (70C): {result.v_mpp_min}V | Array: {result.array_power_kw}kW")
    print(f"Viable: {[c.model_name for c in result.viable_candidates]}")
    print(f"Rejected: {[(c.model_name, c.rejection_type) for c in result.rejected_candidates]}")
    assert any(c.rejection_type == "Overvoltage (Cold)" for c in result.rejected_candidates)
    assert any(c.model_name == "Sungrow SG110CX" and c.rejection_type == "Capacity Mismatch (Sizing)" for c in result.rejected_candidates)
    assert "Sungrow SG110CX" not in [c.model_name for c in result.viable_candidates]

    # Test Under-voltage (Hot MPPT) with a short 4-panel string (v_mpp_min = 151.9V < 200V)
    short_res = evaluate_compatibility(EnvironmentParams(panel_count=4, min_temp_c=-10))
    print(f"Short String (4 panels) Hot MPPT: {short_res.v_mpp_min}V -> Rejected: {len(short_res.rejected_candidates)}")
    assert all(c.rejection_type == "Under-voltage (Hot MPPT)" for c in short_res.rejected_candidates)

    # Test custom PVModuleSpec
    custom_pv = PVModuleSpec(
        model_name="SunPower Maxeon 6",
        voc_stc=54.5,
        vmp_stc=45.4,
        temp_coef_voc=-0.0024,
        temp_coef_vmp=-0.0029,
    )
    custom_res = evaluate_compatibility(EnvironmentParams(panel_count=14, min_temp_c=-10, pv_module=custom_pv))
    print(f"Custom PV ({custom_res.pv_module_used}): Cold Voc={custom_res.calculated_string_voltage}V, Hot Vmpp={custom_res.v_mpp_min}V")
    print(f"\nSysML v2:\n{result.sysml_notation}")


def test_mcda():
    print("\n=== MCDA Trade-Off ===")
    result = run_mcda_tradeoff(TradeOffParams(
        selected_models=["SMA Hybrid 800", "ABB Trio 900", "Fronius Symo", "SolarEdge SE10K"],
        weights={"Capital Cost": 0.3, "Efficiency": 0.3, "20-Yr LCOE": 0.2, "Supply Risk": 0.2}
    ))
    for arch in result.ranked_architectures:
        print(f"  #{arch.rank} {arch.model_name}: {arch.composite_score} | Normalized: {arch.normalized_scores}")
    print(f"Recommendation: {result.recommendation}")

    # Verify edge case: max_val == min_val (single candidate -> no ZeroDivisionError, score = 10.0)
    single = run_mcda_tradeoff(TradeOffParams(
        selected_models=["Fronius Symo"],
        weights={"Capital Cost": 0.5, "Efficiency": 0.5}
    ))
    assert single.ranked_architectures[0].composite_score == 10.0, "Identical min/max should yield 10.0"


def test_failure():
    print("\n=== Failure Mode Analysis ===")
    result = analyze_failure_modes(FailureModeParams(
        inverter_model="Sunny Tripower",
        operating_voltage=745.0,
        ambient_temp_c=-15,
        load_factor=1.2
    ))
    print(f"Overall Risk: {result.overall_risk} (max RPN {result.max_rpn})")
    for fm in result.failure_modes:
        print(f"  [RPN {fm.rpn} = {fm.severity}x{fm.occurrence}x{fm.detection}] {fm.failure_mode_name} -- {fm.mitigation_strategy}")
    for rec in result.mitigation_recommendations:
        print(f"  RECOMMENDATION: {rec}")


def test_sysml():
    print("\n=== SysML v2 Generation ===")
    result = generate_sysml(SysMLRequest(
        component_name="SolarInverter",
        component_type="part",
        properties={"maxVoltage": "900", "efficiency": "98.6", "manufacturer": "ABB"},
        connections=["PVString", "GridInterface"],
        ports=[
            SysMLPortSpec(direction="out", port_name="dcPower", port_type="ElectricalPower", item_flow="DCStringCurrent"),
            SysMLPortSpec(direction="in", port_name="gridPower", port_type="ACInterconnection", item_flow="ThreePhaseAC"),
        ],
        allocations=[
            SysMLAllocationSpec(source="FunctionalDef", target="LogicalDef"),
            SysMLAllocationSpec(source="LogicalDef", target="SolarInverter"),
        ],
    ))
    print(result.notation)
    assert "out port dcPower : ElectricalPower" in result.notation
    assert "in port gridPower : ACInterconnection" in result.notation
    assert "allocate FunctionalDef to LogicalDef;" in result.notation
    print("\nExplicit RFLP Allocations Block:\n" + generate_sysml_allocations())


def test_rflp_traceability_matrix():
    print("\n=== RFLP Traceability Matrix ===")
    matrix = generate_rflp_traceability_matrix(RFLPTraceabilityParams(
        selected_inverter="SMA Hybrid 800",
        panel_count=14,
        min_temp_c=-10.0,
        target_capacity_kw=7.0,
    ))
    print(f"Selected Inverter: {matrix.selected_inverter} | PV Module: {matrix.pv_module} | FMECA Risk: {matrix.fmeca_overall_risk} (Max RPN: {matrix.fmeca_max_rpn})")
    print(matrix.markdown_table)
    print("\nSysML Allocations:\n" + matrix.sysml_allocations)
    assert len(matrix.rows) >= 4
    assert matrix.fmeca_max_rpn > 0
    assert "FMECA RPN=" in matrix.markdown_table
    assert "SMA Hybrid 800" in matrix.markdown_table


def test_audit_log():
    print("\n=== Decision Audit Log ===")
    log = get_decision_log(10)
    print(f"Total entries: {log.total_entries}")
    for entry in log.entries[-3:]:
        print(f"  [{entry.timestamp}] {entry.action}: {entry.result_summary}")


def test_sensitivity():
    print("\n=== Sensitivity Analysis ===")
    result = run_sensitivity_analysis(14, -10, "panel_count")
    print(f"Varying: {result.parameter_varied}")
    print(f"Base: {result.base_case.panel_count} panels -> {result.base_case.calculated_voltage}V")
    for s in result.scenarios:
        print(f"  {s.panel_count} panels -> {s.calculated_voltage}V ({s.viable_count} viable)")

    result2 = run_sensitivity_analysis(14, -10, "temperature")
    print(f"\nVarying: {result2.parameter_varied}")
    for s in result2.scenarios:
        print(f"  {s.min_temp_c}C -> {s.calculated_voltage}V ({s.viable_count} viable)")


def test_decision_report():
    print("\n=== Decision Report ===")
    report = generate_decision_report(20)
    print(f"Total decisions: {report.total_decisions}")
    print(f"RFLP Summary: {report.rflp_summary}")
    print(report.report_text[:500])


def test_mcda_flexible_keys():
    print("\n=== MCDA Flexible Keys ===")
    result = run_mcda_tradeoff(TradeOffParams(
        selected_models=["SMA Hybrid 800", "ABB Trio 900"],
        weights={"cost": 0.4, "efficiency": 0.3, "lcoe": 0.2, "risk": 0.1}
    ))
    top = result.ranked_architectures[0]
    print(f"Top: {top.model_name} (score {top.composite_score})")
    assert top.composite_score > 0, "MCDA scores should be > 0 with flexible keys"
    print("PASS: Flexible key matching works!")


if __name__ == "__main__":
    clear_decision_log()
    test_compatibility()
    test_mcda()
    test_mcda_flexible_keys()
    test_failure()
    test_sysml()
    test_rflp_traceability_matrix()
    test_sensitivity()
    test_decision_report()
    test_audit_log()
