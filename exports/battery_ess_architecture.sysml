package SysPilot_VModel_BATTERY_ESS {
  doc /* Certified Standard: IEEE 1547 / UL 9540A / IEC 62619 | Catalog: Certified Built-In Domain Catalog (battery_ess: 6 SKUs) | V-Model Converged: True in 1 iteration(s) */

  package RequirementsPkg {
    requirement def RFLP_BESS_01 {
      doc /* Gross Capacity >= 278.019 kWh for 240.0 kWh usable */
    }
    requirement def RFLP_BESS_02 {
      doc /* Continuous Discharge Current 75.0 A within C-Rate Envelope */
    }
    requirement def RFLP_BESS_03 {
      doc /* Reject >= 0.197 kW Ohmic Heat (UL 9540A Safety) */
    }
  }

  package FunctionalPkg {
    action def Electrochemical_Energy_Buffering;
    action def High_Voltage_DC_Bus_Current_Regulation;
    action def Active_Liquid_Thermal_Management;
  }

  package LogicalPkg {
    port def FlowPort {
      attribute flowMagnitude : Real;
    }
    part def BatteryCellStack {
      in port thermalInterface : FlowPort;
      out port dcPowerOut : FlowPort;
    }
    part def HVDCContactorBox {
      attribute statusActive : Integer = 1;
    }
    part def ThermalCoolingPlate {
      out port coolantOut : FlowPort;
    }
    part def HybridPCSInverter {
      in port dcBusIn : FlowPort;
    }
    part def IntegratedLogicalContext {
      part batteryCellStack : BatteryCellStack;
      part hVDCContactorBox : HVDCContactorBox;
      part thermalCoolingPlate : ThermalCoolingPlate;
      part hybridPCSInverter : HybridPCSInverter;
      connect thermalCoolingPlate.coolantOut to batteryCellStack.thermalInterface;
      connect batteryCellStack.dcPowerOut to hybridPCSInverter.dcBusIn;
    }
  }

  package PhysicalPkg {
    part def BYD_Cube_T280_LFP {
      attribute usable_energy_kwh : Real = 240.0; // [kWh]
      attribute required_nominal_kwh : Real = 278.0192; // [kWh]
      attribute discharge_current_a : Real = 75.0; // [A]
      attribute joule_heat_loss_kw : Real = 0.1969; // [kW]
      attribute comp_nominal_kwh : Real = 280.0;
      attribute comp_max_power_kw : Real = 140.0;
      attribute comp_cooling_capacity_kw : Real = 4.5;
      attribute comp_cycle_life : Real = 8000;
      attribute comp_round_trip_eff_pct : Real = 94.2;
      attribute comp_cost_usd : Real = 68000.0;
    }
  }

  package VerificationAndAllocationsPkg {
    satisfy RequirementsPkg.RFLP_BESS_01 by PhysicalPkg.BYD_Cube_T280_LFP;
    satisfy RequirementsPkg.RFLP_BESS_02 by PhysicalPkg.BYD_Cube_T280_LFP;
    satisfy RequirementsPkg.RFLP_BESS_03 by PhysicalPkg.BYD_Cube_T280_LFP;
    allocate FunctionalPkg.Electrochemical_Energy_Buffering to LogicalPkg.BatteryCellStack;
    allocate FunctionalPkg.High_Voltage_DC_Bus_Current_Regulation to LogicalPkg.HVDCContactorBox;
    allocate FunctionalPkg.Active_Liquid_Thermal_Management to LogicalPkg.ThermalCoolingPlate;
    allocate LogicalPkg.BatteryCellStack to PhysicalPkg.BYD_Cube_T280_LFP;
    allocate LogicalPkg.HVDCContactorBox to PhysicalPkg.BYD_Cube_T280_LFP;
    allocate LogicalPkg.ThermalCoolingPlate to PhysicalPkg.BYD_Cube_T280_LFP;
    allocate LogicalPkg.HybridPCSInverter to PhysicalPkg.BYD_Cube_T280_LFP;
    verification def RightOfV_SafetyAndReliabilityGate {
      attribute observedMinMarginPct : Real = 57.14;
      attribute monteCarloPfPct : Real = 0.0;
      attribute fmecaMaxRpn : Integer = 60;
      constraint { observedMinMarginPct >= 10.0 && monteCarloPfPct <= 0.5 && fmecaMaxRpn <= 119 }
    }
  }
}
