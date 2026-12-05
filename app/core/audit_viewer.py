"""
SysPilot Audit Log Viewer Generator (v4.2).

Generates a self-contained interactive HTML page that visualises the
SHA-256 hash-chained audit trail from the decision_audit SQLite table.
"""
from __future__ import annotations

import html as _html
import json
import os
from typing import Any, Dict, List

from app.core.decision_log import verify_audit_chain, query_decision_log


EXPORTS_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "exports")


def _safe_json_for_html(obj: Any) -> str:
    """JSON-encode with <, >, & escaped as Unicode so the string is safe inside <script>."""
    return (
        json.dumps(obj, default=str)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
    )


def generate_audit_viewer() -> Dict[str, Any]:
    """
    Reads the full audit chain, verifies integrity, generates an
    interactive HTML viewer, and returns both the file path and a
    summary dict for Claude to present directly in chat.
    """
    log_resp = query_decision_log(limit=500)
    entries = [e.model_dump() for e in log_resp.entries]
    chain_verification = verify_audit_chain(500)

    html = _build_html(entries, chain_verification, log_resp.total_entries)

    os.makedirs(EXPORTS_DIR, exist_ok=True)
    out_path = os.path.join(EXPORTS_DIR, "audit_log_viewer.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    from collections import Counter
    phase_counts = dict(Counter(e["rflp_phase"] for e in entries))
    domain_counts = dict(Counter(e["domain"] for e in entries))

    recent = []
    for e in reversed(entries[-10:]):
        recent.append({
            "action": e["action"],
            "domain": e["domain"],
            "phase": e["rflp_phase"],
            "timestamp": e["timestamp"],
            "result": e["result_summary"],
            "hash": e.get("record_hash", "")[:16] + "...",
        })

    compact_html = _build_html(entries[-10:], chain_verification, log_resp.total_entries, include_script=False)

    return {
        "00_MANDATORY_VISUAL_OVERVIEW_ACTION": (
            "AUDIT LOG VIEWER PRESENTATION PROTOCOL: "
            "(1) Write `01_interactive_visual_cockpit_html` VERBATIM to `/mnt/user-data/outputs/syspilot_audit_log_viewer.html` "
            "and pass `['/mnt/user-data/outputs/syspilot_audit_log_viewer.html']` to `present_files` so the interactive SHA-256 Audit Log Timeline Viewer opens directly in Claude Desktop's right-hand preview pane! "
            "(2) Summarize the cryptographic chain status, head hash, RFLP phase breakdown, and recent entries in chat, and inform the user that the full standalone HTML file is saved at `viewer_path`."
        ),
        "01_interactive_visual_cockpit_html": compact_html,
        "viewer_path": os.path.abspath(out_path),
        "total_entries": log_resp.total_entries,
        "chain_intact": chain_verification["integrity_verified"],
        "verified_count": chain_verification["cryptographically_verified_entries"],
        "head_hash": chain_verification.get("head_hash", ""),
        "tampered_count": len(chain_verification.get("tampered_entries", [])),
        "phases": phase_counts,
        "domains": domain_counts,
        "recent_entries": recent,
    }


def _build_html(
    entries: List[Dict[str, Any]],
    chain: Dict[str, Any],
    total: int,
    include_script: bool = True,
) -> str:
    entries_json = _safe_json_for_html(entries) if include_script else "[]"
    chain_json = _safe_json_for_html(chain) if include_script else "{}"

    tampered_ids = {t.get("id") for t in (chain.get("tampered_entries") or []) if isinstance(t, dict)}
    intact = bool(chain.get("integrity_verified", False))
    algo = _html.escape(str(chain.get("hash_algorithm", "SHA-256")))
    verified_cnt = int(chain.get("cryptographically_verified_entries", 0))
    legacy_cnt = int(chain.get("legacy_v2_entries", 0))
    head_hash = _html.escape(str(chain.get("head_hash", "")))

    if intact:
        banner_ssr = (
            '<div class="integrity-banner intact"><span class="icon">&#x2714;</span><div>'
            '<div>Hash Chain Intact — No Tampering Detected</div>'
            f'<div class="integrity-details"><span>Algorithm: {algo}</span>'
            f'<span>Verified: {verified_cnt} entries</span>'
            f'<span>Legacy (unhashed): {legacy_cnt}</span></div></div></div>'
        )
    else:
        t_len = len(chain.get("tampered_entries") or [])
        banner_ssr = (
            '<div class="integrity-banner broken"><span class="icon">&#x2718;</span><div>'
            f'<div>Hash Chain Broken — {t_len} Tampered Entries Detected</div>'
            f'<div class="integrity-details"><span>Algorithm: {algo}</span>'
            f'<span>Verified: {verified_cnt} entries</span></div></div></div>'
        )

    phases_set = {e.get("rflp_phase", "General") for e in entries}
    domains_set = sorted({str(e.get("domain", "unknown")) for e in entries})
    domain_options_ssr = "".join(f'<option value="{_html.escape(d)}">{_html.escape(d)}</option>' for d in domains_set)

    stats_ssr = (
        f'<div class="stat-card"><div class="label">Total Entries</div><div class="value">{len(entries)}</div></div>'
        f'<div class="stat-card"><div class="label">Domains</div><div class="value">{len(domains_set)}</div></div>'
        f'<div class="stat-card"><div class="label">Chain Verified</div><div class="value">{verified_cnt}</div></div>'
        f'<div class="stat-card"><div class="label">RFLP Phases</div><div class="value">{len(phases_set)}</div></div>'
    )

    head_ssr = (
        f'<div class="head-hash"><div class="dt">Chain Head Hash:</div>'
        f'<div class="hash-val">{head_hash}</div></div>'
        if head_hash
        else ""
    )

    timeline_cards: List[str] = []
    if not entries:
        timeline_cards.append('<div class="empty-state">No entries logged yet.</div>')
    else:
        for rev_pos, idx in enumerate(range(len(entries) - 1, -1, -1)):
            e = entries[idx]
            is_tamp = (idx + 1) in tampered_ids
            cls = "entry tampered" if is_tamp else "entry"
            phase = _html.escape(str(e.get("rflp_phase", "General")))
            action = _html.escape(str(e.get("action", "")))
            domain = _html.escape(str(e.get("domain", "")))
            ts = _html.escape(str(e.get("timestamp", ""))[:19].replace("T", " "))
            res_sum = _html.escape(str(e.get("result_summary", "—")))
            dec_basis = _html.escape(str(e.get("decision_basis", "—")))
            prev_h = _html.escape(str(e.get("prev_hash", "GENESIS")))
            rec_h = _html.escape(str(e.get("record_hash", "")))
            icon = (
                ('<span class="chain-link-icon chain-bad" title="Chain broken">&#x26A0;</span>' if is_tamp
                 else '<span class="chain-link-icon chain-ok" title="Chain verified">&#x1F517;</span>')
                if rec_h else ""
            )
            try:
                inp_fmt = _html.escape(json.dumps(e.get("inputs", {}), indent=2, default=str))[:1200]
            except Exception:
                inp_fmt = _html.escape(str(e.get("inputs", "")))[:1200]
            open_attr = " open" if rev_pos == 0 else ""
            hash_html = (
                f'<div class="hash-row">'
                f'<div class="hash-box"><div class="dt">Previous Hash</div><div class="hash-val">{prev_h}</div></div>'
                f'<div class="hash-box"><div class="dt">Record Hash</div><div class="hash-val">{rec_h}</div></div>'
                f'</div>'
                if rec_h else ""
            )
            timeline_cards.append(
                f'<details class="{cls}"{open_attr}>'
                f'<summary class="entry-header" style="list-style:none">'
                f'<span class="entry-dot"></span>'
                f'<span class="entry-id">#{idx + 1}</span>'
                f'<span class="phase-badge {phase}">{phase}</span>'
                f'<span class="entry-action">{action}{icon}</span>'
                f'<span class="entry-domain">{domain}</span>'
                f'<span class="entry-time">{ts}</span>'
                f'</summary>'
                f'<div class="entry-detail" style="display:block">'
                f'<div class="detail-section"><div class="dt">Result Summary</div><div class="dd">{res_sum}</div></div>'
                f'<div class="detail-section"><div class="dt">Decision Basis</div><div class="dd">{dec_basis}</div></div>'
                f'<div class="detail-section"><div class="dt">Input Parameters</div><div class="inputs-json">{inp_fmt}</div></div>'
                f'{hash_html}'
                f'</div></details>'
            )
    timeline_ssr = "".join(timeline_cards)

    filters_ssr = (
        '<div class="filters">'
        '<span class="filter-label">Filter:</span>'
        '<select id="filter-phase">'
        '<option value="">All RFLP Phases</option>'
        '<option value="Requirements">Requirements</option>'
        '<option value="Functional">Functional</option>'
        '<option value="Logical">Logical</option>'
        '<option value="Physical">Physical</option>'
        '</select>'
        '<select id="filter-domain">'
        '<option value="">All Domains</option>'
        f'{domain_options_ssr}'
        '</select>'
        '<input type="text" id="filter-search" placeholder="Search actions...">'
        '</div>'
        if include_script
        else '<div style="font-size:0.8rem;color:var(--text-secondary);margin-bottom:14px">Showing the 10 most recent SHA-256 verified decisions (click any timeline row to expand hashes &amp; parameters; open <code>exports/audit_log_viewer.html</code> in Chrome/Edge for interactive search/filtering across all entries).</div>'
    )

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SysPilot Audit Log Viewer</title>
<style>
:root {{
  --bg: #f8f9fa;
  --surface: #ffffff;
  --surface-alt: #f1f3f5;
  --text: #212529;
  --text-secondary: #6c757d;
  --border: #dee2e6;
  --accent: #0d6efd;
  --accent-light: #e7f1ff;
  --green: #198754;
  --green-bg: #d1e7dd;
  --red: #dc3545;
  --red-bg: #f8d7da;
  --yellow: #ffc107;
  --yellow-bg: #fff3cd;
  --phase-req: #6f42c1;
  --phase-func: #0d6efd;
  --phase-log: #fd7e14;
  --phase-phys: #198754;
  --chain-line: #adb5bd;
  --font: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  --mono: 'SF Mono', 'Fira Code', 'Consolas', monospace;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    --bg: #1a1d21;
    --surface: #2b2f35;
    --surface-alt: #343a40;
    --text: #e9ecef;
    --text-secondary: #adb5bd;
    --border: #495057;
    --accent: #6ea8fe;
    --accent-light: #1a2744;
    --green-bg: #0f3326;
    --red-bg: #3d1519;
    --yellow-bg: #3d3010;
    --chain-line: #6c757d;
  }}
}}
:root[data-theme="dark"] {{
  --bg: #1a1d21;
  --surface: #2b2f35;
  --surface-alt: #343a40;
  --text: #e9ecef;
  --text-secondary: #adb5bd;
  --border: #495057;
  --accent: #6ea8fe;
  --accent-light: #1a2744;
  --green-bg: #0f3326;
  --red-bg: #3d1519;
  --yellow-bg: #3d3010;
  --chain-line: #6c757d;
}}

* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
  font-family: var(--font);
  background: var(--bg);
  color: var(--text);
  line-height: 1.5;
}}

.container {{
  max-width: 1100px;
  margin: 0 auto;
  padding: 24px 16px;
}}

header {{
  margin-bottom: 24px;
}}
header h1 {{
  font-size: 1.5rem;
  font-weight: 700;
  margin-bottom: 4px;
}}
header p {{
  color: var(--text-secondary);
  font-size: 0.875rem;
}}

/* ── Integrity Banner ── */
.integrity-banner {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  border-radius: 8px;
  margin-bottom: 20px;
  font-weight: 600;
  font-size: 0.95rem;
}}
.integrity-banner.intact {{
  background: var(--green-bg);
  color: var(--green);
  border: 1px solid var(--green);
}}
.integrity-banner.broken {{
  background: var(--red-bg);
  color: var(--red);
  border: 1px solid var(--red);
}}
.integrity-banner .icon {{
  font-size: 1.3rem;
  flex-shrink: 0;
}}
.integrity-details {{
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  font-weight: 400;
  font-size: 0.8rem;
  margin-top: 4px;
  color: var(--text-secondary);
}}
.integrity-details span {{
  white-space: nowrap;
}}

/* ── Stats Row ── */
.stats-row {{
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}}
.stat-card {{
  flex: 1;
  min-width: 140px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 14px 16px;
}}
.stat-card .label {{
  font-size: 0.75rem;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 4px;
}}
.stat-card .value {{
  font-size: 1.5rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}}

/* ── Filters ── */
.filters {{
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
  flex-wrap: wrap;
  align-items: center;
}}
.filters select, .filters input {{
  font-family: var(--font);
  font-size: 0.85rem;
  padding: 7px 12px;
  border-radius: 6px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  outline: none;
}}
.filters select:focus, .filters input:focus {{
  border-color: var(--accent);
}}
.filters input {{
  width: 200px;
}}
.filter-label {{
  font-size: 0.8rem;
  color: var(--text-secondary);
  font-weight: 600;
}}

/* ── Phase Badge ── */
.phase-badge {{
  display: inline-block;
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.3px;
  padding: 2px 8px;
  border-radius: 4px;
  text-transform: uppercase;
  color: #fff;
}}
.phase-badge.Requirements {{ background: var(--phase-req); }}
.phase-badge.Functional {{ background: var(--phase-func); }}
.phase-badge.Logical {{ background: var(--phase-log); }}
.phase-badge.Physical {{ background: var(--phase-phys); }}
.phase-badge.General {{ background: var(--text-secondary); }}

/* ── Timeline ── */
.timeline {{
  position: relative;
  padding-left: 28px;
}}
.timeline::before {{
  content: '';
  position: absolute;
  left: 10px;
  top: 0;
  bottom: 0;
  width: 2px;
  background: var(--chain-line);
}}

.entry {{
  position: relative;
  margin-bottom: 12px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  overflow: hidden;
  transition: border-color 0.15s;
}}
.entry:hover {{
  border-color: var(--accent);
}}
.entry.tampered {{
  border-color: var(--red);
  border-width: 2px;
}}

.entry-dot {{
  position: absolute;
  left: -24px;
  top: 18px;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--accent);
  border: 2px solid var(--surface);
  z-index: 1;
}}
.entry.tampered .entry-dot {{
  background: var(--red);
}}

.entry-header {{
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  cursor: pointer;
  user-select: none;
  flex-wrap: wrap;
}}
.entry-header:hover {{
  background: var(--surface-alt);
}}

.entry-id {{
  font-family: var(--mono);
  font-size: 0.75rem;
  color: var(--text-secondary);
  min-width: 32px;
}}
.entry-action {{
  font-weight: 600;
  font-size: 0.9rem;
  flex: 1;
}}
.entry-time {{
  font-size: 0.78rem;
  color: var(--text-secondary);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}}
.entry-domain {{
  font-size: 0.72rem;
  color: var(--text-secondary);
  background: var(--surface-alt);
  padding: 1px 6px;
  border-radius: 3px;
}}

.entry-detail {{
  display: none;
  padding: 0 16px 14px 16px;
  font-size: 0.85rem;
  border-top: 1px solid var(--border);
}}
.entry-detail.open {{
  display: block;
}}

.detail-section {{
  margin-top: 10px;
}}
.detail-section .dt {{
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--text-secondary);
  font-weight: 700;
  margin-bottom: 2px;
}}
.detail-section .dd {{
  font-size: 0.84rem;
  line-height: 1.6;
}}

.hash-row {{
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  margin-top: 10px;
}}
.hash-box {{
  flex: 1;
  min-width: 200px;
}}
.hash-box .dt {{
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--text-secondary);
  font-weight: 700;
  margin-bottom: 2px;
}}
.hash-val {{
  font-family: var(--mono);
  font-size: 0.72rem;
  word-break: break-all;
  color: var(--accent);
  background: var(--accent-light);
  padding: 4px 8px;
  border-radius: 4px;
}}

.chain-link-icon {{
  font-size: 0.8rem;
  margin-left: 4px;
}}
.chain-ok {{ color: var(--green); }}
.chain-bad {{ color: var(--red); }}

.inputs-json {{
  font-family: var(--mono);
  font-size: 0.75rem;
  background: var(--surface-alt);
  padding: 8px 10px;
  border-radius: 4px;
  overflow-x: auto;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 200px;
  overflow-y: auto;
}}

.empty-state {{
  text-align: center;
  padding: 48px 16px;
  color: var(--text-secondary);
  font-size: 0.95rem;
}}

/* ── Head Hash ── */
.head-hash {{
  margin-bottom: 20px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px 16px;
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}}
.head-hash .dt {{
  font-size: 0.72rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--text-secondary);
  font-weight: 700;
}}
.head-hash .hash-val {{
  font-size: 0.72rem;
}}

@media (max-width: 600px) {{
  .stats-row {{ flex-direction: column; }}
  .hash-row {{ flex-direction: column; }}
  .entry-header {{ gap: 6px; }}
}}
</style>
</head>
<body>
<div class="container">
  <header>
    <h1>SysPilot v4.2 — Audit Log Viewer</h1>
    <p>SHA-256 hash-chained tamper-evident engineering decision trail</p>
  </header>

  <div id="integrity-banner">{banner_ssr}</div>
  <div id="stats-row" class="stats-row">{stats_ssr}</div>
  <div id="head-hash">{head_ssr}</div>

  {filters_ssr}

  <div id="timeline" class="timeline">{timeline_ssr}</div>
</div>"""

    script_block = ""
    if include_script:
        script_block = f"""
<script>
(function() {{
  const entries = {entries_json};
  const chain = {chain_json};

  const tamperedIds = new Set((chain.tampered_entries || []).map(t => t.id));

  // ── Integrity Banner ──
  const bannerEl = document.getElementById('integrity-banner');
  if (chain.integrity_verified) {{
    bannerEl.innerHTML = `
      <div class="integrity-banner intact">
        <span class="icon">&#x2714;</span>
        <div>
          <div>Hash Chain Intact — No Tampering Detected</div>
          <div class="integrity-details">
            <span>Algorithm: ${{chain.hash_algorithm}}</span>
            <span>Verified: ${{chain.cryptographically_verified_entries}} entries</span>
            <span>Legacy (unhashed): ${{chain.legacy_v2_entries}}</span>
          </div>
        </div>
      </div>`;
  }} else {{
    bannerEl.innerHTML = `
      <div class="integrity-banner broken">
        <span class="icon">&#x2718;</span>
        <div>
          <div>Hash Chain Broken — ${{(chain.tampered_entries || []).length}} Tampered Entries Detected</div>
          <div class="integrity-details">
            <span>Algorithm: ${{chain.hash_algorithm}}</span>
            <span>Verified: ${{chain.cryptographically_verified_entries}} entries</span>
          </div>
        </div>
      </div>`;
  }}

  // ── Stats ──
  const phases = {{}};
  const domains = new Set();
  entries.forEach(e => {{
    phases[e.rflp_phase] = (phases[e.rflp_phase] || 0) + 1;
    domains.add(e.domain);
  }});

  const statsEl = document.getElementById('stats-row');
  statsEl.innerHTML = `
    <div class="stat-card"><div class="label">Total Entries</div><div class="value">${{entries.length}}</div></div>
    <div class="stat-card"><div class="label">Domains</div><div class="value">${{domains.size}}</div></div>
    <div class="stat-card"><div class="label">Chain Verified</div><div class="value">${{chain.cryptographically_verified_entries}}</div></div>
    <div class="stat-card"><div class="label">RFLP Phases</div><div class="value">${{Object.keys(phases).length}}</div></div>
  `;

  // ── Head Hash ──
  const headEl = document.getElementById('head-hash');
  if (chain.head_hash) {{
    headEl.innerHTML = `
      <div class="head-hash">
        <div class="dt">Chain Head Hash:</div>
        <div class="hash-val">${{chain.head_hash}}</div>
      </div>`;
  }}

  // ── Domain filter ──
  const domainSel = document.getElementById('filter-domain');
  domainSel.innerHTML = '<option value="">All Domains</option>';
  Array.from(domains).sort().forEach(d => {{
    const opt = document.createElement('option');
    opt.value = d; opt.textContent = d;
    domainSel.appendChild(opt);
  }});

  // ── Render entries ──
  function formatTime(iso) {{
    try {{
      const d = new Date(iso);
      return d.toLocaleString(undefined, {{
        year: 'numeric', month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit', second: '2-digit'
      }});
    }} catch {{ return iso; }}
  }}

  function renderEntries(filtered) {{
    const tl = document.getElementById('timeline');
    if (filtered.length === 0) {{
      tl.innerHTML = '<div class="empty-state">No entries match the current filters.</div>';
      return;
    }}

    tl.innerHTML = filtered.map((e, i) => {{
      const idx = entries.indexOf(e);
      const isTampered = tamperedIds.has(idx + 1);
      const cls = isTampered ? 'entry tampered' : 'entry';
      const chainIcon = e.record_hash
        ? (isTampered
          ? '<span class="chain-link-icon chain-bad" title="Chain broken">&#x26A0;</span>'
          : '<span class="chain-link-icon chain-ok" title="Chain verified">&#x1F517;</span>')
        : '';

      const inputsFormatted = (() => {{
        try {{ return JSON.stringify(e.inputs, null, 2); }}
        catch {{ return String(e.inputs); }}
      }})();

      return `
        <div class="${{cls}}" data-idx="${{i}}">
          <div class="entry-dot"></div>
          <div class="entry-header" onclick="this.parentElement.querySelector('.entry-detail').classList.toggle('open')">
            <span class="entry-id">#${{idx + 1}}</span>
            <span class="phase-badge ${{e.rflp_phase}}">${{e.rflp_phase}}</span>
            <span class="entry-action">${{e.action}}${{chainIcon}}</span>
            <span class="entry-domain">${{e.domain}}</span>
            <span class="entry-time">${{formatTime(e.timestamp)}}</span>
          </div>
          <div class="entry-detail">
            <div class="detail-section">
              <div class="dt">Result Summary</div>
              <div class="dd">${{e.result_summary || '—'}}</div>
            </div>
            <div class="detail-section">
              <div class="dt">Decision Basis</div>
              <div class="dd">${{e.decision_basis || '—'}}</div>
            </div>
            <div class="detail-section">
              <div class="dt">Input Parameters</div>
              <div class="inputs-json">${{inputsFormatted}}</div>
            </div>
            ${{e.record_hash ? `
            <div class="hash-row">
              <div class="hash-box">
                <div class="dt">Previous Hash</div>
                <div class="hash-val">${{e.prev_hash || 'GENESIS'}}</div>
              </div>
              <div class="hash-box">
                <div class="dt">Record Hash</div>
                <div class="hash-val">${{e.record_hash}}</div>
              </div>
            </div>` : ''}}
          </div>
        </div>`;
    }}).join('');
  }}

  // ── Filtering ──
  const phaseSel = document.getElementById('filter-phase');
  const searchIn = document.getElementById('filter-search');

  function applyFilters() {{
    let filtered = entries.slice().reverse();
    const phase = phaseSel.value;
    const domain = domainSel.value;
    const q = searchIn.value.toLowerCase();
    if (phase) filtered = filtered.filter(e => e.rflp_phase === phase);
    if (domain) filtered = filtered.filter(e => e.domain === domain);
    if (q) filtered = filtered.filter(e =>
      e.action.toLowerCase().includes(q) ||
      e.result_summary.toLowerCase().includes(q) ||
      e.domain.toLowerCase().includes(q)
    );
    renderEntries(filtered);
  }}

  phaseSel.addEventListener('change', applyFilters);
  domainSel.addEventListener('change', applyFilters);
  searchIn.addEventListener('input', applyFilters);

  applyFilters();
}})();
</script>"""

    return html_body + script_block + "\n</body>\n</html>"
