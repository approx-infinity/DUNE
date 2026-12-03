# Xenon-135 & Samarium-149 Fission Product Poisons

Fission creates unstable daughter isotopes whose decay products possess **enormous thermal neutron absorption cross-sections**. Because they parasitically capture neutrons that would otherwise induce fission, nuclear engineers call them **fission product poisons**.

---

## Decay Chains Overview

Compare the two dominant thermal reactor poison chains modeled in DUNE:

<figure class="dune-figure" markdown="1">

![Xenon-135 and Samarium-149 Decay Chains](../assets/poisons-chains.svg)

<figcaption markdown="1">
<strong>Figure 1 — Xenon-135 (Transient) and Samarium-149 (Stable) Poison Chains.</strong> Xenon-135 decays radioactively with a 9.2-hour half-life, whereas Samarium-149 is completely stable and can only be destroyed by neutron absorption when the reactor operates.
</figcaption>

</figure>

---

## 1. Xenon-135 Dynamics

Most $\text{Xe-135}$ forms indirectly through $\text{I-135}$ decay ($\gamma_I = 0.061$), supplemented by a small direct fission yield ($\gamma_X = 0.003$). Xenon is removed both by $\beta$-decay ($\lambda_X = 2.09 \times 10^{-5}\text{ s}^{-1}$) and by **neutron burnout** ($\sigma_{aX} = 2.6 \times 10^6\text{ barns}$) under flux $\phi = \eta \, n \, v$:

$$\frac{dI}{dt} = \gamma_I \Sigma_f \phi - \lambda_I I$$

$$\frac{dX}{dt} = \gamma_X \Sigma_f \phi + \lambda_I I - \lambda_X X - \sigma_{aX} \phi X$$

### Reactivity Worth

$$\rho_{\text{Xe}} = -\frac{\sigma_{aX}\, \eta\, X}{\nu\, \Sigma_f\, \beta}$$

!!! warning "The Xenon Peak (Dead-Time) After Shutdown"
    During steady operation, intense neutron burnout destroys $\text{Xe-135}$ rapidly. **When you SCRAM the reactor**, $\phi$ drops near zero so burnout halts immediately—yet the large accumulated inventory of $\text{I-135}$ continues decaying into $\text{Xe-135}$ ($T_{1/2} = 6.6\text{ hr}$) faster than $\text{Xe-135}$ decays ($T_{1/2} = 9.2\text{ hr}$). Xenon concentration spikes over the next **8–11 hours** before slowly decaying away. If positive rod excess reactivity cannot overcome this negative $\rho_{\text{Xe}}$, the core enters **xenon dead-time** and cannot restart until Xenon subsides.

---

## 2. Samarium-149 Dynamics

$\text{Sm-149}$ is **stable** ($\lambda_{Sm} = 0$), so once created from $\text{Pm-149}$ decay it can **only** be removed by neutron absorption ($\sigma_{aSm} = 40{,}800\text{ barns}$):

$$\frac{dNd}{dt} = \gamma_{Nd} \Sigma_f \phi - \lambda_{Nd} Nd$$

$$\frac{dPm}{dt} = \lambda_{Nd} Nd - \lambda_{Pm} Pm - \sigma_{aPm} \phi Pm$$

$$\frac{dSm}{dt} = \lambda_{Pm} Pm - \sigma_{aSm} \phi Sm$$

$$\rho_{\text{Sm}} = -\frac{\sigma_{aSm}\, \eta\, Sm}{\nu\, \Sigma_f\, \beta}$$

---

## Key Contrast: Xenon-135 vs. Samarium-149

| Property | Xenon-135 | Samarium-149 |
|---|---|---|
| Thermal absorption cross-section | **`2,600,000` barns** | **`40,800` barns** |
| Radioactive decay? | Yes ($T_{1/2} \approx 9.2\text{ hr}$) | **No (stable isotope)** |
| Equilibrium timescale | ~40–50 hours | ~3–5+ days |
| Post-shutdown behavior | Peaks around 8–11 hr, then decays away | Builds up from $\text{Pm-149}$ decay and **persists permanently** until restart |
