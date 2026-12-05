"""
First-Principles Verified Physics Law Library (SysPilot v3.0).

Provides 26 canonical, unit-checked physical laws across 6 branches of engineering
(Electromagnetism, Classical Mechanics, Structural Mechanics, Thermodynamics & Heat Transfer,
Fluid Mechanics, and Astrodynamics / Solar-System Physics).

Any law can be solved forward OR inverted symbolically/numerically to solve for ANY
missing variable with full Pint dimensional homogeneity enforcement.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from app.core.universal_solver import solve_universal_physics
from app.schemas.universal_models import (
    EquationSpec,
    ExecutePhysicsLawParams,
    FirstPrinciplesQueryParams,
    UniversalPhysicsParams,
    UniversalPhysicsResult,
)

PHYSICS_LAWS_REGISTRY: Dict[str, Dict[str, Any]] = {
    # ---------------- ELECTROMAGNETISM & POWER ----------------
    "joule_heating": {
        "name": "Joule Ohmic Power Dissipation",
        "branch": "electromagnetism",
        "lhs": "P_loss",
        "rhs": "I**2 * R",
        "variables": {"P_loss": "W", "I": "A", "R": "ohm"},
        "standard": "IEC 60050 / Fundamental EM",
        "description": "Resistive thermal power loss in conductors, busbars, battery cells, and windings.",
    },
    "three_phase_ac_power": {
        "name": "Three-Phase Balanced Real AC Power",
        "branch": "electromagnetism",
        "lhs": "P_ac",
        "rhs": "sqrt(3) * V_ll * I_line * pf",
        "variables": {"P_ac": "W", "V_ll": "V", "I_line": "A", "pf": "dimensionless"},
        "standard": "IEEE 1459",
        "description": "Active power in three-phase AC grids, inverters, and industrial motor drives.",
    },
    "pv_string_temp_voltage": {
        "name": "PV Open-Circuit Voltage Temperature Scaling",
        "branch": "electromagnetism",
        "lhs": "V_string",
        "rhs": "N_panels * V_oc_stc * (1 + alpha_voc * (T_ambient - T_stc))",
        "variables": {
            "V_string": "V",
            "N_panels": "dimensionless",
            "V_oc_stc": "V",
            "alpha_voc": "1 / K",
            "T_ambient": "degC",
            "T_stc": "degC",
        },
        "standard": "IEC 62548",
        "description": "Cold/hot photovoltaic string voltage corrected for cell/ambient temperature.",
    },
    "capacitor_stored_energy": {
        "name": "Electrostatic Capacitor Energy",
        "branch": "electromagnetism",
        "lhs": "E_cap",
        "rhs": "0.5 * C * V**2",
        "variables": {"E_cap": "J", "C": "F", "V": "V"},
        "standard": "IEC 61071",
        "description": "Stored energy in DC-link capacitors and pulsed-power banks.",
    },
    "rc_time_constant": {
        "name": "RC Circuit Time Constant & Cutoff Frequency",
        "branch": "electromagnetism",
        "lhs": "f_cutoff",
        "rhs": "1 / (2 * pi * R * C)",
        "variables": {"f_cutoff": "Hz", "R": "ohm", "C": "F"},
        "standard": "IEEE Signal & Filter Theory",
        "description": " -3 dB cutoff frequency of first-order analog RC filters.",
    },

    # ---------------- CLASSICAL MECHANICS & DRIVETRAINS ----------------
    "rotational_mechanical_power": {
        "name": "Rotational Shaft Power",
        "branch": "mechanics",
        "lhs": "P_shaft",
        "rhs": "torque * omega",
        "variables": {"P_shaft": "W", "torque": "N * m", "omega": "rad / s"},
        "standard": "ISO 80000-4",
        "description": "Mechanical power transmitted by rotating motors, turbines, and robot joints.",
    },
    "aerodynamic_drag_force": {
        "name": "Aerodynamic / Hydrodynamic Quadratic Drag",
        "branch": "mechanics",
        "lhs": "F_drag",
        "rhs": "0.5 * rho * v**2 * C_d * A_front",
        "variables": {
            "F_drag": "N",
            "rho": "kg / m**3",
            "v": "m / s",
            "C_d": "dimensionless",
            "A_front": "m**2",
        },
        "standard": "SAE J2263 / Fluid Dynamics",
        "description": "Aerodynamic or hydrodynamic drag force on vehicles, drones, wind blades, and hulls.",
    },
    "vehicle_tractive_power": {
        "name": "Vehicle Grade + Rolling + Aero Tractive Power",
        "branch": "mechanics",
        "lhs": "P_traction",
        "rhs": "(m * g0 * (C_rr * cos(grade_rad) + sin(grade_rad)) + 0.5 * rho_air_sl * C_d * A_front * v**2) * v",
        "variables": {
            "P_traction": "W",
            "m": "kg",
            "C_rr": "dimensionless",
            "grade_rad": "rad",
            "C_d": "dimensionless",
            "A_front": "m**2",
            "v": "m / s",
        },
        "standard": "ISO 8715 / Vehicle Longitudinal Dynamics",
        "description": "Continuous wheel tractive power required at speed v on incline grade_rad.",
    },
    "kinetic_energy_translational": {
        "name": "Translational Kinetic Energy",
        "branch": "mechanics",
        "lhs": "E_kin",
        "rhs": "0.5 * m * v**2",
        "variables": {"E_kin": "J", "m": "kg", "v": "m / s"},
        "standard": "Newtonian Mechanics",
        "description": "Kinetic energy for crashworthiness, braking energy recovery, and ballistics.",
    },
    "drone_momentum_hover_power": {
        "name": "Actuator-Disk Ideal Rotor Hover Power",
        "branch": "mechanics",
        "lhs": "P_hover",
        "rhs": "thrust**1.5 / (figure_of_merit * sqrt(2 * rho * A_disk))",
        "variables": {
            "P_hover": "W",
            "thrust": "N",
            "figure_of_merit": "dimensionless",
            "rho": "kg / m**3",
            "A_disk": "m**2",
        },
        "standard": "Rankine-Froude Momentum Theory",
        "description": "Aerodynamic electrical/shaft power required to hover a multicopter or helicopter.",
    },

    # ---------------- STRUCTURAL MECHANICS ----------------
    "beam_bending_stress": {
        "name": "Euler-Bernoulli Flexural Bending Stress",
        "branch": "structures",
        "lhs": "sigma_bend",
        "rhs": "(M_max * c_dist) / I_area",
        "variables": {"sigma_bend": "Pa", "M_max": "N * m", "c_dist": "m", "I_area": "m**4"},
        "standard": "Eurocode 3 / AISC 360",
        "description": "Maximum outer-fiber normal stress under bending moment M_max.",
    },
    "beam_deflection_simply_supported": {
        "name": "Simply-Supported Beam Midspan Point-Load Deflection",
        "branch": "structures",
        "lhs": "delta_max",
        "rhs": "(F_load * L_span**3) / (48 * E_mod * I_area)",
        "variables": {
            "delta_max": "m",
            "F_load": "N",
            "L_span": "m",
            "E_mod": "Pa",
            "I_area": "m**4",
        },
        "standard": "Eurocode 3 / Roark's Formulas",
        "description": "Maximum elastic midspan deflection of a simply supported beam under central load.",
    },
    "euler_buckling": {
        "name": "Euler Critical Column Buckling Load",
        "branch": "structures",
        "lhs": "F_crit",
        "rhs": "(pi**2 * E_mod * I_area) / (K_eff * L_col)**2",
        "variables": {
            "F_crit": "N",
            "E_mod": "Pa",
            "I_area": "m**4",
            "K_eff": "dimensionless",
            "L_col": "m",
        },
        "standard": "Eurocode 3 EN 1993-1-1",
        "description": "Elastic buckling instability threshold for slender compression columns and struts.",
    },
    "thin_wall_hoop_stress": {
        "name": "Thin-Walled Pressure Vessel Circumferential Hoop Stress",
        "branch": "structures",
        "lhs": "sigma_hoop",
        "rhs": "(P_internal * r_inner) / t_wall",
        "variables": {
            "sigma_hoop": "Pa",
            "P_internal": "Pa",
            "r_inner": "m",
            "t_wall": "m",
        },
        "standard": "ASME BPVC Section VIII",
        "description": "Circumferential tensile stress in pressurized tanks, H2 cylinders, pipes, and submarine hulls.",
    },

    # ---------------- THERMODYNAMICS & HEAT TRANSFER ----------------
    "fourier_conduction": {
        "name": "Fourier 1D Steady Thermal Conduction",
        "branch": "thermodynamics",
        "lhs": "Q_cond",
        "rhs": "(k_cond * A_cross * (T_hot - T_cold)) / thickness",
        "variables": {
            "Q_cond": "W",
            "k_cond": "W / (m * K)",
            "A_cross": "m**2",
            "T_hot": "degC",
            "T_cold": "degC",
            "thickness": "m",
        },
        "standard": "ISO 6946 / Heat Transfer",
        "description": "Conductive heat transfer across insulation, cold plates, walls, and TIM layers.",
    },
    "newton_convection": {
        "name": "Newton's Law of Convective Cooling",
        "branch": "thermodynamics",
        "lhs": "Q_conv",
        "rhs": "h_conv * A_surf * (T_surface - T_fluid)",
        "variables": {
            "Q_conv": "W",
            "h_conv": "W / (m**2 * K)",
            "A_surf": "m**2",
            "T_surface": "degC",
            "T_fluid": "degC",
        },
        "standard": "VDI Heat Atlas",
        "description": "Convective heat transfer from heatsinks, fins, electronics, and heat exchangers.",
    },
    "stefan_boltzmann": {
        "name": "Stefan-Boltzmann Net Thermal Radiation",
        "branch": "thermodynamics",
        "lhs": "Q_rad",
        "rhs": "emissivity * sigma_sb * A_surf * (T_emitter**4 - T_surroundings**4)",
        "variables": {
            "Q_rad": "W",
            "emissivity": "dimensionless",
            "A_surf": "m**2",
            "T_emitter": "degC",
            "T_surroundings": "degC",
        },
        "standard": "CODATA / Radiative Transfer (Auto-converts degC -> Kelvin!)",
        "description": "Radiative heat rejection for spacecraft radiators, furnaces, and solar thermal receivers.",
    },
    "carnot_efficiency": {
        "name": "Carnot Maximum Thermodynamic Cycle Efficiency",
        "branch": "thermodynamics",
        "lhs": "eta_carnot",
        "rhs": "1 - (T_cold / T_hot)",
        "variables": {"eta_carnot": "dimensionless", "T_cold": "degC", "T_hot": "degC"},
        "standard": "Second Law of Thermodynamics",
        "description": "Upper-bound thermal efficiency of any heat engine operating between T_hot and T_cold.",
    },
    "ideal_gas_law": {
        "name": "Ideal Gas Equation of State",
        "branch": "thermodynamics",
        "lhs": "P_gas",
        "rhs": "(n_moles * R_gas * T_gas) / V_vessel",
        "variables": {
            "P_gas": "Pa",
            "n_moles": "mol",
            "T_gas": "degC",
            "V_vessel": "m**3",
        },
        "standard": "Thermodynamics / IUPAC",
        "description": "Relates pressure, volume, molar quantity, and absolute temperature of gases.",
    },

    # ---------------- FLUID MECHANICS & HYDRAULICS ----------------
    "reynolds_number": {
        "name": "Pipe / Internal Flow Reynolds Number",
        "branch": "fluids",
        "lhs": "Re",
        "rhs": "(rho * v_flow * D_hyd) / mu_visc",
        "variables": {
            "Re": "dimensionless",
            "rho": "kg / m**3",
            "v_flow": "m / s",
            "D_hyd": "m",
            "mu_visc": "Pa * s",
        },
        "standard": "ISO 5167",
        "description": "Dimensionless ratio of inertial to viscous forces identifying laminar (<2300) vs turbulent (>4000) flow.",
    },
    "darcy_weisbach": {
        "name": "Darcy-Weisbach Pipe Frictional Pressure Drop",
        "branch": "fluids",
        "lhs": "delta_P",
        "rhs": "f_darcy * (L_pipe / D_pipe) * 0.5 * rho * v_flow**2",
        "variables": {
            "delta_P": "Pa",
            "f_darcy": "dimensionless",
            "L_pipe": "m",
            "D_pipe": "m",
            "rho": "kg / m**3",
            "v_flow": "m / s",
        },
        "standard": "ASME / Crane TP-410",
        "description": "Pressure loss along pressurized water, coolant, oil, or gas pipelines.",
    },
    "hydraulic_pump_power": {
        "name": "Hydraulic Pump Shaft Power",
        "branch": "fluids",
        "lhs": "P_pump",
        "rhs": "(Q_vol * delta_P) / eta_pump",
        "variables": {
            "P_pump": "W",
            "Q_vol": "m**3 / s",
            "delta_P": "Pa",
            "eta_pump": "dimensionless",
        },
        "standard": "ISO 9906",
        "description": "Mechanical shaft power required by a pump moving volumetric flow Q_vol across pressure rise delta_P.",
    },

    # ---------------- ASTRODYNAMICS & SOLAR-SYSTEM ENGINEERING ----------------
    "tsiolkovsky_rocket": {
        "name": "Tsiolkovsky Ideal Rocket Equation",
        "branch": "astrodynamics",
        "lhs": "delta_v",
        "rhs": "I_sp * g0 * ln(m_wet / m_dry)",
        "variables": {
            "delta_v": "m / s",
            "I_sp": "s",
            "m_wet": "kg",
            "m_dry": "kg",
        },
        "standard": "NASA SP-8072 / Astrodynamics",
        "description": "Delta-v capability of chemical, electric, or cold-gas spacecraft propulsion stages.",
    },
    "vis_viva_orbit": {
        "name": "Vis-Viva Orbital Velocity Law",
        "branch": "astrodynamics",
        "lhs": "v_orbit",
        "rhs": "sqrt(mu_body * (2 / r_pos - 1 / a_semi))",
        "variables": {
            "v_orbit": "m / s",
            "mu_body": "m**3 / s**2",
            "r_pos": "m",
            "a_semi": "m",
        },
        "standard": "Keplerian Astrodynamics",
        "description": "Exact orbital speed at radius r_pos on an elliptical/circular/hyperbolic trajectory around any planet or star.",
    },
    "kepler_orbital_period": {
        "name": "Kepler's Third Law Orbital Period",
        "branch": "astrodynamics",
        "lhs": "T_orbit",
        "rhs": "2 * pi * sqrt(a_semi**3 / mu_body)",
        "variables": {
            "T_orbit": "s",
            "a_semi": "m",
            "mu_body": "m**3 / s**2",
        },
        "standard": "IAU / Orbital Mechanics",
        "description": "Orbital period of satellites, moons, or planets (e.g., LEO, GEO, Mars orbit, heliocentric orbits).",
    },
    "planetary_solar_irradiance": {
        "name": "Inverse-Square Solar-System Irradiance Law",
        "branch": "astrodynamics",
        "lhs": "S_local",
        "rhs": "S_solar_1au * (AU / r_heliocentric)**2",
        "variables": {
            "S_local": "W / m**2",
            "r_heliocentric": "m",
        },
        "standard": "ECSS-E-ST-20C / Planetary Space Power",
        "description": "Available solar flux anywhere in the Solar System (Mercury, Earth, Mars, Jupiter, Deep Space).",
    },
}


def query_first_principles(params: FirstPrinciplesQueryParams) -> Dict[str, Any]:
    """Lists or searches canonical unit-verified laws in the First-Principles Registry."""
    q = (params.search_query or "").strip().lower()
    branch = (params.branch or "").strip().lower()

    matches: List[Dict[str, Any]] = []
    for law_id, spec in PHYSICS_LAWS_REGISTRY.items():
        if branch and spec["branch"].lower() != branch:
            continue
        haystack = f"{law_id} {spec['name']} {spec['branch']} {spec['description']} {spec['standard']}".lower()
        if q and q not in haystack:
            continue
        matches.append({
            "law_id": law_id,
            "name": spec["name"],
            "branch": spec["branch"],
            "equation": f"{spec['lhs']} = {spec['rhs']}",
            "variables": spec["variables"],
            "standard": spec["standard"],
            "description": spec["description"],
        })

    return {
        "total_laws_in_registry": len(PHYSICS_LAWS_REGISTRY),
        "matched_count": len(matches),
        "branches_available": sorted({v["branch"] for v in PHYSICS_LAWS_REGISTRY.values()}),
        "laws": matches,
    }


def execute_physics_law(params: ExecutePhysicsLawParams) -> UniversalPhysicsResult:
    """Executes a registered First-Principles Law either forward or in reverse (solving for any missing variable)."""
    spec = PHYSICS_LAWS_REGISTRY.get(params.law_id)
    if not spec:
        raise ValueError(
            f"Unknown law_id '{params.law_id}'. Available laws: {sorted(PHYSICS_LAWS_REGISTRY.keys())}"
        )

    var_units: Dict[str, str] = spec["variables"]
    target_var: Optional[str] = params.solve_for

    if not target_var:
        missing = [v for v in var_units if v not in params.inputs]
        if len(missing) == 1:
            target_var = missing[0]
        else:
            target_var = spec["lhs"]

    if target_var not in var_units:
        raise ValueError(
            f"Variable '{target_var}' is not part of law '{params.law_id}'. Valid variables: {list(var_units.keys())}"
        )

    desired_unit = params.output_unit or var_units[target_var]
    eq_spec = EquationSpec(
        lhs=spec["lhs"],
        rhs=spec["rhs"],
        expected_unit=desired_unit if target_var == spec["lhs"] else None,
        standard_ref=spec["standard"],
    )

    is_inverse = target_var != spec["lhs"]
    u_Params = UniversalPhysicsParams(
        problem_title=f"{spec['name']} ({spec['standard']})",
        domain=spec["branch"],
        knowns=params.inputs,
        equations=[eq_spec],
        solve_for=[target_var] if is_inverse else [],
        unknown_units={target_var: desired_unit},
    )

    return solve_universal_physics(
        u_Params,
        tier_label=f"Tier-1 First-Principles Law ({spec['standard']})",
    )
