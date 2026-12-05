package SysPilot_VModel_THERMAL_FLUID {
  doc /* Certified Standard: ISO 9906 / ISO 5167 / ASME B31.3 | Catalog: Certified Built-In Domain Catalog (thermal_fluid: 6 SKUs) | V-Model Converged: True in 1 iteration(s) */

  package RequirementsPkg {
    requirement def RFLP_THM_01 {
      doc /* Deliver 50.0 m3/h across 27.943 m Total Head (2.732 bar) */
    }
    requirement def RFLP_THM_02 {
      doc /* Prevent Cavitation (NPSHa = 4.5 m) & Reject 220.0 kW (dT=3.797 K) */
    }
  }

  package FunctionalPkg {
    action def Continuous_Hydraulic_Pressurization;
    action def Suction_Pressure_Integrity;
  }

  package LogicalPkg {
    port def FlowPort {
      attribute flowMagnitude : Real;
    }
    part def CentrifugalPump {
      out port pressurizedCoolantOut : FlowPort;
    }
    part def SuctionHeader {
      attribute statusActive : Integer = 1;
    }
    part def PlateHeatExchanger {
      in port coldSideIn : FlowPort;
    }
    part def IntegratedLogicalContext {
      part centrifugalPump : CentrifugalPump;
      part suctionHeader : SuctionHeader;
      part plateHeatExchanger : PlateHeatExchanger;
      connect centrifugalPump.pressurizedCoolantOut to plateHeatExchanger.coldSideIn;
    }
  }

  package PhysicalPkg {
    part def Grundfos_NK_65_200 {
      attribute flow_velocity_ms : Real = 2.7631; // [m / s]
      attribute reynolds_num : Real = 247624.0297; // [dimensionless]
      attribute dp_friction_bar : Real = 1.2655; // [bar]
      attribute dp_total_bar : Real = 2.7321; // [bar]
      attribute total_head_m : Real = 27.943; // [m]
      attribute hydraulic_power_kw : Real = 3.7945; // [kW]
      attribute coolant_delta_T_K : Real = 3.7972; // [K]
      attribute comp_max_flow_m3h : Real = 85.0;
      attribute comp_max_head_m : Real = 48.0;
      attribute comp_npsh_req_m : Real = 2.8;
      attribute comp_efficiency_pct : Real = 81.5;
      attribute comp_cost_usd : Real = 4200.0;
      attribute comp_mtbf_hours : Real = 45000;
    }
  }

  package VerificationAndAllocationsPkg {
    satisfy RequirementsPkg.RFLP_THM_01 by PhysicalPkg.Grundfos_NK_65_200;
    satisfy RequirementsPkg.RFLP_THM_02 by PhysicalPkg.Grundfos_NK_65_200;
    allocate FunctionalPkg.Continuous_Hydraulic_Pressurization to LogicalPkg.CentrifugalPump;
    allocate FunctionalPkg.Suction_Pressure_Integrity to LogicalPkg.SuctionHeader;
    allocate LogicalPkg.CentrifugalPump to PhysicalPkg.Grundfos_NK_65_200;
    allocate LogicalPkg.SuctionHeader to PhysicalPkg.Grundfos_NK_65_200;
    allocate LogicalPkg.PlateHeatExchanger to PhysicalPkg.Grundfos_NK_65_200;
    verification def RightOfV_SafetyAndReliabilityGate {
      attribute observedMinMarginPct : Real = 26.67;
      attribute monteCarloPfPct : Real = 0.0;
      attribute fmecaMaxRpn : Integer = 108;
      constraint { observedMinMarginPct >= 10.0 && monteCarloPfPct <= 0.5 && fmecaMaxRpn <= 119 }
    }
  }
}
