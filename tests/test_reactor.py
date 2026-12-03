"""Integration and unit tests for DUNEReactor control and simulation."""

import numpy as np
import pytest

import dune
from dune.reactor import DUNEReactor
from dune.reactorPhysics import qFuel


def test_package_metadata():
    assert dune.__version__ == "0.3.0"
    assert dune.DUNEReactor is DUNEReactor


def test_initial_state_dimensions_and_defaults():
    reactor = DUNEReactor(tstep=0.01)
    assert len(reactor.S) == 23
    assert reactor.storVals.shape[0] == 15
    assert reactor.storVals.shape[1] == len(reactor.time)
    assert reactor.S[9] == 0.0  # Rods start fully inserted
    assert reactor.reactivity < 0.0  # Subcritical at shutdown
    assert np.all(np.isfinite(reactor.S))


def test_time_step_advances_time_and_records_history():
    reactor = DUNEReactor(tstep=0.01)
    t_before = reactor.t[-1]
    reactor.timeStep()
    assert reactor.t[-1] == pytest.approx(t_before + 0.01)
    assert reactor.time[-1] == pytest.approx(reactor.t[-1])
    assert np.all(np.isfinite(reactor.S))


def test_rod_withdrawal_increases_reactivity_and_power():
    reactor = DUNEReactor(tstep=0.01)
    reactor.setRodPosition(80.0)
    for _ in range(100):
        reactor.timeStep()
    assert reactor.S[9] > 0.0

    # Once rods are withdrawn just above critical (55%), power rises without SCRAM
    reactor.S[9] = 55.0
    reactor.setRodPosition(55.0)
    power_before = qFuel(reactor.S[0])
    for _ in range(100):
        reactor.timeStep()
    assert reactor.scramToggle is False
    assert reactor.reactivity > 0.0
    assert qFuel(reactor.S[0]) > power_before


def test_manual_scram_inserts_rods():
    reactor = DUNEReactor(tstep=0.01)
    reactor.S[9] = 60.0
    reactor.setRodPosition(60.0)
    reactor.SCRAM(True)
    reactor.timeStep()
    assert reactor.scramToggle is True
    assert reactor.S[9] == 0.0
    assert reactor.hrate == 0.0


def test_automatic_scram_on_fuel_and_coolant_overtemp():
    reactor_fuel = DUNEReactor(tstep=0.01)
    reactor_fuel.S[9] = 50.0
    reactor_fuel.S[7] = 1750.0  # Above 1700 K fuel SCRAM limit
    reactor_fuel.timeStep()
    assert reactor_fuel.scramToggle is True
    assert reactor_fuel.S[9] == 0.0

    reactor_coolant = DUNEReactor(tstep=0.01)
    reactor_coolant.S[9] = 50.0
    reactor_coolant.S[8] = 750.0  # Above 700 K coolant SCRAM limit
    reactor_coolant.timeStep()
    assert reactor_coolant.scramToggle is True
    assert reactor_coolant.S[9] == 0.0


def test_pid_power_control_bounds_rod_rate():
    reactor = DUNEReactor(tstep=0.01)
    reactor.togglePwrCtrl(200.0, True)
    assert reactor.pwrCtrl is True
    assert reactor.pwrSet == 200.0
    reactor.timeStep()
    assert abs(reactor.hrate) <= 0.60 + 1e-12


def test_manual_coolant_control_sets_flow_rate():
    reactor = DUNEReactor(tstep=0.01)
    reactor.toggleCoolantCtrl(750.0, True)
    assert reactor.coolantCtrl is True
    assert reactor.coolantSetPoint == pytest.approx(750.0e3)
    assert reactor.mdotC == pytest.approx(750.0e3)


def test_prompt_jump_mode_withdraws_rod_and_clamps_at_100():
    reactor = DUNEReactor(tstep=0.01)
    reactor.S[9] = 50.0
    reactor.togglePromptJumpMode(True)
    assert reactor.S[9] == pytest.approx(52.0)
    assert reactor.hrate == 0.0

    reactor.S[9] = 99.0
    reactor.togglePromptJumpMode(True)
    assert reactor.S[9] == pytest.approx(100.0)


def test_coolant_ramp_rate_is_timestep_consistent():
    r_coarse = DUNEReactor(tstep=0.02)
    r_fine = DUNEReactor(tstep=0.005)
    r_coarse.coolantSetPoint = 400.0e3
    r_fine.coolantSetPoint = 400.0e3
    for _ in range(50):  # 1.0 s
        r_coarse._DUNEReactor__controlCoolantRate()
    for _ in range(200):  # 1.0 s
        r_fine._DUNEReactor__controlCoolantRate()
    assert r_coarse.mdotC == pytest.approx(r_fine.mdotC, rel=1e-2)


def test_speed_multiplier_scales_simulated_time_and_xenon_buildup():
    reactor = DUNEReactor(tstep=0.005)
    with pytest.raises(ValueError):
        reactor.setSpeedMultiplier(0)

    reactor.setSpeedMultiplier(1000)
    reactor.S[9] = 60.0
    reactor.setRodPosition(60.0)
    t_start = reactor.t[-1]
    for _ in range(100):  # 100 * 5 s = 500 s simulated
        reactor.timeStep()
    assert reactor.t[-1] - t_start == pytest.approx(500.0)
    assert reactor.S[11] > 0.0  # Xenon-135 built up over accelerated run
    assert np.all(np.isfinite(reactor.S))


def test_post_scram_decay_heat_persists():
    from dune.reactorPhysics import DECAY_HEAT_FRACTIONS, qDecay, qTotal

    reactor = DUNEReactor(tstep=0.01)
    # Place reactor at steady ~200 MW thermal state with equilibrium decay heat
    reactor.S[0] = 3.6e9
    reactor.S[1:7] = reactor.S[0] * 0.0065 / 0.1  # non-zero precursors
    q_pre = qFuel(reactor.S[0], reactor.S[15], reactor.S[17])
    reactor.S[20:23] = DECAY_HEAT_FRACTIONS * q_pre
    reactor.S[9] = 60.0
    reactor.SCRAM(True)
    for _ in range(50):  # 0.5 s after SCRAM
        reactor.timeStep()
    assert qDecay(reactor.S) > 0.03 * q_pre
    assert qTotal(reactor.S) > qFuel(reactor.S[0], reactor.S[15], reactor.S[17])
