# SysPilot v4.2 — Closed-Loop Neuro-Symbolic MBSE & Verification Plugin

**SysPilot v4.2** is a Model-Based Systems Engineering (MBSE) Model Context Protocol (**MCP**) server and OpenAPI 3.1 service that eliminates Large Language Model (LLM) mathematical, dimensional, trade-off, and safety-verification hallucinations across safety-critical engineering design.

Instead of letting an LLM estimate equations, fabricate trade-off rankings, or emit unverified SysML text, SysPilot couples conversational AI hosts (**Claude Desktop**, **Cursor**, **ChatGPT Actions**, and university OpenAI-compatible gateways) to a **deterministic Python neuro-symbolic verification kernel** implementing the **INCOSE / Fraunhofer CONSENS Systems Engineering V-Model**.

---

## Key Capabilities

1. **Zero-Hallucination Dimensional & Symbolic Physics Firewall (`Pint` + `SymPy` + `SciPy`):**
   - Enforces Buckingham-$\Pi$ dimensional homogeneity across every equation before numerical evaluation (catching unit-mismatch disasters like $\text{kW} + \text{MJ}$ before solving).
   - **3-Tier Epistemic & Physical Conservation Guardrails:** Distinguishes certified constitutive prefactors (`Tier-1/2`) from open-world user formulas (`Tier-3`) while enforcing 1st/2nd/3rd-Law thermodynamic ($\eta \in [0, 1]$, $T \ge 0\text{ K}$) and relativistic ($|v| \le c$) invariants.
   - **Zero `eval()` AST Sandbox:** 100% of dynamic mathematical, compatibility, and SysML constraint expressions execute inside a pure `ast.NodeVisitor` whitelist ([`app/core/safe_expr.py`](app/core/safe_expr.py)).

2. **Enterprise PLM Compatibility, Live CSV/JSON BOM Ingestion & Modular `N`-Parallel Scaling:**
   - Evaluates **8 certified multi-physics domain packs** (Solar PV, Grid BESS, EV/Robotics Drivetrain, Structural Mechanics, Thermal-Fluid Hydraulics, Orbital Spacecraft, Heavy-Lift eVTOL UAV, and Industrial Green $\text{H}_2$ Electrolysis) plus **26 forward-and-inverse canonical physics laws**.
   - Ingests live **CSV / TSV / JSON vendor datasheets** pasted directly into Claude or ChatGPT and automatically synthesizes **`N_parallel` modular multi-unit arrays** when plant capacity exceeds single-unit ratings ([`app/core/plm_bom_engine.py`](app/core/plm_bom_engine.py)).

3. **Rigorous Multi-Criteria Decision Analysis (MCDA) & Stakeholder Weight-Stability Governance:**
   - Computes exact **TOPSIS** ($L_2$ Euclidean distance to Ideal/Nadir), **WSM**, and **Pareto-dominance frontiers**.
   - Audits near-tie fragility via **1D bisection critical weight-flip solvers** ($10^{-4}$ precision), **2,000-trial Dirichlet/uniform weight perturbation**, and **Belton-Gear leave-one-out Rank-Reversal checks** ([`app/core/weight_stability_engine.py`](app/core/weight_stability_engine.py)).

4. **Closed-Loop Self-Healing Right-to-Left V-Model Feedback:**
   - Couples calibrated **AIAG-VDA Action Priority (AP) Stress-Margin FMECA** + cascading port-fault propagation with **3,000-trial vectorized Monte Carlo Reliability ($P_f$)** and Spearman rank-variance decomposition.
   - When the nominal Rank #1 hardware violates a Right-of-V safety margin, RPN, Action Priority, or tail failure probability ($P_f$) gate, SysPilot **automatically synthesizes a derived requirement (`REQ-DERIVED-*`), prunes unsafe candidates on the Left of the V, and re-converges** ([`app/core/vmodel_orchestrator.py`](app/core/vmodel_orchestrator.py)).

5. **4-Layer Formal SysML v2 Verifier & Industrial MBSE Digital-Thread Interoperability:**
   - Verifies 5-package **OMG SysML v2** models across 4 formal layers: (i) `requirement def` $\leftrightarrow$ `satisfy` closure (`0` orphan requirements), (ii) `LogicalPkg` $\leftrightarrow$ `allocate` closure, (iii) `connect` port direction (`out` $\to$ `in`) & type conjugation, and (iv) AST-sandboxed `constraint { ... }` satisfaction ([`app/core/sysml_engine.py`](app/core/sysml_engine.py)).
   - Automatically exports **industrial MBSE Digital-Thread artifacts** to `exports/`:
     - `exports/<domain>_architecture.sysml` — **OMG SysML v2** textual architecture model
     - `exports/<domain>_requirements.reqif` — **OMG ReqIF 1.2 XML** specification for IBM DOORS, Cameo, Capella, and Polarion
     - `exports/<domain>_rflp_verification_matrix.csv` — **ISO/IEC/IEEE 29148** RFLP traceability matrix
     - `exports/<domain>_vmodel_cockpit.html` — **Zero-CDN Interactive HTML + Pure Vector SVG Visual Cockpit** (Pareto Scatter, Weight-Stability Bars, AIAG-VDA $10 \times 10$ Risk Heatmap, 3,000-Trial Monte Carlo Histogram, and **INCOSE $N^2$ DSM** with CONSENS `[E]/[M]/[I]/[S]` port classification) that renders natively inside Claude Desktop's CSP-restricted Artifact Pane.

6. **Glass-Box 11-Step Jupyter Calculation Trace & Live Vector Schematics (`generate_calculation_trace`):**
   - Generates a pre-executed **`.ipynb` Jupyter notebook** and standalone **`.html` preview** (`exports/<domain>_calculation_trace.ipynb`) independently re-verifying every step from Pint dimensional physics to TOPSIS/WSM, 1D bisection flip weights, FMECA, 3,000-trial Monte Carlo, and SysML v2 ([`app/core/trace_notebook.py`](app/core/trace_notebook.py)).
   - Embeds **live-annotated vector `<svg>` schematics** (IEC 62548 PV electrical wiring, Mars PCDU & orbital umbra, modular 45 MW H₂ plant P&ID, Eurocode 3 shear/moment/deflection diagrams) and acts as an editable *What-If* sandbox.

7. **Tamper-Evident SHA-256 RFLP Audit Log Viewer (`generate_audit_log_viewer`):**
   - Cryptographically hash-chains every logged engineering decision in SQLite (`app/data/syspilot_logs.db`) tagged by **RFLP phase** (`Requirements`, `Functional`, `Logical`, `Physical`).
   - Exports an interactive timeline viewer (`exports/audit_log_viewer.html`) with automatic chain-integrity verification, domain/phase filters, and a Zero-JS preview card for Claude Desktop ([`app/core/audit_viewer.py`](app/core/audit_viewer.py)).

---

## System Architecture

```mermaid
flowchart TD
    Host["Claude Desktop (MCP stdio — 10 Read-Only Tools) / ChatGPT Actions / REST API"] --> Orch["Closed-Loop V-Model Orchestrator & PLM Engine"]
    Orch --> AST["Pure AST Mathematical Sandbox (0 Python eval() Calls)"]
    AST --> Phys["Pint Dimensional Firewall + SymPy Symbolic Solver + 3-Tier Conservation Guardrails"]
    Phys --> Compat["PLM Compatibility Filtering + Live CSV/JSON BOM + N-Parallel Array Synthesis"]
    Compat --> MCDA["TOPSIS & Pareto Frontier + 1D Flip Bisection + Belton-Gear Rank-Reversal Audit"]
    MCDA --> VV["AIAG-VDA Stress-Margin FMECA + Port Fault Cascades + 3,000-Trial Monte Carlo UQ"]
    VV --> Gate{"Right-of-V Safety & Reliability Gates Passed?"}
    Gate -- "NO: Synthesize REQ-DERIVED-* & Prune" --> Compat
    Gate -- "YES: V&V Converged" --> SysML["4-Layer Formal 5-Package OMG SysML v2 Verifier + INCOSE N² DSM"]
    SysML --> Thread["Digital-Thread Exports: .sysml + OMG .reqif XML + RFLP .csv + SVG Cockpit + Jupyter Trace (.ipynb) + SHA-256 Audit Viewer"]
```

For full architectural diagrams and design rationale, see [`docs/SIX_PILLARS_ARCHITECTURE.md`](docs/SIX_PILLARS_ARCHITECTURE.md).

---

## Certified Multi-Physics Engineering Domains

| Domain ID | Engineering Domain | Governing Standard / Physics Basis |
| :--- | :--- | :--- |
| `solar_pv` | Utility & Commercial Photovoltaic String & Inverter Sizing | IEC 62548 / IEC 62109 |
| `battery_ess` | Grid & Microgrid Lithium-Ion Battery Energy Storage (BESS) | IEEE 1547 / UL 9540A |
| `ev_robotics_drive` | Electric Vehicle & Autonomous Mobile Robot Traction Drivetrain | ISO 8715 Longitudinal Dynamics |
| `structural_mech` | Structural Steel Beam Bending, Shear & Serviceability Deflection | Eurocode 3 (EN 1993-1-1) |
| `thermal_fluid` | Industrial Hydraulic Pumping, Darcy-Weisbach Head & NPSH Cavitation | ISO 9906 / Hydraulic Institute |
| `aerospace_orbital` | Interplanetary Spacecraft Propulsion, Kepler Orbit & Solar Flux | NASA SP-8072 / ECSS-E-ST-20C |
| `uav_aerospace_drone` | Heavy-Lift Multi-Rotor & eVTOL Rotorcraft Momentum & Endurance | EASA SC-VTOL / Rankine-Froude |
| `green_h2_electrolyzer` | Industrial PEM / Alkaline / SOEC Green Hydrogen Plant | ISO 22734 / Faraday Electrolysis |

---

## Installation & Quickstart

### 1. Install Dependencies

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Connect to Claude Desktop (MCP `stdio` Plugin)

Add `syspilot` to your Claude Desktop configuration (`%APPDATA%\Claude\claude_desktop_config.json` on Windows or `~/Library/Application Support/Claude/claude_desktop_config.json` on macOS):

```json
{
  "mcpServers": {
    "syspilot": {
      "command": "python",
      "args": ["/absolute/path/to/Syspilot_Plugin_Changes/mcp_server.py"]
    }
  }
}
```

Restart Claude Desktop. All **10 read-only MCP tools** (8 single-call V-Model/Physics/SysML engines + `generate_calculation_trace` + `generate_audit_log_viewer`), **2 guided MBSE workflow prompts**, and **3 engineering resources** load automatically.

### 3. Run FastAPI Server / ChatGPT OpenAPI 3.1 Schema / Streamlit Workbench

```bash
# Start REST API & ChatGPT Custom GPT Actions OpenAPI server (http://127.0.0.1:8000/docs):
uvicorn app.main:app --reload --port 8000

# Optional local engineering workbench:
python -m streamlit run dashboard.py
```

---

## Verification & Reproducible 12-Trap Adversarial Benchmark

Run the complete automated verification suite and regenerate the empirical hallucination benchmark report ([`docs/BENCHMARK_REPORT.md`](docs/BENCHMARK_REPORT.md)):

```bash
# 1. Legacy v2.0 Solar PV regression suite:
python test_plugin.py

# 2. Full v4.0 Defense Suite (8 domains, AST 0-eval scan, strict SysML v2, CSV PLM scaling, ReqIF/N² DSM, 12-trap benchmark):
pytest test_universal_syspilot.py -v

# 3. Regenerate the 12-Trap Adversarial Verification Report (docs/BENCHMARK_REPORT.md):
python -m app.core.benchmark_engine
```

---

## Repository Structure

```text
├── app/
│   ├── agent/
│   │   ├── llm_router.py              # OpenAI-compatible neuro-symbolic agent router
│   │   └── tools.py                   # Tool registry & dispatcher
│   ├── core/
│   │   ├── safe_expr.py               # Pure AST mathematical/boolean sandbox (0 eval() calls)
│   │   ├── universal_solver.py        # Pint dimensional firewall + SymPy/SciPy + 3-Tier guardrails
│   │   ├── first_principles.py        # 26 canonical forward/inverse physics & engineering laws
│   │   ├── causal_reasoner.py         # Symbolic partial derivatives, elasticities & proof certificates
│   │   ├── domain_engine.py           # Certified YAML domain pack evaluator
│   │   ├── plm_bom_engine.py          # Live CSV/JSON PLM BOM ingestion & N-parallel array scaling
│   │   ├── universal_mcda.py          # TOPSIS, WSM, Pareto frontier & multi-subsystem synthesis
│   │   ├── weight_stability_engine.py # 1D flip bisection & Belton-Gear rank-reversal governance
│   │   ├── universal_fmeca.py         # Calibrated AIAG-VDA stress-margin FMECA & port cascades
│   │   ├── uncertainty_engine.py      # Vectorized Monte Carlo UQ & Spearman sensitivity
│   │   ├── vmodel_orchestrator.py     # Closed-loop self-healing MBSE V-Model orchestrator
│   │   ├── sysml_engine.py            # 4-layer formal OMG SysML v2 metamodel & port verifier
│   │   ├── mbse_interoperability.py   # OMG ReqIF 1.2 XML, .sysml, RFLP .csv & INCOSE N² DSM
│   │   ├── visual_cockpit.py          # Zero-CDN HTML + pure vector SVG Visual MBSE Cockpit
│   │   ├── trace_notebook.py          # Pre-executed 11-step Glass-Box Jupyter Trace & SVG schematics
│   │   ├── audit_viewer.py            # Interactive SHA-256 RFLP Audit Log Timeline Viewer
│   │   ├── benchmark_engine.py        # 12-trap adversarial multi-domain benchmark suite
│   │   └── decision_log.py            # Tamper-evident SHA-256 cryptographic audit chain
│   ├── domains/packs/                 # 8 certified multi-physics YAML MBSE domain packs
│   ├── schemas/                       # Strict Pydantic v2 input/output schemas
│   └── main.py                        # FastAPI v4.2 + ChatGPT OpenAPI 3.1 exporter
├── benchmarks/                        # A/B benchmark guide, CSV datasheets & presentations
├── docs/
│   ├── SIX_PILLARS_ARCHITECTURE.md    # End-to-end 6-pillar technical architecture & Mermaid diagrams
│   └── BENCHMARK_REPORT.md            # Live-generated 12/12 adversarial verification report
├── exports/                           # Auto-exported cockpits, .ipynb traces, audit viewer, .sysml, .reqif & .csv
├── mcp_server.py                      # Official MCP stdio server (10 read-only tools, 2 prompts, 3 resources)
├── dashboard.py                       # Interactive Streamlit engineering workbench
├── test_plugin.py                     # Legacy v2.0 regression suite
└── test_universal_syspilot.py         # Comprehensive v4.0 defense & security test suite
```
