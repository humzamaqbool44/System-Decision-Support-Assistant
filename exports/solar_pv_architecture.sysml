package SysPilot_VModel_SOLAR_PV {
  doc /* Certified Standard: IEC 62548 / IEC 62109 | Catalog: Certified Built-In Domain Catalog (solar_pv: 8 SKUs) | V-Model Converged: True in 2 iteration(s) */

  package RequirementsPkg {
    requirement def RFLP_PV_01 {
      doc /* IEC 62548 Cold-Start String Voltage <= V_max (779.52 V) */
    }
    requirement def RFLP_PV_02 {
      doc /* Hot-Cell (70 degC) MPPT Voltage >= V_mppt_min (531.79 V) */
    }
    requirement def RFLP_PV_03 {
      doc /* Array Sizing (7.0 kW) & High Conversion Efficiency */
    }
    requirement def DerivedSafetyReq_1 {
      doc /* REQ-DERIVED-01: Prune 'Fronius Symo' due to V&V gate violation (Min physical safety margin (8.29%) < required derating (10.0%)) and enforce >= 10.0% physical safety margin with Pf <= 0.5%. */
    }
  }

  package FunctionalPkg {
    action def DC_Overvoltage_Surge;
    action def Continuous_Perturb_and_Observe_MPPT_Tracking;
    action def Three_Phase_PWM_DC_to_AC_Inversion;
  }

  package LogicalPkg {
    port def FlowPort {
      attribute flowMagnitude : Real;
    }
    part def PVString {
      attribute statusActive : Integer = 1;
    }
    part def MPPTTrackerController {
      attribute statusActive : Integer = 1;
    }
    part def IGBTBridge {
      in port dcLinkIn : FlowPort;
      out port acGridOut : FlowPort;
    }
    part def InverterDCBus {
      out port dcBusOut : FlowPort;
    }
    part def PointOfCommonCoupling {
      in port gridFeedIn : FlowPort;
    }
    part def IntegratedLogicalContext {
      part pVString : PVString;
      part mPPTTrackerController : MPPTTrackerController;
      part iGBTBridge : IGBTBridge;
      part inverterDCBus : InverterDCBus;
      part pointOfCommonCoupling : PointOfCommonCoupling;
      connect inverterDCBus.dcBusOut to iGBTBridge.dcLinkIn;
      connect iGBTBridge.acGridOut to pointOfCommonCoupling.gridFeedIn;
    }
  }

  package PhysicalPkg {
    part def ABB_Trio_900 {
      attribute v_cold : Real = 779.52; // [V]
      attribute v_mpp_hot : Real = 531.79; // [V]
      attribute array_power_kw : Real = 7.0; // [kW]
      attribute comp_v_limit : Real = 900.0;
      attribute comp_mppt_min : Real = 200.0;
      attribute comp_rated_power_kw : Real = 10.0;
      attribute comp_cost_usd : Real = 3100.0;
      attribute comp_lcoe_usd_kwh : Real = 0.075;
      attribute comp_efficiency_pct : Real = 98.6;
    }
  }

  package VerificationAndAllocationsPkg {
    satisfy RequirementsPkg.RFLP_PV_01 by PhysicalPkg.ABB_Trio_900;
    satisfy RequirementsPkg.RFLP_PV_02 by PhysicalPkg.ABB_Trio_900;
    satisfy RequirementsPkg.RFLP_PV_03 by PhysicalPkg.ABB_Trio_900;
    satisfy RequirementsPkg.DerivedSafetyReq_1 by PhysicalPkg.ABB_Trio_900;
    allocate FunctionalPkg.DC_Overvoltage_Surge to LogicalPkg.PVString;
    allocate FunctionalPkg.Continuous_Perturb_and_Observe_MPPT_Tracking to LogicalPkg.MPPTTrackerController;
    allocate FunctionalPkg.Three_Phase_PWM_DC_to_AC_Inversion to LogicalPkg.IGBTBridge;
    allocate LogicalPkg.PVString to PhysicalPkg.ABB_Trio_900;
    allocate LogicalPkg.MPPTTrackerController to PhysicalPkg.ABB_Trio_900;
    allocate LogicalPkg.IGBTBridge to PhysicalPkg.ABB_Trio_900;
    allocate LogicalPkg.InverterDCBus to PhysicalPkg.ABB_Trio_900;
    allocate LogicalPkg.PointOfCommonCoupling to PhysicalPkg.ABB_Trio_900;
    verification def RightOfV_SafetyAndReliabilityGate {
      attribute observedMinMarginPct : Real = 13.39;
      attribute monteCarloPfPct : Real = 0.0;
      attribute fmecaMaxRpn : Integer = 64;
      constraint { observedMinMarginPct >= 10.0 && monteCarloPfPct <= 0.5 && fmecaMaxRpn <= 119 }
    }
  }
}
