
from dataclasses import dataclass
from typing import Dict


@dataclass
class HybridDesalinationInputs:
    seawater_feed_m3_day: float
    inlet_salinity_g_l: float
    geothermal_heat_kwh_day: float
    recovered_heat_kwh_day: float
    electricity_available_kwh_day: float

    ro_share_pct: float
    med_share_pct: float
    microwave_brine_share_pct: float

    ro_specific_energy_kwh_m3: float
    ro_recovery_pct: float
    ro_pretreatment_energy_kwh_m3: float
    ro_residual_salt_ppm: float
    ro_membrane_stress_pct: float

    med_thermal_energy_kwh_m3: float
    med_electric_energy_kwh_m3: float
    med_recovery_pct: float
    med_heat_recovery_pct: float
    med_residual_salt_ppm: float
    med_scaling_risk_pct: float

    microwave_power_kw: float
    microwave_coupling_pct: float
    microwave_brine_water_reduction_pct: float
    brine_salt_recovery_pct: float

    electricity_cost_chf_kwh: float
    geothermal_heat_cost_chf_kwh: float
    membrane_maintenance_chf_m3: float
    brine_handling_chf_m3: float
    target_reactor_grade_ppm: float


def normalize_shares(ro: float, med: float, mw: float):
    total = max(0.001, ro + med + mw)
    return ro / total, med / total, mw / total


def risk_label(value: float) -> str:
    if value < 30:
        return "Low"
    if value < 60:
        return "Medium"
    return "High"


def calculate_refined_hybrid(i: HybridDesalinationInputs) -> Dict[str, float]:
    ro_s, med_s, mw_s = normalize_shares(i.ro_share_pct, i.med_share_pct, i.microwave_brine_share_pct)

    feed_ro = i.seawater_feed_m3_day * ro_s
    feed_med = i.seawater_feed_m3_day * med_s
    feed_mw = i.seawater_feed_m3_day * mw_s

    salt_input_kg_day = i.seawater_feed_m3_day * i.inlet_salinity_g_l

    ro_recovery = max(0.0, min(1.0, i.ro_recovery_pct / 100.0))
    med_recovery = max(0.0, min(1.0, i.med_recovery_pct / 100.0))
    med_heat_rec = max(0.0, min(1.0, i.med_heat_recovery_pct / 100.0))
    mw_coupling = max(0.0, min(1.0, i.microwave_coupling_pct / 100.0))
    mw_brine_reduction = max(0.0, min(1.0, i.microwave_brine_water_reduction_pct / 100.0))
    salt_recovery = max(0.0, min(1.0, i.brine_salt_recovery_pct / 100.0))

    # Reverse Osmosis branch.
    ro_pure = feed_ro * ro_recovery
    ro_brine = max(0.0, feed_ro - ro_pure)
    ro_electric = feed_ro * (i.ro_specific_energy_kwh_m3 + i.ro_pretreatment_energy_kwh_m3)

    # Geothermal MED branch, constrained by available heat.
    med_theoretical_pure = feed_med * med_recovery
    med_required_heat = med_theoretical_pure * i.med_thermal_energy_kwh_m3
    available_heat = max(0.0, i.geothermal_heat_kwh_day + i.recovered_heat_kwh_day)
    med_heat_factor = min(1.0, available_heat / max(med_required_heat, 0.001))
    med_pure = med_theoretical_pure * med_heat_factor
    med_brine = max(0.0, feed_med - med_pure)
    med_thermal_used = med_required_heat * med_heat_factor
    med_electric = feed_med * i.med_electric_energy_kwh_m3
    med_recovered_heat = med_thermal_used * med_heat_rec

    # Microwave branch as brine/support treatment only.
    mw_energy = i.microwave_power_kw * 24.0
    useful_mw_energy = mw_energy * mw_coupling
    brine_to_mw = feed_mw + ro_brine * 0.45 + med_brine * 0.35
    # conservative water-removal equivalent: high thermal cost because it is brine/support, not main desalination
    mw_water_removed = min(brine_to_mw * mw_brine_reduction, useful_mw_energy / 250.0)
    mw_condensed_pure = mw_water_removed * 0.50
    mw_final_brine = max(0.0, brine_to_mw - mw_water_removed)

    pure_total = ro_pure + med_pure + mw_condensed_pure
    brine_total = max(0.0, i.seawater_feed_m3_day - pure_total)
    recovery_pct = pure_total / max(i.seawater_feed_m3_day, 0.001) * 100.0

    electric_total = ro_electric + med_electric + mw_energy
    thermal_total = med_thermal_used
    equivalent_energy = electric_total + thermal_total

    electric_kwh_m3 = electric_total / max(pure_total, 0.001)
    thermal_kwh_m3 = thermal_total / max(pure_total, 0.001)
    equivalent_kwh_m3 = equivalent_energy / max(pure_total, 0.001)

    brine_salinity_g_l = 0.0
    if brine_total > 0:
        brine_salinity_g_l = salt_input_kg_day / brine_total

    brine_concentration_ratio = brine_salinity_g_l / max(i.inlet_salinity_g_l, 0.001)
    salt_recovery_potential = salt_input_kg_day * salt_recovery * min(1.0, brine_concentration_ratio / 2.0)

    # Purity: weighted residual salt ppm, with optional post-polishing signal.
    weighted_ppm = (
        ro_pure * i.ro_residual_salt_ppm
        + med_pure * i.med_residual_salt_ppm
        + mw_condensed_pure * max(i.ro_residual_salt_ppm, i.med_residual_salt_ppm)
    ) / max(pure_total, 0.001)

    # Reactor-grade readiness assumes polishing/deionization can improve by factor if base water is already good.
    polishing_factor = 0.35 if weighted_ppm <= 50 else 0.55 if weighted_ppm <= 150 else 0.75
    reactor_feed_ppm = weighted_ppm * polishing_factor
    purity_score = max(0.0, min(100.0, 100.0 - reactor_feed_ppm / max(i.target_reactor_grade_ppm, 0.001) * 35.0))
    reactor_grade_readiness = max(0.0, min(100.0, purity_score + max(0.0, 60.0 - reactor_feed_ppm) * 0.15))

    electricity_margin = i.electricity_available_kwh_day - electric_total
    heat_margin = available_heat - thermal_total

    electricity_cost = electric_total * i.electricity_cost_chf_kwh
    heat_cost = thermal_total * i.geothermal_heat_cost_chf_kwh
    membrane_cost = ro_pure * i.membrane_maintenance_chf_m3
    brine_cost = brine_total * i.brine_handling_chf_m3
    total_cost = electricity_cost + heat_cost + membrane_cost + brine_cost
    cost_chf_m3 = total_cost / max(pure_total, 0.001)

    fouling_risk = min(100.0, i.ro_membrane_stress_pct * 0.42 + i.med_scaling_risk_pct * 0.32 + brine_concentration_ratio * 8.0 + i.inlet_salinity_g_l * 0.25)
    corrosion_risk = min(100.0, brine_concentration_ratio * 14.0 + i.inlet_salinity_g_l * 0.35 + i.med_scaling_risk_pct * 0.20)
    brine_handling_risk = min(100.0, brine_total / max(i.seawater_feed_m3_day, 0.001) * 55.0 + brine_concentration_ratio * 12.0)

    downstream_steam_readiness = (
        min(100.0, pure_total / max(i.seawater_feed_m3_day * 0.30, 0.001) * 40.0)
        + reactor_grade_readiness * 0.40
        + max(0.0, 100.0 - fouling_risk) * 0.20
    )
    downstream_steam_readiness = max(0.0, min(100.0, downstream_steam_readiness))

    score = 15.0
    if recovery_pct >= 55: score += 16
    elif recovery_pct >= 40: score += 11
    if electric_kwh_m3 <= 8: score += 18
    elif electric_kwh_m3 <= 15: score += 12
    if equivalent_kwh_m3 <= 45: score += 14
    elif equivalent_kwh_m3 <= 80: score += 8
    if electricity_margin >= 0: score += 8
    if heat_margin >= 0: score += 8
    if cost_chf_m3 <= 5: score += 10
    elif cost_chf_m3 <= 10: score += 6
    if reactor_grade_readiness >= 75: score += 8
    if fouling_risk < 55: score += 6
    if salt_recovery_potential > 100: score += 5
    score = max(0.0, min(100.0, score))

    return {
        "feed_ro_m3_day": feed_ro,
        "feed_med_m3_day": feed_med,
        "feed_mw_m3_day": feed_mw,
        "pure_ro_m3_day": ro_pure,
        "pure_med_m3_day": med_pure,
        "pure_microwave_m3_day": mw_condensed_pure,
        "pure_total_m3_day": pure_total,
        "brine_total_m3_day": brine_total,
        "water_recovery_pct": recovery_pct,
        "salt_input_kg_day": salt_input_kg_day,
        "brine_salinity_g_l": brine_salinity_g_l,
        "brine_concentration_ratio": brine_concentration_ratio,
        "salt_recovery_potential_kg_day": salt_recovery_potential,
        "ro_electric_kwh_day": ro_electric,
        "med_electric_kwh_day": med_electric,
        "microwave_energy_kwh_day": mw_energy,
        "total_electric_kwh_day": electric_total,
        "med_thermal_used_kwh_day": thermal_total,
        "med_recovered_heat_kwh_day": med_recovered_heat,
        "equivalent_energy_kwh_day": equivalent_energy,
        "electric_kwh_m3": electric_kwh_m3,
        "thermal_kwh_m3": thermal_kwh_m3,
        "equivalent_kwh_m3": equivalent_kwh_m3,
        "electricity_margin_kwh_day": electricity_margin,
        "heat_margin_kwh_day": heat_margin,
        "weighted_residual_salt_ppm": weighted_ppm,
        "reactor_feed_ppm_after_polishing": reactor_feed_ppm,
        "water_purity_score": purity_score,
        "reactor_grade_readiness": reactor_grade_readiness,
        "fouling_risk_pct": fouling_risk,
        "corrosion_risk_pct": corrosion_risk,
        "brine_handling_risk_pct": brine_handling_risk,
        "downstream_steam_readiness": downstream_steam_readiness,
        "electricity_cost_chf_day": electricity_cost,
        "heat_cost_chf_day": heat_cost,
        "membrane_cost_chf_day": membrane_cost,
        "brine_cost_chf_day": brine_cost,
        "total_cost_chf_day": total_cost,
        "cost_chf_m3": cost_chf_m3,
        "process_score": score,
        "microwave_final_brine_m3_day": mw_final_brine,
    }


def interpretation(r: Dict[str, float]) -> str:
    if r["process_score"] >= 80 and r["reactor_grade_readiness"] >= 75:
        return "Strong refined hybrid pathway. RO carries main water production, geothermal MED uses heat efficiently, and the output is credible for downstream steam preparation after polishing."
    if r["electricity_margin_kwh_day"] < 0:
        return "Electricity demand exceeds available electricity. Reduce RO load, microwave power or increase geothermal power allocation."
    if r["heat_margin_kwh_day"] < 0:
        return "Thermal demand exceeds available geothermal/recovered heat. Reduce MED share or improve heat recovery."
    if r["reactor_grade_readiness"] < 55:
        return "Water output is not yet reactor-grade. Improve RO rejection, polishing or MED quality before feeding the hydrogen branch."
    if r["fouling_risk_pct"] >= 70:
        return "Fouling/scaling risk is high. Improve pretreatment, lower recovery stress, or reduce brine concentration before scale-up."
    return "Promising refined scenario. Optimize cost, water purity, fouling risk and export values before connecting to V4.3."
