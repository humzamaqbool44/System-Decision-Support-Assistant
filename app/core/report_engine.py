from datetime import datetime, timezone
from collections import Counter
from app.schemas.models import (
    DecisionReport,
    DecisionLogEntry,
    EnvironmentParams,
    TradeOffParams,
    FailureModeParams,
    RFLPTraceabilityParams,
    RFLPTraceabilityRow,
    RFLPTraceabilityMatrix,
    SysMLAllocationSpec,
)
from app.core.decision_log import get_decision_log
from app.core.physics_engine import evaluate_compatibility, load_plm_catalog
from app.core.mcda_engine import run_mcda_tradeoff
from app.core.failure_engine import analyze_failure_modes
from app.core.sysml_engine import generate_sysml_allocations


def generate_decision_report(limit: int = 100) -> DecisionReport:
    """Generates a structured decision report from the audit log."""
    log = get_decision_log(limit)
    entries = log.entries

    phase_counts = Counter(e.rflp_phase for e in entries if e.rflp_phase)

    lines = [
        "SYSPILOT DECISION REPORT",
        "=" * 40,
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"Total Decisions Logged: {log.total_entries}",
        "",
        "RFLP PHASE DISTRIBUTION:",
    ]
    for phase in ["Requirements", "Functional", "Logical", "Physical"]:
        count = phase_counts.get(phase, 0)
        bar = "#" * count
        lines.append(f"  {phase:15s} | {bar} ({count})")

    lines.append("")
    lines.append("DECISION TRAIL:")
    lines.append("-" * 40)

    for i, entry in enumerate(entries, 1):
        lines.append(f"\n[{i}] {entry.action} ({entry.rflp_phase})")
        lines.append(f"    Time:   {entry.timestamp}")
        lines.append(f"    Result: {entry.result_summary}")
        lines.append(f"    Basis:  {entry.decision_basis}")

    lines.append("")
    lines.append("=" * 40)
    lines.append("All computations are deterministic and reproducible.")
    lines.append("No LLM inference was used for any numerical result.")

    return DecisionReport(
        generated_at=datetime.now(timezone.utc).isoformat(),
        total_decisions=log.total_entries,
        rflp_summary=dict(phase_counts),
        entries=entries,
        report_text="\n".join(lines)
    )


def generate_rflp_traceability_matrix(
    params: RFLPTraceabilityParams | None = None,
) -> RFLPTraceabilityMatrix:
    """Generates a structured RFLP Traceability Matrix (JSON + Markdown table + SysML v2 allocations)
    by dynamically running the physics compatibility, MCDA trade-off, and quantitative FMECA engines."""
    if params is None:
        params = RFLPTraceabilityParams()

    log = get_decision_log(params.limit)
    inferred_panels = params.panel_count
    inferred_temp = params.min_temp_c
    inferred_inverter = params.selected_inverter

    for entry in reversed(log.entries):
        if inferred_panels is None and "panel_count" in entry.inputs:
            inferred_panels = int(entry.inputs["panel_count"])
        if inferred_temp is None and "min_temp_c" in entry.inputs:
            inferred_temp = float(entry.inputs["min_temp_c"])
        if inferred_inverter is None:
            if "inverter_model" in entry.inputs:
                inferred_inverter = str(entry.inputs["inverter_model"])
            elif entry.action == "MCDA Trade-Off" and "Top ranked:" in entry.result_summary:
                inferred_inverter = entry.result_summary.split("Top ranked:")[1].split("(")[0].strip()

    panel_count = inferred_panels if inferred_panels is not None else 14
    min_temp_c = inferred_temp if inferred_temp is not None else -10.0

    # 1. Execute deterministic physics compatibility + sizing filter
    compat = evaluate_compatibility(EnvironmentParams(panel_count=panel_count, min_temp_c=min_temp_c))
    catalog = {item["model_name"]: item for item in load_plm_catalog()}
    viable_names = [c.model_name for c in compat.viable_candidates]
    rejected_map = {r.model_name: r for r in compat.rejected_candidates}

    # 2. Execute MCDA trade-off across viable candidates to select/verify physical inverter
    mcda_top_score = None
    if viable_names:
        mcda_res = run_mcda_tradeoff(
            TradeOffParams(
                selected_models=viable_names,
                weights={"Capital Cost": 0.3, "Efficiency": 0.3, "20-Yr LCOE": 0.2, "Supply Risk": 0.2},
                array_power_kw=compat.array_power_kw,
            )
        )
        default_viable = mcda_res.ranked_architectures[0].model_name
        score_lookup = {a.model_name: a.composite_score for a in mcda_res.ranked_architectures}
    else:
        default_viable = "SMA Hybrid 800"
        score_lookup = {}

    # Enforce proper filtering: if no inverter was explicitly requested (or if an unviable one was inferred from log), use viable top-ranked
    if params.selected_inverter and params.selected_inverter in catalog:
        selected_inverter = params.selected_inverter
    elif inferred_inverter and inferred_inverter in viable_names:
        selected_inverter = inferred_inverter
    else:
        selected_inverter = default_viable

    inv_spec = catalog[selected_inverter]
    mcda_top_score = score_lookup.get(selected_inverter)

    # 3. Dynamically execute Quantitative FMECA failure engine on the selected inverter and conditions
    rated_kw = float(inv_spec.get("rated_power_kw", 10.0))
    load_factor = min(1.5, max(0.0, round(compat.array_power_kw / rated_kw, 2)))
    fmeca = analyze_failure_modes(
        FailureModeParams(
            inverter_model=selected_inverter,
            operating_voltage=compat.calculated_string_voltage,
            ambient_temp_c=min_temp_c,
            min_temp_c=min_temp_c,
            load_factor=load_factor,
        )
    )
    fm_by_name = {f.failure_mode_name: f for f in fmeca.failure_modes}
    ov_fm = fm_by_name.get("Overvoltage Trip Event", fmeca.failure_modes[0])
    th_fm = fm_by_name.get("Thermal Stress on IGBTs", fmeca.failure_modes[0])
    ol_fm = fm_by_name.get("Overload Condition", fmeca.failure_modes[0])
    sc_fm = fm_by_name.get("Supply Chain Disruption", fmeca.failure_modes[0])

    is_rejected = selected_inverter in rejected_map
    rejection_detail = rejected_map[selected_inverter].reason if is_rejected else ""

    rows = [
        RFLPTraceabilityRow(
            trace_id="RFLP-01",
            requirement=(
                f"Cold-Weather Voltage Limit: T_min = {min_temp_c}°C, "
                f"IEC 62548 Voc_cold = {compat.calculated_string_voltage}V <= V_max"
            ),
            functional=(
                f"Overvoltage Trip Protection [FMECA RPN={ov_fm.rpn} "
                f"(S={ov_fm.severity}xO={ov_fm.occurrence}xD={ov_fm.detection})]"
            ),
            logical=f"PVString ({panel_count} series modules, {compat.array_power_kw}kW) -> DCInputProtectionBus",
            physical=(
                f"{selected_inverter} (v_limit={inv_spec['v_limit']}V, rated={rated_kw}kW) + "
                f"{compat.pv_module_used} ({panel_count}x panels)"
            ),
            verification_status=(
                f"Rejected ({rejection_detail})"
                if is_rejected and rejected_map[selected_inverter].rejection_type == "Overvoltage (Cold)"
                else f"Verified (Voc margin {round(inv_spec['v_limit'] - compat.calculated_string_voltage, 1)}V, RPN={ov_fm.rpn})"
            ),
        ),
        RFLPTraceabilityRow(
            trace_id="RFLP-02",
            requirement=(
                f"Hot-Weather MPPT Tracking: T_cell = 70°C, "
                f"V_mpp_min = {compat.v_mpp_min}V >= V_mppt_min"
            ),
            functional="Dynamic Maximum Power Point Tracking (MPPT) under High Thermal Load",
            logical="MPPTTrackerSubsystem (out port dcPower : ElectricalPower)",
            physical=f"{selected_inverter} MPPT Stage (mppt_min={inv_spec.get('mppt_min', 200.0)}V)",
            verification_status=(
                f"Rejected ({rejection_detail})"
                if is_rejected and rejected_map[selected_inverter].rejection_type == "Under-voltage (Hot MPPT)"
                else f"Verified (Vmpp={compat.v_mpp_min}V >= {inv_spec.get('mppt_min', 200.0)}V)"
            ),
        ),
        RFLPTraceabilityRow(
            trace_id="RFLP-03",
            requirement=f"Target Array Sizing ({compat.array_power_kw} kW) & Conversion Efficiency",
            functional=(
                f"DC-to-AC Conversion & Overload Control [FMECA RPN={ol_fm.rpn} "
                f"(S={ol_fm.severity}xO={ol_fm.occurrence}xD={ol_fm.detection}), Load Factor={load_factor}]"
            ),
            logical="InverterSubsystem (in port gridPower : ACInterconnection)",
            physical=f"{selected_inverter} (Rated={rated_kw}kW, Efficiency={inv_spec['efficiency']}%, Capex=${inv_spec['cost']})",
            verification_status=(
                f"Rejected ({rejection_detail})"
                if is_rejected and rejected_map[selected_inverter].rejection_type == "Capacity Mismatch (Sizing)"
                else f"Verified (DC/AC={load_factor}, RPN={ol_fm.rpn})"
            ),
        ),
        RFLPTraceabilityRow(
            trace_id="RFLP-04",
            requirement="Lifecycle Cost & Supply Chain Resilience Optimization",
            functional=(
                f"Dynamic Min-Max MCDA Trade-Off & Supply Risk Control [FMECA RPN={sc_fm.rpn} "
                f"(S={sc_fm.severity}xO={sc_fm.occurrence}xD={sc_fm.detection})]"
            ),
            logical="ArchitectureTradeOffController (Logical MCDA Ranking)",
            physical=(
                f"{selected_inverter} (20-Yr LCOE=${inv_spec['lcoe']}/kWh, "
                f"Supply Risk={inv_spec['risk_level']}"
                + (f", MCDA Score={mcda_top_score}" if mcda_top_score is not None else "")
                + ")"
            ),
            verification_status=f"Verified (RPN={sc_fm.rpn})",
        ),
        RFLPTraceabilityRow(
            trace_id="RFLP-05",
            requirement=f"Quantitative FMECA Safety Margin (Max RPN < 120; Actual Max RPN={fmeca.max_rpn})",
            functional=(
                f"IGBT Thermal Stress Mitigation [FMECA RPN={th_fm.rpn} "
                f"(S={th_fm.severity}xO={th_fm.occurrence}xD={th_fm.detection}): {th_fm.mitigation_strategy}]"
            ),
            logical="ThermalManagement & FaultDetectionMonitor",
            physical=f"{selected_inverter} IGBT Power Module & Rated Enclosure",
            verification_status=(
                f"HIGH RISK (Max RPN={fmeca.max_rpn} >= 120)"
                if fmeca.overall_risk == "HIGH"
                else f"Verified ({fmeca.overall_risk} Risk, Max RPN={fmeca.max_rpn})"
            ),
        ),
    ]

    allocations = [
        SysMLAllocationSpec(source="RequirementsDef.ColdVoltageRequirement", target="FunctionalDef.OvervoltageProtection"),
        SysMLAllocationSpec(source="FunctionalDef.OvervoltageProtection", target="LogicalDef.DCInputProtectionBus"),
        SysMLAllocationSpec(source="LogicalDef.DCInputProtectionBus", target=f"PhysicalDef.{selected_inverter.replace(' ', '_')}"),
        SysMLAllocationSpec(source="FunctionalDef.ConvertDCPower", target="LogicalDef.InverterSubsystem"),
        SysMLAllocationSpec(source="LogicalDef.InverterSubsystem", target=f"PhysicalDef.{selected_inverter.replace(' ', '_')}"),
    ]
    sysml_allocations = generate_sysml_allocations(allocations)

    md_lines = [
        "| Trace ID | Requirements (R) | Functional (F) | Logical (L) | Physical (P) | Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in rows:
        md_lines.append(
            f"| {r.trace_id} | {r.requirement} | {r.functional} | {r.logical} | {r.physical} | {r.verification_status} |"
        )

    return RFLPTraceabilityMatrix(
        generated_at=datetime.now(timezone.utc).isoformat(),
        selected_inverter=selected_inverter,
        pv_module=compat.pv_module_used,
        fmeca_overall_risk=fmeca.overall_risk,
        fmeca_max_rpn=fmeca.max_rpn,
        rows=rows,
        sysml_allocations=sysml_allocations,
        markdown_table="\n".join(md_lines),
    )
