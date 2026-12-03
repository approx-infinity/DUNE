# Student Lab Experiments

Use these guided laboratory exercises to connect nuclear engineering theory directly to live transients inside DUNE.

---

## Lab 1: Subcritical Startup & Reactor Period

**Goal**: Observe subcritical multiplication, criticality near `50%` rod height, and exponential power rise.

1. Start DUNE at `1x` speed (rods begin at `0%`, reactivity `-5.00 $`, steady source power $\approx 26\text{–}85\text{ W}$).
2. Withdraw rods to `45%` by clicking the core mimic or typing `45` and clicking **Set**. Notice power climbs to a higher plateau and holds steady—this is **subcritical multiplication** sustained by $S_{\text{source}}$.
3. Move rods to `52%` ($\rho_D > 0$). Watch **Thermal Power** rise exponentially until rising $T_f$ and $T_c$ insert enough negative reactivity feedback to return $\rho_D \to 0$.
4. Measure the stable **reactor period** during the early exponential climb (before temperature feedback slows it down):

$$T = \frac{t_2 - t_1}{\ln(P_2 / P_1)}$$

---

## Lab 2: Prompt Jump Phenomenon

**Goal**: Distinguish instantaneous prompt neutron response from the slower delayed-neutron period.

1. Stabilize the reactor at moderate power (e.g., enable **PID**, set `150 MW`, wait until steady, then turn **PID Off**).
2. Click **Inject Prompt Jump (+2% Rod)**.
3. Observe two distinct timescales in **Thermal Power**:
   - An **instantaneous vertical step jump** ($\frac{P_1}{P_0} \approx \frac{1}{1 - \Delta\rho_D}$) as prompt neutrons equilibrate within $\sim\Lambda / \beta \approx 15\text{ ms}$.
   - A slower drift afterward until negative Doppler ($\alpha_F$) and moderator ($\alpha_M$) feedback stabilize the core at a new higher temperature.

---

## Lab 3: Coolant Flow Transient & Moderator Feedback

**Goal**: See $\alpha_M$ and Dittus–Boelter $h \propto \dot{m}_c^{0.8}$ coupling regulate power without moving control rods.

1. Stabilize at `300 MW` with **PID Off** and note the automatic flow rate (~`700 kg/s`).
2. Switch Coolant Flow from **Auto** to **Manual**, enter `250 kg/s`, and click **Set**.
3. Watch **Coolant Temp** and **Fuel Temp** rise, driving **Total Reactivity** negative via $\alpha_M$ and $\alpha_F$—so reactor power **self-regulates downward** automatically!
4. Restore flow to `1000 kg/s` (a **cold-water injection** transient): cooler water adds positive moderator reactivity and power temporarily surges upward.

---

## Lab 4: Post-SCRAM Decay Heat & Cooling

**Goal**: Demonstrate why active cooling remains vital after shutdown.

1. Operate at `400–500 MW` for ~30 seconds so decay-heat groups $D_1$ and $D_2$ accumulate.
2. Click **SCRAM**.
3. Observe on **Thermal Power** that power does **not** drop to zero—the dashed **Decay Heat** trace starts at ~`6.5%` of pre-SCRAM power (~`26–32 MW`) and decays gradually over minutes, keeping $T_f > T_c$.

---

## Lab 5: Xenon-135 Buildup & Shutdown Dead-Time

**Goal**: Observe multi-hour fission-product poisoning using DUNE's `1000x` time acceleration.

1. Enable **PID** at `400 MW` and switch **Time Scale** to **`1000x`**.
2. Watch **Fission Product Poisons** switch units to `time [min]` and `time [hr]` as **Xe-135** climbs toward equilibrium (~40 hours) while **PID** slowly withdraws rods to compensate for negative $\rho_{\text{Xe}}$.
3. Click **SCRAM** and keep running at `1000x`: observe **Xe-135 spike sharply** after shutdown (as $\text{I-135}$ continues decaying into $\text{Xe-135}$ while neutron burnout has stopped) before decaying away over ~1–2 days.

---

## Lab 6: Long-Term Burnup & Pu-239 Breeding

**Goal**: Track fissile depletion and plutonium breeding over days of operation.

1. Run at `500 MW` at **`1000x`** (optionally click **CSV: Off → CSV: Rec** to record telemetry).
2. Switch plots to the **`Burnup`** view and observe:
   - **Core Burnup** (`MWd/kgU`) rising linearly at steady thermal power.
   - **U-235 Burned** climbing steadily while **Pu-239** breeds in from $\text{U-238}$ neutron capture and **FP** accumulates.
