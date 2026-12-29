# EV Motorway Energy Consumption & Range Optimizer

Interactive Python/Streamlit application for the UET Lahore 3rd-Semester CEP (*Introduction to Computer Programming for Data Science*).

## Files
- `app.py` — Streamlit GUI (Sections A–D: Inputs, Results, Interactive Visualizations, Engineering Recommendation)
- `ev_model.py` — Core physics engine (`F_roll`, `F_aero`, `P_bat`, energy, range, SOC, feasibility)
- `ev_dataset.csv` — EV specifications dataset (includes PDF baseline dummy row + real EVs)
- `run_scenarios.py` — Batch script that exports the 72 mandatory scenarios to CSV for your report
- `requirements.txt` — Python dependencies

## How to Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

To generate the mandatory scenario table for your technical report:
```bash
python run_scenarios.py
```
