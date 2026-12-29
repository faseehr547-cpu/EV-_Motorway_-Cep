"""
Interactive Streamlit Application:
EV Motorway Energy Consumption & Driving Strategy Optimizer
UET Lahore - 3rd Semester ICP for Data Science (CEP 2026)
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ev_model import (
    MODES_KMH,
    ScenarioInput,
    VehicleSpec,
    evaluate_mode,
    recommend_mode,
    speed_sweep,
)

st.set_page_config(
    page_title="EV Motorway Energy & Range Optimizer",
    page_icon="⚡",
    layout="wide",
)


@st.cache_data
def load_vehicles(path: str = "ev_dataset.csv") -> pd.DataFrame:
    return pd.read_csv(path)


df_vehicles = load_vehicles()

DEFAULTS = {
    "model": df_vehicles["model"].iloc[0],
    "mode": "Normal",
    "distance_km": 250.0,
    "payload_kg": 150.0,
    "max_time_h": 3.5,
    "soc_initial": 80.0,
    "wind_mps": 0.0,
    "soc_min": 15.0,
    "heating_on": False,
}

for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

st.title("⚡ EV Motorway Energy Consumption & Driving Strategy Optimizer")
st.caption(
    "Interactive Python-based analysis tool implementing the simplified Wang et al. (2018) "
    "vehicle dynamics and battery energy model."
)

# -------------------------------------------------------------------------
# Section A: Vehicle and Operating Inputs
# -------------------------------------------------------------------------
with st.sidebar:
    st.header("Section A: Vehicle & Operating Inputs")

    model_name = st.selectbox(
        "Select EV Model",
        df_vehicles["model"].tolist(),
        key="model",
    )
    row = df_vehicles[df_vehicles["model"] == model_name].iloc[0]
    vehicle = VehicleSpec(
        model=str(row["model"]),
        manufacturer=str(row["manufacturer"]),
        curb_mass_kg=float(row["curb_mass_kg"]),
        battery_kwh=float(row["battery_kwh"]),
        cd=float(row["cd"]),
        frontal_area_m2=float(row["frontal_area_m2"]),
        fr=float(row["fr"]),
    )

    with st.expander("Selected Vehicle Specifications", expanded=True):
        st.markdown(
            f"- **Manufacturer:** {vehicle.manufacturer}\n"
            f"- **Battery Capacity:** {vehicle.battery_kwh:.1f} kWh\n"
            f"- **Curb Mass:** {vehicle.curb_mass_kg:.0f} kg\n"
            f"- **Drag Coefficient ($C_d$):** {vehicle.cd:.2f}\n"
            f"- **Frontal Area ($A_f$):** {vehicle.frontal_area_m2:.2f} m²\n"
            f"- **Rolling Resistance ($f_r$):** {vehicle.fr:.3f}"
        )

    mode = st.radio(
        "Driving Mode (Constant Speed)",
        list(MODES_KMH.keys()),
        format_func=lambda m: f"{m} ({MODES_KMH[m]:.0f} km/h)",
        key="mode",
    )

    distance_km = st.number_input(
        "Journey Distance (km)",
        min_value=10.0,
        max_value=1200.0,
        step=10.0,
        key="distance_km",
    )
    payload_kg = st.number_input(
        "Passenger & Luggage Mass (kg)",
        min_value=0.0,
        max_value=800.0,
        step=25.0,
        key="payload_kg",
    )
    max_time_h = st.number_input(
        "Maximum Journey Time (hours)",
        min_value=0.5,
        max_value=24.0,
        step=0.25,
        key="max_time_h",
    )

    soc_initial = st.slider(
        "Initial Battery SOC (%)",
        min_value=10.0,
        max_value=100.0,
        step=1.0,
        key="soc_initial",
    )
    wind_mps = st.slider(
        "Longitudinal Wind Speed (m/s) [-Headwind / +Tailwind]",
        min_value=-15.0,
        max_value=15.0,
        step=0.5,
        key="wind_mps",
    )
    soc_min = st.slider(
        "Minimum Arrival SOC (%)",
        min_value=5.0,
        max_value=50.0,
        step=1.0,
        key="soc_min",
    )
    heating_on = st.checkbox(
        "Cabin Heating Active (1000 W vs 210 W)",
        key="heating_on",
    )

    col_calc, col_reset = st.columns(2)
    with col_calc:
        st.button("Calculate", type="primary", use_container_width=True)
    with col_reset:
        if st.button("Reset", use_container_width=True):
            for k, v in DEFAULTS.items():
                st.session_state[k] = v
            st.rerun()

inp = ScenarioInput(
    distance_km=distance_km,
    payload_kg=payload_kg,
    wind_mps=wind_mps,
    soc_initial=soc_initial,
    soc_min=soc_min,
    max_time_h=max_time_h,
    heating_on=heating_on,
)

res = evaluate_mode(vehicle, mode, inp)
best_mode, mode_df = recommend_mode(vehicle, inp)

# -------------------------------------------------------------------------
# Section B: Energy Calculation Results
# -------------------------------------------------------------------------
st.header("Section B: Energy Calculation Results")

b1, b2, b3, b4, b5 = st.columns(5)
b1.metric("Rolling Resistance", f"{res['f_roll_n']:.1f} N")
b2.metric("Aerodynamic Drag", f"{res['f_aero_n']:.1f} N")
b3.metric("Battery Power", f"{res['p_bat_kw']:.2f} kW")
b4.metric("Energy Consumption", f"{res['e_100_kwh']:.2f} kWh/100 km")
b5.metric("Journey Time", f"{res['time_h']:.2f} h")

b6, b7, b8, b9 = st.columns(4)
b6.metric("Total Trip Energy", f"{res['e_trip_kwh']:.2f} kWh")
b7.metric("Estimated Range (Total)", f"{res['range_total_km']:.1f} km")
b8.metric("Remaining Battery SOC", f"{res['soc_final_raw']:.1f}%")
b9.metric("Trip Feasibility", "✅ Feasible" if res["feasible"] else "❌ Not Feasible")

if res["insufficient_soc"]:
    st.error(
        f"**Insufficient SOC:** Final SOC ({res['soc_final_raw']:.1f}%) falls below the "
        f"minimum arrival SOC ({soc_min:.1f}%)."
    )
if not res["time_ok"]:
    st.warning(
        f"**Time Constraint Exceeded:** Journey time ({res['time_h']:.2f} h) exceeds "
        f"the maximum allowed time ({max_time_h:.2f} h)."
    )

# -------------------------------------------------------------------------
# Section C: Interactive Visualizations
# -------------------------------------------------------------------------
st.header("Section C: Interactive Visualizations")
sweep_df = speed_sweep(vehicle, inp)

c1, c2 = st.columns(2)
with c1:
    fig_e = px.line(
        sweep_df,
        x="speed_kmh",
        y="e_100_kwh",
        title="Energy Consumption vs. Speed",
        labels={"speed_kmh": "Speed (km/h)", "e_100_kwh": "Energy Consumption (kWh/100 km)"},
    )
    fig_e.add_vline(
        x=res["speed_kmh"],
        line_dash="dot",
        line_color="orange",
        annotation_text=f"{mode} ({res['speed_kmh']:.0f} km/h)",
    )
    st.plotly_chart(fig_e, use_container_width=True)

with c2:
    fig_r = px.line(
        sweep_df,
        x="speed_kmh",
        y="range_total_km",
        title="Estimated Driving Range vs. Speed",
        labels={"speed_kmh": "Speed (km/h)", "range_total_km": "Estimated Range (km)"},
    )
    fig_r.add_vline(
        x=res["speed_kmh"],
        line_dash="dot",
        line_color="orange",
        annotation_text=f"{mode}",
    )
    st.plotly_chart(fig_r, use_container_width=True)

c3, c4 = st.columns(2)
with c3:
    dist_grid = np.linspace(0.0, distance_km, 50)
    soc_curve = soc_initial - (dist_grid / distance_km) * (res["e_trip_kwh"] / vehicle.battery_kwh) * 100.0
    fig_soc = go.Figure()
    fig_soc.add_trace(
        go.Scatter(x=dist_grid, y=soc_curve, mode="lines", name=f"{mode} SOC", line=dict(width=3))
    )
    fig_soc.add_hline(
        y=soc_min,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Min SOC ({soc_min:.0f}%)",
    )
    fig_soc.update_layout(
        title="Battery SOC vs. Distance",
        xaxis_title="Distance (km)",
        yaxis_title="Battery SOC (%)",
    )
    st.plotly_chart(fig_soc, use_container_width=True)

with c4:
    plot_df = mode_df[["mode", "e_trip_kwh", "time_h", "soc_final_raw"]].rename(
        columns={
            "e_trip_kwh": "Trip Energy (kWh)",
            "time_h": "Time (h)",
            "soc_final_raw": "Final SOC (%)",
        }
    )
    melted = plot_df.melt(id_vars="mode", var_name="Metric", value_name="Value")
    fig_modes = px.bar(
        melted,
        x="mode",
        y="Value",
        color="Metric",
        barmode="group",
        title="Driving Mode Comparison (Eco / Normal / Sport)",
        labels={"mode": "Driving Mode"},
    )
    st.plotly_chart(fig_modes, use_container_width=True)

st.subheader("EV Model Comparison (Current Operating Conditions)")
comp_rows = []
for _, r in df_vehicles.iterrows():
    v_spec = VehicleSpec(
        model=str(r["model"]),
        manufacturer=str(r["manufacturer"]),
        curb_mass_kg=float(r["curb_mass_kg"]),
        battery_kwh=float(r["battery_kwh"]),
        cd=float(r["cd"]),
        frontal_area_m2=float(r["frontal_area_m2"]),
        fr=float(r["fr"]),
    )
    v_res = evaluate_mode(v_spec, mode, inp)
    comp_rows.append({
        "EV Model": v_spec.model,
        "Battery (kWh)": v_spec.battery_kwh,
        "kWh/100 km": round(v_res["e_100_kwh"], 2),
        "Trip Energy (kWh)": round(v_res["e_trip_kwh"], 2),
        "Total Range (km)": round(v_res["range_total_km"], 1),
        "Final SOC (%)": round(v_res["soc_final_raw"], 1),
        "Feasible": "Yes" if v_res["feasible"] else "No",
    })
comp_df = pd.DataFrame(comp_rows)

cc1, cc2 = st.columns([1.2, 1.0])
with cc1:
    st.dataframe(comp_df, use_container_width=True, hide_index=True)
with cc2:
    fig_comp = px.bar(
        comp_df,
        x="EV Model",
        y="kWh/100 km",
        title=f"Energy Efficiency Comparison ({mode} Mode)",
        color="EV Model",
    )
    fig_comp.update_layout(showlegend=False)
    st.plotly_chart(fig_comp, use_container_width=True)

# -------------------------------------------------------------------------
# Section D: Engineering Recommendation
# -------------------------------------------------------------------------
st.header("Section D: Engineering Recommendation")

display_modes = mode_df[[
    "mode", "speed_kmh", "p_bat_kw", "e_100_kwh", "e_trip_kwh", "time_h", "soc_final_raw", "feasible"
]].rename(columns={
    "mode": "Mode",
    "speed_kmh": "Speed (km/h)",
    "p_bat_kw": "Power (kW)",
    "e_100_kwh": "kWh/100 km",
    "e_trip_kwh": "Trip Energy (kWh)",
    "time_h": "Time (h)",
    "soc_final_raw": "Final SOC (%)",
    "feasible": "Feasible",
})
st.dataframe(display_modes.round(2), use_container_width=True, hide_index=True)

if best_mode is None:
    st.error(
        "**No feasible driving strategy found.** None of the three modes satisfy both "
        "the minimum arrival SOC and maximum journey time constraints. Consider raising "
        "initial SOC, turning off cabin heating, reducing payload, or planning a charging stop."
    )
else:
    best_row = mode_df[mode_df["mode"] == best_mode].iloc[0]
    st.success(
        f"**Recommended Strategy: {best_mode} Mode ({best_row['speed_kmh']:.0f} km/h)** — "
        f"It achieves the lowest trip energy consumption among feasible options "
        f"(**{best_row['e_trip_kwh']:.2f} kWh**, **{best_row['e_100_kwh']:.2f} kWh/100 km**), "
        f"completes the {distance_km:.0f} km trip in **{best_row['time_h']:.2f} h** "
        f"(limit: {max_time_h:.2f} h), and arrives with **{best_row['soc_final_raw']:.1f}% SOC** "
        f"(minimum: {soc_min:.1f}%)."
    )
