# How Everything Couples Together

A nuclear reactor is **not** a collection of independent equations—it is a **closed-loop coupled dynamical system**. Moving a control rod by `2%` or changing coolant flow triggers simultaneous responses across neutronics, heat transfer, fission product poisons, and fuel composition, all of which feed back into **total reactivity** $\rho$.

!!! abstract "What You Will Learn"
    - How reactivity drives neutron density, thermal power, temperatures, poisons, and burnup in one unified loop.
    - Why negative fuel Doppler ($\alpha_F < 0$) and moderator ($\alpha_M < 0$) feedback make the core inherently self-regulating.
    - Why reactor timescales span **9 orders of magnitude**, requiring an implicit stiff ODE solver.

---

## Master Coupling Flowchart

Trace the forward chain from **Control Rod Position** through **Neutronics**, **Thermal-Hydraulics**, **Poisons**, and **Burnup**—and follow the feedback arrows returning to **Total Reactivity**:

<figure class="dune-figure" markdown="1">

![Master Coupling Loop Diagram](../assets/coupling-loop.svg)

<figcaption markdown="1">
<strong>Figure 1 — Closed-Loop Physics Coupling in DUNE.</strong> Green/blue paths trace forward energy and isotope generation; dashed red/purple feedback lines return temperature, poison, and burnup reactivity terms back to total reactivity $\rho_D$.
</figcaption>

</figure>

---

## The Reactivity Balance Equation

At every instant in time, [`rho()`](https://github.com/approx-infinity/DUNE/blob/main/src/dune/reactorPhysics.py) sums **six physical reactivity contributions** measured in **Dollars** (denoted $\rho_D = \Delta k / (k \beta)$, where `1.00 $` equals one delayed-neutron fraction $\beta$):

$$\rho_D = \rho_{\text{rod}}(h) + \rho_{\text{fuel}}(T_f) + \rho_{\text{coolant}}(T_c) + \rho_{\text{Xe}}(X) + \rho_{\text{Sm}}(Sm) + \rho_{\text{burnup}}(N_{235}, N_{239}, N_{\text{FP}})$$

| Term | Typical Range | Timescale | Physical Mechanism |
|---|---|---|---|
| $\rho_{\text{rod}}(h)$ | `-5.0 $` to `+5.0 $` | Seconds | Core excess reactivity (`+5.0 $`) minus sinusoidal control rod worth (`0–10 $`). |
| $\rho_{\text{fuel}}(T_f)$ | $\le 0$ above $T_{\text{in}}$ | Seconds | **Doppler broadening** in U-238 captures more resonance neutrons as fuel heats ($\alpha_F = -2.0\text{ pcm/K}$). |
| $\rho_{\text{coolant}}(T_c)$ | $\le 0$ above $T_{\text{in}}$ | Seconds–Minutes | **Moderator density effect**: warmer water expands and moderates fewer neutrons ($\alpha_M = -3.0\text{ pcm/K}$). |
| $\rho_{\text{Xe}}(X)$ | $\le 0$ | Hours | **Xenon-135** parasitic thermal neutron absorption ($\sigma_{aX} = 2.6 \times 10^6\text{ barns}$). |
| $\rho_{\text{Sm}}(Sm)$ | $\le 0$ | Days | **Samarium-149** stable fission-product absorption ($\sigma_{aSm} = 40{,}800\text{ barns}$). |
| $\rho_{\text{burnup}}$ | Usually $< 0$ | Days–Months | Combined reactivity of U-235 depletion, Pu-239 breeding, and fission-product buildup. |

---

## Why Negative Feedback Makes a Reactor Self-Regulating

Suppose the reactor is steady and you **withdraw the control rod slightly** ($\rho_{\text{rod}}$ turns positive):

1. **Positive reactivity** ($\rho_D > 0$) causes neutron population $n(t)$ and fission power $Q_{\text{fission}}$ to rise.
2. **Fuel and coolant heat up**: $T_f$ climbs rapidly, followed by coolant temperature $T_c$.
3. **Thermal feedback responds**: $\alpha_F (T_f - T_{\text{in}}) + \alpha_M (T_c - T_{\text{in}})$ adds negative reactivity.
4. **New steady state**: Total reactivity returns cleanly to $\rho_D = 0$ at a higher equilibrium thermal power.

!!! note "Inherent Safety Principle"
    Because both $\alpha_F < 0$ and $\alpha_M < 0$, a power increase automatically inserts **negative reactivity** that arrests the transient—as long as temperatures remain below the automatic SCRAM limits ($T_f \le 1700\text{ K}$, $T_c \le 700\text{ K}$).

Conversely, if **coolant flow drops** suddenly:

1. Convective heat transfer $h \cdot A_c (T_f - T_c)$ drops because $h \propto \dot{m}_c^{0.8}$.
2. Both $T_c$ and $T_f$ rise.
3. Negative $\alpha_F$ and $\alpha_M$ feedback automatically **reduces reactor power** to match the reduced cooling capacity.

---

## Timescale Separation Across Reactor Physics

A fundamental challenge in nuclear engineering is that coupled processes span **12 orders of magnitude in time**—from $10^{-4}\text{ s}$ prompt neutrons to multi-year uranium depletion:

<figure class="dune-figure" markdown="1">

![Reactor Physics Timescales Diagram](../assets/timescales.svg)

<figcaption markdown="1">
<strong>Figure 2 — Reactor Physics Timescale Hierarchy.</strong> Use DUNE's <code>1x / 10x / 100x / 1000x</code> speed selector to observe fast kinetics at <code>1x</code> and multi-hour Xenon or burnup transients at <code>1000x</code>.
</figcaption>

</figure>
