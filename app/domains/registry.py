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
