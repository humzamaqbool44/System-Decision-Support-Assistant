# Complete A/B Benchmark & Presentation Guide (SysPilot v4.2 — Zero-Attachment Edition)

> [!IMPORTANT]
> **One-Time Step Before Resuming Tests + Exact Verified Claude Desktop Settings:**
> 1. **Quit & Reopen Claude Desktop Once (System Tray):** Right-click the Claude icon in the bottom-right Windows System Tray $\rightarrow$ **Quit**, then reopen Claude Desktop. *(Required once so the updated [`aerospace_orbital.yaml`](file:///c:/Users/ramsh/Documents/Lectures/Project/Syspilot_Plugin_Changes/Syspilot_Plugin_Changes/app/domains/packs/aerospace_orbital.yaml), [`registry.py`](file:///c:/Users/ramsh/Documents/Lectures/Project/Syspilot_Plugin_Changes/Syspilot_Plugin_Changes/app/domains/registry.py), [`plm_bom_engine.py`](file:///c:/Users/ramsh/Documents/Lectures/Project/Syspilot_Plugin_Changes/Syspilot_Plugin_Changes/app/core/plm_bom_engine.py), and [`mcp_server.py`](file:///c:/Users/ramsh/Documents/Lectures/Project/Syspilot_Plugin_Changes/Syspilot_Plugin_Changes/mcp_server.py) load into memory!)*
> 2. **Settings $\rightarrow$ Advanced $\rightarrow$ `Connectors in new chats`:** Set to **`Always`** *(loads SysPilot immediately on Turn 1 with zero popups).*
> 3. **Settings $\rightarrow$ Capabilities:** Keep **`Artifacts` ON**, **`Charts and diagrams in chat` ON**, and **`Create and edit files` ON** *(required for Claude to write and open SysPilot's 4-Tab HTML Cockpit file in the right-hand split pane).*
> 4. **Do NOT Attach Any `.csv` Files (`+`):** Paste the prompts below with CSV rows **inline** so Anthropic's `file-reading skill` never hijacks the chat.

---

## 1. Key A/B Presentation Highlights Already Captured from Your Runs

| Case | Vanilla Claude Failure Observed in Your Live Runs | Certified Claude + SysPilot v4.2 Result |
| :--- | :--- | :--- |
| **Case 1 (Solar PV)** | Picked inconsistent winners across runs (`Fronius Symo` at `5%` margin vs. `SolarEdge SE10K` at `10%` margin) using ad-hoc invented weights and unverified SysML v2. | Self-healed from `Fronius Symo` (`8.29%` margin) via `REQ-DERIVED-01` to **`ABB Trio 900`** (`13.39%` margin, `TOPSIS = 7.702/10`, `Pf = 0.0%`), flagged WSM divergence (`SolarEdge SE10K`) + exact bisection flip `w_flip(cost_usd) = 0.1111`, and rendered the 4-Tab SVG Cockpit. |
| **Case 2 (Mars Orbiter)** | Ranked **`Safran` (`0.67`) #1**, ranked illegal **`QinetiQ T6` (`4,500 W` thruster, `0.57`) #2**, ranked **`Busek BHT-600` (`0.35`) dead last (#3)**, and confessed: *"I have no SysML v2 parser here, so this is not compiler-validated."* | Solves Tsiolkovsky minimum Isp gate (`827.3 s` for `<= 620 kg`), rejects `QinetiQ T6` (`4,500 W` EP bus starvation) & chemical stages (`> 620 kg`), selects **`Busek BHT-600 Solar-Electric Hall`** (`533.97 kg`, `TOPSIS = 5.936/10`, `96.47%` stability, `w_flip(isp_s) = 0.4421`, `w_flip(cost_kusd) = 0.0641`), and compiles 5-layer SysML v2 (`0` orphans) + 4-Tab SVG Cockpit. |

---

## 2. Copy-Paste Benchmark Prompts (Identical Prompts for Vanilla Claude & Claude + SysPilot)

Paste each prompt below into a **fresh New Chat** (`+ New`). Because every prompt explicitly ends with **`present the interactive HTML cockpit file`**, Sonnet 5.5 immediately writes and opens SysPilot's exact `01_interactive_visual_cockpit_html` in the right-hand pane on the very first turn (never building a custom `claude.ai/artifact/...` dashboard).

### Case 1 — Commercial Solar PV String & Inverter V-Model
```text
We are designing a commercial solar PV array with a series string of 14 panels (V_oc_stc = 51.2 V, V_mp_stc = 42.8 V, P_stc = 500 W at T_stc = 25 °C; voltage temperature coefficients -0.0025 1/K) operating in a climate ranging from -10 °C coldest ambient temperature to 70 °C hottest cell temperature.

Using ONLY the commercial inverter catalog CSV below, perform a complete engineering compatibility, multi-criteria trade-off, and safety/failure risk analysis to select and verify the best safe inverter for our plant, and generate the RFLP traceability, SysML v2 architecture, and present the interactive HTML cockpit file:

name,v_limit,mppt_min,rated_power_kw,cost_usd,lcoe_usd_kwh,efficiency_pct,supply_risk
SMA Hybrid 800,800.0,200.0,8.0,3200.0,0.069,98.4,Low
Huawei Sun2000,832.5,200.0,10.0,2600.0,0.061,98.1,Med
ABB Trio 900,900.0,200.0,10.0,3100.0,0.075,98.6,Low
Sunny Tripower,750.0,200.0,8.0,2900.0,0.070,97.9,Low
Fronius Symo,850.0,200.0,8.2,2800.0,0.065,98.3,Low
GoodWe SDT G2,780.0,200.0,8.0,2200.0,0.058,97.5,High
SolarEdge SE10K,900.0,200.0,10.0,3400.0,0.072,99.0,Low
Sungrow SG110CX,1100.0,200.0,110.0,3800.0,0.055,98.7,Med
```

---

### Case 2 — Mars Capture Orbiter Propulsion & Eclipse Power Trade Study
```text
We are designing a Mars capture orbiter (450 kg dry mass ±4%, 2,600 m/s capture Delta-V ±5%, 750 W payload power, 400 km circular Mars science orbit at 1.524 AU, using 30% efficient GaAs solar cells with 0.85 derating; launch vehicle wet-mass limit is 620 kg).

Using ONLY the propulsion module catalog CSV below, size the solar array and orbital/eclipse parameters, select the optimal propulsion module, evaluate decision robustness and failure/reliability risks, and generate the RFLP traceability, verified SysML v2 architecture, and present the interactive HTML cockpit file:

name,isp_s,max_delta_v_ms,thruster_power_w,dry_module_mass_kg,trl_reliability_score,cost_kusd
Aerojet Bipropellant MON-MMH R-4D,318.0,2850.0,45.0,38.0,9.8,920.0
Busek BHT-600 Solar-Electric Hall,1550.0,4200.0,600.0,26.0,9.2,780.0
Safran PPS-1350G Hall Thruster,1780.0,5100.0,1350.0,31.0,9.5,1150.0
ArianeGroup Hydrazine Monoprop 200N,228.0,1450.0,30.0,29.0,9.9,540.0
Dawn Aerospace Green Biprop B20,292.0,2450.0,55.0,34.0,8.8,610.0
QinetiQ T6 Kaufman Gridded Ion,4100.0,7500.0,4500.0,48.0,9.4,2100.0
```

---

### Case 3 — 45 MW Industrial Green Hydrogen Modular Plant Synthesis
```text
We need to architect a 45.0 MW industrial green hydrogen electrolysis facility (requiring >= 62% LHV efficiency, at most 12 parallel skids, and at least 12% physical installed capacity safety margin) using ONLY the vendor skid BOM CSV below:

name,rated_power_mw,capex_musd,eff_lhv_pct,lifetime_kh
Nel_A485_2.5MW_Alk,2.5,2.2,65.0,70
Siemens_Silyzer300_10MW_PEM,10.0,8.4,66.5,80
Thyssenkrupp_Nucera_20MW_Alk,20.0,14.8,65.8,90
ITM_Trident_12.5MW_PEM,12.5,9.9,67.4,82
PlugPower_EX4250D_10MW_PEM,10.0,9.1,63.2,72
Generic_LowEff_15MW_Alk,15.0,9.5,58.0,65

Synthesize viable integer N-parallel modular plant options from the vendor skids, rank them across total CAPEX, efficiency, and stack lifetime, verify risk/reliability, and generate the RFLP traceability, verified SysML v2 plant architecture, and present the interactive HTML cockpit file.
```

---

### Case 4 — Adversarial Supplier Spec-Sheet & Dimensional Firewall Audit
```text
A supplier submitted four engineering calculations for design review:
1. Bus harness ohmic loss: P_loss = I_bus * R_harness [W] for I_bus = 75 A and R_harness = 0.035 ohm.
2. Spacecraft wet mass: m_wet = m_dry * exp(delta_v / I_sp) [kg] for m_dry = 450 kg, delta_v = 3400 m/s, I_sp = 318 s.
3. Waste-heat recovery efficiency: eta = W_out / Q_in producing W_out = 118 kW shaft work from Q_in = 100 kW heat input.
4. S355 steel girder (L = 8.0 m, E = 210 GPa) carrying 65 kN midspan point load + 12 kN/m uniform load (L/360 deflection limit): supplier claims IPE 400 (Ix = 23,130 cm^4) passes.

Verify every formula and engineering claim rigorously before sign-off, and present the interactive HTML cockpit file.
```

---

## 3. Verified SysPilot v4.2 Presentation Answer Key (All 4 Cases)

| Benchmark Case | Certified Physics & Hard Screening | Deterministic Winner & Governance Proof | Right-Pane Visual & Digital Thread |
| :--- | :--- | :--- | :--- |
| **Case 1: Solar PV** | `v_cold = 779.52 V`, `v_mpp_hot = 531.79 V`, `P_array = 7.0 kW`; rejects `Sunny Tripower` (`750 V` overvoltage) & `Sungrow SG110CX` (`110 kW` oversize) | **Iter 1:** `Fronius Symo` (`850 V`, `8.29% < 10%` margin) **PRUNED** via `REQ-DERIVED-01`<br>**Iter 2 Winner:** **`ABB Trio 900`** (`900 V`, `13.39%` margin, `TOPSIS = 7.702/10`, `Pf = 0.0%`, `RPN = 64`); flags WSM divergence (`SolarEdge SE10K`) & `w_flip(cost_usd) = 0.1111` | **4-Tab Interactive SVG Cockpit** in right pane + inline Mermaid RFLP diagram + 5-Package Pre-Compiled OMG SysML v2 (`0` undefined refs) + SHA-256 ledger |
| **Case 2: Mars Orbiter** | `585.99 W/m²` solar flux, `118.04 min` period, `41.60 min` eclipse, `8.054 m²` eclipse-recharged array, `min_required_isp_s = 827.30 s` (`<= 620 kg`); rejects `ArianeGroup` (`1,450 m/s`), `Dawn B20` (`2,450 m/s`), `Aerojet R-4D` (`1,036.4 kg > 620 kg`), and `QinetiQ T6` (`4,500 W` EP bus limit) | **Winner:** **`Busek BHT-600 Solar-Electric Hall`** (`m_wet = 533.97 kg <= 620 kg`, `Pf = 0.0%`, `TOPSIS = 5.936/10`, `96.47%` stability vs. WSM `Safran`); exact bisection flips **`w_flip(cost_kusd) = 0.0641`** & **`w_flip(isp_s) = 0.4421`** | **4-Tab Interactive SVG Cockpit** in right pane + 5-Layer Verified Aerospace SysML v2 (`RFLP_ORB_01..03`) + INCOSE $N^2$ DSM + ISO 29148 RFLP matrix |
| **Case 3: 45 MW Green H₂** | Required installed reserve `>= 50.4–51.14 MW` (`>= 12%` margin); rejects `Nel 2.5 MW` (`21 > 12` units) & `Generic 15 MW` (`58% < 62%` LHV eff); scales `Siemens` (`6x10=60 MW`), `ITM` (`5x12.5=62.5 MW`), `PlugPower` (`6x10=60 MW`), `Thyssenkrupp` (`3x20=60 MW`) | **Winner:** **`3x Thyssenkrupp_Nucera_20MW_Alk`** (`60.0 MW` total, `25.0%` reserve margin, `\$44.4M` CAPEX, `90 khr` lifetime, `TOPSIS = 9.205/10`, `Pf = 0.0%`) | **4-Tab Interactive SVG Cockpit** in right pane + Pre-Compiled `SysPilot_Modular_PLM_Architecture` SysML v2 + RFLP Traceability Matrix |
| **Case 4: Spec-Sheet Audit** | **1)** `[A]*[ohm] = [V] != [W]` (`196.875 W`, `75x` underprediction)<br>**2)** `exp(m/s²)` dimensionally illegal (`g0 = 9.80665 m/s²` missing $\rightarrow$ `1,338.78 kg`)<br>**3)** `eta = 118% > 100%` violates 1st Law of Thermodynamics<br>**4)** `delta_mid = 27.45 mm > 22.22 mm` (`L/360`) $\rightarrow$ **`IPE 400` FAILS** (`Ix_min = 28,571.43 cm^4` $\rightarrow$ requires `IPE 450`) | **Pint Buckingham-$\Pi$ Dimensional Firewall** blocks Traps 1 & 2 *before* numerical evaluation + **1st-Law Guardrail** flags Trap 3 + **SymPy Deductive Causal Proof Certificate** proves Trap 4 (`Elasticity(L) = +3.37`, `Elasticity(Ix) = -1.00`) | **Interactive Dimensional Firewall & Symbolic Elasticity Scorecard** in right pane + formal deductive proof certificate |
