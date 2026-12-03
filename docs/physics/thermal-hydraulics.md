# Thermal-Hydraulics & Temperature Feedback

Nuclear fission deposits energy inside uranium dioxide ($\text{UO}_2$) fuel pellets, while pressurized water coolant removes that heat from the core. Because nuclear cross-sections and water density both depend on temperature, **heat transfer directly governs reactivity**.

---

## Thermal Energy Flow

<figure class="dune-figure" markdown="1">

![DUNE Thermal-Hydraulics Energy Path](../assets/thermal-diagram.svg)

<figcaption markdown="1">
<strong>Figure 1 — Core Heat Generation, Convection, and Temperature Feedback.</strong> Energy splits between prompt fission heat and delayed decay heat in the fuel ($T_f$), transfers to water coolant ($T_c$) via Dittus–Boelter convection, and drives dual reactivity feedback ($\alpha_F, \alpha_M$).
</figcaption>

</figure>

---

## Fission Power & Heat Transfer Equations

### 1. Instantaneous Fission Power

DUNE computes fission power directly from the neutron density $n$ and the **isotope-coupled** macroscopic fission cross-section $\Sigma_f(N_{235}, N_{239\text{Pu}})$:

$$Q_{\text{fission}} = V_r \, V_{f,\text{fuel}} \, (n \, v) \, \Sigma_f \, E_f$$

| Parameter | Value | Description |
|---|---:|---|
| $V_r$ | $3.0 \times 10^6\text{ cm}^3$ | Active reactor core volume |
| $V_{f,\text{fuel}}$ | `0.40` | Fuel volume fraction ($V_{f,\text{H}_2\text{O}} = 0.60$) |
| $v$ | $2.2 \times 10^5\text{ cm/s}$ | Thermal neutron speed ($2200\text{ m/s}$) |
| $E_f$ | $3.204 \times 10^{-11}\text{ J}$ | Energy released per fission ($\approx 200\text{ MeV}$) |

### 2. Lumped Fuel Temperature ($T_f$)

Total thermal power deposited in the $\text{UO}_2$ fuel equals prompt fission power plus the three decay-heat groups, $Q_{\text{total}} = (1 - 0.065) Q_{\text{fission}} + \sum_{k=1}^3 D_k$:

$$\frac{dT_f}{dt} = \frac{Q_{\text{total}} - h(\dot{m}_c)\, A_c\, (T_f - T_c)}{\rho_{\text{UO}_2}\, V_{f,\text{fuel}}\, V_r\, C_{p,\text{UO}_2}(T_f)}$$

- Fuel density and heat transfer area: $\rho_{\text{UO}_2} = 10.5\text{ g/cm}^3$, $A_c = 4.0 \times 10^5\text{ cm}^2$
- Temperature-dependent heat capacity: $C_{p,\text{UO}_2}(T_f) = 0.2455 + 5.86 \times 10^{-5}(T_f - 273.15)\ [\text{J/(g}\cdot\text{K)}]$

### 3. Lumped Coolant Temperature ($T_c$)

Heat enters the water from fuel cladding and leaves via coolant mass flow $\dot{m}_c$ entering at inlet temperature $T_{\text{in}} = 450\text{ K}$:

$$\frac{dT_c}{dt} = \frac{h(\dot{m}_c)\, A_c\, (T_f - T_c) + \dot{m}_c\, C_{p,\text{H}_2\text{O}}(T_c)\, (T_{\text{in}} - T_c)}{\rho_{\text{H}_2\text{O}}\, V_{f,\text{H}_2\text{O}}\, V_r\, C_{p,\text{H}_2\text{O}}(T_c)}$$

- Coolant density: $\rho_{\text{H}_2\text{O}} = 1.0\text{ g/cm}^3$
- Temperature-dependent specific heat: $C_{p,\text{H}_2\text{O}}(T_c) = 4.2 + 0.001(T_c - 273.15)\ [\text{J/(g}\cdot\text{K)}]$

### 4. Flow-Dependent Heat Transfer (Dittus–Boelter Scaling)

In turbulent channel flow, the convective heat transfer coefficient scales with $Re^{0.8}$, coupling pump mass flow rate $\dot{m}_c$ directly to fuel-to-coolant cooling efficiency:

$$h(\dot{m}_c) = h_0 \left(\frac{\dot{m}_c}{\dot{m}_0}\right)^{0.8}, \qquad h_0 = 1.5\text{ W/(cm}^2\cdot\text{K)},\quad \dot{m}_0 = 1000\text{ kg/s}$$

---

## Dual Temperature Reactivity Feedback ($\alpha_F$ and $\alpha_M$)

DUNE separates temperature feedback into two distinct physical effects:

$$\rho_{\text{temp}} = \underbrace{\alpha_F (T_f - T_{\text{in}})}_{\text{Fuel Doppler}} + \underbrace{\alpha_M (T_c - T_{\text{in}})}_{\text{Moderator / Coolant}}$$

1. **Fuel Doppler Feedback ($\alpha_F = -2.0\text{ pcm/K}$)**:
   As $\text{UO}_2$ heats up, thermal motion of $\text{U-238}$ nuclei broadens neutron capture resonances, absorbing more neutrons during slowing-down. Because fission energy is born directly in the fuel, $\alpha_F$ acts **almost instantaneously** to curb power excursions.
2. **Moderator / Coolant Feedback ($\alpha_M = -3.0\text{ pcm/K}$)**:
   As water warms, its density drops and neutron moderation weakens in an under-moderated PWR-like lattice. Because $\alpha_M < 0$, **increasing coolant flow** cools $T_c$ and adds positive reactivity (cold-water transient), while **reducing coolant flow** heats $T_c$ and passively lowers reactor power.
