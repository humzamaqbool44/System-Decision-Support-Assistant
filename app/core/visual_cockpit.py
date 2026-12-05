"""
Deterministic Zero-CDN Interactive SVG + HTML MBSE Visual Cockpit &
SysML v2 Internal Block Diagram (IBD) Generator (SysPilot v4.0).

Solves three critical visualization failure modes in LLM engineering plugins:
  1. Eliminates plain-text-only MCP output by generating interactive multi-panel visual artifacts.
  2. Eliminates LLM visual coordinate hallucination — every Pareto point, weight-stability bar,
     AIAG-VDA 10x10 risk cell, and 3,000-trial Monte Carlo bin is computed deterministically in Python.
  3. Zero external JS/CSS CDNs — renders 100% offline inside Claude Desktop's strict CSP sandbox
     AND saves as a standalone `.html` engineering report in `exports/`.
"""
from __future__ import annotations

import html
import os
import re
from typing import Any, Dict, List

from app.core.universal_fmeca import compute_aiag_vda_action_priority


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def _clean_id(val: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", val).strip("_") or "Node"


def build_mermaid_sysml_ibd(
    pack: Dict[str, Any],
    selected_comp_name: str,
    fmeca_dict: Dict[str, Any],
) -> str:
    """Builds a syntax-safe Mermaid SysML v2 Internal Block & Cascading Port-Fault Diagram (IBD)."""
    lines = [
        "flowchart LR",
        '  subgraph IBD["SysML v2 Internal Block & Port-Cascade View (IBD)"]',
    ]
    conns = pack.get("port_connections", [])
    seen_blocks = set()
    for idx, pc in enumerate(conns, 1):
        fc_id = f"BLK_{_clean_id(pc['from_component'])}"
        tc_id = f"BLK_{_clean_id(pc['to_component'])}"
        if fc_id not in seen_blocks:
            lines.append(f'    {fc_id}["<<part>> {pc["from_component"]}"]')
            seen_blocks.add(fc_id)
        if tc_id not in seen_blocks:
            lines.append(f'    {tc_id}["<<part>> {pc["to_component"]}"]')
            seen_blocks.add(tc_id)
        edge_lbl = f"{pc['from_port']} -> {pc['to_port']} (Fault: {pc['propagation_effect'][:42]})".replace('"', "'")
        lines.append(f'    {fc_id} ==>|"{edge_lbl}"| {tc_id}')

    phys_id = "PHYS_ALLOC_TARGET"
    safe_sel = selected_comp_name.replace('"', "'")
    risk_tag = fmeca_dict.get("overall_risk", "LOW")
    rpn_tag = fmeca_dict.get("max_rpn", 0)
    lines.append(f'    {phys_id}["<<physical>> {safe_sel} | FMECA Risk={risk_tag} (Max RPN={rpn_tag})"]')
    for blk in sorted(seen_blocks):
        lines.append(f'    {blk} -. "<<allocate>>" .-> {phys_id}')
    lines.append("  end")
    return "\n".join(lines)


def _svg_pareto_scatter(mcda_ranking: Dict[str, Any]) -> str:
    ranked: List[Dict[str, Any]] = mcda_ranking.get("ranked_candidates", [])
    weights: Dict[str, float] = mcda_ranking.get("normalized_weights", {})
    if not ranked or len(weights) < 2:
        return "<p>Single criterion or single candidate — 2D Pareto plot skipped.</p>"

    sorted_crit = sorted(weights.items(), key=lambda kv: kv[1], reverse=True)
    cx, cy = sorted_crit[0][0], sorted_crit[1][0]

    w, h = 580, 310
    pad_l, pad_r, pad_t, pad_b = 58, 30, 28, 48
    pw = w - pad_l - pad_r
    ph = h - pad_t - pad_b

    def sx(val_0_10: float) -> float:
        return pad_l + (max(0.0, min(10.0, val_0_10)) / 10.0) * pw

    def sy(val_0_10: float) -> float:
        return pad_t + ph - (max(0.0, min(10.0, val_0_10)) / 10.0) * ph

    svg = [f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px;height:auto;display:block;">']
    # Grid lines
    for tick in (0, 2.5, 5.0, 7.5, 10.0):
        gx = sx(tick)
        gy = sy(tick)
        svg.append(f'<line x1="{gx:.1f}" y1="{pad_t}" x2="{gx:.1f}" y2="{pad_t + ph}" stroke="#cbd5e1" stroke-dasharray="3,3" stroke-width="1"/>')
        svg.append(f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{pad_l + pw}" y2="{gy:.1f}" stroke="#cbd5e1" stroke-dasharray="3,3" stroke-width="1"/>')
        svg.append(f'<text x="{gx:.1f}" y="{pad_t + ph + 18}" text-anchor="middle" font-size="12" fill="#475569">{tick:g}</text>')
        svg.append(f'<text x="{pad_l - 10}" y="{gy + 4:.1f}" text-anchor="end" font-size="12" fill="#475569">{tick:g}</text>')

    # Axes & Ideal Utopia Star
    svg.append(f'<rect x="{pad_l}" y="{pad_t}" width="{pw}" height="{ph}" fill="none" stroke="#64748b" stroke-width="1.5"/>')
    ux, uy = sx(10.0), sy(10.0)
    svg.append(f'<circle cx="{ux:.1f}" cy="{uy:.1f}" r="6" fill="#10b981" opacity="0.25"/>')
    svg.append(f'<text x="{ux - 8:.1f}" y="{uy + 16:.1f}" text-anchor="end" font-size="12" font-weight="600" fill="#059669">Ideal Utopia (10,10)</text>')

    # Pareto polyline in 2D utility space
    pareto_pts = [
        (float(r["normalized_scores"].get(cx, 5.0)), float(r["normalized_scores"].get(cy, 5.0)))
        for r in ranked if r.get("is_pareto_optimal")
    ]
    if len(pareto_pts) >= 2:
        pareto_pts.sort(key=lambda p: (p[0], -p[1]))
        poly_str = " ".join(f"{sx(px):.1f},{sy(py):.1f}" for px, py in pareto_pts)
        svg.append(f'<polyline points="{poly_str}" fill="none" stroke="#10b981" stroke-width="2.2" stroke-dasharray="6,4"/>')

    # Candidate points
    for idx, r in enumerate(ranked):
        vx = float(r["normalized_scores"].get(cx, 5.0))
        vy = float(r["normalized_scores"].get(cy, 5.0))
        px, py = sx(vx), sy(vy)
        is_win = r["rank"] == 1
        is_par = bool(r.get("is_pareto_optimal"))
        color = "#0ea5e9" if is_win else ("#10b981" if is_par else "#94a3b8")
        radius = 8.5 if is_win else 6.5
        if is_win:
            svg.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="13" fill="#0ea5e9" opacity="0.22"/>')
        svg.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{radius}" fill="{color}" stroke="#0f172a" stroke-width="1.2">'
            f'<title>#{r["rank"]} {_esc(r["name"])} | TOPSIS={r["topsis_score"]} | {cx}={vx:.1f}, {cy}={vy:.1f}</title></circle>'
        )
        short_nm = _esc(r["name"][:20])
        dy_lbl = -11 if (idx % 2 == 0) else 17
        anchor = "end" if vx > 7.5 else ("start" if vx < 2.5 else "middle")
        svg.append(f'<text x="{px:.1f}" y="{py + dy_lbl:.1f}" text-anchor="{anchor}" font-size="12" font-weight="{"700" if is_win else "500"}" fill="#1e293b">#{r["rank"]} {short_nm}</text>')

    svg.append(f'<text x="{pad_l + pw / 2:.1f}" y="{h - 8}" text-anchor="middle" font-size="12" font-weight="600" fill="#334155">Normalized Utility: {_esc(cx)} (0-10)</text>')
    svg.append(f'<text x="16" y="{pad_t + ph / 2:.1f}" text-anchor="middle" font-size="12" font-weight="600" fill="#334155" transform="rotate(-90 16 {pad_t + ph / 2:.1f})">Utility: {_esc(cy)} (0-10)</text>')
    svg.append("</svg>")
    return "\n".join(svg)


def _svg_weight_stability_bars(stab: Dict[str, Any]) -> str:
    probs: List[Dict[str, Any]] = stab.get("candidate_win_probabilities", [])
    if not probs:
        return "<p>No multi-candidate weight perturbation data.</p>"

    row_h = 38
    pad_l, pad_r, pad_t, pad_b = 185, 65, 20, 26
    w = 580
    h = pad_t + pad_b + max(1, len(probs)) * row_h
    bar_max_w = w - pad_l - pad_r

    svg = [f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px;height:auto;display:block;">']
    for idx, item in enumerate(probs):
        y = pad_t + idx * row_h
        pct = float(item.get("win_probability_pct", 0.0))
        bw = max(2.0, (pct / 100.0) * bar_max_w)
        fill = "#0ea5e9" if idx == 0 else "#64748b"
        nm = _esc(str(item["name"])[:24])
        svg.append(f'<text x="{pad_l - 10}" y="{y + 20}" text-anchor="end" font-size="12" font-weight="{"700" if idx == 0 else "500"}" fill="#1e293b">{nm}</text>')
        svg.append(f'<rect x="{pad_l}" y="{y + 6}" width="{bar_max_w}" height="20" rx="4" fill="#e2e8f0"/>')
        svg.append(f'<rect x="{pad_l}" y="{y + 6}" width="{bw:.1f}" height="20" rx="4" fill="{fill}"/>')
        svg.append(f'<text x="{pad_l + bw + 8:.1f}" y="{y + 20}" font-size="12" font-weight="600" fill="#0f172a">{pct:.1f}%</text>')
    svg.append(f'<text x="{pad_l + bar_max_w / 2:.1f}" y="{h - 6}" text-anchor="middle" font-size="12" fill="#475569">Rank #1 Win Probability Across Stakeholder Weight Perturbations</text>')
    svg.append("</svg>")
    return "\n".join(svg)


def _svg_fmeca_heatmap(fmeca: Dict[str, Any]) -> str:
    modes: List[Dict[str, Any]] = fmeca.get("failure_modes", [])
    cell = 26
    pad_l, pad_t, pad_b, pad_r = 52, 24, 44, 24
    w = pad_l + 10 * cell + pad_r
    h = pad_t + 10 * cell + pad_b

    ap_bg = {"LOW": "#dcfce7", "MEDIUM": "#fef3c7", "HIGH": "#fee2e2"}
    svg = [f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px;height:auto;display:block;">']

    for sev in range(1, 11):
        row_idx = 10 - sev  # Sev 10 at top
        cy = pad_t + row_idx * cell
        svg.append(f'<text x="{pad_l - 8}" y="{cy + 17}" text-anchor="end" font-size="12" fill="#334155">{sev}</text>')
        row_aps = [compute_aiag_vda_action_priority(sev, occ, 2, sev * occ * 2) for occ in range(1, 11)]
        run_start = 0
        for idx_c in range(1, 11):
            if idx_c == 10 or row_aps[idx_c] != row_aps[run_start]:
                span = idx_c - run_start
                svg.append(f'<rect x="{pad_l + run_start * cell}" y="{cy}" width="{span * cell}" height="{cell}" fill="{ap_bg[row_aps[run_start]]}"/>')
                run_start = idx_c
    for k in range(11):
        gx = pad_l + k * cell
        gy = pad_t + k * cell
        svg.append(f'<line x1="{gx}" y1="{pad_t}" x2="{gx}" y2="{pad_t + 10 * cell}" stroke="#cbd5e1" stroke-width="0.8"/>')
        svg.append(f'<line x1="{pad_l}" y1="{gy}" x2="{pad_l + 10 * cell}" y2="{gy}" stroke="#cbd5e1" stroke-width="0.8"/>')
    for occ in range(1, 11):
        cx = pad_l + (occ - 0.5) * cell
        svg.append(f'<text x="{cx:.1f}" y="{pad_t + 10 * cell + 16}" text-anchor="middle" font-size="12" fill="#334155">{occ}</text>')

    # Plot failure modes
    for idx, m in enumerate(modes, 1):
        s_v = max(1, min(10, int(m["severity"])))
        o_v = max(1, min(10, int(m["occurrence"])))
        px = pad_l + (o_v - 0.5) * cell
        py = pad_t + (10 - s_v + 0.5) * cell
        badge_fill = "#dc2626" if m["action_priority"] == "HIGH" else ("#d97706" if m["action_priority"] == "MEDIUM" else "#059669")
        svg.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="9.5" fill="{badge_fill}" stroke="#ffffff" stroke-width="1.8">'
            f'<title>F{idx}: {_esc(m["failure_mode_name"])} (S={s_v}, O={o_v}, D={m["detection"]}, RPN={m["rpn"]}, Margin={m["margin_pct"]}%)</title></circle>'
        )
        svg.append(f'<text x="{px:.1f}" y="{py + 4:.1f}" text-anchor="middle" font-size="12" font-weight="700" fill="#ffffff">{idx}</text>')

    svg.append(f'<text x="{pad_l + 5 * cell}" y="{h - 6}" text-anchor="middle" font-size="12" font-weight="600" fill="#334155">Occurrence Rating O (1-10)</text>')
    svg.append(f'<text x="15" y="{pad_t + 5 * cell}" text-anchor="middle" font-size="12" font-weight="600" fill="#334155" transform="rotate(-90 15 {pad_t + 5 * cell})">Severity S (1-10)</text>')
    svg.append("</svg>")
    return "\n".join(svg)


def _svg_monte_carlo_histogram(mc: Dict[str, Any], req_margin_pct: float) -> str:
    bins: List[float] = mc.get("histogram_bins", [])
    counts: List[int] = mc.get("histogram_counts", [])
    if len(bins) < 2 or not counts:
        return "<p>No Monte Carlo histogram bins available.</p>"

    w, h = 580, 280
    pad_l, pad_r, pad_t, pad_b = 54, 24, 26, 46
    pw = w - pad_l - pad_r
    ph = h - pad_t - pad_b

    lo_x = min(bins[0], -0.02)
    hi_x = max(bins[-1], req_margin_pct / 100.0 + 0.05)
    span_x = max(1e-6, hi_x - lo_x)
    max_c = max(max(counts), 1)

    def sx(x_val: float) -> float:
        return pad_l + ((x_val - lo_x) / span_x) * pw

    svg = [f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px;height:auto;display:block;">']
    svg.append(f'<rect x="{pad_l}" y="{pad_t}" width="{pw}" height="{ph}" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')

    # Histogram bars (margin_ratio converted to % labels)
    for i, cnt in enumerate(counts):
        x0 = sx(bins[i])
        x1 = sx(bins[i + 1])
        bh = (cnt / max_c) * (ph - 12)
        by = pad_t + ph - bh
        mid_b = 0.5 * (bins[i] + bins[i + 1])
        bar_col = "#ef4444" if mid_b < 0.0 else "#0ea5e9"
        svg.append(
            f'<rect x="{x0:.1f}" y="{by:.1f}" width="{max(1.5, x1 - x0 - 1.0):.1f}" height="{bh:.1f}" fill="{bar_col}" opacity="0.82">'
            f'<title>Margin {mid_b * 100:.1f}%: {cnt} trials</title></rect>'
        )

    # Zero-margin physical failure threshold line (Stress == Strength)
    zx = sx(0.0)
    svg.append(f'<line x1="{zx:.1f}" y1="{pad_t}" x2="{zx:.1f}" y2="{pad_t + ph}" stroke="#dc2626" stroke-width="2" stroke-dasharray="5,4"/>')
    svg.append(f'<text x="{zx + 5:.1f}" y="{pad_t + 15}" font-size="12" font-weight="700" fill="#dc2626">Failure Limit (0% Margin)</text>')

    # X ticks
    for frac_t in (0.0, 0.25, 0.5, 0.75, 1.0):
        xv = lo_x + frac_t * span_x
        xp = sx(xv)
        svg.append(f'<text x="{xp:.1f}" y="{pad_t + ph + 18}" text-anchor="middle" font-size="12" fill="#475569">{xv * 100:.1f}%</text>')

    svg.append(
        f'<text x="{pad_l + pw / 2:.1f}" y="{h - 8}" text-anchor="middle" font-size="12" font-weight="600" fill="#334155">'
        f'Stochastic Safety Margin Distribution ({mc.get("n_trials", 3000)} Trials, Pf={round(float(mc.get("probability_of_failure", 0.0)) * 100, 3)}%)</text>'
    )
    svg.append("</svg>")
    return "\n".join(svg)


def render_self_contained_vmodel_html(vmodel_dict: Dict[str, Any], req_margin_pct: float = 10.0) -> str:
    """
    Renders a 100% self-contained, zero-CDN Interactive HTML + Pure SVG MBSE Cockpit
    ready for Claude Desktop HTML Artifacts AND browser/slide presentation.
    """
    dom_name = _esc(vmodel_dict["domain_name"])
    std_name = _esc(vmodel_dict["standard"])
    comp_sel = _esc(vmodel_dict["final_selected_component"])
    converged = bool(vmodel_dict["converged"])
    healed = bool(vmodel_dict["self_healing_triggered"])
    iters = vmodel_dict["iterations"]
    last_it = iters[-1]

    mcda_rank = vmodel_dict["final_mcda_and_stability"]["ranking"]
    stab = vmodel_dict["final_mcda_and_stability"]["weight_stability_audit"]
    fmeca = vmodel_dict["final_fmeca_and_reliability"]["fmeca"]
    mc = vmodel_dict["final_fmeca_and_reliability"]["binding_monte_carlo_verification"]

    svg_pareto = _svg_pareto_scatter(mcda_rank)
    svg_stab = _svg_weight_stability_bars(stab)
    svg_heat = _svg_fmeca_heatmap(fmeca)
    svg_mc = _svg_monte_carlo_histogram(mc, req_margin_pct)

    badge_bg = "#fef3c7" if healed else ("#dcfce7" if converged else "#fee2e2")
    badge_fg = "#92400e" if healed else ("#166534" if converged else "#991b1b")
    badge_txt = (
        f"SELF-HEALED & CONVERGED ({len(iters)} Iterations)"
        if healed
        else ("SINGLE-PASS V-MODEL VERIFIED" if converged else "BOUNDARY WARNING")
    )

    iter_rows_html = []
    for it in iters:
        st_pill = (
            '<span style="background:#dcfce7;color:#166534;padding:2px 8px;border-radius:99px;font-weight:700;">VERIFIED</span>'
            if it["verification_passed"]
            else '<span style="background:#fee2e2;color:#991b1b;padding:2px 8px;border-radius:99px;font-weight:700;">PRUNED & HEALED</span>'
        )
        viol_txt = _esc("; ".join(it.get("gate_violations") or ["All V&V safety gates satisfied"]))
        iter_rows_html.append(
            f"<tr>"
            f"<td><b>#{it['iteration']}</b></td>"
            f"<td>{_esc(it['selected_component'])}</td>"
            f"<td>{it['mcda_topsis_score']}/10</td>"
            f"<td>{it['min_observed_margin_pct']}%</td>"
            f"<td>{it['fmeca_max_rpn']} ({_esc(it['fmeca_overall_risk'])})</td>"
            f"<td>{it['monte_carlo_pf_pct']}%</td>"
            f"<td>{st_pill}</td>"
            f"<td>{viol_txt}</td>"
            f"</tr>"
        )

    flip_items_html = []
    for fb in stab.get("weight_flip_boundaries", []):
        flip_items_html.append(f"<li><b>{_esc(fb['criterion'])}:</b> {_esc(fb['stability_note'])}</li>")

    fm_items_html = []
    for idx, fm_m in enumerate(fmeca.get("failure_modes", []), 1):
        fm_items_html.append(
            f"<li><b>[F{idx}] {_esc(fm_m['failure_mode_name'])}</b> — "
            f"Margin={fm_m['margin_pct']}%, S/O/D={fm_m['severity']}/{fm_m['occurrence']}/{fm_m['detection']}, "
            f"RPN={fm_m['rpn']}, AP=<b>{fm_m['action_priority']}</b></li>"
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>SysPilot v4.0 Visual MBSE Cockpit — {dom_name}</title>
<style>
  * {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
  body {{ margin: 0; padding: 18px; background: #f8fafc; color: #0f172a; font-size: 13px; line-height: 1.45; }}
  .hdr {{ background: #ffffff; border: 1px solid #cbd5e1; border-radius: 12px; padding: 16px 20px; margin-bottom: 14px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; }}
  .title {{ font-size: 18px; font-weight: 800; color: #0f172a; margin: 0; }}
  .sub {{ font-size: 12px; color: #475569; margin-top: 3px; }}
  .badge {{ background: {badge_bg}; color: {badge_fg}; padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 700; border: 1px solid rgba(0,0,0,0.08); }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-bottom: 14px; }}
  .kpi {{ background: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 12px 14px; }}
  .kpi-lbl {{ font-size: 12px; color: #64748b; font-weight: 600; }}
  .kpi-val {{ font-size: 17px; font-weight: 800; color: #0f172a; margin-top: 4px; }}
  .tabs {{ display: flex; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; }}
  .tab-btn {{ padding: 8px 14px; border-radius: 8px; border: 1px solid #cbd5e1; background: #ffffff; color: #334155; font-size: 12px; font-weight: 700; cursor: pointer; }}
  .tab-btn.active {{ background: #0284c7; color: #ffffff; border-color: #0284c7; }}
  .panel {{ display: none; background: #ffffff; border: 1px solid #cbd5e1; border-radius: 12px; padding: 16px; }}
  .panel.active {{ display: block; }}
  .grid2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; align-items: start; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; margin-top: 8px; }}
  th, td {{ border-bottom: 1px solid #e2e8f0; padding: 8px 6px; text-align: left; }}
  th {{ background: #f1f5f9; color: #334155; font-weight: 700; }}
  pre {{ background: #0f172a; color: #e2e8f0; padding: 12px; border-radius: 8px; overflow-x: auto; font-size: 12px; }}
</style>
</head>
<body>
  <div class="hdr">
    <div>
      <div class="title">SysPilot v4.0 — Closed-Loop MBSE Visual Cockpit: {dom_name}</div>
      <div class="sub">Certified Standard: <b>{std_name}</b> • Deterministic Neuro-Symbolic V-Model Verification (Zero LLM Math/Chart Hallucination)</div>
    </div>
    <div class="badge">{badge_txt}</div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="kpi-lbl">Selected Architecture</div><div class="kpi-val">{comp_sel}</div></div>
    <div class="kpi"><div class="kpi-lbl">TOPSIS Score</div><div class="kpi-val">{last_it['mcda_topsis_score']} / 10</div></div>
    <div class="kpi"><div class="kpi-lbl">Weight Stability</div><div class="kpi-val">{last_it['mcda_winner_stability_pct']}% ({_esc(stab['decision_robustness_rating'])})</div></div>
    <div class="kpi"><div class="kpi-lbl">Min Safety Margin</div><div class="kpi-val">{last_it['min_observed_margin_pct']}%</div></div>
    <div class="kpi"><div class="kpi-lbl">AIAG-VDA FMECA</div><div class="kpi-val">{_esc(last_it['fmeca_overall_risk'])} (RPN {last_it['fmeca_max_rpn']})</div></div>
    <div class="kpi"><div class="kpi-lbl">Monte Carlo Tail Pf</div><div class="kpi-val">{last_it['monte_carlo_pf_pct']}%</div></div>
  </div>

  <div class="tabs">
    <button class="tab-btn active" onclick="showTab('t1', this)">1. Pareto & Weight Stability</button>
    <button class="tab-btn" onclick="showTab('t2', this)">2. AIAG-VDA Risk Matrix & Monte Carlo</button>
    <button class="tab-btn" onclick="showTab('t3', this)">3. Closed-Loop V-Model Ledger</button>
    <button class="tab-btn" onclick="showTab('t4', this)">4. Executable 5-Package OMG SysML v2</button>
  </div>

  <div id="t1" class="panel active">
    <div class="grid2">
      <div>
        <h3 style="margin-top:0;font-size:14px;">Exact 2D Pareto Frontier & TOPSIS Utility Space</h3>
        {svg_pareto}
      </div>
      <div>
        <h3 style="margin-top:0;font-size:14px;">Stakeholder Weight Perturbation & Flip Thresholds</h3>
        {svg_stab}
        <ul style="font-size:12px;padding-left:18px;color:#334155;">{''.join(flip_items_html)}</ul>
      </div>
    </div>
  </div>

  <div id="t2" class="panel">
    <div class="grid2">
      <div>
        <h3 style="margin-top:0;font-size:14px;">AIAG-VDA 10×10 Severity × Occurrence Risk Heatmap</h3>
        {svg_heat}
        <ul style="font-size:12px;padding-left:18px;color:#334155;">{''.join(fm_items_html)}</ul>
      </div>
      <div>
        <h3 style="margin-top:0;font-size:14px;">3,000-Trial Stochastic Binding Margin Histogram</h3>
        {svg_mc}
        <p style="font-size:12px;color:#475569;"><b>Executive Summary:</b> {_esc(vmodel_dict['executive_engineering_summary'])}</p>
      </div>
    </div>
  </div>

  <div id="t3" class="panel">
    <h3 style="margin-top:0;font-size:14px;">Closed-Loop Self-Healing V-Model Convergence Ledger</h3>
    <table>
      <thead><tr><th>Iter</th><th>Candidate</th><th>TOPSIS</th><th>Min Margin</th><th>Max RPN</th><th>MC Pf</th><th>Gate Status</th><th>Audit Detail</th></tr></thead>
      <tbody>{''.join(iter_rows_html)}</tbody>
    </table>
  </div>

  <div id="t4" class="panel">
    <h3 style="margin-top:0;font-size:14px;">5-Package Executable OMG SysML v2 Model (AST & Port-Conjugation Verified)</h3>
    <pre>{_esc(vmodel_dict['omg_sysml_v2_full_model'])}</pre>
  </div>

  <script>
    function showTab(id, btn) {{
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      btn.classList.add('active');
    }}
  </script>
</body>
</html>"""


def save_visual_cockpit_html(domain_id: str, html_content: str) -> str:
    """Persists the self-contained HTML/SVG visual cockpit to `exports/<domain_id>_vmodel_cockpit.html`."""
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    export_dir = os.path.join(base_dir, "exports")
    os.makedirs(export_dir, exist_ok=True)
    out_path = os.path.join(export_dir, f"{domain_id}_vmodel_cockpit.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    return out_path
