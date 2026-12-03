# DUNE — Nuclear Reactor Simulator

**DUNE** is an interactive, educational nuclear reactor simulator that models how **neutronics**, **thermal-hydraulics**, **post-SCRAM decay heat**, **fission product poisoning**, **fuel burnup**, and **control systems** work together inside a nuclear reactor core.

Whether you are an undergraduate student learning reactor kinetics for the first time or an instructor demonstrating reactor transients in class, DUNE connects textbook differential equations directly to real-time plots—and optionally to a 3D-printed Arduino physical reactor model.

---

## The Big Picture: Physics Mind Map

Before diving into equations, explore how every physical phenomenon inside DUNE connects around the reactor core:

<figure class="dune-figure" markdown="1">

![DUNE Reactor Core Physics Mind Map](assets/mindmap-overview.svg)

<figcaption markdown="1">
<strong>Figure 1 — DUNE Physics Architecture Mind Map.</strong> Six tightly coupled domains govern core behavior across timescales ranging from 100 microseconds (prompt neutrons) to months (fuel burnup and plutonium breeding).
</figcaption>

</figure>

---

## Learning Path

<div class="dune-path-grid" markdown="0">

  <a class="dune-path-card dune-card-blue" href="physics/coupling/">
    <div class="dune-card-top">
      <span class="dune-card-icon" aria-hidden="true">
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a8 8 0 0 0 .1-6"/><path d="M4.5 9a8 8 0 0 0 .1 6"/><path d="m15 5 2-2 2 2"/><path d="m5 19 2 2 2-2"/></svg>
      </span>
      <span class="dune-card-step">STEP 01 · BIG PICTURE</span>
    </div>
    <h3>Understand the Coupling</h3>
    <p>See how a single control rod movement ripples through neutron flux, heat transfer, xenon poisoning, and burnup—and feeds back into reactivity.</p>
    <span class="dune-card-cta">How Everything Couples <span>→</span></span>
  </a>

  <a class="dune-path-card dune-card-rose" href="physics/kinetics/">
    <div class="dune-card-top">
      <span class="dune-card-icon" aria-hidden="true">
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(35 12 12)"/><ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(-35 12 12)"/><circle cx="12" cy="12" r="1.5" fill="currentColor"/></svg>
      </span>
      <span class="dune-card-step">STEP 02 · CORE PHYSICS</span>
    </div>
    <h3>Study Each Physics Module</h3>
    <p>Step-by-step derivations, physical intuition, and exact parameters from <code>reactorPhysics.py</code> across kinetics, thermal-hydraulics, decay heat, poisons, and burnup.</p>
    <span class="dune-card-cta">Neutron Point Kinetics <span>→</span></span>
  </a>

  <a class="dune-path-card dune-card-emerald" href="solver/numerical-methods/">
    <div class="dune-card-top">
      <span class="dune-card-icon" aria-hidden="true">
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 18c3 0 4-12 8-12s5 12 8 12"/><path d="M3 12h18" stroke-dasharray="2 2"/></svg>
      </span>
      <span class="dune-card-step">STEP 03 · NUMERICAL ENGINE</span>
    </div>
    <h3>See How DUNE Solves the Math</h3>
    <p>Explore the <strong>23-state ODE vector</strong>, why reactor kinetics is numerically stiff, and how <code>odeint</code> (LSODA) scales smoothly from <code>1x</code> to <code>1000x</code>.</p>
    <span class="dune-card-cta">23-State ODE System &amp; Solver <span>→</span></span>
  </a>

  <a class="dune-path-card dune-card-amber" href="guide/experiments/">
    <div class="dune-card-top">
      <span class="dune-card-icon" aria-hidden="true">
        <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 3h6"/><path d="M10 3v5.5L5.2 17A2 2 0 0 0 7 20h10a2 2 0 0 0 1.8-3L14 8.5V3"/><path d="M7.5 14h9"/></svg>
      </span>
      <span class="dune-card-step">STEP 04 · HANDS-ON LABS</span>
    </div>
    <h3>Run Classroom Labs</h3>
    <p>Try 6 guided hands-on experiments directly in the simulator—from measuring stable reactor period to observing Xenon-135 shutdown dead-time.</p>
    <span class="dune-card-cta">Student Lab Experiments <span>→</span></span>
  </a>

</div>

---

## Quick Start

Install DUNE in an environment with Python 3.9 or newer:

```bash
git clone https://github.com/approx-infinity/DUNE.git
cd DUNE
pip install -e .
dune
```

Or launch directly as a Python module:

```bash
python -m dune
```

!!! tip "New to Reactor Physics?"
    Begin with [How Everything Couples](physics/coupling.md) to build mental intuition for the closed-loop feedback paths before reading the differential equations in each subsystem guide.
