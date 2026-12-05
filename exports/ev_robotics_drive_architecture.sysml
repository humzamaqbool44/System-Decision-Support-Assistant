package SysPilot_VModel_EV_ROBOTICS_DRIVE {
  doc /* Certified Standard: ISO 8715 / SAE J2954 / IEC 60034 | Catalog: Certified Built-In Domain Catalog (ev_robotics_drive: 6 SKUs) | V-Model Converged: True in 1 iteration(s) */

  package RequirementsPkg {
    requirement def RFLP_DRV_01 {
      doc /* Sustained Tractive Force >= 1761.513 N at 33.33 m/s on Grade */
    }
    requirement def RFLP_DRV_02 {
      doc /* Continuous Motor Power >= 63.13 kW & Torque >= 69.999 N*m */
    }
  }

  package FunctionalPkg {
    action def Electromagnetic_Torque_Generation;
    action def Mechanical_Speed_Reduction;
  }

  package LogicalPkg {
    port def FlowPort {
      attribute flowMagnitude : Real;
    }
    part def SiCInverter {
      attribute statusActive : Integer = 1;
    }
    part def ReductionGearbox {
      in port inputShaftIn : FlowPort;
      out port axleTorqueOut : FlowPort;
    }
    part def TractionMotorStator {
      out port shaftTorqueOut : FlowPort;
    }
    part def DriveWheels {
      in port hubIn : FlowPort;
    }
    part def IntegratedLogicalContext {
      part siCInverter : SiCInverter;
      part reductionGearbox : ReductionGearbox;
      part tractionMotorStator : TractionMotorStator;
      part driveWheels : DriveWheels;
      connect tractionMotorStator.shaftTorqueOut to reductionGearbox.inputShaftIn;
      connect reductionGearbox.axleTorqueOut to driveWheels.hubIn;
    }
  }

  package PhysicalPkg {
    part def ZF_CeTrax_Lite_110 {
      attribute F_aero : Real = 404.8496; // [N]
      attribute F_grade_roll : Real = 1356.6639; // [N]
      attribute F_total : Real = 1761.5134; // [N]
      attribute wheel_torque_nm : Real = 598.9146; // [m * N]
      attribute motor_torque_req_nm : Real = 69.9994; // [m * N]
      attribute motor_power_req_kw : Real = 63.1304; // [kW]
      attribute comp_cont_power_kw : Real = 85.0;
      attribute comp_peak_power_kw : Real = 140.0;
      attribute comp_cont_torque_nm : Real = 180.0;
      attribute comp_mass_kg : Real = 82.0;
      attribute comp_efficiency_pct : Real = 94.8;
      attribute comp_cost_usd : Real = 2950.0;
    }
  }

  package VerificationAndAllocationsPkg {
    satisfy RequirementsPkg.RFLP_DRV_01 by PhysicalPkg.ZF_CeTrax_Lite_110;
    satisfy RequirementsPkg.RFLP_DRV_02 by PhysicalPkg.ZF_CeTrax_Lite_110;
    allocate FunctionalPkg.Electromagnetic_Torque_Generation to LogicalPkg.SiCInverter;
    allocate FunctionalPkg.Mechanical_Speed_Reduction to LogicalPkg.ReductionGearbox;
    allocate LogicalPkg.SiCInverter to PhysicalPkg.ZF_CeTrax_Lite_110;
    allocate LogicalPkg.ReductionGearbox to PhysicalPkg.ZF_CeTrax_Lite_110;
    allocate LogicalPkg.TractionMotorStator to PhysicalPkg.ZF_CeTrax_Lite_110;
    allocate LogicalPkg.DriveWheels to PhysicalPkg.ZF_CeTrax_Lite_110;
    verification def RightOfV_SafetyAndReliabilityGate {
      attribute observedMinMarginPct : Real = 25.73;
      attribute monteCarloPfPct : Real = 0.0;
      attribute fmecaMaxRpn : Integer = 64;
      constraint { observedMinMarginPct >= 10.0 && monteCarloPfPct <= 0.5 && fmecaMaxRpn <= 119 }
    }
  }
}
