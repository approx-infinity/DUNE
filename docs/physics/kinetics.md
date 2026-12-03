# Neutron Point Kinetics

Point kinetics treats the entire reactor core as a single spatially averaged region and tracks how the **neutron population density** $n(t)$ and **six delayed-neutron precursor groups** $C_1(t)\dots C_6(t)$ evolve over time.

---

## Prompt vs. Delayed Neutrons

When a $\text{U-235}$ nucleus fissions, roughly **99.35%** of neutrons are emitted almost instantaneously (**prompt neutrons**, generation time $\Lambda = 10^{-4}\text{ s}$). Only **0.65%** ($\beta \approx 0.006502$) are emitted **seconds later** following the $\beta$-decay of fission-fragment **delayed neutron precursors** $C_i$.

<figure class="dune-figure" markdown="1">

![Six-Group Point Kinetics Mechanism](../assets/kinetics-diagram.svg)

<figcaption markdown="1">
<strong>Figure 1 — Prompt vs. Delayed Neutron Pathways.</strong> Delayed precursors $C_1\dots C_6$ stretch the effective neutron generation time from $10^{-4}\text{ s}$ to roughly $0.1\text{ s}$, making mechanical reactor control possible.
</figcaption>

</figure>

!!! info "Why Delayed Neutrons Make Control Possible"
    If all neutrons were prompt, $\Lambda = 10^{-4}\text{ s}$ would cause power to multiply thousands of times in milliseconds for even tiny reactivity insertions. Delayed neutrons slow reactor response to human and mechanical timescales—provided reactivity remains below **one dollar** ($\rho_D < 1.00$, i.e., $\rho < \beta$).

---

## Governing Equations in DUNE

Inside [`dndt()`](https://github.com/approx-infinity/DUNE/blob/main/src/dune/reactorPhysics.py), DUNE converts reactivity in **Dollars** ($\rho_D$, where `1.00 $` $= \beta$) into absolute reactivity $\rho = \beta \, \rho_D$:

$$\frac{dn}{dt} = \frac{\beta(\rho_D - 1)}{\Lambda}\, n + \sum_{i=1}^{6} \lambda_i C_i + S_{\text{source}}$$

$$\frac{dC_i}{dt} = \frac{\beta_i}{\Lambda}\, n - \lambda_i C_i \qquad (i = 1, \dots, 6)$$

| Symbol | Value / Units | Physical Meaning |
|---|---|---|
| $n$ | $\text{n/cm}^3$ | Thermal neutron population density |
| $C_i$ | $\text{atoms/cm}^3$ | Precursor concentration for delayed group $i$ |
| $\rho_D$ | Dollars (`$`), $\rho / \beta$ | Total net reactivity relative to $\beta$ |
| $\beta$ | $\sum_{i=1}^6 \beta_i \approx 0.006502$ | Total delayed neutron fraction |
| $\Lambda$ | $10^{-4}\text{ s}$ | Prompt neutron generation time |
| $S_{\text{source}}$ | $1.0 \times 10^5\text{ n/(cm}^3\cdot\text{s)}$ | Constant external startup neutron source ($\text{Cf-252}$ / $(\alpha, n)$) |

---

## 6-Group Delayed Neutron Data ($\text{U-235}$)

| Group $i$ | Yield Fraction $\beta_i$ | Decay Constant $\lambda_i\ [\text{s}^{-1}]$ | Half-Life $T_{1/2}\ [\text{s}]$ |
|---:|---:|---:|---:|
| 1 | `0.000215` | `0.0124` | `55.9` |
| 2 | `0.001424` | `0.0305` | `22.7` |
| 3 | `0.001274` | `0.111` | `6.24` |
| 4 | `0.002568` | `0.301` | `2.30` |
| 5 | `0.000748` | `1.14` | `0.61` |
| 6 | `0.000273` | `3.01` | `0.23` |

---

## Key Behaviors Students Observe

### 1. Subcritical Multiplication ($S_{\text{source}}$)

Even when fully shut down ($\rho_D = -5.0$, control rods at `0%`), the external source $S_{\text{source}}$ sustains a finite equilibrium neutron level:

$$n_{\text{eq}} \approx \frac{S_{\text{source}} \Lambda}{-\beta \rho_D}$$

As rods are withdrawn toward criticality ($\rho_D \to 0^-$), the denominator shrinks and $n_{\text{eq}}$ rises smoothly—this is **subcritical multiplication** during reactor startup.

### 2. Prompt Jump Phenomenon

When a positive reactivity step $\Delta\rho_D < 1.0$ is inserted abruptly (such as clicking **Inject Prompt Jump (+2% Rod)** in DUNE), neutron density $n(t)$ jumps almost instantaneously before precursor inventories $C_i$ have time to change:

$$\frac{n_1}{n_0} \approx \frac{1}{1 - \Delta\rho_D}$$

Following this prompt jump, power rises smoothly along the slower **stable reactor period** governed by delayed neutrons until temperature feedback arrests the excursion.

### 3. Prompt Criticality ($\rho_D \ge 1.00$)

At $\rho_D = 1.00$, the prompt coefficient $\frac{\beta(\rho_D - 1)}{\Lambda}$ crosses zero and becomes positive for $\rho_D > 1.00$. Neutron power then multiplies on the $\Lambda = 10^{-4}\text{ s}$ prompt timescale—without waiting for delayed precursors—until negative fuel Doppler feedback or automatic SCRAM ($T_f > 1700\text{ K}$) shuts the core down.
