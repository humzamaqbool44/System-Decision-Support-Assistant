package SysPilot_VModel_STRUCTURAL_MECH {
  doc /* Certified Standard: Eurocode 3 (EN 1993-1-1) / AISC 360 | Catalog: Certified Built-In Domain Catalog (structural_mech: 6 SKUs) | V-Model Converged: True in 2 iteration(s) */

  package RequirementsPkg {
    requirement def RFLP_STR_01 {
      doc /* Ultimate Bending Resistance >= 226.0 kN*m (Wx >= 954.93 cm3) */
    }
    requirement def RFLP_STR_02 {
      doc /* Midspan Deflection <= 22.222 mm (Ix >= 28571.429 cm4) */
    }
    requirement def DerivedSafetyReq_1 {
      doc /* REQ-DERIVED-01: Prune 'IPE 450 S355' due to V&V gate violation (1 HIGH AIAG-VDA Action Priority hazard(s)) and enforce >= 10.0% physical safety margin with Pf <= 0.5%. */
    }
  }

  package FunctionalPkg {
    action def Primary_Flexural_Load_Transfer;
    action def Elastic_Stiffness;
  }

  package LogicalPkg {
    port def FlowPort {
      attribute flowMagnitude : Real;
    }
    part def MainSteelGirder {
      out port supportReactionOut : FlowPort;
    }
    part def EndBearingColumns {
      in port axialLoadIn : FlowPort;
    }
    part def IntegratedLogicalContext {
      part mainSteelGirder : MainSteelGirder;
      part endBearingColumns : EndBearingColumns;
      connect mainSteelGirder.supportReactionOut to endBearingColumns.axialLoadIn;
    }
  }

  package PhysicalPkg {
    part def HEB_360_S355_GreenSteel {
      attribute M_bending_max : Real = 226.0; // [kN * m]
      attribute V_shear_max : Real = 80.5; // [kN]
      attribute delta_allowable_mm : Real = 22.2222; // [mm]
      attribute sigma_allowable_mpa : Real = 236.6667; // [MPa]
      attribute W_section_min_cm3 : Real = 954.9296; // [cm ** 3]
      attribute I_min_deflection_cm4 : Real = 28571.4286; // [cm ** 4]
      attribute comp_Ix_cm4 : Real = 43190.0;
      attribute comp_Wx_cm3 : Real = 2400.0;
      attribute comp_V_shear_cap_kn : Real = 890.0;
      attribute comp_linear_mass_kg_m : Real = 142.0;
      attribute comp_cost_usd_per_m : Real = 310.0;
      attribute comp_embodied_co2_kg_m : Real = 78.0;
    }
  }

  package VerificationAndAllocationsPkg {
    satisfy RequirementsPkg.RFLP_STR_01 by PhysicalPkg.HEB_360_S355_GreenSteel;
    satisfy RequirementsPkg.RFLP_STR_02 by PhysicalPkg.HEB_360_S355_GreenSteel;
    satisfy RequirementsPkg.DerivedSafetyReq_1 by PhysicalPkg.HEB_360_S355_GreenSteel;
    allocate FunctionalPkg.Primary_Flexural_Load_Transfer to LogicalPkg.MainSteelGirder;
    allocate FunctionalPkg.Elastic_Stiffness to LogicalPkg.MainSteelGirder;
    allocate LogicalPkg.MainSteelGirder to PhysicalPkg.HEB_360_S355_GreenSteel;
    allocate LogicalPkg.EndBearingColumns to PhysicalPkg.HEB_360_S355_GreenSteel;
    verification def RightOfV_SafetyAndReliabilityGate {
      attribute observedMinMarginPct : Real = 33.85;
      attribute monteCarloPfPct : Real = 0.0;
      attribute fmecaMaxRpn : Integer = 63;
      constraint { observedMinMarginPct >= 10.0 && monteCarloPfPct <= 0.5 && fmecaMaxRpn <= 119 }
    }
  }
}
