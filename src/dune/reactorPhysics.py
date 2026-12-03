#!/usr/bin/env python3

# Contains reactor kenetics equations
# and reactor parameters

import numpy as np

# 6-group delayed neutron precursor data for U-235 (more accurate)
beta_i = np.array([0.000215, 0.001424, 0.001274, 0.002568, 0.000748, 0.000273])  # delayed neutron fractions
lambda_i = np.array([0.0124, 0.0305, 0.111, 0.301, 1.14, 3.01])  # decay constants [1/s]
beta = np.sum(beta_i)  # total delayed neutron fraction = 0.0065
Lamb = 10.e-5  # average neutron lifetime [s]

v = 2.2e5  # thermal neutron velocity [cm/s] (2200 m/s)
Ef = 3.204e-11  # energy per fission [J]
Sigma_f0 = 0.0065  # Fresh-fuel effective macroscopic fission cross-section [1/cm]
Sigma_f = Sigma_f0  # Alias for fresh-fuel reference
Vr = 3.e6  # reactor volumue [cc]
Lc = Lamb * v  # mean nutron travel length in core [cm]
VfFuel = 0.4
VfH2O = 1. - VfFuel

hc = 1.    # W/cm^2 * K avg heat transfer coeff between fuel and water
Ac = 4.e5  # cm^2  fuel to coolant contact area
Tin = 450.  # K coolant inlet temperature

# Reactivity temperature feedback coefficients [$/K]
alphaF = -2.0e-5 / beta  # Fuel Doppler coefficient (~ -2.0 pcm/K)
alphaM = -3.0e-5 / beta  # Moderator/coolant temperature coefficient (~ -3.0 pcm/K)
alphaT = alphaF  # Backward-compatible alias for fuel coefficient

# Number of delayed neutron groups
NUM_GROUPS = 6

# External neutron source strength [neutrons/cm^3/s]
# This represents spontaneous fission sources, startup sources, etc.
# Typical startup source: ~1e3 to 1e6 n/cm^3/s
S_source = 1.0e5  # neutron source rate [n/cm^3/s]

# Total control rod worth [$] (10.0 dollars from fully inserted to fully withdrawn)
ROD_WORTH_TOTAL = 10.0

# Excess reactivity of fresh fuel [$]
# Rods must be inserted to compensate: at rod=0%, reactor is subcritical (-$5.0)
# At 50% rod withdrawal (cold), reactor reaches criticality (sinusoidal worth curve)
RHO_EXCESS = 5.0  # $5.00 excess reactivity with fresh fuel

# Xenon-135 and Iodine-135 parameters
gamma_I = 0.061  # I-135 yield per fission (direct)
gamma_X = 0.003  # Xe-135 yield per fission (direct)
lambda_I = 2.87e-5  # I-135 decay constant [1/s] (half-life ~6.6 hr)
lambda_X = 2.09e-5  # Xe-135 decay constant [1/s] (half-life ~9.2 hr)
sigma_aX = 2.6e6 * 1e-24  # Xe-135 absorption cross-section [cm^2] (2.6 million barns)
eta = 0.6  # neutron survival factor (flux = eta * n)
nu = 2.43  # neutrons per fission for U-235

# Samarium-149 chain parameters (Nd-149 → Pm-149 → Sm-149)
gamma_Nd = 0.011  # Nd-149 yield per fission
lambda_Nd = 9.67e-5  # Nd-149 decay constant [1/s] (half-life ~1.73 hr)
lambda_Pm = 1.46e-6  # Pm-149 decay constant [1/s] (half-life ~53.1 hr)
sigma_aPm = 1400 * 1e-24  # Pm-149 absorption cross-section [cm^2] (1400 barns)
sigma_aSm = 40800 * 1e-24  # Sm-149 absorption cross-section [cm^2] (40,800 barns)
# Note: Sm-149 is essentially stable (half-life ~2e15 years), so no decay term

# ============================================================================
# Burnup and Fuel Isotope Depletion Parameters
# ============================================================================

# Microscopic cross-sections [cm^2] (1 barn = 1e-24 cm^2)
sigma_f235 = 585.0 * 1e-24   # U-235 fission cross-section [cm^2] (585 barns thermal)
sigma_c238 = 2.68 * 1e-24    # U-238 capture cross-section [cm^2] (2.68 barns thermal)
sigma_f239 = 750.0 * 1e-24   # Pu-239 fission cross-section [cm^2] (750 barns thermal)

# Initial fuel composition (number densities [atoms/cm^3])
# For typical 4% enriched UO2 fuel with density ~10.5 g/cm^3
N235_0 = 9.84e20     # Initial U-235 number density [atoms/cm^3]
N238_0 = 2.21e22     # U-238 number density [atoms/cm^3] (assumed constant for simplicity)
N239Pu_0 = 0.0       # Initial Pu-239 (none at fresh fuel)
NFP_0 = 0.0          # Initial fission products (none at fresh fuel)

# Fission product yield (lumped) and lumped FP thermal absorption cross-section
Y_FP = 2.0  # ~2 fission products per fission
sigma_aFP = 50.0 * 1e-24  # Lumped fission product absorption cross-section [cm^2] (50 barns)

# Neutrons per fission for U-235 and Pu-239
nu_235 = nu  # 2.43
nu_239 = 2.87

# Core geometry/self-shielding factor linking fuel number densities to homogenized Sigma_f0
FISSILE_GEOM_FACTOR = Sigma_f0 / (sigma_f235 * N235_0)

# Heavy metal mass for burnup calculation
# M_HM = total heavy metal inventory in kg (U-235 + U-238 initially)
# For Vr = 3e6 cc with VfFuel = 0.4 and UO2 density ~10.5 g/cm^3
# Fuel volume = 3e6 * 0.4 = 1.2e6 cc
# UO2 mass = 1.2e6 * 10.5 = 1.26e7 g = 12600 kg
# U mass fraction in UO2 = 238/(238+32) = 0.881
# Heavy metal mass = 12600 * 0.881 = 11100 kg
M_HM = 11100.0  # Heavy metal inventory [kg]

# ============================================================================
# Post-SCRAM Decay Heat Parameters (3 exponential precursor groups)
# ============================================================================
# Total steady-state decay heat fraction = sum(DECAY_HEAT_FRACTIONS) = 6.5% of fission power
DECAY_HEAT_FRACTIONS = np.array([0.025, 0.022, 0.018])  # short, medium, long groups
DECAY_HEAT_LAMBDAS = np.array([0.07, 0.0046, 1.9e-4])   # decay constants [1/s]
DECAY_HEAT_TOTAL_FRAC = float(np.sum(DECAY_HEAT_FRACTIONS))
NUM_DECAY_GROUPS = len(DECAY_HEAT_FRACTIONS)

# Define all terms in list S[]
# S = [neutrons/cc, C1..C6, fuelT, coolantT, rodPosition, I135, Xe135, Nd149, Pm149, Sm149,
#      N235, N238, N239Pu, NFP, Burnup, D1, D2, D3]
# Indices: 0=n, 1-6=C1-C6, 7=Tfuel, 8=Tcoolant, 9=rod, 10=I135, 11=Xe135, 12=Nd149,
#          13=Pm149, 14=Sm149, 15=N235, 16=N238, 17=N239Pu, 18=NFP, 19=Burnup, 20-22=D1-D3 (decay heat [W])

def dndt(S, t, reactivity):
    """
    Time derivative of neutron population with 6 delayed neutron groups
    and external neutron source.
    
    dn/dt = (rho - beta)/Lambda * n + sum(lambda_i * C_i) + S_source
    
    The source term S_source provides a continuous supply of neutrons,
    representing startup sources, spontaneous fission, or (alpha,n) reactions.
    """
    # Sum contributions from all delayed neutron groups
    delayed_contribution = np.sum(lambda_i * S[1:7])
    # Point kinetics equation with external source (reactivity is in Dollars: rho = reactivity * beta)
    ndot = beta * (reactivity - 1.0) / Lamb * S[0] + delayed_contribution + S_source
    if S[0] <= 0. and ndot < 0.:
        return 0.
    else:
        return ndot


def dCdt(S, t, group_index):
    """
    Time derivative of delayed neutron precursor population for a specific group.
    group_index: 0-5 for groups 1-6
    Units of first term:
        (beta_i[unitless] / Lambda [s]) * [#/cm^3] = [#/cm^3-s]
    Units of second term:
        lambda_i [1/s] * [#/cm^3] = [#/cm^3 -s]
    """
    C_index = group_index + 1  # Precursor concentration at S[1] to S[6]
    Cdot = (beta_i[group_index] / Lamb) * S[0] - lambda_i[group_index] * S[C_index]
    if S[C_index] < 0. and Cdot < 0.:
        return 0.
    else:
        return Cdot


def macroSigmaF(N235=N235_0, N239Pu=N239Pu_0):
    """
    Effective macroscopic fission cross-section [1/cm] coupled directly to
    U-235 and Pu-239 concentrations.
    """
    return max(FISSILE_GEOM_FACTOR * (sigma_f235 * max(N235, 0.0) + sigma_f239 * max(N239Pu, 0.0)), 1e-12)


def dIdt(S, t):
    """
    Time derivative of Iodine-135 concentration.
    I-135 is produced directly from fission and decays to Xe-135.
    Units: [atoms/cm^3-s]
    """
    n = S[0]  # neutron density
    I = S[10]  # I-135 concentration
    phi = eta * n * v  # neutron flux [n/cm^2-s]
    sigma_f_curr = macroSigmaF(S[15], S[17])

    # Production from fission: gamma_I * Sigma_f * phi
    production = gamma_I * sigma_f_curr * phi

    # Decay: lambda_I * I
    decay = lambda_I * I

    return production - decay


def dXdt(S, t):
    """
    Time derivative of Xenon-135 concentration.
    Xe-135 is produced directly from fission and from I-135 decay,
    and is removed by decay and neutron absorption (burnout).
    Units: [atoms/cm^3-s]
    """
    n = S[0]  # neutron density
    I = S[10]  # I-135 concentration
    X = S[11]  # Xe-135 concentration
    phi = eta * n * v  # neutron flux [n/cm^2-s]
    sigma_f_curr = macroSigmaF(S[15], S[17])

    # Direct production from fission
    direct_production = gamma_X * sigma_f_curr * phi

    # Production from I-135 decay
    from_iodine = lambda_I * I

    # Decay
    decay = lambda_X * X

    # Neutron absorption (burnout)
    burnout = sigma_aX * phi * X

    return direct_production + from_iodine - decay - burnout


def dNddt(S, t):
    """
    Time derivative of Neodymium-149 concentration.
    Nd-149 is produced directly from fission and decays to Pm-149.
    Units: [atoms/cm^3-s]
    """
    n = S[0]  # neutron density
    Nd = S[12]  # Nd-149 concentration
    phi = eta * n * v  # neutron flux [n/cm^2-s]
    sigma_f_curr = macroSigmaF(S[15], S[17])

    # Production from fission
    production = gamma_Nd * sigma_f_curr * phi

    # Decay to Pm-149
    decay = lambda_Nd * Nd

    return production - decay


def dPmdt(S, t):
    """
    Time derivative of Promethium-149 concentration.
    Pm-149 is produced from Nd-149 decay and removed by decay to Sm-149
    and neutron absorption.
    Units: [atoms/cm^3-s]
    """
    n = S[0]  # neutron density
    Nd = S[12]  # Nd-149 concentration
    Pm = S[13]  # Pm-149 concentration
    phi = eta * n * v  # neutron flux [n/cm^2-s]

    # Production from Nd-149 decay
    from_neodymium = lambda_Nd * Nd

    # Decay to Sm-149
    decay = lambda_Pm * Pm

    # Neutron absorption
    absorption = sigma_aPm * phi * Pm

    return from_neodymium - decay - absorption


def dSmdt(S, t):
    """
    Time derivative of Samarium-149 concentration.
    Sm-149 is produced from Pm-149 decay and removed only by neutron absorption.
    Sm-149 is essentially stable (no radioactive decay).
    Units: [atoms/cm^3-s]
    """
    n = S[0]  # neutron density
    Pm = S[13]  # Pm-149 concentration
    Sm = S[14]  # Sm-149 concentration
    phi = eta * n * v  # neutron flux [n/cm^2-s]

    # Production from Pm-149 decay
    from_promethium = lambda_Pm * Pm

    # Neutron absorption (burnout) - only removal mechanism
    burnout = sigma_aSm * phi * Sm

    return from_promethium - burnout


def dN235dt(S, t):
    """
    Time derivative of U-235 number density.
    U-235 is depleted by fission.
    Units: [atoms/cm^3-s]
    """
    n = S[0]  # neutron density
    N235 = S[15]  # U-235 concentration
    phi = eta * n * v  # neutron flux [n/cm^2-s]
    
    # Depletion by fission
    depletion = sigma_f235 * phi * N235
    
    return -depletion


def dN238dt(S, t):
    """
    Time derivative of U-238 number density.
    U-238 is depleted by neutron capture (producing Pu-239).
    Units: [atoms/cm^3-s]
    """
    n = S[0]  # neutron density
    N238 = S[16]  # U-238 concentration
    phi = eta * n * v  # neutron flux [n/cm^2-s]
    
    # Depletion by capture
    depletion = sigma_c238 * phi * N238
    
    return -depletion


def dN239Pudt(S, t):
    """
    Time derivative of Pu-239 number density.
    Pu-239 is produced from U-238 capture and depleted by fission.
    Units: [atoms/cm^3-s]
    """
    n = S[0]  # neutron density
    N238 = S[16]  # U-238 concentration
    N239Pu = S[17]  # Pu-239 concentration
    phi = eta * n * v  # neutron flux [n/cm^2-s]
    
    # Production from U-238 capture
    production = sigma_c238 * phi * N238
    
    # Depletion by fission
    depletion = sigma_f239 * phi * N239Pu
    
    return production - depletion


def dNFPdt(S, t):
    """
    Time derivative of lumped fission product concentration.
    Fission products are produced from fissions of U-235 and Pu-239.
    Units: [atoms/cm^3-s]
    """
    n = S[0]  # neutron density
    N235 = S[15]
    N239Pu = S[17]
    phi = eta * n * v  # neutron flux [n/cm^2-s]
    
    # Production from U-235 fission
    from_U235 = Y_FP * sigma_f235 * phi * N235
    
    # Production from Pu-239 fission
    from_Pu239 = Y_FP * sigma_f239 * phi * N239Pu
    
    return from_U235 + from_Pu239


def dBdt(S, t):
    """
    Time derivative of burnup.
    Burnup = integrated thermal power / heavy metal mass.
    Units: [MWd/kgU per second]
    """
    power_MW = qTotal(S) / 1.0e6  # total thermal power (fission + decay heat) in MW

    # dB/dt = P(MW) / M_HM(kg) / 86400(s/day)
    # Result in MWd/kgU per second
    return power_MW / (M_HM * 86400.0)


def qFuel(n, N235=N235_0, N239Pu=N239Pu_0):
    """
    Given neutron population and fissile concentrations, return fission power [W].
    """
    return Vr * VfFuel * (n * v) * macroSigmaF(N235, N239Pu) * Ef


def qDecay(S):
    """
    Return total post-fission decay heat power [W] from decay-heat groups D1..D3.
    """
    if len(S) >= 23:
        return float(np.sum(np.maximum(S[20:23], 0.0)))
    return 0.0


def qTotal(S):
    """
    Return total thermal power [W] deposited in fuel:
    prompt fission heat (1 - DECAY_HEAT_TOTAL_FRAC) + decay heat D1..D3.
    At steady state with constant fission power, qTotal equals qFuel.
    """
    q_fiss = qFuel(S[0], S[15], S[17])
    if len(S) >= 23:
        return (1.0 - DECAY_HEAT_TOTAL_FRAC) * q_fiss + qDecay(S)
    return q_fiss


def dDdt(S, t, group_index):
    """
    Time derivative of decay-heat power for group `group_index` (0..2) [W/s].
    """
    q_fiss = qFuel(S[0], S[15], S[17])
    D_curr = S[20 + group_index]
    return DECAY_HEAT_LAMBDAS[group_index] * (DECAY_HEAT_FRACTIONS[group_index] * q_fiss - D_curr)


def dTfdt(S, t, mdotC):
    """
    Time derivative of fuel temperature with improved heat transfer.
    Uses temperature-dependent properties, Dittus-Boelter correlation,
    and total fuel power (prompt fission + decay heat).
    """
    # Temperature-dependent UO2 heat capacity (J/g*K)
    T_fuel = S[7]  # fuel temperature at index 7
    CpUO2 = 0.2455 + 5.86e-5 * (T_fuel - 273.15)  # temperature dependent
    densityUO2 = 10.5  # g/cc (consistent with M_HM UO2 inventory)

    # Improved heat transfer coefficient using flow-dependent correlation
    # Dittus-Boelter-like correlation: h = h0 * (mdot/mdot0)^0.8
    h0 = 1.5  # W/cm^2*K baseline heat transfer coefficient
    mdot0 = 1000.e3  # reference flow rate
    h = h0 * (mdotC / mdot0) ** 0.8

    return (qTotal(S) - Ac * h * (S[7] - S[8])) / (densityUO2 * VfFuel * Vr * CpUO2)


def dTcdt(S, t, mdotC):
    """
    Time derivative of water coolant with improved heat transfer.
    Uses temperature-dependent properties and coolant volume fraction.
    """
    # Temperature-dependent water properties
    T_coolant = S[8]  # coolant temperature at index 8
    CpH2O = 4.2 + 0.001 * (T_coolant - 273.15)  # J/g*K (pressurized liquid water)
    densityH2O = 1.0  # g/cc
    
    # Use same improved heat transfer coefficient
    h0 = 1.5
    mdot0 = 1000.e3
    h = h0 * (mdotC / mdot0) ** 0.8
    
    return (Ac * h * (S[7] - S[8]) + CpH2O * (Tin - S[8]) * mdotC) / (densityH2O * VfH2O * Vr * CpH2O)


def diffRodWorth(h):
    """
    Differential control rod worth curve using sinusoidal shape [$/%].
    Total worth: ROD_WORTH_TOTAL ($) from fully inserted (0%) to fully withdrawn (100%).
    """
    return ROD_WORTH_TOTAL * (np.pi / 200.0) * np.sin(np.pi * h / 100.0)


def intRodWorth(h1, h2):
    """
    Integral control rod worth curve.
    Returns reactivity in dollars ($).
    Total worth: ROD_WORTH_TOTAL ($) from fully inserted (0%) to fully withdrawn (100%).
    """
    def integral(h):
        return -0.5 * ROD_WORTH_TOTAL * np.cos(np.pi * h / 100.0)

    return integral(h2) - integral(h1)


def rho(S, t, hrate, deltaT):
    """
    Total reactivity including fuel Doppler, moderator/coolant temperature,
    control rod, Xenon-135, Samarium-149 poisoning, and burnup-induced reactivity
    from isotope depletion.
    Reactivity in units of Dollars (deltaK / Beta).
    """
    # Temperature reactivity feedback: fuel Doppler + moderator/coolant
    rho_fuel = alphaF * (S[7] - Tin)
    rho_coolant = alphaM * (S[8] - Tin)
    rho_temp = rho_fuel + rho_coolant

    # Control rod reactivity
    # Physical interpretation:
    #   - RHO_EXCESS = core excess reactivity with NO rods inserted ($5.0)
    #   - intRodWorth(S[9], 100) = rod worth from current position to fully withdrawn
    #   - At h=100 (fully withdrawn): rho_rod = RHO_EXCESS - 0 = +$5.0
    #   - At h=0 (fully inserted): rho_rod = RHO_EXCESS - $10.0 = -$5.0 (subcritical)
    rho_rod = RHO_EXCESS - intRodWorth(S[9], 100.)

    N235 = S[15]
    N239Pu = S[17]
    NFP = S[18]
    sigma_f_curr = macroSigmaF(N235, N239Pu)

    # Xenon-135 poisoning reactivity (always negative)
    X = S[11]  # Xe-135 concentration
    rho_Xe = -(sigma_aX * eta * X) / (nu * sigma_f_curr * beta)

    # Samarium-149 poisoning reactivity (always negative)
    Sm = S[14]  # Sm-149 concentration
    rho_Sm = -(sigma_aSm * eta * Sm) / (nu * sigma_f_curr * beta)

    # Direct physical burnup reactivity from fissile inventory & lumped FP absorption
    delta_Sigma_f235 = FISSILE_GEOM_FACTOR * sigma_f235 * (N235 - N235_0)
    delta_Sigma_f239 = FISSILE_GEOM_FACTOR * sigma_f239 * (N239Pu - N239Pu_0)
    delta_Sigma_aFP = FISSILE_GEOM_FACTOR * sigma_aFP * NFP
    rho_burnup = (
        delta_Sigma_f235
        + (nu_239 / nu_235) * delta_Sigma_f239
        - delta_Sigma_aFP / nu_235
    ) / (Sigma_f0 * beta)

    return rho_temp + rho_rod + rho_Xe + rho_Sm + rho_burnup


def reactorSystem(S, t, hrate, deltaT, mdotC=1000.e3):
    """
    Complete reactor system with 6 delayed neutron groups, Xenon-135, Samarium-149 poisoning,
    fuel isotope depletion, burnup tracking, and 3 decay-heat groups.
    State vector S = [n, C1-C6, Tfuel, Tcoolant, rodPosition, I135, Xe135, Nd149, Pm149, Sm149,
                      N235, N238, N239Pu, NFP, Burnup, D1, D2, D3]
    Total: 23 state variables
    """
    n = S[0]
    C = S[1:7]
    T_fuel = S[7]
    T_coolant = S[8]
    rod = S[9]
    I = S[10]
    X = S[11]
    Nd = S[12]
    Pm = S[13]
    Sm = S[14]
    N235 = S[15]
    N238 = S[16]
    N239Pu = S[17]
    NFP = S[18]

    sigma_f_curr = max(FISSILE_GEOM_FACTOR * (sigma_f235 * max(N235, 0.0) + sigma_f239 * max(N239Pu, 0.0)), 1e-12)

    # Reactivity ($)
    rho_temp = alphaF * (T_fuel - Tin) + alphaM * (T_coolant - Tin)
    rho_rod = RHO_EXCESS - (-0.5 * ROD_WORTH_TOTAL * (np.cos(np.pi) - np.cos(np.pi * rod / 100.0)))
    rho_Xe = -(sigma_aX * eta * X) / (nu * sigma_f_curr * beta)
    rho_Sm = -(sigma_aSm * eta * Sm) / (nu * sigma_f_curr * beta)
    delta_Sigma_f235 = FISSILE_GEOM_FACTOR * sigma_f235 * (N235 - N235_0)
    delta_Sigma_f239 = FISSILE_GEOM_FACTOR * sigma_f239 * (N239Pu - N239Pu_0)
    delta_Sigma_aFP = FISSILE_GEOM_FACTOR * sigma_aFP * NFP
    rho_burnup = (
        delta_Sigma_f235
        + (nu_239 / nu_235) * delta_Sigma_f239
        - delta_Sigma_aFP / nu_235
    ) / (Sigma_f0 * beta)
    reactivity = rho_temp + rho_rod + rho_Xe + rho_Sm + rho_burnup

    dSdt = np.empty(23, dtype=float)

    # Point kinetics
    delayed_contribution = float(np.dot(lambda_i, C))
    ndot = beta * (reactivity - 1.0) / Lamb * n + delayed_contribution + S_source
    dSdt[0] = 0.0 if (n <= 0.0 and ndot < 0.0) else ndot

    Cdot = (beta_i / Lamb) * n - lambda_i * C
    Cdot = np.where((C < 0.0) & (Cdot < 0.0), 0.0, Cdot)
    dSdt[1:7] = Cdot

    # Power and decay heat
    q_fiss = Vr * VfFuel * (n * v) * sigma_f_curr * Ef
    D = S[20:23]
    q_decay = float(np.sum(np.maximum(D, 0.0)))
    q_tot = (1.0 - DECAY_HEAT_TOTAL_FRAC) * q_fiss + q_decay

    # Thermal hydraulics
    CpUO2 = 0.2455 + 5.86e-5 * (T_fuel - 273.15)
    CpH2O = 4.2 + 0.001 * (T_coolant - 273.15)
    h = 1.5 * (mdotC / 1000.e3) ** 0.8
    q_conv = Ac * h * (T_fuel - T_coolant)
    dSdt[7] = (q_tot - q_conv) / (10.5 * VfFuel * Vr * CpUO2)
    dSdt[8] = (q_conv + CpH2O * (Tin - T_coolant) * mdotC) / (1.0 * VfH2O * Vr * CpH2O)
    dSdt[9] = hrate

    # Fission product poisons
    phi_p = eta * n
    phi = phi_p * v
    dSdt[10] = gamma_I * sigma_f_curr * phi - lambda_I * I
    dSdt[11] = gamma_X * sigma_f_curr * phi + lambda_I * I - lambda_X * X - sigma_aX * phi * X
    dSdt[12] = gamma_Nd * sigma_f_curr * phi - lambda_Nd * Nd
    dSdt[13] = lambda_Nd * Nd - lambda_Pm * Pm - sigma_aPm * phi * Pm
    dSdt[14] = lambda_Pm * Pm - sigma_aSm * phi * Sm

    # Burnup & fuel isotope depletion
    fiss_235 = sigma_f235 * phi * N235
    cap_238 = sigma_c238 * phi * N238
    fiss_239 = sigma_f239 * phi * N239Pu
    dSdt[15] = -fiss_235
    dSdt[16] = -cap_238
    dSdt[17] = cap_238 - fiss_239
    dSdt[18] = Y_FP * (fiss_235 + fiss_239)
    dSdt[19] = (q_tot / 1.0e6) / (M_HM * 86400.0)

    # Decay-heat groups
    dSdt[20:23] = DECAY_HEAT_LAMBDAS * (DECAY_HEAT_FRACTIONS * q_fiss - D)

    return dSdt
