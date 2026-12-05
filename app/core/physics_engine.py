from app.schemas.models import (
    EnvironmentParams, PVModuleSpec, InverterComponent, CompatibilityResult, RejectedComponent
)

T_STC = 25.0
T_HOT_CELL = 70.0
DEFAULT_MPPT_MIN = 200.0
DEFAULT_RATED_POWER_KW = 10.0
MAX_INVERTER_OVERSIZE_RATIO = 2.5
MAX_DC_AC_RATIO = 1.5


def load_plm_catalog() -> list[dict]:
    """PLM component catalog. In production, queries SAP/Teamcenter."""
    return [
        {"model_name": "SMA Hybrid 800", "v_limit": 800.0, "mppt_min": 200.0, "rated_power_kw": 8.0, "cost": 3200.0, "lcoe": 0.069, "efficiency": 98.4, "risk_level": "Low"},
        {"model_name": "Huawei Sun2000", "v_limit": 832.5, "mppt_min": 200.0, "rated_power_kw": 10.0, "cost": 2600.0, "lcoe": 0.061, "efficiency": 98.1, "risk_level": "Med"},
        {"model_name": "ABB Trio 900", "v_limit": 900.0, "mppt_min": 200.0, "rated_power_kw": 10.0, "cost": 3100.0, "lcoe": 0.075, "efficiency": 98.6, "risk_level": "Low"},
        {"model_name": "Sunny Tripower", "v_limit": 750.0, "mppt_min": 200.0, "rated_power_kw": 8.0, "cost": 2900.0, "lcoe": 0.070, "efficiency": 97.9, "risk_level": "Low"},
        {"model_name": "Fronius Symo", "v_limit": 850.0, "mppt_min": 200.0, "rated_power_kw": 8.2, "cost": 2800.0, "lcoe": 0.065, "efficiency": 98.3, "risk_level": "Low"},
        {"model_name": "GoodWe SDT G2", "v_limit": 780.0, "mppt_min": 200.0, "rated_power_kw": 8.0, "cost": 2200.0, "lcoe": 0.058, "efficiency": 97.5, "risk_level": "High"},
        {"model_name": "SolarEdge SE10K", "v_limit": 900.0, "mppt_min": 200.0, "rated_power_kw": 10.0, "cost": 3400.0, "lcoe": 0.072, "efficiency": 99.0, "risk_level": "Low"},
        {"model_name": "Sungrow SG110CX", "v_limit": 1100.0, "mppt_min": 200.0, "rated_power_kw": 110.0, "cost": 3800.0, "lcoe": 0.055, "efficiency": 98.7, "risk_level": "Med"},
    ]


def is_capacity_compatible(array_power_kw: float, rated_power_kw: float) -> tuple[bool, str]:
    """Checks whether inverter rated power is appropriately sized for the PV array capacity."""
    if rated_power_kw > array_power_kw * MAX_INVERTER_OVERSIZE_RATIO:
        return (
            False,
            f"Capacity Mismatch (Sizing): Industrial {rated_power_kw}kW inverter is oversized for {array_power_kw}kW array (max {round(array_power_kw * MAX_INVERTER_OVERSIZE_RATIO, 1)}kW)",
        )
    if array_power_kw > rated_power_kw * MAX_DC_AC_RATIO:
        return (
            False,
            f"Capacity Mismatch (Sizing): Inverter rated power ({rated_power_kw}kW) is undersized for {array_power_kw}kW array (DC/AC ratio > {MAX_DC_AC_RATIO})",
        )
    return True, ""


def evaluate_compatibility(params: EnvironmentParams) -> CompatibilityResult:
    pv: PVModuleSpec = params.pv_module or PVModuleSpec()

    # Cold-start maximum open-circuit string voltage (IEC 62548)
    cold_temp_diff = params.min_temp_c - T_STC
    calculated_voltage = round(
        params.panel_count * pv.voc_stc * (1 + (cold_temp_diff * pv.temp_coef_voc)),
        1,
    )

    # Hot-weather minimum MPPT voltage at 70°C cell temperature
    v_mpp_min = round(
        params.panel_count * pv.vmp_stc * (1 + ((T_HOT_CELL - T_STC) * pv.temp_coef_vmp)),
        1,
    )

    # Array nominal DC capacity in kW
    array_power_kw = round((params.panel_count * pv.power_stc_w) / 1000.0, 2)

    raw_catalog = load_plm_catalog()
    viable, rejected = [], []

    for item in raw_catalog:
        v_limit = item["v_limit"]
        mppt_min = item.get("mppt_min", DEFAULT_MPPT_MIN)
        rated_power_kw = item.get("rated_power_kw", DEFAULT_RATED_POWER_KW)
        sizing_ok, sizing_reason = is_capacity_compatible(array_power_kw, rated_power_kw)

        if v_limit < calculated_voltage:
            rejected.append(RejectedComponent(
                model_name=item["model_name"],
                v_limit=v_limit,
                mppt_min=mppt_min,
                rated_power_kw=rated_power_kw,
                rejection_type="Overvoltage (Cold)",
                reason=f"Overvoltage (Cold): Voltage limit ({v_limit}V) < cold string voltage ({calculated_voltage}V)",
            ))
        elif mppt_min > v_mpp_min:
            rejected.append(RejectedComponent(
                model_name=item["model_name"],
                v_limit=v_limit,
                mppt_min=mppt_min,
                rated_power_kw=rated_power_kw,
                rejection_type="Under-voltage (Hot MPPT)",
                reason=f"Under-voltage (Hot MPPT): MPPT min ({mppt_min}V) > hot MPPT voltage ({v_mpp_min}V at 70°C)",
            ))
        elif not sizing_ok:
            rejected.append(RejectedComponent(
                model_name=item["model_name"],
                v_limit=v_limit,
                mppt_min=mppt_min,
                rated_power_kw=rated_power_kw,
                rejection_type="Capacity Mismatch (Sizing)",
                reason=sizing_reason,
            ))
        else:
            viable.append(InverterComponent(**{**item, "mppt_min": mppt_min, "rated_power_kw": rated_power_kw}))

    sysml = _generate_compatibility_sysml(params, pv, calculated_voltage, v_mpp_min, array_power_kw, viable)

    return CompatibilityResult(
        calculated_string_voltage=calculated_voltage,
        v_mpp_min=v_mpp_min,
        array_power_kw=array_power_kw,
        pv_module_used=pv.model_name,
        viable_candidates=viable,
        rejected_candidates=rejected,
        rejected_count=len(rejected),
        sysml_notation=sysml
    )


def _generate_compatibility_sysml(params, pv: PVModuleSpec, voltage: float, v_mpp_min: float, array_power_kw: float, viable):
    viable_names = ", ".join(f'"{v.model_name}"' for v in viable)
    return (
        f"package SysPilot_PV_Analysis {{\n"
        f"  part def PVString {{\n"
        f'    attribute pvModule : String = "{pv.model_name}";\n'
        f"    attribute panelCount : Integer = {params.panel_count};\n"
        f"    attribute arrayPowerKw : Real = {array_power_kw};\n"
        f"    attribute minTemp : Real = {params.min_temp_c};\n"
        f"    attribute coldStringVoltage : Real = {voltage};\n"
        f"    attribute hotMppMinVoltage : Real = {v_mpp_min};\n"
        f"  }}\n"
        f"  constraint def VoltageLimit {{\n"
        f"    constraint {{ inverter.vMax >= pvString.coldStringVoltage && inverter.mpptMin <= pvString.hotMppMinVoltage }}\n"
        f"  }}\n"
        f"  requirement def SafeOperatingRange {{\n"
        f"    doc /* Inverter must tolerate {voltage}V cold-start, track MPPT down to {v_mpp_min}V at 70C, and match {array_power_kw}kW array sizing */\n"
        f"  }}\n"
        f"  comment /* Viable candidates: {viable_names} */\n"
        f"}}"
    )
