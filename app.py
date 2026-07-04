
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from modules.hybrid_desalination_refined import HybridDesalinationInputs, calculate_refined_hybrid, interpretation, risk_label

st.set_page_config(page_title="HydrogenOrg V4.2b Hybrid Geothermal Desalination Simulator", page_icon="💧", layout="wide")

st.title("HydrogenOrg V4.2b — Hybrid Geothermal Desalination Simulator")
st.subheader("Integrated Engineering Phase — Module 2 Refined")
st.info("Refined model: separates electric energy, thermal energy and equivalent energy; adds cost, water purity, reactor-grade readiness and fouling/scaling risk.")

with st.expander("Engineering architecture", expanded=True):
    st.markdown("""
**Recommended hierarchy**

1. **Reverse Osmosis** for main pure-water production.  
2. **Geothermal Multi-Effect Distillation** for heat-driven complementary desalination.  
3. **Microwave treatment** as brine/support module, not as the main evaporation engine.  

The key refinement is that the model now separates **electric kWh/m³**, **thermal kWh/m³**, and **equivalent kWh/m³**.
""")

with st.sidebar:
    st.header("V4.2b Scenario Builder")

    st.subheader("Feed and available energy")
    seawater_feed = st.slider("Seawater feed (m³/day)", 10.0, 10000.0, 1000.0, 10.0)
    salinity = st.slider("Inlet salinity (g/L)", 5.0, 70.0, 35.0, 1.0)
    geothermal_heat = st.slider("Geothermal heat available (kWh/day)", 0, 500000, 120000, 500)
    recovered_heat = st.slider("Recovered heat available (kWh/day)", 0, 300000, 30000, 500)
    electricity_available = st.slider("Electricity available for desalination (kWh/day)", 0, 200000, 12000, 250)

    st.subheader("Technology split")
    ro_share = st.slider("Reverse Osmosis share (%)", 0, 100, 70, 1)
    med_share = st.slider("Geothermal MED share (%)", 0, 100, 25, 1)
    mw_share = st.slider("Microwave brine/support share (%)", 0, 100, 5, 1)

    st.subheader("Reverse Osmosis")
    ro_energy = st.slider("RO specific electric energy (kWh/m³)", 1.5, 12.0, 4.0, 0.1)
    ro_recovery = st.slider("RO recovery (%)", 20, 65, 45, 1)
    ro_pretreat = st.slider("RO pretreatment energy (kWh/m³)", 0.0, 5.0, 0.8, 0.1)
    ro_residual_salt = st.slider("RO residual salt after treatment (ppm)", 1.0, 500.0, 45.0, 1.0)
    ro_membrane_stress = st.slider("RO membrane stress / fouling signal (%)", 0, 100, 38, 1)

    st.subheader("Geothermal MED")
    med_thermal = st.slider("MED thermal energy (kWh/m³)", 40.0, 250.0, 95.0, 1.0)
    med_electric = st.slider("MED electric auxiliary energy (kWh/m³)", 0.5, 8.0, 2.0, 0.1)
    med_recovery = st.slider("MED recovery (%)", 15, 70, 42, 1)
    med_heat_recovery = st.slider("MED heat recovery (%)", 0, 85, 58, 1)
    med_residual_salt = st.slider("MED residual salt after condensation (ppm)", 0.5, 100.0, 8.0, 0.5)
    med_scaling_risk = st.slider("MED scaling risk (%)", 0, 100, 32, 1)

    st.subheader("Microwave brine/support")
    mw_power = st.slider("Microwave brine treatment power (kW)", 0.0, 3000.0, 120.0, 10.0)
    mw_coupling = st.slider("Microwave coupling efficiency (%)", 0, 100, 55, 1)
    mw_brine_reduction = st.slider("Microwave brine water reduction (%)", 0, 50, 12, 1)
    salt_recovery = st.slider("Salt recovery potential (%)", 0, 90, 35, 1)

    st.subheader("Costs and reactor-grade water")
    electricity_cost = st.slider("Electricity cost (CHF/kWh)", 0.01, 0.80, 0.16, 0.01)
    geothermal_cost = st.slider("Geothermal heat cost (CHF/kWh thermal)", 0.000, 0.200, 0.025, 0.005)
    membrane_cost = st.slider("RO membrane / maintenance cost (CHF/m³)", 0.00, 5.00, 0.45, 0.05)
    brine_cost = st.slider("Brine handling cost (CHF/m³)", 0.00, 5.00, 0.30, 0.05)
    target_reactor_ppm = st.slider("Target reactor-grade residual salt (ppm)", 0.1, 50.0, 5.0, 0.1)

inputs = HybridDesalinationInputs(
    seawater_feed, salinity, geothermal_heat, recovered_heat, electricity_available,
    ro_share, med_share, mw_share,
    ro_energy, ro_recovery, ro_pretreat, ro_residual_salt, ro_membrane_stress,
    med_thermal, med_electric, med_recovery, med_heat_recovery, med_residual_salt, med_scaling_risk,
    mw_power, mw_coupling, mw_brine_reduction, salt_recovery,
    electricity_cost, geothermal_cost, membrane_cost, brine_cost, target_reactor_ppm
)

r = calculate_refined_hybrid(inputs)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Pure water", f"{r['pure_total_m3_day']:.1f} m³/day", f"{r['water_recovery_pct']:.1f}% recovery")
c2.metric("Electric energy", f"{r['electric_kwh_m3']:.1f} kWh/m³", "electric only")
c3.metric("Thermal energy", f"{r['thermal_kwh_m3']:.1f} kWh/m³", "geothermal heat")
c4.metric("Water cost", f"CHF {r['cost_chf_m3']:.2f}/m³", "rough estimate")
c5.metric("Process score", f"{r['process_score']:.0f}/100", "refined hybrid signal")

c6, c7, c8, c9 = st.columns(4)
c6.metric("Reactor-grade readiness", f"{r['reactor_grade_readiness']:.0f}/100", f"{r['reactor_feed_ppm_after_polishing']:.1f} ppm after polishing")
c7.metric("Fouling risk", f"{r['fouling_risk_pct']:.0f}%", risk_label(r["fouling_risk_pct"]))
c8.metric("Brine stream", f"{r['brine_total_m3_day']:.1f} m³/day", f"{r['brine_salinity_g_l']:.1f} g/L")
c9.metric("Salt potential", f"{r['salt_recovery_potential_kg_day']:.0f} kg/day", "theoretical")

tabs = st.tabs([
    "Overview",
    "Technology split",
    "Energy separation",
    "Cost model",
    "Water quality",
    "Risk model",
    "Downstream export",
    "Validation roadmap"
])

with tabs[0]:
    st.header("Refined hybrid geothermal desalination concept")
    st.markdown("""
This V4.2b version is not a new concept, but a more engineering-oriented refinement.

It separates:
- **electric energy** for RO, pumps, auxiliaries and microwave support
- **thermal energy** for geothermal MED
- **equivalent energy** as a combined comparison signal

It also adds:
- estimated **CHF/m³**
- reactor-grade water readiness
- fouling/scaling/corrosion/brine risk
""")
    st.success(interpretation(r))

with tabs[1]:
    st.header("Technology split")
    df = pd.DataFrame({
        "Technology": ["Reverse Osmosis", "Geothermal MED", "Microwave brine/support"],
        "Feed m³/day": [r["feed_ro_m3_day"], r["feed_med_m3_day"], r["feed_mw_m3_day"]],
        "Pure water m³/day": [r["pure_ro_m3_day"], r["pure_med_m3_day"], r["pure_microwave_m3_day"]],
    })
    st.dataframe(df, use_container_width=True)
    fig, ax = plt.subplots()
    ax.bar(df["Technology"], df["Pure water m³/day"])
    ax.set_ylabel("m³/day")
    ax.set_title("Pure water production by pathway")
    plt.xticks(rotation=25, ha="right")
    st.pyplot(fig)

with tabs[2]:
    st.header("Energy separation")
    df = pd.DataFrame({
        "Metric": [
            "RO electricity", "MED electricity", "Microwave electricity", "Total electric demand",
            "MED thermal heat used", "Electric kWh/m³", "Thermal kWh/m³", "Equivalent kWh/m³",
            "Electricity margin", "Heat margin", "MED recovered heat"
        ],
        "Value": [
            f"{r['ro_electric_kwh_day']:.1f} kWh/day",
            f"{r['med_electric_kwh_day']:.1f} kWh/day",
            f"{r['microwave_energy_kwh_day']:.1f} kWh/day",
            f"{r['total_electric_kwh_day']:.1f} kWh/day",
            f"{r['med_thermal_used_kwh_day']:.1f} kWh/day",
            f"{r['electric_kwh_m3']:.2f} kWh/m³",
            f"{r['thermal_kwh_m3']:.2f} kWh/m³",
            f"{r['equivalent_kwh_m3']:.2f} kWh/m³",
            f"{r['electricity_margin_kwh_day']:.1f} kWh/day",
            f"{r['heat_margin_kwh_day']:.1f} kWh/day",
            f"{r['med_recovered_heat_kwh_day']:.1f} kWh/day",
        ],
    })
    st.dataframe(df, use_container_width=True)

with tabs[3]:
    st.header("Cost model")
    df = pd.DataFrame({
        "Cost stream": ["Electricity", "Geothermal heat", "Membrane / maintenance", "Brine handling", "Total"],
        "CHF/day": [
            r["electricity_cost_chf_day"],
            r["heat_cost_chf_day"],
            r["membrane_cost_chf_day"],
            r["brine_cost_chf_day"],
            r["total_cost_chf_day"],
        ],
    })
    st.dataframe(df, use_container_width=True)
    st.metric("Estimated water cost", f"CHF {r['cost_chf_m3']:.2f}/m³")

with tabs[4]:
    st.header("Water quality and reactor-grade readiness")
    df = pd.DataFrame({
        "Metric": [
            "Weighted residual salt before polishing",
            "Estimated residual salt after polishing",
            "Target reactor-grade residual salt",
            "Water purity score",
            "Reactor-grade water readiness",
            "Downstream steam readiness",
        ],
        "Value": [
            f"{r['weighted_residual_salt_ppm']:.2f} ppm",
            f"{r['reactor_feed_ppm_after_polishing']:.2f} ppm",
            f"{target_reactor_ppm:.2f} ppm",
            f"{r['water_purity_score']:.1f}/100",
            f"{r['reactor_grade_readiness']:.1f}/100",
            f"{r['downstream_steam_readiness']:.1f}/100",
        ],
    })
    st.dataframe(df, use_container_width=True)

with tabs[5]:
    st.header("Risk model")
    df = pd.DataFrame({
        "Risk": ["Fouling / scaling", "Corrosion", "Brine handling"],
        "Signal": [r["fouling_risk_pct"], r["corrosion_risk_pct"], r["brine_handling_risk_pct"]],
        "Level": [risk_label(r["fouling_risk_pct"]), risk_label(r["corrosion_risk_pct"]), risk_label(r["brine_handling_risk_pct"])],
    })
    st.dataframe(df, use_container_width=True)
    fig, ax = plt.subplots()
    ax.bar(df["Risk"], df["Signal"])
    ax.set_ylim(0, 100)
    ax.set_ylabel("Risk signal (%)")
    ax.set_title("Process risk signals")
    plt.xticks(rotation=20, ha="right")
    st.pyplot(fig)

with tabs[6]:
    st.header("Export data for V4.3")
    export = {
        "module": "V4.2b Hybrid Geothermal Desalination Simulator",
        "pure_water_m3_day": round(r["pure_total_m3_day"], 2),
        "pure_water_kg_day": round(r["pure_total_m3_day"] * 1000, 2),
        "reactor_feed_ppm_after_polishing": round(r["reactor_feed_ppm_after_polishing"], 2),
        "reactor_grade_readiness": round(r["reactor_grade_readiness"], 1),
        "downstream_steam_readiness": round(r["downstream_steam_readiness"], 1),
        "brine_m3_day": round(r["brine_total_m3_day"], 2),
        "brine_salinity_g_l": round(r["brine_salinity_g_l"], 2),
        "salt_recovery_potential_kg_day": round(r["salt_recovery_potential_kg_day"], 2),
        "electricity_demand_kwh_day": round(r["total_electric_kwh_day"], 2),
        "thermal_heat_used_kwh_day": round(r["med_thermal_used_kwh_day"], 2),
        "recovered_heat_kwh_day": round(r["med_recovered_heat_kwh_day"], 2),
        "electric_kwh_m3": round(r["electric_kwh_m3"], 2),
        "thermal_kwh_m3": round(r["thermal_kwh_m3"], 2),
        "cost_chf_m3": round(r["cost_chf_m3"], 2),
        "process_score": round(r["process_score"], 1),
    }
    st.json(export)
    st.caption("These values are intended to feed V4.3 Steam Preparation & Pressure Feed Simulator.")

with tabs[7]:
    st.header("Validation roadmap")
    st.markdown("""
### Key validation needs

1. RO membrane rejection, pretreatment, pressure and fouling behavior.  
2. Real feed-water chemistry and scaling/corrosion risk.  
3. MED heat-transfer coefficient, condenser performance and distillate quality.  
4. Actual electric energy for pumps, controls and auxiliaries.  
5. Thermal integration with V4.1 geothermal heat and recovered heat.  
6. Brine concentration, salt recovery and disposal pathway.  
7. Final polishing / deionization requirements for reactor-grade water.  
8. Compatibility of produced water with V4.3 steam preparation and V4.4 plasma reactor assumptions.  
""")

st.markdown("---")
st.caption("HydrogenOrg V4.2b is a conceptual engineering simulator. It does not represent certified industrial desalination performance data.")
