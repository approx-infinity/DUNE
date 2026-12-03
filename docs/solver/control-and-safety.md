# Control Rods, PID Power Control & Safety Systems

DUNE models the mechanical actuators, automatic feedback controllers, and safety protection trips used to operate a reactor core safely.

---

## 1. Sinusoidal Control Rod Worth

Because neutron flux peaks near the midplane of the core and tapers toward the top and bottom reflectors, differential rod worth follows a sinusoidal axial importance profile rather than a straight line:

$$R(h) = \frac{d\rho_D}{dh} = W_{\text{total}} \, \frac{\pi}{200} \sin\!\left(\frac{\pi h}{100}\right) \qquad [\text{dollars}/\%]$$

Integrating from rod height $h_1$ to $h_2$ yields the integral reactivity worth curve:

$$\Delta\rho_{\text{rod}}(h_1 \to h_2) = -\frac{W_{\text{total}}}{2} \left[\cos\!\left(\frac{\pi h_2}{100}\right) - \cos\!\left(\frac{\pi h_1}{100}\right)\right]$$

With total rod bank worth $W_{\text{total}} = 10.0\text{ dollars}$ and fresh-fuel core excess reactivity $\rho_{\text{excess}} = 5.0\text{ dollars}$:

| Rod Height $h$ | Core State | Rod Reactivity $\rho_{\text{rod}}$ | Notes |
|---:|---|---:|---|
| `0%` | Fully inserted | **`-5.00 $`** | Deeply subcritical cold shutdown margin |
| `50%` | Midplane | **`0.00 $`** | Cold critical point ($R(h)$ differential worth is maximum here) |
| `100%` | Fully withdrawn | **`+5.00 $`** | Full excess reactivity available for temperature feedback, poisons, and burnup |

---

## 2. Manual Rod Positioning & Overshoot Protection

When **PID** is off, `DUNEReactor.__rodCtrl()` moves the rod smoothly toward `rodSetPoint` at up to `0.5 %/s` using a smooth `tanh` approach curve. Velocity is clamped by `abs(diff) / dt` so even large `100x`/`1000x` timesteps land cleanly on target without overshoot.

---

## 3. Automatic PID Power Controller

When **PID** is enabled, `DUNEReactor.__controlPID()` computes rod velocity `hrate` (clamped to `[-0.60, +0.60] %/s`) from power error $e(t) = P_{\text{set}} - Q_{\text{total}}(t)$:

$$\text{hrate} = K_p \, e(t) + K_i \int e(\tau)\, d\tau + K_d \frac{de}{dt}$$

- Controller gains: `Kp = 0.005`, `Ki = 0.0005`, `Kd = 0.002`
- **Integral anti-windup**: `pidIntegral` integrates `error * dt` clamped to `[-500, 500]` and resets cleanly whenever `togglePwrCtrl()` is toggled.

---

## 4. Coolant Flow Control Modes

- **Auto Mode (Default)**: Maps total thermal power (`0–600 MW`) linearly to pump mass flow (`200–1200 kg/s`) and rate-limits `mdotC` changes to `50 kg/s²` (`50e3 * dt`) to prevent thermal shock.
- **Manual Mode**: Locks `coolantSetPoint` to the user-entered flow rate (`kg/s`), allowing you to trigger **loss-of-flow** or **cold-water over-cooling** transients independently of reactor power.

---

## 5. Safety Systems (Manual & Automatic SCRAM)

Every substep monitors fuel and coolant safety limits and immediately inserts the control rod bank if any trip condition occurs:

<figure class="dune-figure" markdown="1">

![DUNE Automatic and Manual SCRAM Logic](../assets/scram-logic.svg)

<figcaption markdown="1">
<strong>Figure 1 — SCRAM Protection Trip Logic.</strong> Both thermal limits ($T_f > 1700\text{ K}$ or $T_c > 700\text{ K}$) and manual operator actuation immediately slam rods to $0\%$ and freeze rod velocity until Reset SCRAM is clicked.
</figcaption>

</figure>

Clicking **Reset SCRAM** clears the trip latch so normal startup procedures can resume (taking decayed delayed precursors and post-shutdown Xenon buildup into account).
