# Architecture & Developer Reference

DUNE follows a clean `src/` Python package layout separating physics, simulation control, custom UI widgets, and the wxPython application.

---

## Repository Layout

```text
DUNE/
├── .github/workflows/
│   ├── ci.yml                  # Ruff lint, pytest (Python 3.9–3.13), package build
│   └── docs.yml                # MkDocs Material build & GitHub Pages deploy
├── arduino/reactorSketch/
│   └── reactorSketch.ino       # Arduino Uno/Nano hardware sketch
├── docs/                       # MkDocs Material documentation source
├── src/dune/
│   ├── __init__.py             # Lazy package exports (__version__, DUNEReactor, main)
│   ├── __main__.py             # `python -m dune` entry point
│   ├── reactorPhysics.py       # 23-state ODE RHS, cross-sections, reactivity, T-H
│   ├── reactor.py              # DUNEReactor solver wrapper, PID/rod/coolant/SCRAM
│   ├── uiWidgets.py            # PillButton, SegmentedControl, KpiCard, ControlRodMimic
│   └── DUNEReactor.py          # CalcFrame GUI, background _sim_worker, CSV & Arduino
├── tests/
│   ├── test_reactor_physics.py # Unit tests for kinetics, poisons, burnup, decay heat
│   └── test_reactor.py         # Integration tests for DUNEReactor controls & solver
├── mkdocs.yml
└── pyproject.toml
```

---

## Key Modules & Entry Points

### `dune.reactorPhysics`
Pure NumPy physics engine (no GUI or SciPy dependencies):
- `reactorSystem(S, t, hrate, deltaT, mdotC)` — Vectorized 23-element derivative $\frac{dS}{dt}$.
- `rho(S, t, hrate, deltaT)` — Total reactivity `[$]` summing rod, fuel Doppler, moderator/coolant, Xe-135, Sm-149, and burnup terms.
- `macroSigmaF(N235, N239Pu)` — Isotope-coupled macroscopic fission cross-section.
- `qFuel(n, N235, N239Pu)`, `qDecay(S)`, `qTotal(S)` — Fission, decay, and total fuel thermal power `[W]`.

### `dune.reactor`
Headless simulation controller (`DUNEReactor`):
- `timeStep()` — Advances by `base_tstep * speedMultiplier` via 1–4 LSODA substeps (`_singleStep`).
- `setSpeedMultiplier(multiplier)` — Sets `1x` to `1000x` time scaling.
- `setRodPosition(rodPos)`, `togglePwrCtrl(pwrSet, ...)`, `toggleCoolantCtrl(coolantSet, ...)`, `togglePromptJumpMode(...)`, `SCRAM(...)`.

---

## Development, Testing & Docs Locally

```bash
pip install -e ".[dev,docs]"

# Run linter and unit/integration tests
ruff check .
pytest --cov=dune

# Preview documentation locally with live reload
mkdocs serve
```
