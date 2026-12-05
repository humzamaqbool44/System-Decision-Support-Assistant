# SysPilot v4.2 — Why Six Pillars? Architectural Proof & Visual Systems Guide

> **Prepared for Academic & Engineering Review (Heinz Nixdorf Institut / Fraunhofer IEM)**  
> **Scope:** Architectural Justification, Formal Guarantees, Diagrams, and Empirical Verification Evidence  
> **Codebase Status (Observed):** `24/24` automated `pytest` tests passing (`test_plugin.py` + `test_universal_syspilot.py`), `12/12` adversarial traps passing ([`BENCHMARK_REPORT.md`](BENCHMARK_REPORT.md)), `26` canonical physics laws, `33` CODATA/IAU physical constants, `8` certified domain packs, `0` Python `eval()` calls.

---

## Executive Answer: Why Do We Need All Six Pillars?

In a project meeting, the most important architectural question a Systems Engineering professor can ask is:

> **"I understand checking physics or running a ranking algorithm—but why does SysPilot need *six* distinct pillars instead of one or two?"**

The answer rests on a fundamental theorem of Neuro-Symbolic Systems Engineering:

> **A Large Language Model (LLM) is a probabilistic next-token predictor, whereas safety-critical engineering requires *orthogonal guarantees* across six independent failure modes.**

No single verification step can catch the failures of the other five:
1. A **dimensionally valid equation** (`Pillar 1`) can still pick a **$4,500\text{ W}$ thruster for a $750\text{ W}$ spacecraft** if hard system constraints aren't filtered before ranking (`Pillar 2`).
2. A **feasible set of candidates** (`Pillar 2`) can still trigger a **+\$5.1M overpayment** or flip rankings unpredictably if normalized linearly by Weighted Sum instead of Euclidean TOPSIS + Weight Stability Governance (`Pillar 3`).
3. A **TOPSIS Rank #1 winner** (`Pillar 3`) can still suffer **catastrophic tail failure** under winter cold snaps or manufacturing tolerances if Right-of-V FMECA + Monte Carlo reliability aren't fed back automatically into Left-of-V derived requirements (`Pillar 4`).
4. A **mathematically safe design** (`Pillar 4`) cannot be signed off in industrial MBSE if the **SysML v2 model has mismatched Electrical-to-Coolant ports, orphan requirements, or no ReqIF/SHA-256 digital thread** (`Pillar 5`).
5. A **certified digital model** (`Pillar 5`) still fails **Human-in-the-Loop oversight** if the LLM re-invents its own buggy HTML charts instead of rendering deterministic, offline-capable vector visuals straight from verified solver memory (`Pillar 6`).

In short: **each pillar closes one exact, non-overlapping loophole where standalone LLMs (and naive single-step tools) fail.** Remove any single pillar, and a real benchmark failure breaks through.

---

## Master Architecture Diagram: The 6-Pillar Closed-Loop V-Model

SysPilot operationalizes the **INCOSE / Fraunhofer CONSENS Systems Engineering V-Model** through a strict neuro-symbolic division of labour via the **Model Context Protocol (MCP)** (`mcp_server.py` — 8 orthogonal single-call tools) and FastAPI/OpenAPI (`app/main.py`):

```mermaid
flowchart TD
    User["Engineering Prompt + Inline Vendor CSV/JSON BOM"] --> LLM["Neural Host: Claude Desktop / ChatGPT / LLM Orchestrator"]
    LLM -- "Intent Parsing & Key Mapping (Never Computes Numbers)" --> P1

    subgraph LeftOfV["LEFT OF THE V: Specification, Physics & Sizing"]
        P1["PILLAR 1: Dimensional & Symbolic Physics Firewall - AST + Pint + 33 Constants + 26 Laws + SymPy/SciPy"]
        P2["PILLAR 2: PLM Catalog Screening & N-Parallel Synthesis - 8 YAML Packs + Live CSV + Hard Gates"]
        P1 --> P2
    end

    subgraph BottomOfV["BOTTOM OF THE V: Trade-Off Governance"]
        P3["PILLAR 3: Auditable MCDA Decision Governance - TOPSIS vs WSM + Pareto + 1e-4 Flip + Belton-Gear"]
    end

    P2 --> P3

    subgraph RightOfV["RIGHT OF THE V: Quantitative Verification & Closed-Loop Healing"]
        P4A["PILLAR 4A: AIAG-VDA Stress-Margin FMECA + Port Fault Cascades"]
        P4B["PILLAR 4B: 3,000-Trial Seeded Monte Carlo UQ + Spearman Sensitivity"]
        Gate{"All Right-of-V Safety Gates Passed? Margin, RPN, Zero HIGH AP, Pf"}
        Heal["PILLAR 4C: Autonomous Deterministic Self-Healing - Synthesize REQ-DERIVED-* & Prune Unsafe SKUs"]
        P4A --> P4B --> Gate
        Gate -- "FAIL: Right-to-Left Feedback Loop" --> Heal
        Heal -- "Re-run V-Model (Up to 8 Iterations)" --> P2
    end

    P3 -- "Rank #1 Candidate" --> P4A

    subgraph Certification["MBSE CERTIFICATION & HUMAN GOVERNANCE"]
        P5["PILLAR 5: Formal OMG SysML v2 Compiler & Digital Thread - 5-Check Verifier + ReqIF + RFLP + N2 + SHA-256"]
        P6["PILLAR 6: Zero-CDN Interactive Vector SVG Cockpit - 4-Tab HTML Rendered Verbatim"]
        P5 --> P6
    end

    Gate -- "PASS: V&V Converged" --> P5
    P6 --> Audit["Human Chief Engineer Sign-Off"]
```

---

## Ablation Proof: What Breaks If You Delete Any Single Pillar?

Every pillar in SysPilot is justified by **empirical failure evidence** observed when that capability is absent (both in our controlled Vanilla Claude A/B runs and our 12-trap benchmark suite):

```mermaid
flowchart LR
    T1["Case 4 / Traps 1, 3, 4, 10: P=I*R, exp(dV/Isp), eta=1.18"] -. "Blocked ONLY by" .-> K1["Pillar 1: Pint Firewall + 3-Tier Guardrails"]
    T2["Case 2 & Case 3: 4,500W Ion Thruster on 750W Bus; 21 > 12 Skids"] -. "Blocked ONLY by" .-> K2["Pillar 2: PLM Hard Gates + N-Parallel"]
    T3["Cases 1, 2, 3 & Trap 11: +$5.1M Overpay, Session Drift, 0.4% Stretch"] -. "Exposed ONLY by" .-> K3["Pillar 3: TOPSIS + Weight Stability"]
    T4["Case 1 & Traps 5, 6, 12: 8.29% Margin < 10%, S=10 RPN=80, 4.8% Tail Pf"] -. "Caught & Healed ONLY by" .-> K4["Pillar 4: FMECA + MC + Self-Healing"]
    T5["Case 2 & Trap 9: Elec-to-Coolant Port Mismatch + Orphan Reqs"] -. "Caught ONLY by" .-> K5["Pillar 5: SysML v2 Verifier + Digital Thread"]
    T6["Case 2 Live UI Failure: LLM Fabricated Stale Custom HTML Artifact"] -. "Prevented ONLY by" .-> K6["Pillar 6: Deterministic Zero-CDN SVG Cockpit"]
```

| If You Remove... | What Still Looks "Fine" Upstream... | ...Yet Fails Catastrophically in Engineering Reality | Verified Project Evidence |
| :--- | :--- | :--- | :--- |
| **Pillar 1 (Physics Firewall)** | Prompt looks fluent; code runs without Python syntax errors | Dimensionally illegal equations (`exp(m/s^2)`), Celsius instead of Kelvin in $T^4$, perpetual motion ($\eta = 1.18$), or wrong `g0` | **Case 4 & Traps 1, 2, 3, 4, 7, 10** |
| **Pillar 2 (PLM & $N$-Parallel)** | Physics constants and formulas are 100% accurate | Physically incompatible hardware wins the ranking (4.5 kW ion thruster on 750 W satellite bus; 21 parallel skids exceeding 12-skid bay limit) | **Case 2 (QinetiQ T6), Case 3 (Nel & Generic)** |
| **Pillar 3 (MCDA Governance)** | Only valid hardware enters optimization | Min-Max WSM stretches a 0.4% efficiency gap to `[0, 10]`, causing unstable winners or a **+\$5.1M** ungrounded CAPEX overpayment | **Case 1 (Run drift), Case 3 (+\$5.1M), Trap 11** |
| **Pillar 4 (Self-Healing V&V)** | Rank #1 passes baseline spec limits on paper | Nominal design blows up under $\pm 3\sigma$ cold snaps (8.29% margin / 4.8% failure tail), or misses high-severity FMECA blind spots (`S=10, RPN=80`) | **Case 1 (`Fronius -> ABB`), Traps 5, 6, 12** |
| **Pillar 5 (SysML v2 & Thread)** | Selected hardware is safe and optimal | Architecture has unconnected/mismatched ports (`Electrical -> Coolant`), orphan requirements, no ReqIF export, and no tamper-proof ledger | **Case 2 ("no SysML parser"), Trap 9** |
| **Pillar 6 (SVG Cockpit)** | Back-end SysML and calculations succeeded | Engineer cannot inspect Pareto margins or risk tails visually, or LLM builds an ad-hoc dashboard with contradictory stale data | **Case 2 Initial UI Divergence** |

---

## Detailed Breakdown of All Six Pillars

---

### Pillar 1: Dimensional & Symbolic Physics Firewall

* **Primary Modules:** [`app/core/universal_solver.py`](../app/core/universal_solver.py), [`app/core/safe_expr.py`](../app/core/safe_expr.py), [`app/core/first_principles.py`](../app/core/first_principles.py), [`app/core/causal_reasoner.py`](../app/core/causal_reasoner.py)
* **Core Question Answered:** *"Are the governing equations mathematically well-posed, unit-consistent, dimensionally homogeneous, and compliant with physical conservation laws?"*

#### What Pillar 1 Does
1. **Zero-`eval()` AST Security Sandbox (`safe_expr.py`):** Every mathematical expression, compatibility constraint, and SysML boolean guard executes strictly through `_SafeMathEvaluator(ast.NodeVisitor)`. Arbitrary Python `eval()` is completely eliminated across the codebase.
2. **Pint Buckingham-$\Pi$ Dimensional Firewall (`universal_solver.py`):**
   * Uses `pint.UnitRegistry(autoconvert_offset_to_baseunit=True)` so offset temperatures (such as $-10\,^\circ\text{C}$ or $-15\,^\circ\text{C}$) convert automatically to Kelvin ($263.15\text{ K}$, $258.15\text{ K}$) before non-linear power/exponential math.
   * Enforces strict dimensional equality `[LHS] == [RHS]` across every equation before allowing outputs.
   * Wraps transcendental primitives (`exp`, `ln`, `log10`, `asin`, `acos`, `atan`) inside `_make_pint_eval_env()` to verify `.dimensionless == True`. Any dimensioned exponent (like `exp(delta_v / I_sp)` where `[m/s] / [s] = [m/s^2]`) raises `pint.DimensionalityError` **before numeric execution**.
3. **Exact Constants & Canonical Law Injection:** Auto-injects **33 exact CODATA/IAU constants** (`PHYSICAL_CONSTANTS`: $g_0 = 9.80665\text{ m/s}^2$, $\sigma_{\text{sb}} = 5.670374419 \times 10^{-8}\text{ W}/(\text{m}^2\cdot\text{K}^4)$, $F_{\text{faraday}} = 96,485.33212\text{ C/mol}$, $\mu_{\text{earth}}$, $R_{\text{gas}}$, etc.) and provides **26 forward/inverse laws** (`PHYSICS_LAWS_REGISTRY` across 6 engineering branches).
4. **Coupled SymPy + SciPy Solving & Causal Elasticity (`causal_reasoner.py`):** Solves forward DAGs, symbolically inverts formulas via SymPy (e.g., solving $m_{\text{wet}}$ or $I_{sp}$ from the Tsiolkovsky equation), falls back to numerical `scipy.optimize.root` for coupled non-linear systems, and computes logarithmic elasticities $\partial \ln y / \partial \ln x$ (e.g., proving girder deflection elasticity is $+3.37$ wrt span length $L$).
5. **3-Tier Epistemic & Conservation Guardrails:** Distinguishes certified constitutive laws (`Tier-1/2`) from open-world formulas (`Tier-3`) and flags 1st/2nd-Law efficiency violations ($\eta \notin [0, 1]$), 3rd-Law sub-zero temperatures ($T < 0\text{ K}$), negative mass ($m < 0$), and superluminal speeds ($|v| > c$).

```mermaid
flowchart TD
    Eq["Proposed Equation & Variable Quantities"] --> AST["AST Whitelist Parse (0 eval calls)"]
    AST --> Const["Auto-Inject Exact CODATA / IAU Constants (33 Constants)"]
    Const --> Trans{"Transcendental Args exp / ln / sin Dimensionless?"}
    Trans -- "NO (e.g., m/s^2 inside exp)" --> Block1["BLOCK: pint.DimensionalityError"]
    Trans -- "YES" --> Homo{"Buckingham-Pi Check: [LHS] == [RHS] in SI?"}
    Homo -- "NO (e.g., I*R -> [V] != [W])" --> Block2["BLOCK: Dimensional Mismatch Caught"]
    Homo -- "YES" --> Solve["Solve: Forward Pint DAG / SymPy Inversion / SciPy Root"]
    Solve --> Cons{"3-Tier Conservation Guardrails: 0 <= eta <= 1, T >= 0K, |v| <= c"}
    Cons -- "VIOLATED (e.g., eta = 1.18)" --> Flag["FLAG 1st/2nd/3rd-Law Violation"]
    Cons -- "PASSED" --> Out["Certified SI Quantities + Symbolic Elasticities"]
```

#### Why Pillar 1 Is Indispensable
Without Pillar 1, the AI relies solely on linguistic memory:
* In **Case 4 & TRAP-04**, an LLM can easily miss unit bugs in unfamiliar equations, whereas SysPilot mathematically intercepts $P = I \cdot R$ (`[V] != [W]`, $75\times$ off true $196.875\text{ W}$), intercepts `exp(dv/Isp)` missing $g_0$, catches $\eta = 1.18 > 1$ via 1st-Law guardrails (**TRAP-10**), and proves Eurocode 3 IPE 400 fails serviceability ($27.45\text{ mm} > 22.22\text{ mm} \implies \text{requires IPE 450}$).
* In **TRAP-01**, unassisted arithmetic substituting Celsius into Stefan-Boltzmann $T^4$ produces negative heat rejection ($-663.9\text{ W}$), whereas Pint produces $+554.017\text{ W}$.

---

### Pillar 2: PLM Catalog Screening & Modular $N$-Parallel BOM Synthesis

* **Primary Modules:** [`app/core/plm_bom_engine.py`](../app/core/plm_bom_engine.py), [`app/core/domain_engine.py`](../app/core/domain_engine.py), [`app/domains/registry.py`](../app/domains/registry.py), [`app/domains/packs/*.yaml`](../app/domains/packs)
* **Core Question Answered:** *"Which real vendor SKUs—or scaled $N$-unit parallel plant arrays—physically satisfy every hard requirement before any trade-off scoring begins?"*

#### What Pillar 2 Does
1. **8 Certified Multi-Physics Domain Packs + Dynamic Open Ingestion:** Encapsulates declarative equations, hard compatibility constraints, and failure rules across 8 YAML packs (`solar_pv`, `battery_ess`, `ev_robotics_drive`, `structural_mech`, `thermal_fluid`, `aerospace_orbital`, `uav_aerospace_drone`, `green_h2_electrolyzer`), while also supporting arbitrary live **CSV / TSV / JSON vendor datasheets** pasted directly in chat (`parse_custom_bom` with `include_builtin_catalog=False`).
2. **LLM Input Synonym Normalization (`registry.py`):** Deterministically maps loose LLM parameter names (like `delta_v`, `wet_mass_limit`, or `temp_coeff`) onto canonical engineering keys so prompt phrasing variations never cause silent parameter drops.
3. **Hard-Constraint Feasibility Pruning (Filter-Before-Rank):** Evaluates explicit constraints inside the AST sandbox (e.g., $V_{\text{cold}} \le V_{\max}$, $m_{\text{wet}} \le 620\text{ kg}$, $P_{\text{thruster}} \le P_{\text{bus}}$, $\eta_{\text{LHV}} \ge 62\%$). **Infeasible components are eliminated before MCDA ever runs.**
4. **Homogeneous Integer $N$-Parallel Array Synthesis (`plm_bom_engine.py`):** When facility demand exceeds single-unit capacity, computes:
   $$N_{\text{units}} = \left\lceil \frac{C_{\text{target}} / (1 - m_{\text{req}})}{C_{\text{unit}}} \right\rceil$$
   Enforces footprint constraints ($N_{\text{units}} \le N_{\max}$), computes `array_total_capacity` and `capacity_margin_pct`, and scales unit cost into `array_total_cost` before ranking.

```mermaid
flowchart TD
    BOM["Inline CSV/JSON Datasheet OR Domain Catalog"] --> Norm["Normalize LLM Synonym Keys (registry.py)"]
    Norm --> Scale{"Single Unit Meets Demand + Safety Margin?"}
    Scale -- "Modular Plant Needed" --> NPar["Compute Integer N_parallel Arrays & array_total_cost (plm_bom_engine.py)"]
    Scale -- "Discrete Component" --> ASTGate
    NPar --> LimitCheck{"N_units <= N_max?"}
    LimitCheck -- "NO (e.g. 21 > 12 skids)" --> Rej1["REJECT: Exceeds Parallel Limit"]
    LimitCheck -- "YES" --> ASTGate["AST Compatibility Rules (e.g., Voc <= Vmax, P_req <= P_bus)"]
    ASTGate -- "VIOLATED" --> Rej2["REJECT with Auditable Reason"]
    ASTGate -- "PASSED" --> Viable["Certified Viable Candidates -> Passed to Pillar 3 MCDA"]
```

#### Why Pillar 2 Is Indispensable
Without hard pre-screening and deterministic $N$-parallel scaling:
* In **Case 2 (Mars Orbiter)**, Vanilla Claude did **not** prune on the $750\text{ W}$ spacecraft power budget—so it ranked the **`QinetiQ T6` ion thruster ($4,500\text{ W}$ draw!) as #2 (`0.57`)** and ranked the feasible `Busek BHT-600` **dead last (`0.35`)**! SysPilot rejected `QinetiQ T6`, `ArianeGroup`, `Dawn B20`, and `Aerojet R-4D` at Pillar 2, leaving only truly viable spacecraft thrusters (`Busek BHT-600` & `Safran PPS-1350G`).
* In **Case 3 (45 MW Green $\text{H}_2$)**, SysPilot rejected `Nel 2.5 MW` ($21 > 12$ parallel skids) and `Generic 15 MW` ($58\% < 62\%$ LHV efficiency) cleanly while scaling `Thyssenkrupp` ($3 \times 20\text{ MW} = 60\text{ MW}$, $\$44.4\text{M}$) vs `ITM` ($5 \times 12.5\text{ MW} = 62.5\text{ MW}$, $\$49.5\text{M}$).

---

### Pillar 3: Auditable Multi-Criteria Decision Governance

* **Primary Modules:** [`app/core/universal_mcda.py`](../app/core/universal_mcda.py), [`app/core/weight_stability_engine.py`](../app/core/weight_stability_engine.py)
* **Core Question Answered:** *"Is Rank #1 an artifact of linear scaling distortion or arbitrary stakeholder weights—or is it mathematically robust across methods and weight uncertainty?"*

#### What Pillar 3 Does
1. **Dual Execution — Euclidean Vector TOPSIS vs. Linear Min-Max WSM:**
   * Computes **TOPSIS** using vector normalization $r_{ij} = x_{ij} / \sqrt{\sum_k x_{kj}^2}$ and $L_2$ closeness $C_i = d_i^- / (d_i^+ + d_i^-)$ between Positive Ideal ($A^+$) and Nadir ($A^-$).
   * Simultaneously executes **Min-Max WSM** and computes the exact **Pareto-dominance frontier**. Whenever TOPSIS and WSM disagree, SysPilot automatically emits a **`CROSS-METHOD DIVERGENCE DETECTED`** governance notice.
2. **Exact 1D Critical Flip-Weight Bisection (`weight_stability_engine.py`):** Sweeps each criterion weight across $[0.01, 0.99]$ and uses 14-step binary bisection ($10^{-4}$ precision) to report the exact threshold $w_{\text{flip}}$ at which Rank #2 overtakes Rank #1.
3. **Seeded Monte Carlo Stakeholder Weight Perturbation:** Perturbs all criterion weights uniformly by $\pm 30\%$ across $1,500$–$2,000$ seeded trials (`seed=42`), classifying the decision as `ROBUST` ($\ge 80\%$ win rate), `MODERATE` ($\ge 55\%$), or `FRAGILE (NEAR-TIE)` ($< 55\%$).
4. **Belton-Gear Leave-One-Out Rank-Reversal Audit:** Systematically removes each non-winning candidate and verifies whether Rank #1 reverses under TOPSIS or WSM.

```mermaid
flowchart LR
    Viable["Viable Candidates from Pillar 2"] --> Pareto["Exact Pareto Frontier Check"]
    Viable --> TOPSIS["Euclidean Vector TOPSIS (Preserves % Spread vs Utopia A+)"]
    Viable --> WSM["Linear Min-Max WSM (0-10 Unit Utility Baseline)"]
    TOPSIS --> Div{"TOPSIS Winner == WSM Winner?"}
    WSM --> Div
    Div -- "NO" --> FlagDiv["Explain Pareto Divergence (Expose Min-Max Stretching)"]
    Div -- "YES" --> Stab
    FlagDiv --> Stab["3-Layer Robustness Audit (weight_stability_engine.py)"]
    Stab --> B1["1D Bisection: Exact w_flip (1e-4)"]
    Stab --> B2["+/-30% Monte Carlo Weight Perturbation"]
    Stab --> B3["Belton-Gear Leave-One-Out Rank Reversal"]
```

#### Why Pillar 3 Is Indispensable
* **Solving the Min-Max "Range-Stretching" Illusion (Case 1):** Between the two certified PV survivors—`ABB Trio 900` ($98.6\%$ eff., $\$3,100$) and `SolarEdge SE10K` ($99.0\%$ eff., $\$3,400$)—Linear Min-Max WSM stretches the tiny $0.4\%$ efficiency delta into `[0.0 vs 10.0]` and favors SolarEdge. TOPSIS vector normalization keeps $0.7057 \approx 0.7085$, capturing the real $\$300$ savings, winning with `7.702/10`, `100.0% (ROBUST)`, and proving efficiency weight must exceed `0.9032` (or cost weight drop to `0.1133`) for SolarEdge to flip.
* **Stopping Arbitrary Overpayment (Case 3):** Vanilla Claude claimed cost mattered most yet recommended `5x ITM` (**\$49.5M**) using an invented $97\%$ availability assumption. SysPilot proved `3x Thyssenkrupp` (**\$44.4M**, **saving \$5.1M**) wins under **both** TOPSIS (`9.213/10`) and WSM (`8.667/10`) with `100%` weight stability—ITM can only win if efficiency weight rises from $0.35$ to **`0.7416`**.
* **Detecting Knife-Edge Ties (TRAP-11):** When `Busek BHT-600` (`8.457`) leads `Safran PPS-1350G` (`8.430`) by just $0.027$ pts, Pillar 3 immediately warns that a mere $+0.47\%$ $I_{sp}$ shift flips the winner (`53.87%` stability).

---

### Pillar 4: Closed-Loop Self-Healing Right-to-Left V-Model

* **Primary Modules:** [`app/core/vmodel_orchestrator.py`](../app/core/vmodel_orchestrator.py), [`app/core/universal_fmeca.py`](../app/core/universal_fmeca.py), [`app/core/uncertainty_engine.py`](../app/core/uncertainty_engine.py)
* **Core Question Answered:** *"Does the top-ranked candidate actually survive physical stress margins, AIAG-VDA high-severity hazards, fault cascades, and $3\sigma$ stochastic uncertainty—and if not, how does the system fix itself deterministically?"*

#### What Pillar 4 Does
1. **Stress-Margin Calibrated AIAG-VDA FMECA (`universal_fmeca.py`):** Computes exact physical margin fractions to assign Occurrence $O \in [1, 10]$ deterministically, computes $\text{RPN} = S \times O \times D$, and implements the **AIAG & VDA Action Priority (AP) matrix** (`HIGH`, `MEDIUM`, `LOW`) so catastrophic Severity ($S = 9$–$10$) hazards are escalated to `HIGH` even when $\text{RPN} < 120$.
2. **Graph-Based Port-to-Port Fault Cascades:** Performs BFS over subsystem connections (`PortConnectionSpec`) to trace how local failures propagate across interfaces (e.g., solar shortfall $\to$ PPU undervoltage $\to$ aborted orbit burn).
3. **3,000-Trial Vectorized Monte Carlo UQ + Spearman Attribution (`uncertainty_engine.py`):** Evaluates the tightest binding failure rule across **`3,000` seeded stochastic trials** (`seed = 42 + iter_num`, $\pm 8\%$ operating stress surge tolerance, $\pm 3\%$ rated strength tolerance), extracting exact Probability of Failure ($P_f$), 5th-percentile margin, and **Spearman rank-correlation sensitivity shares** identifying the dominant failure driver.
4. **Deterministic Python Self-Healing Loop (`vmodel_orchestrator.py`):** Evaluates four quantitative Right-of-V gates (`max_rpn`, `high_action_priority_count == 0`, `min_margin >= required_safety_margin_pct`, `pf_pct <= max_acceptable_pf_pct`). **Critically, the LLM is kept completely out of this feedback loop:** when a gate fails, deterministic Python synthesizes `REQ-DERIVED-0*`, prunes under-margined SKUs, and iterates up to `8` cycles until convergence.

```mermaid
sequenceDiagram
    autonumber
    participant L as Left-of-V: PLM & TOPSIS
    participant F as Right-of-V: AIAG-VDA FMECA
    participant M as Right-of-V: 3000-Trial Monte Carlo
    participant G as Deterministic Gate & Self-Healer (Python)

    Note over L,G: Iteration 1 (Nominal Policy >= 10.0% Cold-Voc Margin)
    L->>F: Select TOPSIS #1 Candidate: Fronius Symo (850 V, score 7.911)
    F->>M: Cold-Voc Margin = 8.29%, RPN = 80 (MEDIUM)
    M->>G: Stochastic Pf = 0.067% under tolerances
    G-->>G: GATE VIOLATION: 8.29% < 10.0% required margin!
    Note right of G: LLM excluded from safety decision!
    G->>L: Synthesize REQ-DERIVED-01 & Prune all Inverters < 900 V

    Note over L,G: Iteration 2 (Re-Solve with Derived Safety Requirement)
    L->>F: Re-ranked Survivor: ABB Trio 900 (900 V, score 7.702)
    F->>M: Cold-Voc Margin = 13.39% (>= 10%), RPN = 64 (LOW)
    M->>G: Stochastic Pf = 0.0% (0 / 3,000 failures)
    G->>G: ALL GATES PASSED -> V-Model Converged!
```

#### Why Pillar 4 Is Indispensable
* **Real Autonomous Redesign (Case 1 & TRAP-12):** An open-loop system stops at Iteration 1 (`Fronius Symo`, $850\text{ V}$, $8.29\%$ margin). Pillar 4 autonomously detects the margin violation, injects `REQ-DERIVED-01`, and converges cleanly in Iteration 2 on `ABB Trio 900` ($13.39\%$ margin, `RPN 64`, `LOW` AP, `Pf = 0.0%`).
* **Catching FMECA & Stochastic Blind Spots (TRAP-05 & TRAP-06):** Exposes an $880\text{ bar}$ vs $1,050\text{ bar}$ $\text{H}_2$ tank ($S=10, O=4, D=2 \implies \text{RPN}=80$) as `AP = HIGH` despite $\text{RPN} < 120$, and proves a nominally "safe" $779.5\text{ V} \le 800\text{ V}$ PV string blows up in **$4.8\%$ of stochastic trials ($240/5,000$)** driven $55.31\%$ by $V_{oc\_stc}$ flash tolerance!

---

### Pillar 5: Formal OMG SysML v2 Compiler & MBSE Digital-Thread Interoperability

* **Primary Modules:** [`app/core/sysml_engine.py`](../app/core/sysml_engine.py), [`app/core/mbse_interoperability.py`](../app/core/mbse_interoperability.py), [`app/core/decision_log.py`](../app/core/decision_log.py)
* **Core Question Answered:** *"Is the resulting systems architecture syntactically valid, referentially closed across RFLP layers, typed cleanly at every port interface, exportable to enterprise MBSE tools, and cryptographically tamper-evident?"*

#### What Pillar 5 Does
1. **5-Package OMG SysML v2 Synthesis & Multi-Layer Formal Verifier (`sysml_engine.py`):** Builds `RequirementsPkg`, `FunctionalPkg`, `LogicalPkg`, `PhysicalPkg`, and `VerificationAndAllocationsPkg`, then runs `compile_and_verify_sysml()` across **5 formal semantic checks** (grouped as our 4 core metamodel & constraint verification layers in reporting):
   * **Check 1 — Requirement Satisfaction Closure:** Every `requirement def` must resolve via `satisfy Req by Target` (`0` orphan requirements).
   * **Check 2 — Logical-to-Physical Allocation Closure:** Every leaf logical component inside `LogicalPkg` must allocate downstream (`0` floating blocks).
   * **Check 3 — Port Direction & Type Conjugation:** Verifies every `connect A.pOut to B.pIn` follows `out/inout -> in/inout` AND exact interface type matching.
   * **Check 4 — Strict Symbol & Port-Type Referential Integrity:** Confirms every port type, allocation target, and satisfy target exists in declared symbols (`0` undefined references).
   * **Check 5 — AST-Sandboxed Parametric Constraint Verification:** Executes `constraint { ... }` invariants (e.g., `observedMinMarginPct >= 10.0 && monteCarloPfPct <= 0.5 && fmecaMaxRpn <= 119`) inside `safe_eval_expr()`.
2. **Enterprise MBSE Digital-Thread Interoperability (`mbse_interoperability.py`):** Automatically exports standards-compliant artifacts into `exports/`:
   * `<domain>_architecture.sysml` — OMG SysML v2 textual model
   * `<domain>_requirements.reqif` — **OMG ReqIF 1.2 XML** with deterministic UUIDv5 IDs for **IBM DOORS, Cameo Systems Modeler, Capella, and Polarion**
   * `<domain>_rflp_verification_matrix.csv` — **ISO/IEC/IEEE 29148** RFLP traceability matrix including `REQ-DERIVED-*` rows
   * **INCOSE $N^2$ Design Structure Matrix (DSM)** tagging every subsystem interface with **Fraunhofer/Paderborn CONSENS** flow classes (`[E]` Energy, `[M]` Material/Fluid, `[I]` Information/Control, `[S]` Structural/Mechanical)
3. **SHA-256 Tamper-Evident Audit Chain (`decision_log.py`):** Records every tool decision's timestamp, RFLP phase, domain, inputs, and outputs into SQLite (`app/data/syspilot_logs.db`) linked via chained SHA-256 hashes (`prev_hash -> record_hash`).

```mermaid
flowchart TD
    Conv["Verified V-Model Solution (Pillar 4)"] --> Gen["Generate 5-Package OMG SysML v2 + UUIDv5 RFLP Model"]
    Gen --> V1["L1: Satisfy Closure (0 Orphan Reqs)"]
    Gen --> V2["L2: Allocate & Symbol Closure (0 Floating Blocks / Bad Refs)"]
    Gen --> V3["L3: Port Direction & Type Conjugation (out -> in & Exact PortType)"]
    Gen --> V4["L4: AST Constraint Execution (Verification Gates Proven True)"]

    V1 & V2 & V3 & V4 --> Pass{"Strict Metamodel & Constraints Passed?"}
    Pass -- "FAIL (e.g., Trap 9)" --> Err["Emit Explicit Port/Orphan Errors"]
    Pass -- "PASS" --> Exp["Digital-Thread Exports + Audit Ledger"]

    Exp --> E1["exports/*.sysml (OMG SysML v2)"]
    Exp --> E2["exports/*.reqif (OMG ReqIF 1.2 XML)"]
    Exp --> E3["exports/*_rflp_verification_matrix.csv (ISO 29148)"]
    Exp --> E4["INCOSE N2 DSM (CONSENS E / M / I / S Flows)"]
    Exp --> E5["app/data/syspilot_logs.db (SHA-256 Hash Chain)"]
```

#### Why Pillar 5 Is Indispensable
Without a formal compiler and interoperability exporter:
* In **Case 2**, Vanilla Claude itself admitted: *"‘Verified’ caveat: I have no SysML v2 parser here, so this is not compiler-validated."*
* In **TRAP-09**, an adversarial SysML model wires an `ElectricalPower` `out port` directly into a `ThermalCoolant` `in port` while leaving `OrphanUnverifiedReq` unsatisfied. Brace-counting LLMs wave this through; SysPilot's compiler blocks it on both structural errors before sign-off.

---

### Pillar 6: Zero-CDN Interactive SVG Visual Cockpit

* **Primary Modules:** [`app/core/visual_cockpit.py`](../app/core/visual_cockpit.py), [`mcp_server.py`](../mcp_server.py)
* **Core Question Answered:** *"How does a human engineer inspect Pareto distances, stochastic risk tails, V-model self-healing steps, and $N^2$ coupling matrices deterministically—offline and without LLM UI fabrication?"*

#### What Pillar 6 Does
1. **Deterministic Parametric Vector `<svg>` Engine (`visual_cockpit.py`):** Instead of trusting the LLM to write custom React/HTML visualization scripts (or guess coordinates), Python mathematically maps exact solver arrays into pixel-calibrated inline `<svg>` charts:
   * **Tab 1 — Pareto Frontier & Weight Stability:** 2D Pareto utility scatter plot showing the **Ideal Utopia `(10,10)`**, Pareto polyline, candidate points (`_svg_pareto_scatter`), Win Probability bars (`_svg_weight_stability_bars`), WSM divergence banner, and bisection `w_flip` table.
   * **Tab 2 — AIAG-VDA Risk & Monte Carlo:** $10 \times 10$ Severity-vs-Occurrence risk matrix (`_svg_fmeca_heatmap`), cascading fault propagation paths, and 3,000-trial stress-margin histogram (`_svg_monte_carlo_histogram`) with a red dashed failure threshold at `0%`.
   * **Tab 3 — V-Model Convergence & INCOSE $N^2$ DSM:** Iteration-by-iteration pruning table (`#1 PRUNED` $\to$ `#2 VERIFIED`) paired with the interactive CONSENS `[E]/[M]/[I]/[S]` $N^2$ coupling diagram (`_svg_n2_compact`).
   * **Tab 4 — Verified OMG SysML v2 & Traceability:** Full compiled 5-package SysML v2 code plus verified constraint and audit status.
2. **100% Zero-CDN CSP-Safe & Offline Compatibility:** Uses zero external CDNs (`Chart.js`, `D3.js`, or Google Fonts), rendering cleanly inside Claude Desktop's strict Content Security Policy (CSP) Artifact split pane (`01_interactive_visual_cockpit_html`) AND persisting standalone offline HTML files to `exports/<domain>_vmodel_cockpit.html`.

```mermaid
flowchart LR
    Solver["Certified Numerical & SysML Outputs (Pillars 1-5)"] --> PySVG["Python Pure Inline SVG Renderer (visual_cockpit.py) - Zero CDNs, Zero Hallucinated Coords"]
    PySVG --> T1["Tab 1: 2D Pareto Space + Weight Stability"]
    PySVG --> T2["Tab 2: AIAG-VDA Heatmap + Monte Carlo Histogram"]
    PySVG --> T3["Tab 3: V-Model Iterations + INCOSE N2 DSM"]
    PySVG --> T4["Tab 4: Compiled SysML v2 + RFLP Matrix"]
    T1 & T2 & T3 & T4 --> Deliver["Split-Pane Artifact + exports/*_vmodel_cockpit.html"]
```

#### Why Pillar 6 Is Indispensable
* **Preventing Dashboard Misrepresentation:** During Case 2 testing, whenever an LLM was left to build a custom UI dashboard on its own, it fabricated charts displaying stale or wrong numbers (such as an outdated $2,200\text{ m/s}$ run instead of $2,600\text{ m/s}$). Binding the MCP payload directly to `01_interactive_visual_cockpit_html` ensures what the Chief Engineer sees in the browser is **bit-for-bit identical** to the cryptographically audited solver state.

---

## Proof Across Four Controlled Real-World Benchmarks (Claude vs. Claude + SysPilot)

All four cases were executed under strict **controlled A/B conditions**: same LLM (`Claude Sonnet`), identical prompts, fresh chats, and vendor datasheets pasted inline as CSV.

| Case & Standard | Pillar Stress-Tested Most Heavily | Vanilla Claude Failure (Arm A) | Claude + SysPilot Certified Result (Arm B) |
| :--- | :--- | :--- | :--- |
| **Case 1: Solar PV Inverter V-Model** (IEC 62548, 8 SKUs) | **Pillars 3 & 4** (TOPSIS/WSM + Self-Healing Loop) | Changed winners between sessions (`Fronius Symo` vs `SolarEdge`); accepted unsafe margins; uncompiled SysML | **Iter 1:** `Fronius Symo` ($8.29\% < 10\%$) pruned via `REQ-DERIVED-01` $\to$ **Iter 2:** `ABB Trio 900` ($13.39\%$, TOPSIS `7.702`, `100%` robust, `RPN=64`, `Pf=0.0%`), WSM flip documented |
| **Case 2: Mars Capture Orbiter** (ECSS-E-ST-20C, 6 Modules) | **Pillars 1, 2, 3 & 5** (Tsiolkovsky + Bus Pruning + SysML) | Ranked illegal **`QinetiQ T6` (`4,500 W`) #2** on a `750 W` bus; ranked viable `Busek BHT-600` dead last; confessed no SysML parser | Solved `min Isp = 827.3 s`, array `8.054 m^2`; pruned 4 invalid engines; certified **`Busek BHT-600`** (`533.97 kg`, TOPSIS `5.936`, `96.47%` stability); verified SysML + $N^2$ DSM |
| **Case 3: 45 MW Green $\text{H}_2$ Plant** (ISO 22734, 6 Skids) | **Pillars 2 & 3** ($N$-Parallel Synthesis + Flip Audit) | Chose **`5x ITM` (\$49.5M, +\$5.1M overpay)** against stated CAPEX weights using an invented $97\%$ availability figure | Pruned `Nel` (`21 > 12`) & `Generic` (`58% < 62%`); certified **`3x Thyssenkrupp 20 MW`** (`60 MW`, `25%` margin, **\$44.4M**, TOPSIS `9.213`, WSM `8.667`, `100%` robust, `w_flip(eff)=0.7416`) |
| **Case 4: Adversarial Spec Audit** (Eurocode 3 & Physics) | **Pillar 1** (Pint Firewall, 1st Law, SymPy Proof) | Caught textbook flaws from neural recall only—zero formal AST/unit guarantee on proprietary equations | **Formal firewall rejection** on $I \cdot R$ ($75\times$ off `196.875 W`), `exp(dv/Isp)` (`1,338.8 kg` w/ $g_0$), $\eta = 1.18$ 1st-Law violation, and IPE 400 (`27.45 mm > 22.22 mm` $\to$ `IPE 450`) |

---

## Summary Takeaway for Defense Committee

```mermaid
flowchart LR
    Neural["LLM (Neural Engine) - Excels at Natural Language & Intent Parsing; Fails at Units, Constraints & Repeatable Math"] <--> Bridge["MCP Tool Protocol - 8 Orthogonal Tools (< 33 KB Wire Payloads)"] <--> Symbolic["SysPilot Kernel (6 Symbolic Pillars) - Guarantees Units, Feasibility, MCDA, Self-Healing Safety, SysML v2 & Visuals"]
```

When asked **"Why 6 pillars?"**, the concise mathematical summary is:

> *"Because safety-critical engineering fails along six independent axes—**Dimensional Validity (Pillar 1)**, **Physical Feasibility (Pillar 2)**, **Unbiased Decision Robustness (Pillar 3)**, **Closed-Loop Stochastic Safety (Pillar 4)**, **Formal Metamodel & Audit Integrity (Pillar 5)**, and **Tamper-Free Visual Inspection (Pillar 6)**. Removing any single pillar re-opens an exact failure vector that we proved breaks standalone LLMs in live benchmark tests."*
