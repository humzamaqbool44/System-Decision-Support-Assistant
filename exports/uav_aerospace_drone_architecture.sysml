package SysPilot_VModel_UAV_AEROSPACE_DRONE {
  doc /* Certified Standard: EASA SC-VTOL / Rankine-Froude Actuator-Disk Theory | Catalog: Certified Built-In Domain Catalog (uav_aerospace_drone: 6 SKUs) | V-Model Converged: False in 1 iteration(s) */

  package RequirementsPkg {
    requirement def RFLP_UAV_01 {
      doc /* MTOW 41.0 kg -> Hover 402.073 N & Peak Thrust >= 804.145 N */
    }
    requirement def RFLP_UAV_02 {
      doc /* Sustain 5.322 kW Hover Draw (3548.122 Wh vs 3080.0 Wh Pack) */
    }
    requirement def DerivedSafetyReq_1 {
      doc /* REQ-DERIVED-01: Prune 'T-Motor U11-II HeavyHex Set' due to V&V gate violation (FMECA Max RPN (200) > limit (119); 2 HIGH AIAG-VDA Action Priority hazard(s); Min physical safety margin (-15.2%) < required derating (10.0%); Monte Carlo Failure Probability (100.0%) > target (0.5%)) and enforce >= 10.0% physical safety margin with Pf <= 0.5%. */
    }
  }

  package FunctionalPkg {
    action def Multi_Rotor_Lift_Generation;
    action def High_Voltage_DC_Power_Delivery;
  }

  package LogicalPkg {
    port def FlowPort {
      attribute flowMagnitude : Real;
    }
    part def FlightControllerMixer {
      attribute statusActive : Integer = 1;
    }
    part def HVTractionBattery {
      out port hvBusOut : FlowPort;
    }
    part def HexRotorPropulsionArray {
      in port escBusIn : FlowPort;
      out port liftForceOut : FlowPort;
    }
    part def AirframeFlightControl {
      in port wrenchIn : FlowPort;
    }
    part def IntegratedLogicalContext {
      part flightControllerMixer : FlightControllerMixer;
      part hVTractionBattery : HVTractionBattery;
      part hexRotorPropulsionArray : HexRotorPropulsionArray;
      part airframeFlightControl : AirframeFlightControl;
      connect hVTractionBattery.hvBusOut to hexRotorPropulsionArray.escBusIn;
      connect hexRotorPropulsionArray.liftForceOut to airframeFlightControl.wrenchIn;
    }
  }

  package PhysicalPkg {
    part def T_Motor_U11_II_HeavyHex_Set {
      attribute total_takeoff_mass_kg : Real = 41.0; // [kg]
      attribute hover_thrust_req_n : Real = 402.0727; // [N]
      attribute min_peak_thrust_n : Real = 804.1453; // [N]
      attribute total_disk_area_m2 : Real = 2.4429; // [m ** 2]
      attribute aero_hover_power_kw : Real = 4.5771; // [kW]
      attribute elec_hover_power_kw : Real = 5.3222; // [kW]
      attribute energy_required_wh : Real = 3548.1215; // [Wh]
      attribute pack_energy_avail_wh : Real = 3080.0; // [Wh]
      attribute comp_max_total_thrust_n : Real = 980.0;
      attribute comp_cont_power_cap_kw : Real = 7.8;
      attribute comp_pod_set_mass_kg : Real = 5.4;
      attribute comp_specific_thrust_g_w : Real = 9.6;
      attribute comp_cost_usd : Real = 2650.0;
      attribute comp_mtbf_flight_hours : Real = 1800;
    }
  }

  package VerificationAndAllocationsPkg {
    satisfy RequirementsPkg.RFLP_UAV_01 by PhysicalPkg.T_Motor_U11_II_HeavyHex_Set;
    satisfy RequirementsPkg.RFLP_UAV_02 by PhysicalPkg.T_Motor_U11_II_HeavyHex_Set;
    satisfy RequirementsPkg.DerivedSafetyReq_1 by PhysicalPkg.T_Motor_U11_II_HeavyHex_Set;
    allocate FunctionalPkg.Multi_Rotor_Lift_Generation to LogicalPkg.FlightControllerMixer;
    allocate FunctionalPkg.High_Voltage_DC_Power_Delivery to LogicalPkg.HVTractionBattery;
    allocate LogicalPkg.FlightControllerMixer to PhysicalPkg.T_Motor_U11_II_HeavyHex_Set;
    allocate LogicalPkg.HVTractionBattery to PhysicalPkg.T_Motor_U11_II_HeavyHex_Set;
    allocate LogicalPkg.HexRotorPropulsionArray to PhysicalPkg.T_Motor_U11_II_HeavyHex_Set;
    allocate LogicalPkg.AirframeFlightControl to PhysicalPkg.T_Motor_U11_II_HeavyHex_Set;
    verification def RightOfV_SafetyAndReliabilityGate {
      attribute observedMinMarginPct : Real = -15.2;
      attribute monteCarloPfPct : Real = 100.0;
      attribute fmecaMaxRpn : Integer = 200;
      constraint { observedMinMarginPct >= 10.0 && monteCarloPfPct <= 0.5 && fmecaMaxRpn <= 119 }
    }
  }
}
