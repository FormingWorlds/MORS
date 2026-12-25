from __future__ import annotations

import logging

import numpy as np
import pytest
from numpy.testing import assert_allclose

import mors.spectrum as spec
import mors.synthesis as synth

pytestmark = [pytest.mark.unit, pytest.mark.timeout(30)]

# GetProperties


@pytest.mark.reference_pinned
@pytest.mark.physics_invariant
@pytest.mark.parametrize(
    'Mstar,pctle,age,Lxuv_dict,Lbol_val',
    ((1.0, 50.0, 1000.0, {'Lx': 1.0e28, 'Leuv1': 2.0e28, 'Leuv2': 3.0e28}, 1.0),),
)
def test_GetProperties_flux_budget(
    monkeypatch, Mstar, pctle, age, Lxuv_dict, Lbol_val, validation_plot
):
    """
    Relates to synthesis.GetProperties():

    - Uses Value() for Rstar/Teff
    - Uses Percentile() for Omega
    - Uses Lxuv() for Lx/Leuv1/Leuv2
    - Computes F_k = L_k / (4*pi*AU^2)
    - Computes Planckian band integral F_pl via PlanckFunction_surf + ScaleTo1AU + trapezoid
    - Defines UV as remainder:
        F_uv = F_bo - F_xr - F_e1 - F_e2 - F_pl
    """

    def fake_Value(Mstar_in, age_in, key):
        if key == 'Rstar':
            return 1.0  # Rsun
        if key == 'Teff':
            return 5000.0
        raise KeyError(key)

    monkeypatch.setattr(synth, 'Value', fake_Value)
    monkeypatch.setattr(synth, 'Percentile', lambda **kwargs: 1.0)
    monkeypatch.setattr(synth, 'Lxuv', lambda **kwargs: dict(Lxuv_dict))
    monkeypatch.setattr(synth, 'Lbol', lambda M, a: Lbol_val)

    # Make Planck contribution small: set surface flux = 0 everywhere
    monkeypatch.setattr(
        spec, 'PlanckFunction_surf', lambda wl, Teff: np.zeros_like(wl, dtype=float)
    )
    monkeypatch.setattr(spec, 'ScaleTo1AU', lambda fl, R_star: fl)

    out = synth.GetProperties(Mstar=Mstar, pctle=pctle, age=age)

    # Check keys exist
    for k in [
        'age',
        'radius',
        'Teff',
        'L_bo',
        'L_xr',
        'L_e1',
        'L_e2',
        'L_pl',
        'L_uv',
        'F_bo',
        'F_xr',
        'F_e1',
        'F_e2',
        'F_pl',
        'F_uv',
    ]:
        assert k in out

    # Recompute expected area and fluxes using same constants as code
    area = 4.0 * synth.const.Pi * synth.const.AU * synth.const.AU

    expected_L_bo = Lbol_val * synth.const.LbolSun
    expected_L_xr = Lxuv_dict['Lx']
    expected_L_e1 = Lxuv_dict['Leuv1']
    expected_L_e2 = Lxuv_dict['Leuv2']

    expected_F_bo = expected_L_bo / area
    expected_F_xr = expected_L_xr / area
    expected_F_e1 = expected_L_e1 / area
    expected_F_e2 = expected_L_e2 / area

    # Planck patched to zero
    expected_F_pl = 0.0
    expected_L_pl = 0.0

    # UV remainder
    expected_F_uv = (
        expected_F_bo - expected_F_xr - expected_F_e1 - expected_F_e2 - expected_F_pl
    )
    expected_L_uv = expected_F_uv * area

    keys = ('F_bo', 'F_xr', 'F_e1', 'F_e2', 'F_pl', 'F_uv')
    ret = tuple(out[k] for k in keys)
    exp = (
        expected_F_bo,
        expected_F_xr,
        expected_F_e1,
        expected_F_e2,
        expected_F_pl,
        expected_F_uv,
    )
    assert_allclose(ret, exp, rtol=1e-12, atol=0.0)

    retL = (out['L_bo'], out['L_xr'], out['L_e1'], out['L_e2'], out['L_pl'], out['L_uv'])
    expL = (
        expected_L_bo,
        expected_L_xr,
        expected_L_e1,
        expected_L_e2,
        expected_L_pl,
        expected_L_uv,
    )
    assert_allclose(retL, expL, rtol=1e-12, atol=0.0)

    # Closure holds by construction (UV is the bolometric remainder); the band
    # pins above carry the per-band checks.
    band_sum = out['F_xr'] + out['F_e1'] + out['F_e2'] + out['F_pl'] + out['F_uv']
    assert_allclose(band_sum, out['F_bo'], rtol=1e-12, atol=0.0)

    def figure():
        import matplotlib.pyplot as plt

        bands = ['F_xr', 'F_e1', 'F_e2', 'F_uv', 'F_bo']
        expect = dict(zip(keys, exp))
        got = dict(zip(keys, ret))
        fig, ax = plt.subplots()
        ax.bar(bands, [got[b] for b in bands], color='0.75', label='code')
        ax.plot(bands, [expect[b] for b in bands], 'o', label='expected')
        ax.plot(['F_bo'], [band_sum], '_', ms=30, mew=2, label='sum of the bands')
        ax.set(yscale='log', ylabel='flux at 1 AU [erg s$^{-1}$ cm$^{-2}$]')
        ax.legend(fontsize='small')
        fig.tight_layout()
        return fig

    validation_plot(figure, 'mors_synthesis_flux_budget')


@pytest.mark.physics_invariant
def test_GetProperties_planck_trapezoid_constant(monkeypatch):
    """A unit Planck flux over the pl band integrates to the band width.

    Analytical limit: with the surface Planck flux patched to 1 at 1 AU, the pl
    band integral reduces to the width of the pl band. Pinning against the
    hand-computed width, plus a positivity guard, rejects a wrong trapezoid
    weight or a dropped bin width in the band integration.
    """
    # Patch dependencies
    monkeypatch.setattr(synth, 'Value', lambda M, a, k: 1.0 if k == 'Rstar' else 5000.0)
    monkeypatch.setattr(synth, 'Percentile', lambda **kwargs: 1.0)
    monkeypatch.setattr(synth, 'Lxuv', lambda **kwargs: {'Lx': 0.0, 'Leuv1': 0.0, 'Leuv2': 0.0})
    monkeypatch.setattr(synth, 'Lbol', lambda M, a: 1.0)

    # Make Planck flux at 1 AU be exactly 1 everywhere in wl_pl
    monkeypatch.setattr(
        spec, 'PlanckFunction_surf', lambda wl, Teff: np.ones_like(wl, dtype=float)
    )
    monkeypatch.setattr(spec, 'ScaleTo1AU', lambda fl, R_star: fl)

    out = synth.GetProperties(Mstar=1.0, pctle=50.0, age=1000.0)

    wlmin, wlmax = spec.bands_limits['pl']
    expected_F_pl = wlmax - wlmin  # integral of 1 dlambda over the pl band

    # A unit integrand yields a strictly positive band integral.
    assert out['F_pl'] > 0.0
    assert_allclose(out['F_pl'], expected_F_pl, rtol=1e-12, atol=0.0)


# CalcBandScales


@pytest.mark.physics_invariant
@pytest.mark.parametrize(
    'modern_dict,hist_dict,expected',
    (
        (
            {'F_xr': 1.0, 'F_e1': 2.0, 'F_e2': 4.0, 'F_uv': 8.0, 'F_pl': 16.0, 'F_bo': 32.0},
            {'F_xr': 2.0, 'F_e1': 6.0, 'F_e2': 8.0, 'F_uv': 4.0, 'F_pl': 8.0, 'F_bo': 64.0},
            {'Q_xr': 2.0, 'Q_e1': 3.0, 'Q_e2': 2.0, 'Q_uv': 0.5, 'Q_pl': 0.5, 'Q_bo': 2.0},
        ),
    ),
)
def test_CalcBandScales(modern_dict, hist_dict, expected):
    """
    Relates to synthesis.CalcBandScales():
      for key in spec.bands_limits.keys():
          Q_key = hist["F_key"] / modern["F_key"]
    """
    with pytest.warns(DeprecationWarning, match='CalcBandScales is deprecated'):
        q = synth.CalcBandScales(modern_dict, hist_dict)
    # Band-scale factors are ratios of positive historical-to-modern fluxes, so
    # every returned scale is strictly positive.
    assert all(val > 0.0 for val in q.values())
    for k, v in expected.items():
        assert_allclose(q[k], v, rtol=0, atol=0)


# CalcScaledSpectrumFromProps


@pytest.mark.physics_invariant
@pytest.mark.parametrize(
    'wl,fl,expected_mult',
    (
        (
            # includes overlap (11 nm -> ['xr','e1'] -> uses 'xr')
            np.array([1.0, 5.0, 9.0, 11.0, 12.0, 20.0, 31.0, 40.0, 100.0, 500.0]),
            np.ones(10) * 10.0,
            # multipliers per wl:
            # 1,5,9,11,12  -> xr
            # 20,31        -> e1
            # 40           -> e2
            # 100          -> uv
            # 500          -> pl
            np.array([2.0, 2.0, 2.0, 2.0, 2.0, 3.0, 3.0, 4.0, 5.0, 6.0]),
        ),
    ),
)
def test_CalcScaledSpectrumFromProps_scales_by_first_band(wl, fl, expected_mult):
    """Rescaling a spectrum keeps the wavelength grid and scales flux per band.

    Each wavelength is scaled by the band-scale factor of the first band it
    falls in (an overlap wavelength uses the shorter-wavelength band). The
    wavelength grid must be left untouched (symmetry) while the flux is
    multiplied bin-by-bin, so a mis-assigned band or a shifted grid fails.
    """
    modern = spec.Spectrum().LoadDirectly(wl, fl)

    modern_dict = {'F_xr': 1, 'F_e1': 1, 'F_e2': 1, 'F_uv': 1, 'F_pl': 1, 'F_bo': 1}
    hist_dict = {'F_xr': 2, 'F_e1': 3, 'F_e2': 4, 'F_uv': 5, 'F_pl': 6, 'F_bo': 1}

    with pytest.warns(DeprecationWarning, match='CalcScaledSpectrumFromProps is deprecated'):
        hist = synth.CalcScaledSpectrumFromProps(modern, modern_dict, hist_dict)

    assert_allclose(hist.wl, modern.wl, rtol=0, atol=0)
    assert_allclose(hist.fl, modern.fl * expected_mult, rtol=0, atol=0)


# FitModernProperties


@pytest.mark.parametrize(
    'age_in,minimize_x,expected',
    (
        # age <= 0 => fit_age False => x0=[1.0], return (x[0], age_in)
        (-1.0, np.array([0.7]), (0.7, -1.0)),
        # age > 0 => fit_age True => x0=[1.0,1000.0], return (x[0], x[1])
        (1000.0, np.array([0.8, 900.0]), (0.8, 900.0)),
    ),
)
def test_FitModernProperties_returns_minimize_solution(
    monkeypatch, age_in, minimize_x, expected
):
    """
    Relates to synthesis.FitModernProperties():

      - Calls modern_spec.CalcBandFluxes()
      - Builds objective _fev() that calls GetProperties()
      - Calls scipy.optimize.minimize(...)
      - Returns best_pctle = result.x[0]
      - Returns best_age   = result.x[1] if fit_age else input age

    Minimize is patched to avoid depending on real stellar models.
    """
    # Make a small valid spectrum (LoadDirectly requires >=10 bins)
    wl = np.linspace(1.0, 900.0, 50)
    fl = np.ones_like(wl)
    modern_spec = spec.Spectrum().LoadDirectly(wl, fl)

    class FakeResult:
        def __init__(self, x):
            self.success = True
            self.x = x

    def fake_minimize(func, x0, method=None):
        # check x0 shape matches code's logic
        if age_in > 0:
            assert len(x0) == 2
            assert_allclose(x0[0], 1.0, rtol=0, atol=0)
            assert_allclose(x0[1], 1000.0, rtol=0, atol=0)
        else:
            assert len(x0) == 1
            assert_allclose(x0[0], 1.0, rtol=0, atol=0)
        return FakeResult(minimize_x)

    monkeypatch.setattr(synth, 'minimize', fake_minimize)

    # Patch GetProperties
    monkeypatch.setattr(
        synth,
        'GetProperties',
        lambda Mstar, pctle, age: {
            # provide the keys _fev uses
            'F_xr': 1.0,
            'F_e1': 1.0,
            'F_e2': 1.0,
            'F_uv': 1.0,
        },
    )

    best_pctle, best_age = synth.FitModernProperties(modern_spec, Mstar=1.0, age=age_in)
    assert_allclose((best_pctle, best_age), expected, rtol=0, atol=0)


@pytest.mark.physics_invariant
def test_CalcScaledSpectrumFromProps_skips_out_of_band_wavelengths():
    """A wavelength outside every bandpass keeps its modern flux unchanged.

    The X-ray band starts at 0.517 nm, so a bin at 0.1 nm lies below all
    bandpasses and WhichBand returns None; that bin must be passed through
    unscaled while in-band bins are multiplied by their band-scale factor.
    This exercises the None-band guard and confirms the grid is preserved.
    """
    # 0.1 nm is below the X-ray lower edge (0.517 nm) so it is in no band; the
    # remaining bins sit inside xr / e1 / uv respectively.
    wl = np.array([0.1, 1.0, 5.0, 9.0, 11.0, 20.0, 31.0, 100.0, 200.0, 300.0])
    fl = np.ones(10) * 10.0
    modern = spec.Spectrum().LoadDirectly(wl, fl)

    modern_dict = {'F_xr': 1, 'F_e1': 1, 'F_e2': 1, 'F_uv': 1, 'F_pl': 1, 'F_bo': 1}
    hist_dict = {'F_xr': 2, 'F_e1': 3, 'F_e2': 4, 'F_uv': 5, 'F_pl': 6, 'F_bo': 1}

    with pytest.warns(DeprecationWarning, match='CalcScaledSpectrumFromProps is deprecated'):
        hist = synth.CalcScaledSpectrumFromProps(modern, modern_dict, hist_dict)

    # Grid untouched.
    assert_allclose(hist.wl, modern.wl, rtol=0, atol=0)

    # The 0.1 nm bin is out of band and keeps its modern flux (scale factor 1).
    assert_allclose(hist.fl[0], modern.fl[0], rtol=0, atol=0)

    # The in-band bins are scaled by their band factor; the 1.0 nm bin is X-ray
    # (Q_xr = 2), so it must differ from the untouched out-of-band bin.
    assert_allclose(hist.fl[1], modern.fl[1] * 2.0, rtol=0, atol=0)
    assert hist.fl[1] > hist.fl[0]


@pytest.mark.physics_invariant
@pytest.mark.parametrize(
    'age_in,x0_expected_len',
    (
        (-1.0, 1),  # age <= 0 => fit_age False => single-parameter objective
        (1000.0, 2),  # age > 0 => fit_age True => two-parameter objective
    ),
)
def test_FitModernProperties_objective_residual_is_nonnegative(
    monkeypatch, age_in, x0_expected_len
):
    """The fit objective returns the root-sum-square band-flux mismatch.

    Driving the real objective once (via a minimize stub that evaluates the
    initial guess) exercises both the fit_age and fixed-age branches and the
    residual accumulation. GetProperties is stubbed, so the age argument it
    receives is not observed and the clamp value is not asserted here. With the
    model band fluxes fixed and the measured band fluxes set to zero, the
    residual reduces to the RSS of the width-normalised model fluxes, which is
    strictly positive here.
    """
    wl = np.linspace(1.0, 900.0, 50)
    fl = np.ones_like(wl)
    modern_spec = spec.Spectrum().LoadDirectly(wl, fl)

    # Fix the measured per-band integrated fluxes to zero so the residual is a
    # closed-form function of the (mocked) model band fluxes only.
    def fake_calc_band_fluxes():
        modern_spec.fl_integ = {'xr': 0.0, 'e1': 0.0, 'e2': 0.0, 'uv': 0.0}

    monkeypatch.setattr(modern_spec, 'CalcBandFluxes', fake_calc_band_fluxes)

    # Model band fluxes [erg s-1 cm-2]; distinct per band so a dropped term shows.
    model_props = {'F_xr': 1.0, 'F_e1': 2.0, 'F_e2': 3.0, 'F_uv': 4.0}
    monkeypatch.setattr(
        synth,
        'GetProperties',
        lambda Mstar, pctle, age: dict(model_props),
    )

    captured = {}

    class FakeResult:
        def __init__(self, x):
            self.success = True
            self.x = x

    def fake_minimize(func, x0, method=None):
        assert len(x0) == x0_expected_len
        captured['residual'] = func(x0)
        return FakeResult(np.atleast_1d(x0).astype(float))

    monkeypatch.setattr(synth, 'minimize', fake_minimize)

    synth.FitModernProperties(modern_spec, Mstar=1.0, age=age_in)

    # Closed-form residual: sqrt(sum_k (F_k / width_k)^2) with zero measured flux.
    expected = 0.0
    for k in ('xr', 'e1', 'e2', 'uv'):
        lim = spec.bands_limits[k]
        wid = lim[1] - lim[0]
        expected += (model_props['F_' + k] / wid) ** 2
    expected = np.sqrt(expected)

    residual = captured['residual']

    # The objective is a Euclidean distance, so it is non-negative.
    assert residual >= 0.0

    # Pin the width-normalised value. A wrong formula that skips the per-band
    # width normalisation would instead give sqrt(1 + 4 + 9 + 16) ~ 5.48, which
    # differs from the correct ~0.13 by far more than the tolerance.
    assert_allclose(residual, expected, rtol=1e-12, atol=0.0)
    wrong_no_width = np.sqrt(1.0 + 4.0 + 9.0 + 16.0)
    assert abs(residual - wrong_no_width) > 1.0


def test_FitModernProperties_logs_error_on_failed_fit(monkeypatch, caplog):
    """A non-converged optimisation is reported without raising.

    When scipy.optimize.minimize returns success=False, the routine logs an
    error and still returns the best available parameters rather than crashing,
    so a failed fit does not abort the calling evolution step.
    """
    wl = np.linspace(1.0, 900.0, 50)
    fl = np.ones_like(wl)
    modern_spec = spec.Spectrum().LoadDirectly(wl, fl)

    monkeypatch.setattr(
        synth,
        'GetProperties',
        lambda Mstar, pctle, age: {'F_xr': 1.0, 'F_e1': 1.0, 'F_e2': 1.0, 'F_uv': 1.0},
    )

    class FailedResult:
        success = False
        x = np.array([0.42])

    monkeypatch.setattr(synth, 'minimize', lambda func, x0, method=None: FailedResult())

    with caplog.at_level(logging.ERROR, logger='fwl.mors.synthesis'):
        best_pctle, best_age = synth.FitModernProperties(modern_spec, Mstar=1.0, age=-1.0)

    # The failure is surfaced as an error-level log record.
    assert any(rec.levelno == logging.ERROR for rec in caplog.records)

    # Despite the failure the routine returns the reported solution and the
    # unchanged input age (fit_age False), not a raised exception.
    assert_allclose(best_pctle, 0.42, rtol=0, atol=0)
    assert_allclose(best_age, -1.0, rtol=0, atol=0)
