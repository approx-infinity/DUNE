import time

import numpy as np
from scipy import integrate

from .reactorPhysics import (
    N235_0,
    N238_0,
    N239Pu_0,
    NFP_0,
    Lamb,
    S_source,
    beta,
    beta_i,
    lambda_i,
    qFuel,
    reactorSystem,
    rho,
)


class DUNEReactor(object):
    """
    Provides methods to interact with the point kenetics model.
    The reactor system state vector (with 6 delayed neutron groups, Xenon-135, Samarium-149 poisoning,
    fuel isotope depletion, and burnup tracking):
    S = [n, C1-C6, Tfuel, Tcoolant, rodPosition, I135, Xe135, Nd149, Pm149, Sm149, N235, N238, N239Pu, NFP, Burnup]
    Total: 20 state variables
    """
    def __init__(self, initialSystemState=None, tstep=0.01):
        """ Initialize reactor system state """
        if initialSystemState is None:
            # Default: [n, C1-C6, Tfuel, Tcoolant, rodPosition, I135, Xe135, Nd149, Pm149, Sm149, N235, N238, N239Pu, NFP, Burnup]
            # Neutron population maintained by external source S_source
            # At subcritical equilibrium: n_eq ≈ S_source * Lamb / (beta - rho)
            # The source provides continuous neutrons even at shutdown
            n0 = S_source * Lamb / beta  # Source-equilibrium neutron population at critical
            # Initialize precursors at equilibrium: C_i = beta_i * n / (lambda_i * Lamb)
            C_init = list(beta_i * n0 / (lambda_i * Lamb))
            I0 = 0.0  # Start with no Iodine-135
            X0 = 0.0  # Start with no Xenon-135
            Nd0 = 0.0  # Start with no Neodymium-149
            Pm0 = 0.0  # Start with no Promethium-149
            Sm0 = 0.0  # Start with no Samarium-149
            # Fuel isotope initial values
            N235_init = N235_0  # Fresh fuel U-235 concentration
            N238_init = N238_0  # Fresh fuel U-238 concentration
            N239Pu_init = N239Pu_0  # No Pu-239 in fresh fuel
            NFP_init = NFP_0  # No fission products in fresh fuel
            B_init = 0.0  # Zero burnup for fresh fuel
            initialSystemState = [n0] + C_init + [450., 450., 0., I0, X0, Nd0, Pm0, Sm0, N235_init, N238_init, N239Pu_init, NFP_init, B_init]
        self.S = np.array(initialSystemState)
        self.reactivity = rho(self.S, 0, 0, 0)
        self.tstep = tstep
        self.t = np.array([0, self.tstep])
        self.hrate = 0.0  # rod movement rate [% / s]
        self.rodSetPoint = 0.0  # initial rod setpoint [%]
        self.mdotC = 200.e3  # coolant flow rate [g / s]
        self.coolantSetPoint = 200.e3
        self.pwrCtrl = False
        self.coolantCtrl = False
        self.scramToggle = False
        self.promptCriticalMode = False
        self.pidBias = 0.0
        self.pidIntegral = 0.0
        self._prevError = None
        # For Storage/Plotting (store key variables)
        self.maxTime = 100.  # maximum time storage history [s]
        dataStorLength = int(self.maxTime / self.tstep)
        self.time = np.zeros(dataStorLength)
        # Store: n, sum(precursors), Tfuel, Tcoolant, rodPosition, reactivity, Xe135, Sm149, N235, N238, N239Pu, NFP, Burnup
        # Pre-fill with initial values so plots don't show zeros at start
        initial_store = np.array([self.S[0], np.sum(self.S[1:7]), 
                                   self.S[7], self.S[8], self.S[9], self.reactivity, 
                                   self.S[11], self.S[14], self.S[15], self.S[16], self.S[17], self.S[18], self.S[19]])
        self.storVals = np.tile(initial_store.reshape(-1, 1), (1, dataStorLength))

    def timeStep(self):
        """ Step reactor system forward in time """
        self.__preStep()
        self.S = integrate.odeint(reactorSystem, self.S, self.t,
                                  args=(self.hrate, self.tstep, self.mdotC))[-1]
        self.reactivity = rho(self.S, 0, 0, 0)
        self.t += self.tstep
        self.storVals = np.roll(self.storVals, -1, axis=1)
        self.time = np.roll(self.time, -1)
        self.time[-1] = self.t[-1]
        # Store key values: [n, sum(C1-C6), Tfuel, Tcoolant, rodPosition, reactivity, Xe135, Sm149, N235, N238, N239Pu, NFP, Burnup]
        self.storVals[:, -1] = np.array([self.S[0], np.sum(self.S[1:7]), 
                                          self.S[7], self.S[8], self.S[9], self.reactivity, 
                                          self.S[11], self.S[14], self.S[15], self.S[16], self.S[17], self.S[18], self.S[19]])

    def __preStep(self):
        """
        Check for valid rod movements or SCRAM condition
        """
        if self.pwrCtrl:
            self.__controlPID()
        else:
            self.__rodCtrl()
        if self.hrate < 0 and self.S[9] <= 0.:
            # do not allow control rods below 0
            self.hrate = 0.
        elif self.hrate > 0 and self.S[9] >= 100.:
            self.hrate = 0.
        if not self.coolantCtrl:
            self.__updateCoolantForPower()
            self.__controlCoolantRate()
        self.__scramCheck()
        if self.scramToggle:
            # Insert control rods all the way
            self.S[9] = 0.
            self.hrate = 0.

    def __scramCheck(self):
        """
        Check for conditions which require us to SCRAM.
        """
        if self.S[7] > 1700:
            # Fuel temp scram (Temp in Kelvin)
            print("Fuel Temperature SCRAM setpoint Exceeded")
            self.SCRAM()
        elif self.S[8] > 700:
            # Coolant temp scram
            print("Coolant Temperature SCRAM setpoint Exceeded")
            self.SCRAM()
        else:
            pass

    def setTimeStep(self, tstep):
        self.tstep = tstep

    def setRodRate(self, rodRate):
        if not self.pwrCtrl:
            self.hrate = rodRate

    def setRodPosition(self, rodPos):
        self.rodSetPoint = float(np.clip(rodPos, 0.0, 100.0))

    def setCoolantRate(self, mdotCin):
        self.coolantSetPoint = mdotCin

    def toggleCoolantCtrl(self, coolantSet, coolantCtrlToggle=True):
        """
        Set coolant flow rate in kg/s (converts to g/s internally)
        """
        self.coolantSetPoint = coolantSet * 1.e3  # convert kg/s to g/s
        self.coolantCtrl = coolantCtrlToggle
        if self.coolantCtrl:
            self.mdotC = self.coolantSetPoint

    def __updateCoolantForPower(self):
        """
        Automatically adjust coolant setpoint based on reactor power
        Maps power to coolant flow rate: low power ~ 200 kg/s, high power ~ 1200 kg/s
        """
        currentPower = qFuel(self.S[0]) / 1.e6  # Power in MW
        maxPwr = 600.  # Maximum power for scaling
        
        # Normalize power (0 to 1)
        normPwr = abs(currentPower / maxPwr)
        if normPwr > 1.0:
            normPwr = 1.0
        
        # Map to coolant flow rate range
        minFlowRate = 200.e3  # 200 kg/s = 200000 g/s at minimum power
        maxFlowRate = 1200.e3  # 1200 kg/s = 1200000 g/s at maximum power
        self.coolantSetPoint = minFlowRate + (maxFlowRate - minFlowRate) * normPwr

    def __controlCoolantRate(self):
        diff = self.coolantSetPoint - self.mdotC
        max_step = 50.e3 * self.tstep  # max ramp rate: 50 kg/s per second
        self.mdotC += float(np.clip(diff / 2.0, -max_step, max_step))

    def togglePwrCtrl(self, pwrSet, pwrCtrlToggle=True):
        """
        Set power in MW
        """
        self.pwrSet = pwrSet
        self.pwrCtrl = pwrCtrlToggle
        self.pidBias = 0.0
        self.pidIntegral = 0.0
        self._prevError = None
        self.hrate = 0.0

    def __controlPID(self):
        maxRate = 0.60  # maximum rod movement rate in %/s
        Kp = 0.005
        Ki = 0.0005
        Kd = 0.002
        if not hasattr(self, 'pwrSet'):
            self.togglePwrCtrl(qFuel(self.S[0]) / 1.e6)
            return
        currentpwr = qFuel(self.S[0]) / 1.e6
        error = self.pwrSet - currentpwr
        self.pidIntegral = float(np.clip(self.pidIntegral + error * self.tstep, -500.0, 500.0))
        if self._prevError is None:
            errorDerivative = 0.0
        else:
            errorDerivative = (error - self._prevError) / self.tstep
        self._prevError = error
        pidOut = self.pidBias + Kp * error + Ki * self.pidIntegral + Kd * errorDerivative
        self.hrate = float(np.clip(pidOut, -maxRate, maxRate))

    def __rodCtrl(self):
        diff = self.S[9] - self.rodSetPoint
        fnDiff = np.tanh(1.0 * abs(diff))  # Relax control rod into position
        if diff < 0.:
            self.hrate = 0.5 * fnDiff
        elif diff > 0.:
            self.hrate = -0.5 * fnDiff
        else:
            self.hrate = 0.

    def SCRAM(self, scramToggle=True):
        """
        You crashed the reactor.
        """
        self.scramToggle = scramToggle

    def togglePromptJumpMode(self, promptCriticalToggle=True):
        """
        Toggle Prompt Jump Mode.
        When enabled, instantly inserts ~$0.31 reactivity (near midplane) by quickly
        withdrawing the control rod by 2% (remaining well below prompt critical $1.00).
        Automatic SCRAM remains enabled.
        WARNING: This is for educational demonstration only!
        """
        self.promptCriticalMode = promptCriticalToggle
        if promptCriticalToggle:
            newPos = min(self.S[9] + 2.0, 100.0)
            self.S[9] = newPos
            self.hrate = 0.0  # Stop any ongoing rod movement


def test():
    """
    Test reactor in rod control and power control modes.
    """
    i = 0
    t0 = time.time()
    duneReactor = DUNEReactor()
    duneReactor.setRodPosition(50.)  # set rod position to 50% withdrawn
    while i < 10000:
        duneReactor.timeStep()
        print("===================================")
        print("Time [s] = %f" % duneReactor.t[-1])
        print("Rod percent Withdrawn = %f" % duneReactor.S[9])
        print("Reactor Power [MW] = %f " % float(qFuel(duneReactor.S[0]) / 1.e6))
        print("Tfuel [K] = %f ,  Tcoolant [K] = %f" % (duneReactor.S[7], duneReactor.S[8]))
        i += 1
    i = 0
    duneReactor.togglePwrCtrl(200.)  # set reactor power to 200 MW
    while i < 10000:
        duneReactor.timeStep()
        print("===================================")
        print("Time [s] = %f" % duneReactor.t[-1])
        print("Rod percent Withdrawn = %f" % duneReactor.S[9])
        print("Reactor Power [MW] = %f " % float(qFuel(duneReactor.S[0]) / 1.e6))
        print("Tfuel [K] = %f ,  Tcoolant [K] = %f" % (duneReactor.S[7], duneReactor.S[8]))
        i += 1
    t1 = time.time()
    print(t1 - t0)

if __name__ == "__main__":
    test()
