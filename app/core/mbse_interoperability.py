"""
MBSE Digital-Thread Interoperability & INCOSE N^2 Design Structure Matrix (DSM) Engine (SysPilot v4.0).

Implements industrial Systems Engineering digital continuity aligned with INCOSE SE Handbook,
Fraunhofer / Paderborn CONSENS (RFLP + E/M/I/S port flows), ISO/IEC/IEEE 29148, OMG SysML v2,
and OMG ReqIF 1.2 XML (`http://www.omg.org/spec/ReqIF/20110401/reqif.xsd`) for seamless import
into Eclipse SysML v2, Cameo Systems Modeler, Capella, Polarion, and IBM DOORS.
"""
from __future__ import annotations

import csv
import html
import os
import re
import uuid
import xml.etree.ElementTree as ET
from typing import Any, Dict, List

_SYSPILOT_UUID_NS = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def _det_id(prefix: str, seed_text: str) -> str:
    """Generates a deterministic XML NCName-compliant UUIDv5 identifier for clean Git diffs."""
    u = uuid.uuid5(_SYSPILOT_UUID_NS, f"syspilot-v4:{prefix}:{seed_text}")
    return f"_{prefix}_{str(u)}"


def classify_consens_flow(from_port: str, to_port: str, propagation_effect: str) -> Dict[str, str]:
    """
    Classifies a directed subsystem port connection into the 4 canonical CONSENS / Paderborn
    Systems Engineering flow types:
      - E: Energy Flow (electrical power, HV bus, thermal heat, propulsive energy)
      - M: Material Flow (fluid, gas, H2, electrolyte, propellant, coolant)
      - I: Information / Control Flow (PWM, GNC, telemetry, CAN, sensor feedback)
      - S: Structural / Mechanical Flow (torque, bending load, shear, axial force, thrust mount)
    """
    blob = f"{from_port} {to_port} {propagation_effect}".lower()
    if any(k in blob for k in ("torque", "shaft", "beam", "girder", "shear", "mount", "frame", "bearing", "structural", "deflect")):
        return {"code": "S", "label": "Structural / Mechanical", "color": "#7c3aed", "bg": "#ede9fe"}
    if any(k in blob for k in ("h2", "gas", "fluid", "flow", "pump", "pipe", "coolant", "propellant", "xenon", "water", "suction")):
        return {"code": "M", "label": "Material / Fluid", "color": "#0284c7", "bg": "#e0f2fe"}
    if any(k in blob for k in ("signal", "cmd", "ctrl", "pwm", "can", "gnc", "track", "telemetry", "sense", "comms")):
        return {"code": "I", "label": "Information / Signal", "color": "#059669", "bg": "#d1fae5"}
    return {"code": "E", "label": "Energy / Power", "color": "#d97706", "bg": "#fef3c7"}


def build_incose_n2_dsm(pack: Dict[str, Any], selected_component: str) -> Dict[str, Any]:
    """
    Constructs an INCOSE N^2 Interface & Design Structure Matrix (DSM) across logical subsystems:
      - Diagonal (i, i): Logical Subsystem Blocks
      - Off-diagonal (row i -> col j): Directed CONSENS interface coupling (Source i feeds Target j)
    Returns structured JSON, a Markdown N^2 matrix table, and a zero-CDN vector SVG diagram.
    """
    blocks: List[str] = []

    def _add_block(raw_name: str) -> None:
        clean = raw_name.strip()
        if clean and clean not in blocks:
            blocks.append(clean)

    for pc in pack.get("port_connections", []):
        _add_block(pc["from_component"])
        _add_block(pc["to_component"])

    for rl in pack.get("rflp_templates", []):
        for part in re.split(r"\+|->|/", rl.get("logical", "")):
            cleaned = re.sub(r"[^A-Za-z0-9_]", "", part.strip())
            if cleaned:
                _add_block(cleaned)

    if not blocks:
        blocks = ["PrimaryLogicalSubsystem"]

    idx_map = {b: i for i, b in enumerate(blocks)}
    cell_couplings: Dict[tuple[int, int], List[Dict[str, str]]] = {}
    flat_couplings: List[Dict[str, Any]] = []

    for pc in pack.get("port_connections", []):
        src = pc["from_component"].strip()
        dst = pc["to_component"].strip()
        i = idx_map[src]
        j = idx_map[dst]
        flow = classify_consens_flow(pc["from_port"], pc["to_port"], pc["propagation_effect"])
        entry = {
            "source_block": src,
            "target_block": dst,
            "row_index": i + 1,
            "col_index": j + 1,
            "port_binding": f"{pc['from_port']} -> {pc['to_port']}",
            "consens_flow_code": flow["code"],
            "consens_flow_type": flow["label"],
            "fault_propagation": pc["propagation_effect"],
        }
        flat_couplings.append(entry)
        cell_couplings.setdefault((i, j), []).append({**entry, "color": flow["color"], "bg": flow["bg"]})

    # Markdown N^2 Table
    n = len(blocks)
    headers = ["Source \\ Target"] + [f"B{j + 1}: {blocks[j]}" for j in range(n)]
    md_lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join([":---"] + [":---:" for _ in range(n)]) + " |",
    ]
    for i in range(n):
        row_cells = [f"**B{i + 1}: {blocks[i]}**"]
        for j in range(n):
            if i == j:
                row_cells.append(f"`[B{i + 1}: {blocks[i]}]`")
            elif (i, j) in cell_couplings:
                tags = ", ".join(f"**[{c['consens_flow_code']}]** `{c['port_binding']}`" for c in cell_couplings[(i, j)])
                row_cells.append(tags)
            else:
                row_cells.append("—")
        md_lines.append("| " + " | ".join(row_cells) + " |")

    # Vector SVG N^2 DSM Diagram (Zero External CDNs, Compact Path Grid)
    cell_w, cell_h = 84, 40
    pad_l, pad_t, pad_r, pad_b = 160, 34, 18, 38
    gw, gh = n * cell_w, n * cell_h
    svg_w = pad_l + gw + pad_r
    svg_h = pad_t + gh + pad_b

    grid_cmds = [f"M{pad_l + k * cell_w},{pad_t}v{gh}" for k in range(n + 1)] + [
        f"M{pad_l},{pad_t + k * cell_h}h{gw}" for k in range(n + 1)
    ]
    svg = [
        f'<svg viewBox="0 0 {svg_w} {svg_h}" width="100%" style="max-width:{svg_w}px;height:auto;display:block">',
        f'<rect x="{pad_l}" y="{pad_t}" width="{gw}" height="{gh}" fill="#f8fafc"/>',
    ]
    for j in range(n):
        cx = pad_l + (j + 0.5) * cell_w
        svg.append(f'<text x="{cx:.0f}" y="{pad_t - 9}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155">B{j + 1}</text>')

    for i in range(n):
        ry = pad_t + i * cell_h
        lbl = blocks[i][:20]
        svg.append(f'<text x="{pad_l - 7}" y="{ry + cell_h / 2 + 4:.0f}" text-anchor="end" font-size="11" font-weight="600" fill="#1e293b">B{i + 1}: {_esc(lbl)}</text>')
        cx_diag = pad_l + i * cell_w
        svg.append(
            f'<rect x="{cx_diag}" y="{ry}" width="{cell_w}" height="{cell_h}" fill="#0f172a">'
            f'<title>B{i + 1}: {_esc(blocks[i])} -> {_esc(selected_component)}</title></rect>'
            f'<text x="{cx_diag + cell_w / 2:.0f}" y="{ry + cell_h / 2 + 4:.0f}" text-anchor="middle" font-size="11" font-weight="700" fill="#f8fafc">B{i + 1}</text>'
        )
        for j in range(n):
            if i != j and (i, j) in cell_couplings:
                cx = pad_l + j * cell_w
                c0 = cell_couplings[(i, j)][0]
                tip = " | ".join(f"[{c['consens_flow_code']}] {c['port_binding']} ({c['fault_propagation']})" for c in cell_couplings[(i, j)])
                codes = "+".join(c["consens_flow_code"] for c in cell_couplings[(i, j)])
                svg.append(
                    f'<rect x="{cx}" y="{ry}" width="{cell_w}" height="{cell_h}" fill="{c0["bg"]}">'
                    f'<title>{_esc(tip)}</title></rect>'
                    f'<text x="{cx + cell_w / 2:.0f}" y="{ry + cell_h / 2 + 4:.0f}" text-anchor="middle" font-size="11" font-weight="800" fill="{c0["color"]}">[{_esc(codes)}] →</text>'
                )

    svg.append(f'<path d="{"".join(grid_cmds)}" stroke="#cbd5e1" stroke-width="1" fill="none"/>')
    svg.append(
        f'<text x="{pad_l + gw / 2:.0f}" y="{svg_h - 10}" text-anchor="middle" font-size="11" fill="#475569">'
        f'INCOSE N² DSM • [E]=Energy [M]=Material [I]=Information [S]=Structural</text></svg>'
    )

    return {
        "logical_subsystems": blocks,
        "matrix_dimension": f"{n}x{n}",
        "interface_couplings_count": len(flat_couplings),
        "couplings": flat_couplings,
        "markdown_n2_table": "\n".join(md_lines),
        "svg_n2_dsm": "\n".join(svg),
    }


def export_mbse_digital_thread_artifacts(
    vmodel_dict: Dict[str, Any],
    pack: Dict[str, Any],
    domain_id: str,
) -> Dict[str, str]:
    """
    Persists standards-compliant industrial MBSE Digital-Thread files to `exports/`:
      1. `<domain_id>_architecture.sysml` — OMG SysML v2 textual architecture package
      2. `<domain_id>_requirements.reqif` — OMG ReqIF 1.2 XML specification (DOORS / Cameo / Capella / Polarion)
      3. `<domain_id>_rflp_verification_matrix.csv` — ISO/IEC/IEEE 29148 RFLP Verification Matrix
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    export_dir = os.path.join(base_dir, "exports")
    os.makedirs(export_dir, exist_ok=True)

    # 1. OMG SysML v2 (.sysml)
    sysml_path = os.path.join(export_dir, f"{domain_id}_architecture.sysml")
    with open(sysml_path, "w", encoding="utf-8") as f_sys:
        f_sys.write(vmodel_dict["omg_sysml_v2_full_model"].strip() + "\n")

    # Prepare unified requirement rows (Baseline RFLP + Synthesized Self-Healing Derived Requirements)
    solved_mags = {
        k: round(float(v["magnitude"]), 4) if isinstance(v, dict) and "magnitude" in v else v
        for k, v in vmodel_dict.get("solved_physics", {}).get("solved_quantities", {}).items()
    }
    last_it = vmodel_dict["iterations"][-1]
    comp_name = vmodel_dict["final_selected_component"]
    ver_status = "VERIFIED" if vmodel_dict["converged"] else "BOUNDARY_WARNING"

    req_rows: List[Dict[str, Any]] = []
    for link in pack.get("rflp_templates", []):
        try:
            req_txt = link["requirement"].format(**solved_mags)
        except Exception:
            req_txt = link["requirement"]
        req_rows.append({
            "req_id": link["trace_id"],
            "category": "BASELINE_STAKEHOLDER_REQ",
            "requirement_text": req_txt,
            "functional_block": link["functional"],
            "logical_block": link["logical"],
            "allocated_physical_component": comp_name,
            "standard": vmodel_dict["standard"],
            "topsis_score": last_it["mcda_topsis_score"],
            "weight_stability_pct": last_it["mcda_winner_stability_pct"],
            "min_safety_margin_pct": last_it["min_observed_margin_pct"],
            "fmeca_overall_risk": last_it["fmeca_overall_risk"],
            "fmeca_max_rpn": last_it["fmeca_max_rpn"],
            "monte_carlo_pf_pct": last_it["monte_carlo_pf_pct"],
            "verification_status": ver_status,
        })

    for idx_d, d_req in enumerate(vmodel_dict.get("derived_requirements_synthesized", []), 1):
        req_rows.append({
            "req_id": f"REQ-DERIVED-{idx_d:02d}",
            "category": "SELF_HEALING_DERIVED_SAFETY_REQ",
            "requirement_text": d_req,
            "functional_block": "Right-of-V Automated Safety Derating & Pruning",
            "logical_block": "VerificationGateController",
            "allocated_physical_component": comp_name,
            "standard": vmodel_dict["standard"],
            "topsis_score": last_it["mcda_topsis_score"],
            "weight_stability_pct": last_it["mcda_winner_stability_pct"],
            "min_safety_margin_pct": last_it["min_observed_margin_pct"],
            "fmeca_overall_risk": last_it["fmeca_overall_risk"],
            "fmeca_max_rpn": last_it["fmeca_max_rpn"],
            "monte_carlo_pf_pct": last_it["monte_carlo_pf_pct"],
            "verification_status": ver_status,
        })

    # 2. ISO/IEC/IEEE 29148 RFLP Verification Matrix (.csv)
    csv_path = os.path.join(export_dir, f"{domain_id}_rflp_verification_matrix.csv")
    fieldnames = [
        "req_id", "category", "requirement_text", "functional_block", "logical_block",
        "allocated_physical_component", "standard", "topsis_score", "weight_stability_pct",
        "min_safety_margin_pct", "fmeca_overall_risk", "fmeca_max_rpn",
        "monte_carlo_pf_pct", "verification_status",
    ]
    with open(csv_path, "w", encoding="utf-8", newline="") as f_csv:
        writer = csv.DictWriter(f_csv, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(req_rows)

    # 3. OMG ReqIF 1.2 XML (.reqif)
    reqif_ns = "http://www.omg.org/spec/ReqIF/20110401/reqif.xsd"
    ET.register_namespace("", reqif_ns)
    fixed_ts = "2026-10-28T00:00:00Z"

    root = ET.Element(f"{{{reqif_ns}}}REQ-IF")
    the_header = ET.SubElement(root, f"{{{reqif_ns}}}THE-HEADER")
    hdr = ET.SubElement(the_header, f"{{{reqif_ns}}}REQ-IF-HEADER", {"IDENTIFIER": _det_id("HDR", domain_id)})
    ET.SubElement(hdr, f"{{{reqif_ns}}}COMMENT").text = (
        f"Exported deterministically by SysPilot v4.0 Closed-Loop Neuro-Symbolic MBSE Engine ({vmodel_dict['standard']})"
    )
    ET.SubElement(hdr, f"{{{reqif_ns}}}CREATION-TIME").text = fixed_ts
    ET.SubElement(hdr, f"{{{reqif_ns}}}REQ-IF-TOOL-ID").text = "SysPilot-NeuroSymbolic-MBSE-v4.0"
    ET.SubElement(hdr, f"{{{reqif_ns}}}REQ-IF-VERSION").text = "1.2"
    ET.SubElement(hdr, f"{{{reqif_ns}}}SOURCE-TOOL-ID").text = "SysPilot-MCP-v4.0"
    ET.SubElement(hdr, f"{{{reqif_ns}}}TITLE").text = f"SysPilot RFLP & Safety Specification — {vmodel_dict['domain_name']}"

    core = ET.SubElement(root, f"{{{reqif_ns}}}CORE-CONTENT")
    content = ET.SubElement(core, f"{{{reqif_ns}}}REQ-IF-CONTENT")

    # DATATYPES
    dts = ET.SubElement(content, f"{{{reqif_ns}}}DATATYPES")
    dt_str_id = _det_id("DT_STR", domain_id)
    dt_real_id = _det_id("DT_REAL", domain_id)
    ET.SubElement(dts, f"{{{reqif_ns}}}DATATYPE-DEFINITION-STRING", {
        "IDENTIFIER": dt_str_id, "LAST-CHANGE": fixed_ts, "LONG-NAME": "ReqIF.String", "MAX-LENGTH": "4096"
    })
    ET.SubElement(dts, f"{{{reqif_ns}}}DATATYPE-DEFINITION-REAL", {
        "IDENTIFIER": dt_real_id, "LAST-CHANGE": fixed_ts, "LONG-NAME": "ReqIF.Real",
        "ACCURACY": "6", "MIN": "-1000000.0", "MAX": "1000000000.0",
    })

    # SPEC-TYPES
    spec_types = ET.SubElement(content, f"{{{reqif_ns}}}SPEC-TYPES")
    sot_id = _det_id("SOT_REQ", domain_id)
    sot = ET.SubElement(spec_types, f"{{{reqif_ns}}}SPEC-OBJECT-TYPE", {
        "IDENTIFIER": sot_id, "LAST-CHANGE": fixed_ts, "LONG-NAME": "SysPilot_RFLP_Requirement"
    })
    spec_attrs = ET.SubElement(sot, f"{{{reqif_ns}}}SPEC-ATTRIBUTES")

    attr_defs = [
        ("ReqIF.ForeignID", "req_id", "STR"),
        ("ReqIF.Category", "category", "STR"),
        ("ReqIF.Text", "requirement_text", "STR"),
        ("SysPilot.FunctionalBlock", "functional_block", "STR"),
        ("SysPilot.LogicalBlock", "logical_block", "STR"),
        ("SysPilot.AllocatedPhysicalPart", "allocated_physical_component", "STR"),
        ("SysPilot.VerificationStatus", "verification_status", "STR"),
        ("SysPilot.MinSafetyMarginPct", "min_safety_margin_pct", "REAL"),
        ("SysPilot.MonteCarloPfPct", "monte_carlo_pf_pct", "REAL"),
    ]
    attr_id_map: Dict[str, str] = {}
    for long_name, key_name, kind in attr_defs:
        aid = _det_id("AD", f"{domain_id}:{key_name}")
        attr_id_map[key_name] = aid
        tag_ad = "ATTRIBUTE-DEFINITION-STRING" if kind == "STR" else "ATTRIBUTE-DEFINITION-REAL"
        ref_tag = "DATATYPE-DEFINITION-STRING-REF" if kind == "STR" else "DATATYPE-DEFINITION-REAL-REF"
        ref_val = dt_str_id if kind == "STR" else dt_real_id
        ad_el = ET.SubElement(spec_attrs, f"{{{reqif_ns}}}{tag_ad}", {
            "IDENTIFIER": aid, "LAST-CHANGE": fixed_ts, "LONG-NAME": long_name
        })
        tp_el = ET.SubElement(ad_el, f"{{{reqif_ns}}}TYPE")
        ET.SubElement(tp_el, f"{{{reqif_ns}}}{ref_tag}").text = ref_val

    spec_type_id = _det_id("ST_DOC", domain_id)
    ET.SubElement(spec_types, f"{{{reqif_ns}}}SPECIFICATION-TYPE", {
        "IDENTIFIER": spec_type_id, "LAST-CHANGE": fixed_ts, "LONG-NAME": "SysPilot_MBSE_Specification"
    })

    # SPEC-OBJECTS
    spec_objs = ET.SubElement(content, f"{{{reqif_ns}}}SPEC-OBJECTS")
    so_ids: List[str] = []
    for r in req_rows:
        so_id = _det_id("SO", f"{domain_id}:{r['req_id']}")
        so_ids.append(so_id)
        so_el = ET.SubElement(spec_objs, f"{{{reqif_ns}}}SPEC-OBJECT", {
            "IDENTIFIER": so_id, "LAST-CHANGE": fixed_ts, "LONG-NAME": r["req_id"]
        })
        so_tp = ET.SubElement(so_el, f"{{{reqif_ns}}}TYPE")
        ET.SubElement(so_tp, f"{{{reqif_ns}}}SPEC-OBJECT-TYPE-REF").text = sot_id
        vals_el = ET.SubElement(so_el, f"{{{reqif_ns}}}VALUES")
        for _, key_name, kind in attr_defs:
            if kind == "STR":
                av = ET.SubElement(vals_el, f"{{{reqif_ns}}}ATTRIBUTE-VALUE-STRING", {"THE-VALUE": str(r[key_name])})
                df = ET.SubElement(av, f"{{{reqif_ns}}}DEFINITION")
                ET.SubElement(df, f"{{{reqif_ns}}}ATTRIBUTE-DEFINITION-STRING-REF").text = attr_id_map[key_name]
            else:
                av = ET.SubElement(vals_el, f"{{{reqif_ns}}}ATTRIBUTE-VALUE-REAL", {"THE-VALUE": str(float(r[key_name]))})
                df = ET.SubElement(av, f"{{{reqif_ns}}}DEFINITION")
                ET.SubElement(df, f"{{{reqif_ns}}}ATTRIBUTE-DEFINITION-REAL-REF").text = attr_id_map[key_name]

    # SPECIFICATIONS hierarchy
    specs_el = ET.SubElement(content, f"{{{reqif_ns}}}SPECIFICATIONS")
    spec_doc = ET.SubElement(specs_el, f"{{{reqif_ns}}}SPECIFICATION", {
        "IDENTIFIER": _det_id("SPEC", domain_id),
        "LAST-CHANGE": fixed_ts,
        "LONG-NAME": f"{vmodel_dict['domain_name']} — Verified RFLP Specification",
    })
    sp_tp = ET.SubElement(spec_doc, f"{{{reqif_ns}}}TYPE")
    ET.SubElement(sp_tp, f"{{{reqif_ns}}}SPECIFICATION-TYPE-REF").text = spec_type_id
    children_el = ET.SubElement(spec_doc, f"{{{reqif_ns}}}CHILDREN")
    for idx_h, so_id in enumerate(so_ids, 1):
        sh_el = ET.SubElement(children_el, f"{{{reqif_ns}}}SPEC-HIERARCHY", {
            "IDENTIFIER": _det_id("SH", f"{domain_id}:{idx_h}"),
            "LAST-CHANGE": fixed_ts,
        })
        obj_ref = ET.SubElement(sh_el, f"{{{reqif_ns}}}OBJECT")
        ET.SubElement(obj_ref, f"{{{reqif_ns}}}SPEC-OBJECT-REF").text = so_id

    ET.indent(root, space="  ")
    reqif_path = os.path.join(export_dir, f"{domain_id}_requirements.reqif")
    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    with open(reqif_path, "wb") as f_reqif:
        f_reqif.write(xml_bytes + b"\n")

    return {
        "sysml_export_path": sysml_path,
        "reqif_export_path": reqif_path,
        "rflp_csv_export_path": csv_path,
    }
