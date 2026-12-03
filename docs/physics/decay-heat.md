# Post-SCRAM Decay Heat

Even after a reactor is **SCRAMmed** and the neutron chain reaction halts within milliseconds, the core continues producing substantial thermal power. Roughly **6.5% of steady-state thermal power** originates from the $\beta$ and $\gamma$ radioactive decay of accumulated fission fragments.

---

## Why Decay Heat Matters

Without decay heat, reactor power after SCRAM would drop straight to background source power (~`26–85 W`). In a real power reactor, losing cooling *after* shutdown can still overheat and damage fuel because decay heat diminishes over **minutes and hours**, not milliseconds.

<figure class="dune-figure" markdown="1">

![Post-SCRAM Decay Heat Energy Split](../assets/decay-heat-diagram.svg)

<figcaption markdown="1">
<strong>Figure 1 — Prompt vs. Delayed Decay-Heat Channels.</strong> During steady operation, 6.5% of fission energy charges three decay-heat groups ($D_1, D_2, D_3$). After SCRAM, prompt fission stops while stored decay heat continues heating the fuel.
</figcaption>

</figure>

---

## 3-Group Exponential Model in DUNE

DUNE tracks three lumped decay-heat power states $D_1, D_2, D_3$ (in **Watts**) representing short-, medium-, and long-lived fission product mixtures:

$$\frac{dD_k}{dt} = \lambda_{D,k} \left( \gamma_{D,k}\, Q_{\text{fission}} - D_k \right), \qquad k \in \{1, 2, 3\}$$

Total thermal power deposited in the $\text{UO}_2$ fuel combines prompt energy and decay heat:

$$Q_{\text{total}} = (1 - \gamma_{D,\text{total}})\, Q_{\text{fission}} + \sum_{k=1}^{3} D_k$$

| Group $k$ | Power Fraction $\gamma_{D,k}$ | Decay Constant $\lambda_{D,k}\ [\text{s}^{-1}]$ | Effective Half-Life |
|---:|---:|---:|---|
| 1 (Short) | `0.025` (`2.5%`) | `0.07` | ~10 seconds |
| 2 (Medium) | `0.022` (`2.2%`) | `0.0046` | ~2.5 minutes |
| 3 (Long) | `0.018` (`1.8%`) | `1.9e-4` | ~1.0 hour |
| **Total** | **`0.065` (`6.5%`)** | — | — |

---

## Steady-State Conservation & Shutdown Behavior

### Steady-State Energy Conservation

At constant fission power $Q_0$, each decay group equilibrates at $D_k = \gamma_{D,k} Q_0$, ensuring exact energy conservation:

$$Q_{\text{total}} = (1 - 0.065) Q_0 + 0.065 Q_0 = Q_0$$

### Post-SCRAM Behavior

The instant fission ceases ($Q_{\text{fission}} \to 0$), total power transitions cleanly onto the dashed **Decay Heat** curve ($\sum D_k$) in the **Thermal Power** plot—starting at ~`6.5%` of prior operating power and decaying over minutes to hours, keeping fuel temperature $T_f$ noticeably above coolant temperature $T_c$ if pump flow is reduced.
