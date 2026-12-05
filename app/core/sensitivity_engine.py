from app.schemas.models import EnvironmentParams, SensitivityParams, SensitivityCase, SensitivityResult
from app.core.physics_engine import evaluate_compatibility


def run_sensitivity_analysis(
    base_panel_count: int | SensitivityParams,
    base_min_temp: float | None = None,
    vary: str = "panel_count",
    steps: list[int | float] = None
) -> SensitivityResult:
    """Runs what-if scenarios by varying one parameter while holding the other fixed."""
    if isinstance(base_panel_count, SensitivityParams):
        params_obj = base_panel_count
        base_panel_count = params_obj.base_panel_count
        base_min_temp = params_obj.base_min_temp
        vary = params_obj.vary
    elif base_min_temp is None:
        raise ValueError("base_min_temp is required when base_panel_count is an int")
    if vary == "panel_count":
        if steps is None:
            steps = [base_panel_count + d for d in [-4, -2, 0, 2, 4]]
        steps = [int(s) for s in steps if s >= 1]
    elif vary == "temperature":
        if steps is None:
            steps = [base_min_temp + d for d in [-20, -10, 0, 10, 20]]
    else:
        raise ValueError("vary must be 'panel_count' or 'temperature'")

    base_params = EnvironmentParams(panel_count=base_panel_count, min_temp_c=base_min_temp)
    base_result = evaluate_compatibility(base_params)
    base_case = SensitivityCase(
        panel_count=base_panel_count,
        min_temp_c=base_min_temp,
        calculated_voltage=base_result.calculated_string_voltage,
        viable_count=len(base_result.viable_candidates),
        rejected_count=base_result.rejected_count
    )

    scenarios = []
    for step in steps:
        if vary == "panel_count":
            pc, temp = int(step), base_min_temp
        else:
            pc, temp = base_panel_count, float(step)

        if pc < 1 or temp > 50:
            continue

        params = EnvironmentParams(panel_count=pc, min_temp_c=temp)
        result = evaluate_compatibility(params)
        scenarios.append(SensitivityCase(
            panel_count=pc,
            min_temp_c=temp,
            calculated_voltage=result.calculated_string_voltage,
            viable_count=len(result.viable_candidates),
            rejected_count=result.rejected_count
        ))

    return SensitivityResult(
        parameter_varied=vary,
        base_case=base_case,
        scenarios=scenarios
    )
