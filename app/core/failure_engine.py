from app.schemas.models import FailureModeParams, FailureModeResult, FailureMode
from app.core.physics_engine import load_plm_catalog

HIGH_RPN_THRESHOLD = 120
MEDIUM_RPN_THRESHOLD = 80


def _clamp(value: int) -> int:
    return max(1, min(10, int(value)))


def analyze_failure_modes(params: FailureModeParams) -> FailureModeResult:
    """Quantitative FMECA: scores Severity/Occurrence/Detection (1-10) per failure mode
    from the operating conditions and computes RPN = S * O * D."""
    catalog = {item["model_name"]: item for item in load_plm_catalog()}
    inverter = catalog.get(params.inverter_model)

    if not inverter:
        raise ValueError(f"Inverter '{params.inverter_model}' not found in catalog.")

    v_limit = inverter["v_limit"]
    voltage_margin = (v_limit - params.operating_voltage) / v_limit
    min_temp = params.min_temp_c if params.min_temp_c is not None else params.ambient_temp_c
    failures = []

    # 1. Overvoltage Trip Event: occurrence rises as string voltage approaches the limit.
    if voltage_margin <= 0:
        ov_occ = 10
    elif voltage_margin < 0.02:
        ov_occ = 8
    elif voltage_margin < 0.05:  # within 5% of the maximum voltage limit
        ov_occ = 6
    else:
        ov_occ = 2
    failures.append(FailureMode(
        failure_mode_name="Overvoltage Trip Event",
        severity=9,
        occurrence=ov_occ,
        detection=3,
        mitigation_strategy=(
            f"Operating at {params.operating_voltage / v_limit * 100:.1f}% of the {v_limit} V limit — "
            "reduce string length or select a higher-rated inverter"
        ),
    ))

    # 2. Thermal Stress on IGBTs: severity rises in cold conditions; occurrence in heat.
    igbt_sev = 5
    if min_temp < -20:
        igbt_sev = 9
    elif min_temp < -10:
        igbt_sev = 8
    igbt_occ = 3
    if params.ambient_temp_c > 45:
        igbt_occ = 7
    failures.append(FailureMode(
        failure_mode_name="Thermal Stress on IGBTs",
        severity=igbt_sev,
        occurrence=igbt_occ,
        detection=4,
        mitigation_strategy=(
            "Use cold-rated IGBT modules or pre-heat the enclosure; ensure ventilation and derate at high temperature"
        ),
    ))

    # 3. Overload Condition: occurrence grows with load factor above rated.
    if params.load_factor > 1.1:
        ol_occ = _clamp(round(4 + (params.load_factor - 1.1) * 20))
    else:
        ol_occ = 2
    failures.append(FailureMode(
        failure_mode_name="Overload Condition",
        severity=7,
        occurrence=ol_occ,
        detection=3,
        mitigation_strategy=f"Load factor {params.load_factor:.2f} vs rated 1.10 — reduce array size or add inverter capacity",
    ))

    # 4. Supply Chain Disruption: occurrence follows the catalog risk level.
    sc_occ = {"high": 6, "medium": 4}.get(str(inverter["risk_level"]).lower(), 2)
    failures.append(FailureMode(
        failure_mode_name="Supply Chain Disruption",
        severity=4,
        occurrence=sc_occ,
        detection=4,
        mitigation_strategy="Identify an alternative supplier or stockpile spares",
    ))

    failures.sort(key=lambda f: f.rpn, reverse=True)
    max_rpn = failures[0].rpn

    if max_rpn >= HIGH_RPN_THRESHOLD:
        overall = "HIGH"
    elif max_rpn >= MEDIUM_RPN_THRESHOLD:
        overall = "MEDIUM"
    else:
        overall = "LOW"

    recommendations = [
        f"{f.failure_mode_name} (RPN {f.rpn}): {f.mitigation_strategy}"
        for f in failures if f.rpn >= HIGH_RPN_THRESHOLD
    ]

    sysml_constraint = (
        f"constraint def OperatingEnvelope {{\n"
        f"  constraint {{ string.voltage <= {v_limit} }}\n"
        f"  constraint {{ ambient.temp >= -20 && ambient.temp <= 50 }}\n"
        f"  constraint {{ load.factor <= 1.1 }}\n"
        f"}}"
    )

    return FailureModeResult(
        inverter_model=params.inverter_model,
        operating_conditions={
            "voltage": params.operating_voltage,
            "temperature": params.ambient_temp_c,
            "min_temp_c": min_temp,
            "load_factor": params.load_factor
        },
        failure_modes=failures,
        overall_risk=overall,
        max_rpn=max_rpn,
        mitigation_recommendations=recommendations,
        sysml_constraint=sysml_constraint
    )
