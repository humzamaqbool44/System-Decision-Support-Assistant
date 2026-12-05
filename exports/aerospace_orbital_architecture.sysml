package SysPilot_VModel_AEROSPACE_ORBITAL {
  doc /* Certified Standard: NASA SP-8072 / ECSS-E-ST-20C / Kepler-Tsiolkovsky | Catalog: User-Uploaded Custom Datasheet (6 SKUs evaluated directly) | V-Model Converged: True in 1 iteration(s) */

  package RequirementsPkg {
    requirement def RFLP_ORB_01 {
      doc /* Deliver >= 2600.0 m/s Delta-V for 3.362 km/s Capture (118.042 min period) */
    }
    requirement def RFLP_ORB_02 {
      doc /* Generate 750.0 W at 1.524 AU (585.987 W/m2 -> 8.054 m2 eclipse-recharged array) */
    }
    requirement def RFLP_ORB_03 {
      doc /* Maintain Spacecraft Wet Mass <= 620.0 kg Launch Adapter Limit (Min Tsiolkovsky Isp >= 827.299 s) */
    }
  }

  package FunctionalPkg {
    action def Trajectory_Orbit_Insertion;
    action def Deep_Space_Photovoltaic_Conversion;
    action def Propellant_Mass_Fraction;
  }

  package LogicalPkg {
    port def FlowPort {
      attribute flowMagnitude : Real;
    }
    part def PropulsionStage {
      in port ppuPowerIn : FlowPort;
    }
    part def GaAsSolarWing {
      out port hvBusOut : FlowPort;
    }
    part def PropellantTankAssembly {
      attribute statusActive : Integer = 1;
    }
    part def IntegratedLogicalContext {
      part propulsionStage : PropulsionStage;
      part gaAsSolarWing : GaAsSolarWing;
      part propellantTankAssembly : PropellantTankAssembly;
      connect gaAsSolarWing.hvBusOut to propulsionStage.ppuPowerIn;
    }
  }

  package PhysicalPkg {
    part def Busek_BHT_600_Solar_Electric_Hall {
      attribute r_heliocentric : Real = 227987154.9468; // [km]
      attribute local_solar_flux_wm2 : Real = 585.9873; // [W / m ** 2]
      attribute required_solar_area_m2 : Real = 5.0192; // [m ** 2]
      attribute r_orbit : Real = 3789.5; // [km]
      attribute orbital_velocity_kms : Real = 3.3618; // [km / s]
      attribute orbital_period_min : Real = 118.0418; // [min]
      attribute eclipse_fraction : Real = 0.3524; // [dimensionless]
      attribute eclipse_duration_min : Real = 41.6014; // [min]
      attribute eclipse_recharged_solar_area_m2 : Real = 8.0543; // [m ** 2]
      attribute max_propellant_mass_kg : Real = 170.0; // [kg]
      attribute min_required_isp_s : Real = 827.2994; // [s]
      attribute comp_isp_s : Real = 1550.0;
      attribute comp_max_delta_v_ms : Real = 4200.0;
      attribute comp_thruster_power_w : Real = 600.0;
      attribute comp_dry_module_mass_kg : Real = 26.0;
      attribute comp_trl_reliability_score : Real = 9.2;
      attribute comp_cost_kusd : Real = 780.0;
    }
  }

  package VerificationAndAllocationsPkg {
    satisfy RequirementsPkg.RFLP_ORB_01 by PhysicalPkg.Busek_BHT_600_Solar_Electric_Hall;
    satisfy RequirementsPkg.RFLP_ORB_02 by PhysicalPkg.Busek_BHT_600_Solar_Electric_Hall;
    satisfy RequirementsPkg.RFLP_ORB_03 by PhysicalPkg.Busek_BHT_600_Solar_Electric_Hall;
    allocate FunctionalPkg.Trajectory_Orbit_Insertion to LogicalPkg.PropulsionStage;
    allocate FunctionalPkg.Deep_Space_Photovoltaic_Conversion to LogicalPkg.GaAsSolarWing;
    allocate FunctionalPkg.Propellant_Mass_Fraction to LogicalPkg.PropellantTankAssembly;
    allocate LogicalPkg.PropulsionStage to PhysicalPkg.Busek_BHT_600_Solar_Electric_Hall;
    allocate LogicalPkg.GaAsSolarWing to PhysicalPkg.Busek_BHT_600_Solar_Electric_Hall;
    allocate LogicalPkg.PropellantTankAssembly to PhysicalPkg.Busek_BHT_600_Solar_Electric_Hall;
    verification def RightOfV_SafetyAndReliabilityGate {
      attribute observedMinMarginPct : Real = 38.1;
      attribute monteCarloPfPct : Real = 0.0;
      attribute fmecaMaxRpn : Integer = 40;
      constraint { observedMinMarginPct >= 10.0 && monteCarloPfPct <= 0.5 && fmecaMaxRpn <= 119 }
    }
  }
}
