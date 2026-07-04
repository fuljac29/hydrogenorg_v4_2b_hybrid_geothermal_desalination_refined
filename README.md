# HydrogenOrg V4.2b — Hybrid Geothermal Desalination Simulator

Integrated Engineering Phase — Module 2 Refined.

This version refines the V4.2 Hybrid simulator by adding:

- electric kWh/m3
- thermal kWh/m3
- equivalent kWh/m3
- estimated cost CHF/m3
- water purity score
- reactor-grade water readiness
- fouling / scaling risk
- corrosion risk
- brine handling risk
- downstream steam readiness for V4.3

## Architecture

- Reverse Osmosis: main pure-water production
- Geothermal MED: heat-driven complementary water production
- Microwave treatment: brine/support module, not main evaporation engine

## Run locally

```powershell
pip install -r requirements.txt
streamlit run app.py
```

## Next module

V4.3 — Steam Preparation & Pressure Feed Simulator

## Disclaimer

This simulator is conceptual and does not represent certified industrial desalination performance data.
