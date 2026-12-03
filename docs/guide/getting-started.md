# Getting Started & GUI Guide

## Installation

### Prerequisites
- Python **3.9 or higher**
- Core dependencies: `numpy`, `scipy`, `matplotlib`, `wxPython`, `pyserial`

```bash
git clone https://github.com/approx-infinity/DUNE.git
cd DUNE
pip install -e .
```

### Launching DUNE
Run the installed console entry point:
```bash
dune
```
Or launch as a Python module:
```bash
python -m dune
```

---

## GUI Overview

1. **Top Header Bar**:
   - **Reactor Status Pill**: Live indicator (`Subcritical`, `Critical`, `Supercritical`, `SCRAM Active`) and simulation clock (`Time: ...`).
   - **Arduino & Optional CSV**: Hardware status (`Online` / `Offline`) and **CSV: Off / CSV: Rec** toggle button (`Ctrl+L`). CSV files are only written when enabled, saved to `SimulationData/reactor_sim_YYYY-MM-DD_HH-MM-SS.csv`.
   - **Speed Selector (`1x | 10x | 100x | 1000x`)**: Accelerates simulation time for studying slow Xenon, Samarium, and Burnup transients.
   - **Pause / SCRAM**: Freezes simulation or triggers emergency rod insertion (`Reset SCRAM` to unlock).

2. **5-Card Telemetry Strip**:
   - Live readouts for **Thermal Power** (plus post-SCRAM decay heat), **Reactivity ($)**, **Fuel Temperature** (with `1700 K` safety bar), **Coolant Temperature** (with flow rate & `700 K` safety bar), and **Xenon-135 / Burnup**.

3. **Left Control Sidebar**:
   - **Control Rod Bank**: Drag directly on the interactive reactor core schematic (Cherenkov blue glow intensifies with power) or type a `%` setpoint and click **Set**.
   - **Control Systems**: Enable **PID** power setpoint control (`MW`), toggle **Auto / Manual** coolant mass flow (`kg/s`), or inject a **Prompt Jump (+2% Rod)** reactivity step.
   - **Isotope Inventory**: Live concentrations for neutrons, decay heat, `Sm-149`, burnup, `U-235`, `U-238`, `Pu-239`, and fission products.

4. **Multi-View Telemetry Plots**:
   - Switch between **`All 6`**, **`Core`** (Power, Reactivity, Temperatures, Poisons), and **`Burnup`** views.
   - Use **Reset**, **Pan**, **Zoom**, **Export PNG**, and the **History Window** slider to inspect transients.

---

## Arduino Hardware-in-the-Loop (Optional)

Upload `arduino/reactorSketch/reactorSketch.ino` to an Arduino board and connect via USB before launching `dune`. DUNE scans serial ports at `9600` baud and streams non-blocking updates on a background thread:

| Command | Range | Physical Hardware |
|---|---|---|
| `r<val>` | `5–140` | Servo motor angle (control rod bank) |
| `p<val>` | `0–250` | Blue RGB LED PWM brightness (power) |
| `c<val>` | `20–180` | Coolant pump motor PWM speed |
| `s<val>` | `0` or `1` | Red RGB LED (SCRAM alarm) |
