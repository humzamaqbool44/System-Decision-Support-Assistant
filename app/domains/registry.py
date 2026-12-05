"""
Domain Pack Registry & Discovery Engine (SysPilot v3.0).

Automatically discovers and caches certified engineering YAML packs from app/domains/packs/.
"""
from __future__ import annotations

import os
from functools import lru_cache
from typing import Any, Dict, List

import yaml

from app.schemas.universal_models import DomainDiscoveryParams

PACKS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "packs")

INPUT_SYNONYMS: Dict[str, str] = {
    # solar_pv aliases
    "n_panels": "panel_count",
    "num_panels": "panel_count",
    "panels": "panel_count",
    "series_panels": "panel_count",
    "v_oc_stc": "voc_stc",
    "voc": "voc_stc",
    "v_oc": "voc_stc",
    "v_mp_stc": "vmp_stc",
    "vmp": "vmp_stc",
    "v_mp": "vmp_stc",
    "v_mpp_stc": "vmp_stc",
    "p_stc": "power_stc",
    "module_power_w": "power_stc",
    "panel_power_w": "power_stc",
    "temp_coeff": "alpha_voc",
    "temp_coeff_voc": "alpha_voc",
    "beta_voc": "alpha_voc",
    "temp_coeff_vmp": "alpha_vmp",
    "beta_vmp": "alpha_vmp",
    "t_cold": "T_min",
    "t_min_c": "T_min",
    "min_temp": "T_min",
    "min_temp_c": "T_min",
    "coldest_ambient_c": "T_min",
    "t_hot": "T_hot_cell",
    "t_max": "T_hot_cell",
    "t_cell_max": "T_hot_cell",
    "hot_cell_temp": "T_hot_cell",
    "max_cell_temp_c": "T_hot_cell",
    # aerospace_orbital aliases
    "dry_mass": "dry_mass_kg",
    "m_dry": "dry_mass_kg",
    "m_dry_kg": "dry_mass_kg",
    "bus_dry_mass_kg": "dry_mass_kg",
    "wet_mass_limit": "max_wet_mass_kg",
    "wet_mass_limit_kg": "max_wet_mass_kg",
    "max_wet_mass": "max_wet_mass_kg",
    "wet_mass_max": "max_wet_mass_kg",
    "wet_mass_max_kg": "max_wet_mass_kg",
    "launch_wet_mass_limit_kg": "max_wet_mass_kg",
    "m_wet_max": "max_wet_mass_kg",
    "m_wet_limit": "max_wet_mass_kg",
    "delta_v": "target_delta_v_ms",
    "delta_v_ms": "target_delta_v_ms",
    "capture_delta_v": "target_delta_v_ms",
    "capture_delta_v_ms": "target_delta_v_ms",
    "target_delta_v": "target_delta_v_ms",
    "dv": "target_delta_v_ms",
    "dv_ms": "target_delta_v_ms",
    "distance_au": "heliocentric_distance_au",
    "heliocentric_au": "heliocentric_distance_au",
    "solar_distance_au": "heliocentric_distance_au",
    "r_au": "heliocentric_distance_au",
    "au": "heliocentric_distance_au",
    "payload_power": "payload_power_w",
    "power_w": "payload_power_w",
    "bus_power_w": "payload_power_w",
    "load_power_w": "payload_power_w",
    "cell_eff": "solar_cell_eff",
    "solar_eff": "solar_cell_eff",
    "solar_efficiency": "solar_cell_eff",
    "gaas_eff": "solar_cell_eff",
    "derating": "solar_derating",
    "array_derating": "solar_derating",
    "derating_factor": "solar_derating",
    "altitude_km": "orbit_altitude_km",
    "orbit_alt_km": "orbit_altitude_km",
    "h_orbit_km": "orbit_altitude_km",
    # structural_mech aliases
    "l": "span_length",
    "length_m": "span_length",
    "span_m": "span_length",
    "p": "central_point_load",
    "f": "central_point_load",
    "point_load_kn": "central_point_load",
    "midspan_load_kn": "central_point_load",
    "q": "distributed_load",
    "uniform_load_kn_m": "distributed_load",
    "e": "youngs_modulus",
    "elastic_modulus_gpa": "youngs_modulus",
    "fy": "yield_strength",
    "yield_strength_mpa": "yield_strength",
}


def normalize_domain_inputs(
    domain_id: str,
    raw_inputs: Dict[str, Any],
    default_inputs: Dict[str, Any],
) -> Dict[str, Any]:
    """Maps LLM synonym input keys (e.g. 'delta_v' -> 'target_delta_v_ms', 'wet_mass_limit' -> 'max_wet_mass_kg') to canonical pack keys."""
    if not raw_inputs:
        return {}
    lower_canonical = {k.lower().replace("_", ""): k for k in default_inputs}
    normalized: Dict[str, Any] = {}
    unmatched: List[str] = []

    for uk, uv in raw_inputs.items():
        if uk in default_inputs:
            normalized[uk] = uv
            continue
        uk_clean = uk.strip().lower()
        uk_compact = uk_clean.replace("_", "")
        if uk_compact in lower_canonical:
            normalized[lower_canonical[uk_compact]] = uv
            continue
        mapped = INPUT_SYNONYMS.get(uk_clean)
        if mapped and mapped in default_inputs:
            normalized[mapped] = uv
            # If user passed a single temp_coeff in solar_pv, apply to both Voc and Vmp unless alpha_vmp also passed
            if domain_id == "solar_pv" and uk_clean == "temp_coeff" and "alpha_vmp" in default_inputs and "alpha_vmp" not in raw_inputs:
                normalized["alpha_vmp"] = uv
            continue
        # Ignore benign uncertainty/tolerance annotations if LLM passes them alongside nominal inputs
        if any(tok in uk_clean for tok in ("tol", "uncert", "sigma", "std")):
            continue
        unmatched.append(uk)

    if unmatched:
        raise ValueError(
            f"Unrecognized input parameter key(s) {unmatched} for domain '{domain_id}'. "
            f"Use exact keys from: {list(default_inputs.keys())}"
        )
    return normalized


@lru_cache(maxsize=1)
def load_all_domain_packs() -> Dict[str, Dict[str, Any]]:
    packs: Dict[str, Dict[str, Any]] = {}
    if not os.path.isdir(PACKS_DIR):
        return packs

    for fname in sorted(os.listdir(PACKS_DIR)):
        if not fname.endswith((".yaml", ".yml")):
            continue
        fpath = os.path.join(PACKS_DIR, fname)
        with open(fpath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        if isinstance(data, dict) and "domain_id" in data:
            packs[str(data["domain_id"])] = data
    return packs


def get_domain_pack(domain_id: str) -> Dict[str, Any]:
    packs = load_all_domain_packs()
    if domain_id not in packs:
        raise ValueError(
            f"Unknown domain_id '{domain_id}'. Available certified domains: {sorted(packs.keys())}"
        )
    return packs[domain_id]


def discover_domains(params: DomainDiscoveryParams) -> Dict[str, Any]:
    packs = load_all_domain_packs()
    if params.domain_id:
        pack = get_domain_pack(params.domain_id)
        return {
            "domain_id": pack["domain_id"],
            "name": pack["name"],
            "standard": pack["standard"],
            "component_category": pack["component_category"],
            "description": pack["description"],
            "default_inputs": pack["default_inputs"],
            "equations": pack["equations"],
            "mcda_criteria": pack["mcda_criteria"],
            "catalog_count": len(pack.get("catalog", [])),
            "catalog": pack.get("catalog", []),
        }

    summaries: List[Dict[str, Any]] = []
    for d_id, pack in packs.items():
        summaries.append({
            "domain_id": d_id,
            "name": pack["name"],
            "standard": pack["standard"],
            "component_category": pack["component_category"],
            "description": pack["description"],
            "input_parameters": {
                k: f"{v['value']} {v['unit']} ({v.get('description', '')})"
                for k, v in pack.get("default_inputs", {}).items()
            },
            "catalog_size": len(pack.get("catalog", [])),
        })

    return {
        "total_certified_domains": len(summaries),
        "domains": summaries,
    }
