"""
Batch script for the mandatory CEP scenario matrix:
2 EV models x 3 driving modes x 2 wind conditions x 3 passenger loads x 2 initial SOCs.
Exports 'mandatory_scenarios_results.csv' for use in the 10-15 page technical report.
"""

import pandas as pd
from ev_model import MODES_KMH, ScenarioInput, VehicleSpec, evaluate_mode


def main():
    df_v = pd.read_csv("ev_dataset.csv")
    selected_models = ["MG4 EV Standard", "BYD Atto 3 Standard"]
    vehicles = []
    for m in selected_models:
        r = df_v[df_v["model"] == m].iloc[0]
        vehicles.append(
            VehicleSpec(
                model=str(r["model"]),
                manufacturer=str(r["manufacturer"]),
                curb_mass_kg=float(r["curb_mass_kg"]),
                battery_kwh=float(r["battery_kwh"]),
                cd=float(r["cd"]),
                frontal_area_m2=float(r["frontal_area_m2"]),
                fr=float(r["fr"]),
            )
        )

    distance_km = 250.0
    max_time_h = 3.5
    soc_min = 15.0
    winds = {"No Wind (0 m/s)": 0.0, "Headwind (-5 m/s)": -5.0}
    loads = {"2 Passengers (150 kg)": 150.0, "3 Passengers (225 kg)": 225.0, "4 Passengers (300 kg)": 300.0}
    initial_socs = [80.0, 100.0]

    records = []
    for v in vehicles:
        for w_label, w_val in winds.items():
            for l_label, l_val in loads.items():
                for soc0 in initial_socs:
                    inp = ScenarioInput(
                        distance_km=distance_km,
                        payload_kg=l_val,
                        wind_mps=w_val,
                        soc_initial=soc0,
                        soc_min=soc_min,
                        max_time_h=max_time_h,
                        heating_on=False,
                    )
                    for mode in MODES_KMH:
                        res = evaluate_mode(v, mode, inp)
                        records.append({
                            "EV Model": v.model,
                            "Wind": w_label,
                            "Loading": l_label,
                            "Initial SOC (%)": soc0,
                            "Mode": mode,
                            "Speed (km/h)": res["speed_kmh"],
                            "F_roll (N)": round(res["f_roll_n"], 2),
                            "F_aero (N)": round(res["f_aero_n"], 2),
                            "P_bat (kW)": round(res["p_bat_kw"], 2),
                            "kWh/100 km": round(res["e_100_kwh"], 2),
                            "Trip Energy (kWh)": round(res["e_trip_kwh"], 2),
                            "Time (h)": round(res["time_h"], 2),
                            "Final SOC (%)": round(res["soc_final_raw"], 2),
                            "Feasible": res["feasible"],
                        })

    out_df = pd.DataFrame(records)
    out_df.to_csv("mandatory_scenarios_results.csv", index=False)
    print(f"Saved {len(out_df)} scenarios to mandatory_scenarios_results.csv")


if __name__ == "__main__":
    main()
