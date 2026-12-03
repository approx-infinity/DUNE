# Fuel Burnup & Isotope Depletion

Over extended operation, fissile $\text{U-235}$ depletes, fertile $\text{U-238}$ captures neutrons to breed fissile $\text{Pu-239}$, and fission products accumulate. DUNE **directly couples** the core's macroscopic fission cross-section $\Sigma_f$ and burnup reactivity $\rho_{\text{burnup}}$ to these evolving isotope densities.

---

## Isotope Evolution Chain

<figure class="dune-figure" markdown="1">

![Fuel Burnup and Plutonium Breeding Chain](../assets/burnup-diagram.svg)

<figcaption markdown="1">
<strong>Figure 1 — Isotope Depletion, Plutonium Breeding, and Core Coupling.</strong> U-238 neutron capture breeds Pu-239, partially offsetting U-235 depletion inside $\Sigma_f$, while fission products (FP) add permanent parasitic absorption.
</figcaption>

</figure>

---

## Governing Depletion Equations

Using thermal flux $\phi = \eta \, n \, v$ inside [`reactorPhysics.py`](https://github.com/approx-infinity/DUNE/blob/main/src/dune/reactorPhysics.py):

$$\frac{dN_{235}}{dt} = -\sigma_{f,235}\, \phi\, N_{235}$$

$$\frac{dN_{238}}{dt} = -\sigma_{c,238}\, \phi\, N_{238}$$

$$\frac{dN_{239\text{Pu}}}{dt} = \sigma_{c,238}\, \phi\, N_{238} - \sigma_{f,239}\, \phi\, N_{239\text{Pu}}$$

$$\frac{dN_{\text{FP}}}{dt} = Y_{\text{FP}} \left( \sigma_{f,235}\, \phi\, N_{235} + \sigma_{f,239}\, \phi\, N_{239\text{Pu}} \right)$$

| Isotope | Initial Density $[\text{atoms/cm}^3]$ | Microscopic Cross-Section | Role in Core |
|---|---:|---:|---|
| $\text{U-235}$ | `9.84e20` (~`4.26%` enriched) | $\sigma_{f,235} = 585\text{ b}$ | Primary fresh fissile fuel |
| $\text{U-238}$ | `2.21e22` | $\sigma_{c,238} = 2.68\text{ b}$ | Fertile isotope breeding $\text{Pu-239}$ |
| $\text{Pu-239}$ | `0.0` | $\sigma_{f,239} = 750\text{ b}$ | Bred fissile isotope ($\nu_{239} = 2.87 > \nu_{235} = 2.43$) |
| $\text{FP}$ | `0.0` | $\sigma_{a,\text{FP}} = 50\text{ b}$ | Lumped parasitic neutron absorbers ($Y_{\text{FP}} = 2.0$) |

---

## Direct Coupling to $\Sigma_f$ and Reactivity

### 1. Coupled Macroscopic Cross-Section

At fresh fuel conditions, calibration factor $g_f = \frac{\Sigma_{f,0}}{\sigma_{f,235} N_{235,0}}$ maps microscopic isotope densities to the homogenized core cross-section ($\Sigma_{f,0} = 0.0065\text{ cm}^{-1}$). As isotopes evolve:

$$\Sigma_f(N_{235}, N_{239\text{Pu}}) = g_f \left( \sigma_{f,235}\, N_{235} + \sigma_{f,239}\, N_{239\text{Pu}} \right)$$

This dynamically updated $\Sigma_f$ feeds directly into **fission power** $Q_{\text{fission}}$, **poison generation**, and **poison reactivity worth**.

### 2. Burnup Reactivity ($\rho_{\text{burnup}}$)

Instead of an arbitrary empirical constant, DUNE derives burnup reactivity directly from one-group neutron balance changes relative to fresh fuel:

$$\rho_{\text{burnup}} = \frac{\Delta \Sigma_{f,235} + \frac{\nu_{239}}{\nu_{235}}\Delta \Sigma_{f,239} - \frac{\Delta \Sigma_{a,\text{FP}}}{\nu_{235}}}{\Sigma_{f,0}\, \beta}$$

- Consuming $\text{U-235}$ removes reactivity ($\Delta\Sigma_{f,235} < 0$).
- Breeding $\text{Pu-239}$ adds reactivity ($\Delta\Sigma_{f,239} > 0$, boosted by $\nu_{239}/\nu_{235}$).
- Accumulating fission products removes reactivity ($-\Delta\Sigma_{a,\text{FP}}$).

### 3. Cumulative Core Burnup ($B$)

Burnup measures total thermal energy extracted per kilogram of initial heavy metal ($M_{\text{HM}} = 11{,}100\text{ kg}$):

$$\frac{dB}{dt} = \frac{Q_{\text{total}}\ [\text{MW}]}{M_{\text{HM}}\ [\text{kg}] \times 86{,}400\ [\text{s/day}]} \qquad [\text{MWd/kgU per second}]$$
