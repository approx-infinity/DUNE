# 23-State ODE System & Numerical Solver

Solving all coupled reactor physics in real time requires handling **stiff differential equations**, **19 orders of magnitude in variable scale**, and **smooth GUI responsiveness** simultaneously.

---

## The 23-Element State Vector `S`

DUNE packs every physical state variable into a single NumPy array `S` of length 23:

| Indices | Variables | Units | Physics Subsystem |
|---|---|---|---|
| `S[0]` | $n$ | $\text{n/cm}^3$ | Prompt neutron density |
| `S[1:7]` | $C_1 \dots C_6$ | $\text{atoms/cm}^3$ | 6 delayed neutron precursor groups |
| `S[7]` | $T_f$ | $\text{K}$ | Lumped $\text{UO}_2$ fuel temperature |
| `S[8]` | $T_c$ | $\text{K}$ | Lumped pressurized water coolant temperature |
| `S[9]` | $h$ | $\%$ | Control rod % withdrawn (`0%` = inserted, `100%` = out) |
| `S[10:12]` | $I_{135}, Xe_{135}$ | $\text{atoms/cm}^3$ | Iodine–Xenon decay chain |
| `S[12:15]` | $Nd_{149}, Pm_{149}, Sm_{149}$ | $\text{atoms/cm}^3$ | Neodymium–Promethium–Samarium chain |
| `S[15:19]` | $N_{235}, N_{238}, N_{239\text{Pu}}, N_{\text{FP}}$ | $\text{atoms/cm}^3$ | Fuel isotopes & lumped fission products |
| `S[19]` | $B$ | $\text{MWd/kgU}$ | Cumulative core burnup |
| `S[20:23]` | $D_1, D_2, D_3$ | $\text{W}$ | 3 post-SCRAM decay-heat groups |

---

## Why the System Is Stiff

An ODE system is **stiff** when it couples ultra-fast relaxation modes with ultra-slow ones:

- **Fastest eigenvalue**: $\frac{\beta}{\Lambda} = \frac{0.0065}{10^{-4}\text{ s}} = 65\text{ s}^{-1}$ (prompt neutron relaxation $\sim 15\text{ ms}$).
- **Slowest eigenvalue**: $\lambda_{\text{Pm}} = 1.46 \times 10^{-6}\text{ s}^{-1}$ (Promethium-149 half-life $\approx 53.1\text{ hr}$) and multi-month fuel depletion.

A standard explicit solver (Euler or fixed-step RK4) would go unstable at any step larger than $\sim 20\text{ ms}$—even when power is completely steady.

### How `scipy.integrate.odeint` (LSODA) Solves It

DUNE integrates `reactorSystem()` using **`odeint`**, wrapping the adaptive Fortran **LSODA** solver:

1. **Automatic Stiffness Switching**: LSODA uses **Adams** (explicit, fast) when non-stiff and automatically switches to **BDF** (implicit Backward Differentiation Formula) when stiff modes dominate.
2. **Zero-Allocation Vectorized RHS**: All 23 derivatives are evaluated inside a single function [`reactorSystem()`](https://github.com/approx-infinity/DUNE/blob/main/src/dune/reactorPhysics.py) returning a contiguous `np.empty(23)` array to minimize Python overhead.

---

## Component-Scaled Absolute Tolerance (`atol`)

Notice the extreme numerical range inside `S`:

- Fertile fuel density: $N_{238} \approx 2.21 \times 10^{22}\text{ atoms/cm}^3$
- Neutrons / burnup: $n$ or $B$ can range from $10^{-6}$ to $10^{11}$

Passing a scalar `atol = 1e-8` forces LSODA to resolve $2.21 \times 10^{22} \pm 10^{-8}$ (**30 significant digits**), exceeding IEEE-754 `float64` precision (~16 digits) and causing step-size stalls. DUNE avoids this in [`DUNEReactor._singleStep()`](https://github.com/approx-infinity/DUNE/blob/main/src/dune/reactor.py) with **component-wise tolerance scaling**:

```python
atol = np.maximum(1e-8 * np.abs(self.S), 1e-6)
self.S = integrate.odeint(
    reactorSystem,
    self.S,
    step_span,
    args=(self.hrate, dt, self.mdotC),
    rtol=1e-6,
    atol=atol,
    mxstep=2000,
)[-1]
```

Every state variable receives a physically proportional error budget across all 19 orders of magnitude.

---

## Operator Splitting, Substepping & Threading

To keep controllers stable at `1000x` while rendering smoothly at `4 Hz`, DUNE separates simulation integration from GUI redrawing:

<figure class="dune-figure" markdown="1">

![DUNE Solver Pipeline and Threading Architecture](../assets/solver-pipeline.svg)

<figcaption markdown="1">
<strong>Figure 1 — Background Solver Pipeline, Substepping, and Thread-Safe GUI Updates.</strong> Each simulation tick subdivides <code>speedMultiplier * base_tstep</code> into 1–4 substeps under <code>_sim_lock</code> while the GUI refreshes KPI cards and persistent Matplotlib artists on a separate timer.
</figcaption>

</figure>

- **Time-Acceleration (`1x` to `1000x`)**: `base_tstep = 0.005 s` scales by `speedMultiplier` and splits into `1` (`1x`), `2` (`10x`), or `4` (`100x` / `1000x`) substeps so `__rodCtrl`, `__controlCoolantRate`, and `__controlPID` remain stable even at `1000x` (`5.0 s` simulated per tick).
- **Non-Blocking UI**: `_sim_worker` runs off the `wxPython` main thread, and `draw_plot()` updates persistent Matplotlib `Line2D` artists (`set_data`) rather than rebuilding axes every frame.
