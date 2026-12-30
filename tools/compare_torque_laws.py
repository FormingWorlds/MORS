"""Compare torque laws on Spada tracks with the MORS coefficients.

Masses are in solar masses, ages in Myr and rates in solar rotation units.
"""

from __future__ import annotations

from unittest.mock import patch

import numpy as np

from mors import NewParams, Star, StarEvo, physicalmodel

# fmt: off
MASSES = {
    5: (0.35, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.1, 1.15, 1.2, 1.21, 1.22, 1.23, 1.24, 1.25),
    50: (0.35, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.94, 0.98, 1, 1.02, 1.04, 1.06, 1.08,
         1.1, 1.12, 1.14, 1.15, 1.16, 1.17, 1.18, 1.188, 1.19, 1.2, 1.21, 1.22, 1.23, 1.24, 1.25),
    95: (0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.7, 0.8, 0.9, 0.95, 1, 1.01, 1.02, 1.03, 1.04,
         1.045, 1.05, 1.055, 1.06, 1.07, 1.08, 1.1, 1.12, 1.15, 1.17, 1.2, 1.22, 1.24, 1.25),
}
# fmt: on
coupling = physicalmodel._torqueCoreEnvelope
growth = physicalmodel._torqueCoreGrowth


def shear_coupling(state, params):
    """Return torques (erg) with the rate difference in Johnstone et al. (2021), Eq. 12."""
    shear = abs(state['OmegaCore'] - state['OmegaEnv'])
    # With timeCEmin = 0, the torque scales as the inverse coupling time.
    factor = (shear / state['OmegaEnv']) ** (-params['bCoreEnvelope'])
    return tuple(torque * factor for torque in coupling(state, params))


def shrinking_core(state):
    """Return torques (erg) with the core rate for mass loss, as specified after Eq. 13."""
    rate = state['OmegaCore'] if state['dMcoredt'] < 0 else state['OmegaEnv']
    return growth(dict(state, OmegaEnv=rate))


def compare(mass, percentile, ages, name, law):
    """Return X-ray and EUV luminosities (erg/s) for MORS and the alternative law."""
    # The solver can stop 0.1% early. Request one more age beyond the comparison.
    grid = np.append(ages, ages[-1] / 0.999)
    params = NewParams(AgeHZ=4900)  # Below the end of the shortest track (Myr).
    args = dict(Mstar=mass, percentile=percentile, AgesOut=grid, params=params)
    base = Star(**args)
    with patch.object(physicalmodel, name, law):
        other = Star(**args)
    take = slice(1, len(ages) + 1)
    np.testing.assert_array_equal(base.AgeTrack[take], other.AgeTrack[take])
    np.testing.assert_allclose(base.AgeTrack[take], ages, rtol=0, atol=1e-3)
    return np.array([[s.LxTrack[take], s.LeuvTrack[take]] for s in (base, other)])


if __name__ == '__main__':
    ages = np.linspace(10, 110, 1001)
    print('Mass (Msun), percentile, peak (%), age (Myr), above 5% (Myr), energy change (%)')
    for mass, pc in [(0.8, 50), (1.0, 50), (1.1, 50), (1.15, 50), (1.2, 50), (1.2, 95)]:
        tracks = compare(mass, pc, ages, '_torqueCoreGrowth', shrinking_core)
        base, other = tracks.sum(axis=1)
        change = 100 * (other / base - 1)
        i = change.argmax()
        over = np.diff(ages)[change[1:] > 5].sum()
        energy = 100 * (np.trapezoid(other, ages) / np.trapezoid(base, ages) - 1)
        print(f'{mass:.2f}, {pc}, {change[i]:.3f}, {ages[i]:.1f}, {over:.1f}, {energy:.3f}')

    print('Percentile, max |X-ray change| (%), max |EUV change| (%), X-ray peak mass (Msun)')
    for pc, masses in MASSES.items():
        peaks = []
        for mass in masses:
            model = StarEvo()
            model.LoadTrack(mass)
            end = min(5000, 0.999 * model.ModelData[mass]['Age'][-1])
            grid = np.r_[np.arange(10, 200.1, 0.2), np.geomspace(202, end, 300)]
            base, other = compare(mass, pc, grid, '_torqueCoreEnvelope', shear_coupling)
            peaks.append(np.max(np.abs(100 * (other / base - 1)), axis=1))
        xray, euv = np.max(peaks, axis=0)
        mass = masses[np.argmax(peaks, axis=0)[0]]
        print(f'{pc}, {xray:.3f}, {euv:.3f}, {mass:.3f}')
