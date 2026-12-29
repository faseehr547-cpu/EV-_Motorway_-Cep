"""
Core physics model, feasibility checks, speed sweep, and recommendation engine
for the UET Lahore CEP: Interactive Python-Based Analysis and Optimization of
Electric Vehicle Energy Consumption for Motorway Driving.
"""

from dataclasses import dataclass
import numpy as np
import pandas as pd

MODES_KMH = {
    "Eco": 60.0,
    "Normal": 80.0,
    "Sport": 100.0,
}


@dataclass
class VehicleSpec:
    model: str
    manufacturer: str
    curb_mass_kg: float
    battery_kwh: float
    cd: float
    frontal_area_m2: float
    fr: float = 0.012


@dataclass
class ScenarioInput:
    distance_km: float
    payload_kg: float
    wind_mps: float          # Tailwind > 0, Headwind < 0 (m/s)
    soc_initial: float       # %
    soc_min: float           # %
    max_time_h: float        # hours
    heating_on: bool = False
    eta: float = 0.95
    rho: float = 1.2
    g: float = 9.81


def evaluate_mode(vehicle: VehicleSpec, mode: str, inp: ScenarioInput) -> dict:
    """Evaluate a single driving mode (Eco, Normal, Sport) under given inputs."""
    speed_kmh = MODES_KMH[mode]
    v = speed_kmh / 3.6
    v_rel = max(0.0, v - inp.wind_mps)

    mass_total = vehicle.curb_mass_kg + inp.payload_kg
    f_roll = vehicle.fr * mass_total * inp.g
    f_aero = 0.5 * inp.rho * vehicle.cd * vehicle.frontal_area_m2 * (v_rel ** 2)

    p_aux_w = 1000.0 if inp.heating_on else 210.0
    p_bat_w = ((f_roll + f_aero) * v) / inp.eta + p_aux_w
    p_bat_kw = p_bat_w / 1000.0

    time_h = inp.distance_km / speed_kmh
    e_trip_kwh = p_bat_kw * time_h
    e_100_kwh = (e_trip_kwh / inp.distance_km) * 100.0

    e_avail_kwh = vehicle.battery_kwh * (inp.soc_initial / 100.0)
    range_total_km = (e_avail_kwh / e_100_kwh) * 100.0 if e_100_kwh > 0 else np.inf

    usable_soc_span = max(0.0, inp.soc_initial - inp.soc_min)
    range_usable_km = (vehicle.battery_kwh * usable_soc_span / e_100_kwh) if e_100_kwh > 0 else np.inf

    soc_final_raw = inp.soc_initial - (e_trip_kwh / vehicle.battery_kwh) * 100.0
    soc_sufficient = soc_final_raw >= inp.soc_min
    time_ok = time_h <= inp.max_time_h
    feasible = soc_sufficient and time_ok

    return {
        "model": vehicle.model,
        "mode": mode,
        "speed_kmh": speed_kmh,
        "v_mps": v,
        "v_rel_mps": v_rel,
        "mass_total_kg": mass_total,
        "f_roll_n": f_roll,
        "f_aero_n": f_aero,
        "p_aux_w": p_aux_w,
        "p_bat_kw": p_bat_kw,
        "e_100_kwh": e_100_kwh,
        "e_trip_kwh": e_trip_kwh,
        "e_avail_kwh": e_avail_kwh,
        "range_total_km": range_total_km,
        "range_usable_km": range_usable_km,
        "time_h": time_h,
        "soc_final_raw": soc_final_raw,
        "soc_final_display": max(0.0, soc_final_raw),
        "insufficient_soc": not soc_sufficient,
        "time_ok": time_ok,
        "feasible": feasible,
    }


def recommend_mode(vehicle: VehicleSpec, inp: ScenarioInput):
    """Compare Eco, Normal, Sport and return the lowest-energy feasible mode."""
    rows = [evaluate_mode(vehicle, m, inp) for m in MODES_KMH]
    df = pd.DataFrame(rows)
    feasible_df = df[df["feasible"]]
    if feasible_df.empty:
        return None, df
    best = feasible_df.sort_values("e_trip_kwh", ascending=True).iloc[0]
    return best["mode"], df


def speed_sweep(vehicle: VehicleSpec, inp: ScenarioInput, speeds_kmh=None) -> pd.DataFrame:
    """Compute energy consumption (kWh/100km) and range (km) across a speed range."""
    if speeds_kmh is None:
        speeds_kmh = np.linspace(40.0, 140.0, 51)
    p_aux_w = 1000.0 if inp.heating_on else 210.0
    mass_total = vehicle.curb_mass_kg + inp.payload_kg
    f_roll = vehicle.fr * mass_total * inp.g

    out = []
    for s in speeds_kmh:
        v = s / 3.6
        v_rel = max(0.0, v - inp.wind_mps)
        f_aero = 0.5 * inp.rho * vehicle.cd * vehicle.frontal_area_m2 * (v_rel ** 2)
        p_bat_kw = (((f_roll + f_aero) * v) / inp.eta + p_aux_w) / 1000.0
        e_100 = (p_bat_kw / s) * 100.0
        e_avail = vehicle.battery_kwh * (inp.soc_initial / 100.0)
        rng = (e_avail / e_100) * 100.0 if e_100 > 0 else np.nan
        usable_span = max(0.0, inp.soc_initial - inp.soc_min)
        rng_usable = (vehicle.battery_kwh * usable_span / e_100) if e_100 > 0 else np.nan
        out.append({
            "speed_kmh": s,
            "p_bat_kw": p_bat_kw,
            "e_100_kwh": e_100,
            "range_total_km": rng,
            "range_usable_km": rng_usable,
        })
    return pd.DataFrame(out)
