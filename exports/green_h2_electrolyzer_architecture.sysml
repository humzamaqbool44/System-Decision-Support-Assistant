package SysPilot_VModel_GREEN_H2_ELECTROLYZER {
  doc /* Certified Standard: ISO 22734 / Faraday Law of Electrolysis / IEC 60079 | Catalog: Certified Built-In Domain Catalog (green_h2_electrolyzer: 6 SKUs) | V-Model Converged: True in 1 iteration(s) */

  package RequirementsPkg {
    requirement def RFLP_H2_01 {
      doc /* Produce 22.0 kg/h H2 (1.156 MW AC, 52.567 kWh/kg) */
    }
    requirement def RFLP_H2_02 {
      doc /* Reject 226.222 kW Stack Heat (19.523 m3/h DI Water Flow) */
    }
  }

  package FunctionalPkg {
    action def Faraday_Water_Electrolysis;
    action def Closed_Loop_Deionized_Thermal_Regulation;
  }

  package LogicalPkg {
    port def FlowPort {
      attribute flowMagnitude : Real;
    }
    part def ThyristorRectifier {
      attribute statusActive : Integer = 1;
    }
    part def DeionizedCoolingLoop {
      out port stackCoolantOut : FlowPort;
    }
    part def PEMElectrolyzerStack {
      in port thermalJacketIn : FlowPort;
      out port h2GasOut : FlowPort;
    }
    part def H2PurificationDryer {
      in port wetH2In : FlowPort;
    }
    part def IntegratedLogicalContext {
      part thyristorRectifier : ThyristorRectifier;
      part deionizedCoolingLoop : DeionizedCoolingLoop;
      part pEMElectrolyzerStack : PEMElectrolyzerStack;
      part h2PurificationDryer : H2PurificationDryer;
      connect deionizedCoolingLoop.stackCoolantOut to pEMElectrolyzerStack.thermalJacketIn;
      connect pEMElectrolyzerStack.h2GasOut to h2PurificationDryer.wetH2In;
    }
  }

  package PhysicalPkg {
    part def Sunfire_Hylink_Alkaline_2_0MW {
      attribute molar_h2_rate_mols : Real = 3.0313; // [mol / s]
      attribute total_cell_current_ka : Real = 596.8908; // [kA]
      attribute dc_stack_power_mw : Real = 1.1102; // [MW]
      attribute ac_plant_power_mw : Real = 1.1565; // [MW]
      attribute waste_heat_kw : Real = 226.2216; // [kW]
      attribute specific_energy_kwh_kg : Real = 52.5671; // [kWh / kg]
      attribute cooling_flow_m3h : Real = 19.5231; // [m ** 3 / h]
      attribute comp_rated_power_mw : Real = 2.0;
      attribute comp_cooling_skid_kw : Real = 560.0;
      attribute comp_output_pressure_bar : Real = 30.0;
      attribute comp_stack_lifetime_hr : Real = 90000;
      attribute comp_system_eff_lhv_pct : Real = 64.5;
      attribute comp_capex_kusd : Real = 1350.0;
    }
  }

  package VerificationAndAllocationsPkg {
    satisfy RequirementsPkg.RFLP_H2_01 by PhysicalPkg.Sunfire_Hylink_Alkaline_2_0MW;
    satisfy RequirementsPkg.RFLP_H2_02 by PhysicalPkg.Sunfire_Hylink_Alkaline_2_0MW;
    allocate FunctionalPkg.Faraday_Water_Electrolysis to LogicalPkg.ThyristorRectifier;
    allocate FunctionalPkg.Closed_Loop_Deionized_Thermal_Regulation to LogicalPkg.DeionizedCoolingLoop;
    allocate LogicalPkg.ThyristorRectifier to PhysicalPkg.Sunfire_Hylink_Alkaline_2_0MW;
    allocate LogicalPkg.DeionizedCoolingLoop to PhysicalPkg.Sunfire_Hylink_Alkaline_2_0MW;
    allocate LogicalPkg.PEMElectrolyzerStack to PhysicalPkg.Sunfire_Hylink_Alkaline_2_0MW;
    allocate LogicalPkg.H2PurificationDryer to PhysicalPkg.Sunfire_Hylink_Alkaline_2_0MW;
    verification def RightOfV_SafetyAndReliabilityGate {
      attribute observedMinMarginPct : Real = 42.2;
      attribute monteCarloPfPct : Real = 0.0;
      attribute fmecaMaxRpn : Integer = 48;
      constraint { observedMinMarginPct >= 10.0 && monteCarloPfPct <= 0.5 && fmecaMaxRpn <= 119 }
    }
  }
}
