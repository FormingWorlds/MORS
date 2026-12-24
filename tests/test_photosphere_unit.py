"""Tests for src/mors/photosphere.py.

The spectra are toy files and the track is a toy star that warms and contracts (``toy_star.py``).
Invariants: the light of the spectrum is the bolometric flux of the track; flux finite and not
negative; one wavelength grid at all ages, up to 1 mm; the shape today is that of the given spectrum;
a black body above 2.5 um. The tests with real spectra and tracks are in
``test_photosphere.py``. Anchor: docs/Validation/photosphere.md.
"""

from __future__ import annotations

import logging

import numpy as np
import pytest

pytest.importorskip('hypothesis')
from hypothesis import HealthCheck, given, settings  # noqa: E402
from hypothesis import strategies as st  # noqa: E402
from toy_star import (  # noqa: E402
    AU_CM,
    ToyBaraffeTrack,
    ToyStar,
    black_body,
    toy_star_at,
    write_phoenix_files,
)

from mors import StarLight  # noqa: E402
from mors.phoenix import PhoenixGrid, log_g  # noqa: E402
from mors.photosphere import FLUX_MIN  # noqa: E402

pytestmark = [pytest.mark.unit, pytest.mark.timeout(30)]

NOW = 1000.0  # age today of the toy star [Myr]
once_per_example = settings(
    max_examples=40, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)


def _today(grid, age=NOW):
    """Spectrum at 1 au of the toy star at `age` [Myr], with a flat part from 1 to 300 nm that has
    a point on each edge of the bands and one just below 300 nm."""
    teff, radius, _ = toy_star_at(age)
    wl, fl = grid.spectrum(teff, log_g(1.0, radius))
    fl = fl * (radius * 6.957e10 / AU_CM) ** 2
    short = np.union1d(np.geomspace(1.0, 299.0, 60), [12.5, 32.0, 92.0, 299.9, 300.0])
    return np.append(short, wl), np.append(np.full(short.size, 1e-3 * fl[0]), fl)


def _light(grid, track=ToyStar, *, age=NOW):
    """Light of the toy star, whose known spectrum is that of `age` [Myr]."""
    return StarLight(track(), grid, age, *_today(grid, age))


def _level(light):
    """Light above the black-body start over a black body of the Teff of today."""
    far = light.wl > light.wl_black_body
    return light.fl_now[far] / black_body(light.wl[far], light.now.teff)


# Light of the star


@pytest.mark.physics_invariant
@once_per_example
@given(log_age=st.floats(0.0, 4.0), track=st.sampled_from([ToyStar, ToyBaraffeTrack]))
def test_at_every_age_the_light_is_that_of_the_track(toy_grid, log_age, track):
    """At any age from 1 Myr to 10 Gyr the integral of the spectrum is the bolometric flux of the
    track at 1 au within 1e-6, the flux is finite and not negative, and the wavelengths are the
    same at each age, increase and reach 1 mm."""
    light = _light(toy_grid, track)
    wl, fl = light.spectrum(10**log_age)
    expected = toy_star_at(10**log_age)[2] / (4 * np.pi * AU_CM**2)
    assert np.trapezoid(fl, wl) == pytest.approx(expected, rel=1e-6)
    assert np.isfinite(fl).all() and fl.min() >= 0
    assert (np.diff(wl) > 0).all() and wl[-1] == pytest.approx(1e6, rel=1e-12)
    np.testing.assert_array_equal(wl, light.spectrum(NOW)[0])


@pytest.mark.physics_invariant
def test_today_the_spectrum_keeps_its_shape(toy_grid):
    """At `age_now` every wavelength has the same factor on the given spectrum, within 1e-12."""
    light = _light(toy_grid)
    wl, fl = light.spectrum(NOW)
    own = wl <= light.wl_black_body
    given_wl, given_fl = _today(toy_grid)
    np.testing.assert_array_equal(wl[own], given_wl)
    factor = fl[own] / given_fl
    np.testing.assert_allclose(factor, factor[0], rtol=1e-12)
    assert factor[0] == pytest.approx(1.0, abs=0.1)  # the toy star has the light of its track


@pytest.mark.physics_invariant
@pytest.mark.parametrize('track', [ToyStar, ToyBaraffeTrack])
def test_the_change_of_each_part_of_the_spectrum(toy_grid, track):
    """From 1 Gyr back to 10 Myr, before the scaling to L: X-ray, EUV1 and EUV2 follow their own
    light of a `Star` and all light of a `BaraffeTrack`, 92 to 300 nm follows all light, 300 nm to
    2.5 um the ratio of the two surface spectra times the ratio of the areas, and above 2.5 um the
    ratio of two black bodies at the median level of the PHOENIX ratio over the last 6 % in
    wavelength."""
    light = _light(toy_grid, track)
    age, wl, star = 10.0, light.wl, ToyStar()
    ratio = light.change(light.state(age))
    names = ['Lx', 'Leuv1', 'Leuv2', 'Lbol'] if track is ToyStar else ['Lbol'] * 4
    expected = [star.Value(age, n) / star.Value(NOW, n) for n in names]
    for lo, hi, factor in zip((0, 12.5, 32, 92), (12.5, 32, 92, 300), expected):
        part = (wl >= lo) & (wl < hi)
        assert part.sum() > 5
        np.testing.assert_allclose(ratio[part], factor, rtol=1e-12)
    if track is ToyStar:
        assert np.diff(np.sort(np.log(expected))).min() > 0.2  # the 4 factors do differ

    (teff, radius, _), (teff0, radius0, _) = toy_star_at(age), toy_star_at(NOW)
    area = (radius / radius0) ** 2
    part = (wl > 310) & (wl < 2480)
    surface = toy_grid.spectrum(teff, log_g(1.0, radius))[1]
    surface0 = toy_grid.spectrum(teff0, log_g(1.0, radius0))[1]
    phoenix = (wl > 300) & (wl <= light.wl_black_body)
    direct = np.interp(wl[part], wl[phoenix], surface / surface0) * area
    np.testing.assert_allclose(ratio[part], direct, rtol=2e-3)
    first = (surface / surface0)[0] * area
    assert ratio[wl == 300] == pytest.approx(first, rel=0.02)  # the mean of the first bin
    assert first < 0.8 * expected[3]  # the light at 300 nm fell more than all light

    far = wl > 2500
    level = ratio[far] / (black_body(wl[far], teff) / black_body(wl[far], teff0))
    # The constants of the source and of the test differ by 7e-6
    np.testing.assert_allclose(level, level[0], rtol=1e-4)
    end = wl[phoenix] > 2500 / 1.06
    bodies = black_body(wl[phoenix][end], teff) / black_body(wl[phoenix][end], teff0)
    levels = (surface / surface0)[end] / bodies * area
    median = np.median(levels)
    assert level[0] == pytest.approx(median, rel=5e-3)  # the bins are 0.5 % wide
    assert abs(np.mean(levels) / median - 1) > 0.01  # the mean of the band is another level
    end_level = ratio[~far][-1] / black_body(2500.0, teff) * black_body(2500.0, teff0)
    assert abs(end_level / median - 1) > 0.02  # and the last point another one


@pytest.mark.physics_invariant
def test_the_light_above_2500_nm_barely_depends_on_the_age_of_the_given_spectrum(toy_grid):
    """A PHOENIX star at 30 Myr has within 0.5 % the same light above 2.5 um whether its known
    spectrum is that of 1 Gyr or that of 10 Myr, although the band at the end of the files changes
    with Teff. With real spectra the limit is 2 %."""
    old, young = _light(toy_grid), _light(toy_grid, age=10.0)
    wl, fl = old.spectrum(30.0)
    np.testing.assert_allclose(young.wl, wl, rtol=1e-12)
    far = wl > 2500
    np.testing.assert_allclose(young.spectrum(30.0)[1][far], fl[far], rtol=5e-3)
    assert np.trapezoid(fl[far], wl[far]) > 0.02 * np.trapezoid(fl, wl)


# Spectrum of today


@pytest.mark.physics_invariant
@pytest.mark.parametrize('track', [ToyStar, ToyBaraffeTrack])
def test_without_a_spectrum_the_star_has_the_phoenix_spectrum_of_its_track(toy_grid, track):
    """A star without a given spectrum has at `age_now` the PHOENIX spectrum of its own Teff and
    log g, seen from 1 au: the surface flux times (R / au)^2. Its state is that of the track."""
    light = StarLight(track(), toy_grid, NOW)
    teff, radius, lum = toy_star_at(NOW)
    # Nominal G M_sun of the IAU, 1.3271244e26 cm3 s-2, which MORS has within 8e-4
    assert light.now[:3] == pytest.approx((teff, radius, 4.4381), abs=5e-4)
    assert light.now.flux[-1] == pytest.approx(lum / (4 * np.pi * AU_CM**2), rel=1e-12)
    wl, surface = toy_grid.spectrum(teff, light.now.logg)
    own = light.wl <= light.wl_black_body
    np.testing.assert_array_equal(light.wl[own], wl)
    np.testing.assert_allclose(
        light.fl_now[own], surface * (radius * 6.957e10 / AU_CM) ** 2, rtol=1e-12
    )


@pytest.mark.physics_invariant
@pytest.mark.parametrize('first', [0, 1])
def test_two_stars_on_one_grid_point_keep_their_own_light(toy_grid, first):
    """2 stars with 1 grid and equal Teff and log g, but radii in the ratio 1.5, get spectra today
    in the ratio of the radii squared, 2.25, in either order: no scaled spectrum is shared."""

    class Star(ToyStar):
        def __init__(self, scale):
            self.scale, self.Mstar = scale, scale**2  # M / R^2 stays

        def Value(self, age, name):
            return super().Value(age, name) * {'Teff': 1, 'Rstar': self.scale}.get(
                name, self.Mstar
            )

    scales = (1.0, 1.5) if first == 0 else (1.5, 1.0)
    lights = {scale: StarLight(Star(scale), toy_grid, NOW) for scale in scales}
    assert lights[1.0].now[::2] == pytest.approx(lights[1.5].now[::2], rel=1e-12)
    np.testing.assert_allclose(lights[1.5].fl_now, 2.25 * lights[1.0].fl_now, rtol=1e-12)


@pytest.mark.physics_invariant
def test_the_black_body_joins_the_level_of_the_spectrum(toy_grid):
    """Above the end of the given spectrum the light today is a black body of the Teff of the
    star, at the median level of the last 6 % in wavelength, so 1 noisy last point does not set
    the level."""
    wl, fl = _today(toy_grid)
    fl[-1] *= 0.5
    light = StarLight(ToyStar(), toy_grid, NOW, wl, fl)
    level = _level(light)
    assert light.wl_black_body == wl[-1] and level.size > 300
    np.testing.assert_allclose(level, level[0], rtol=1e-4)
    window = wl > wl[-1] / 1.06
    median = np.median(fl[window] / black_body(wl[window], light.now.teff))
    assert level[0] == pytest.approx(median, rel=1e-4)


@pytest.mark.physics_invariant
@pytest.mark.parametrize('flux', [0.0, -1.0, np.nan])
def test_the_black_body_starts_at_the_last_wavelength_with_light(toy_grid, flux):
    """A given spectrum whose last 100 points have no light, as an observed one can have, goes on
    as a black body from its last point with light, at the level of the points before it. The
    star keeps its light above 2.5 um."""
    wl, fl = _today(toy_grid)
    whole = StarLight(ToyStar(), toy_grid, NOW, wl, fl).spectrum(NOW)
    fl[-100:] = flux
    light = StarLight(ToyStar(), toy_grid, NOW, wl, fl)
    assert light.wl_black_body == wl[-101]
    np.testing.assert_array_equal(light.wl[: wl.size - 100], wl[:-100])
    end = StarLight(ToyStar(), toy_grid, NOW, wl[:-100], fl[:-100])
    np.testing.assert_array_equal(light.fl_now, end.fl_now)
    at_5_um = [np.interp(5000.0, *s) for s in (light.spectrum(NOW), whole)]
    assert at_5_um[0] == pytest.approx(at_5_um[1], rel=0.2)


@pytest.mark.physics_invariant
@once_per_example
@given(dark=st.sets(st.integers(-40, -2)), flux=st.sampled_from([0.0, -1.0, np.nan]))
def test_points_without_light_do_not_set_the_level_of_the_black_body(toy_grid, dark, flux):
    """Whichever of the points before the last one have no light, the black body has the median
    level of the last 6 % of the points with light, which lies between the lowest and the highest
    level of the whole spectrum there. The points without light keep the floor."""
    wl, fl = _today(toy_grid)
    window = wl > wl[-1] / 1.15
    levels = fl[window] / black_body(wl[window], toy_star_at(NOW)[0])
    dark = np.array(sorted(dark), dtype=int) + wl.size
    lit = np.delete(np.arange(wl.size), dark)
    fl[dark] = flux
    light = StarLight(ToyStar(), toy_grid, NOW, wl, fl)
    level = _level(light)
    assert levels.min() * (1 - 1e-4) <= level[0] <= levels.max() * (1 + 1e-4)
    bright = StarLight(ToyStar(), toy_grid, NOW, wl[lit], fl[lit])
    np.testing.assert_array_equal(light.fl_now[-level.size :], bright.fl_now[-level.size :])
    np.testing.assert_array_equal(light.fl_now[dark], np.full(len(dark), FLUX_MIN))


@pytest.mark.physics_invariant
@pytest.mark.parametrize('near', [1, 2])
def test_the_blue_light_does_not_set_the_level_of_the_black_body(toy_grid, near):
    """With only 1 or 2 points in the last 6 %, the black body has their median level, and 100
    times more light below 400 nm changes nothing above the last point."""
    wl, fl = _today(toy_grid)
    kept = (wl < 400) | (wl >= wl[-near])
    wl, fl = wl[kept], fl[kept]
    level = _level(StarLight(ToyStar(), toy_grid, NOW, wl, fl))
    levels = fl[-near:] / black_body(wl[-near:], toy_star_at(NOW)[0])
    assert level == pytest.approx(np.full(level.size, np.median(levels)), rel=1e-4)
    blue = StarLight(ToyStar(), toy_grid, NOW, wl, np.where(wl < 400, 100 * fl, fl))
    np.testing.assert_array_equal(_level(blue), level)


@pytest.mark.physics_invariant
def test_a_spectrum_that_reaches_1_mm_gets_no_black_body(toy_grid):
    """A given spectrum that ends at 1 mm, like `sun.txt`, keeps its own points only."""
    wl, fl = _today(toy_grid)
    far = np.geomspace(wl[-1], 1e6, 200)[1:]
    fl = np.append(fl, fl[-1] * (far / wl[-1]) ** -4)
    wl = np.append(wl, far)
    light = StarLight(ToyStar(), toy_grid, NOW, wl, fl)
    np.testing.assert_array_equal(light.wl, wl)
    np.testing.assert_array_equal(light.fl_now, fl)
    assert light.wl_black_body == pytest.approx(1e6, rel=1e-12)


@pytest.mark.physics_invariant
@pytest.mark.parametrize('end', [2.0e4, 9.9e5])
def test_a_spectrum_that_ends_before_1_mm_is_continued_to_it(toy_grid, end):
    """A given spectrum that ends in the far infrared, also just before 1 mm, reaches 1 mm."""
    wl, fl = _today(toy_grid)
    far = np.geomspace(wl[-1], end, 200)[1:]
    light = StarLight(
        ToyStar(),
        toy_grid,
        NOW,
        np.append(wl, far),
        np.append(fl, fl[-1] * (far / wl[-1]) ** -4),
    )
    assert light.wl_black_body == pytest.approx(end, rel=1e-12)
    assert light.wl[-1] == pytest.approx(1e6, rel=1e-12) and (np.diff(light.wl) > 0).all()


@pytest.mark.physics_invariant
def test_an_observed_spectrum_with_gaps_is_cleaned(toy_grid):
    """Zero, negative and missing fluxes get the floor of 1e-20, repeated wavelengths go, and the
    points are sorted, so the spectrum stays positive at every age. Lists are fine too."""
    wl, fl = _today(toy_grid)
    fl[[3, 5, 7]] = 0.0, -1.0, np.nan
    order = np.r_[np.arange(len(wl))[::-1], 200, 201]
    light = StarLight(ToyStar(), toy_grid, NOW, list(wl[order]), list(fl[order]))
    np.testing.assert_array_equal(light.wl[: len(wl)], wl)
    np.testing.assert_array_equal(light.fl_now[[3, 5, 7]], 1e-20)
    assert light.spectrum(10.0)[1].min() > 0


@pytest.mark.physics_invariant
@pytest.mark.parametrize(
    'part, value',
    [('flux', np.inf), ('wavelength', 0.0), ('wavelength', -5.0), ('wavelength', np.nan)],
)
def test_a_spectrum_out_of_range_is_refused(toy_grid, part, value):
    """A flux of plus infinity, or a wavelength that is zero, negative or missing, is an error."""
    wl, fl = _today(toy_grid)
    assert StarLight(ToyStar(), toy_grid, NOW, wl, fl).wl[2] == wl[2]
    (fl if part == 'flux' else wl)[2] = value
    with pytest.raises(ValueError, match='out of range'):
        StarLight(ToyStar(), toy_grid, NOW, wl, fl)


@pytest.mark.parametrize('flux', [0.0, -1.0, np.nan, -np.inf, None])
def test_a_spectrum_without_light_is_refused(toy_grid, flux):
    """A spectrum whose flux is zero, negative or missing at every wavelength, or that has no
    points, is an error: the floor of the flux must not become the light of the star."""
    wl, _ = _today(toy_grid)
    wl = wl if flux is not None else wl[:0]
    with pytest.raises(ValueError, match='out of range'):
        StarLight(ToyStar(), toy_grid, NOW, wl, np.full(wl.size, flux or 0.0))
    assert _light(toy_grid).fl_now.max() > 1.0


@pytest.mark.parametrize('extra', [-1, 1])
def test_a_spectrum_with_unequal_columns_is_refused(toy_grid, extra):
    """One flux too few or too many is an error, also where the surplus would go unseen."""
    wl, fl = _today(toy_grid)
    other = np.append(fl, 1.0) if extra > 0 else fl[:-1]
    with pytest.raises(ValueError, match=f'{wl.size} wavelengths and {wl.size + extra} fluxes'):
        StarLight(ToyStar(), toy_grid, NOW, wl, other)
    with pytest.raises(ValueError, match=f'{wl.size} wavelengths and 1 fluxes'):
        StarLight(ToyStar(), toy_grid, NOW, wl)
    with pytest.raises(ValueError, match=f'1 wavelengths and {wl.size} fluxes'):
        StarLight(ToyStar(), toy_grid, NOW, fl=fl)


@pytest.mark.physics_invariant
@pytest.mark.parametrize('end', [280.0, 700.0, 999.9, 1000.0, 1010.0])
def test_a_spectrum_that_ends_in_the_visible_is_refused(toy_grid, end):
    """The black body takes its level from the end of the given spectrum. Below 1000 nm this is
    not the level of the infrared, where a cool star has most of its light, so it is an error."""
    wl, fl = _today(toy_grid)
    wl[abs(wl - end).argmin()] = end
    fl[wl > end] = 0.0  # the last light counts, not the last point
    if end < 1000:
        with pytest.raises(ValueError, match='must reach 1000 nm'):
            StarLight(ToyStar(), toy_grid, NOW, wl, fl)
    else:
        assert StarLight(ToyStar(), toy_grid, NOW, wl, fl).wl_black_body == end


# Checks


@pytest.mark.physics_invariant
@pytest.mark.parametrize('factor', [0.5, 0.899, 0.901, 1.099, 1.101, 3.0])
def test_a_phoenix_star_must_have_the_light_of_its_track(toy_grid, tmp_path, caplog, factor):
    """A solar-composition star without a given spectrum whose total differs by more than 10 % from
    its track is an error. With a given spectrum, or with PHOENIX spectra of another composition
    on a track of solar composition, it is a warning and the spectrum is scaled; a smaller
    difference passes."""

    class Star(ToyStar):
        dim = 1.0

        def Value(self, age, name):
            return super().Value(age, name) / (self.dim if name == 'Lbol' else 1.0)

    wl, fl = StarLight(Star(), toy_grid, NOW).spectrum(NOW)
    start = np.trapezoid(StarLight(Star(), toy_grid, NOW).fl_now, wl) / np.trapezoid(fl, wl)
    Star.dim = factor / start  # total today `factor` times that of the track
    wrong, text = abs(factor - 1) > 0.1, f'is {factor:.3g} times that of the track'
    others = [
        PhoenixGrid(write_phoenix_files(tmp_path, (5800,), FeH=FeH, alpha=alpha), FeH, alpha)
        for FeH, alpha in ((0.5, 0.0), (0.0, 0.4))
    ]
    star = StarLight(Star(), toy_grid, NOW)
    for scaled in (
        StarLight(Star(), toy_grid, NOW, *_today(toy_grid)),
        *(StarLight(Star(), grid, NOW) for grid in others),
    ):
        caplog.clear()
        with caplog.at_level(logging.WARNING, logger='fwl.mors.photosphere'):
            total = np.trapezoid(scaled.spectrum(NOW)[1], scaled.wl)
        assert total == pytest.approx(star.now.flux[-1], rel=1e-6)
        assert ('times that of the track' in caplog.text) == wrong
    if wrong:
        with pytest.raises(ValueError, match=text):
            star.spectrum(NOW)
    else:
        assert star.spectrum(NOW)[1].min() >= 0


@pytest.mark.physics_invariant
@pytest.mark.parametrize('cool', ['today', 'then'])
def test_a_star_cooler_than_the_library_is_scaled_to_its_track(
    toy_grid, caplog, monkeypatch, cool
):
    """Below 2300 K the PHOENIX spectrum is an estimate, so a total far from that of the
    track is a warning, whether the star is that cool today or at the wanted age. At 2300 K, the
    coolest file, it is an error."""

    class Star(ToyStar):
        def Value(self, age, name):
            cold = (age == NOW) == (cool == 'today')
            return {'Teff': 2200.0 if cold else 2400.0, 'Rstar': 0.1}.get(name, 2.0e30)

    light = StarLight(Star(), toy_grid, NOW)
    with caplog.at_level(logging.WARNING, logger='fwl.mors.photosphere'):
        wl, fl = light.spectrum(10.0)
    assert 'times that of the track' in caplog.text
    assert np.trapezoid(fl, wl) == pytest.approx(2.0e30 / (4 * np.pi * AU_CM**2), rel=1e-6)

    monkeypatch.setattr(
        Star, 'Value', lambda _, age, name: {'Teff': 2300.0, 'Rstar': 0.1}.get(name, 2.0e30)
    )
    with pytest.raises(ValueError, match='times that of the track'):
        StarLight(Star(), toy_grid, NOW).spectrum(10.0)


@pytest.mark.physics_invariant
@pytest.mark.parametrize(
    'dteff, dradius, outdated',
    [
        (0.0, 1.0, False),
        (49.9, 1.0, False),
        (50.0, 1.0, False),
        (50.1, 1.0, True),
        (-50.1, 1.0, True),
        (0.0, 10 ** (0.0499), False),
        (0.0, 10 ** (0.0501), True),
        (0.0, 10 ** (-0.0501), True),
    ],
)
def test_the_star_needs_a_new_spectrum_after_50_k_or_0_1_dex(
    toy_grid, dteff, dradius, outdated
):
    """A change of Teff above 50 K or of log g above 0.1 dex, up or down, makes the spectrum
    outdated; log g changes by twice the change of log radius."""
    light = _light(toy_grid)

    class Star(ToyStar):
        def Value(self, age, name):
            changed = age > 15
            star = {'Teff': 5000 + dteff * changed, 'Rstar': 1.0 * dradius**changed}
            return star.get(name, 3.8e33)

    light.track = Star()
    assert light.outdated(10.0, 20.0) is outdated
    assert light.outdated(10.0, 11.0) is False


@pytest.mark.physics_invariant
@pytest.mark.parametrize('value', [-5.0, np.nan])
def test_a_spectrum_with_a_negative_or_missing_flux_is_not_returned(toy_grid, value):
    """The check of the total and of the sign refuses a spectrum with a flux below 0 or a NaN."""
    light = _light(toy_grid)
    assert light.spectrum(10.0)[1].min() > 0
    light.fl_now[100] = value
    with pytest.raises(ValueError, match='flux below 0 or a total of'):
        light.spectrum(10.0)


@pytest.mark.physics_invariant
@pytest.mark.parametrize('name', ['Lx', 'Leuv1', 'Leuv2', 'Lbol'])
@pytest.mark.parametrize('age', [10.0, NOW])
@pytest.mark.parametrize('value', [np.nan, np.inf, -np.inf, 0.0, -1.0])
def test_a_missing_band_of_a_rotating_star_is_an_error(toy_grid, name, age, value):
    """Only a Baraffe track has no X-ray and extreme-ultraviolet light. A light of `mors.Star`
    that is missing, infinite or not above 0 is an error that names the age, today and at the
    wanted age."""

    class Star(ToyStar):
        def Value(self, t, wanted):
            return value if (t, wanted) == (age, name) else super().Value(t, wanted)

    assert _light(toy_grid).spectrum(10.0)[1].min() > 0
    with pytest.raises(ValueError, match=f'track has a light of .* at {age:.4g} Myr'):
        _light(toy_grid, Star).spectrum(10.0)


@pytest.mark.physics_invariant
@pytest.mark.parametrize('track', [ToyStar, ToyBaraffeTrack])
def test_the_state_holds_the_star_of_the_track(toy_grid, track):
    """The state has the Teff and the radius of the track, and its light in 4 bands as flux at
    1 au. A Baraffe track has no X-ray and extreme-ultraviolet light, so these are missing."""
    state = _light(toy_grid, track).state(10.0)
    teff, radius, _ = toy_star_at(10.0)
    assert (state.teff, state.radius) == pytest.approx((teff, radius), rel=1e-12)
    lum = np.array([ToyStar().Value(10.0, n) for n in ('Lx', 'Leuv1', 'Leuv2', 'Lbol')])
    if track is ToyBaraffeTrack:
        lum[:3] = np.nan
    np.testing.assert_allclose(state.flux, lum / (4 * np.pi * AU_CM**2), rtol=1e-6)


@pytest.mark.parametrize('track', [ToyStar, ToyBaraffeTrack])
@pytest.mark.parametrize('age', [np.nan, np.inf, 0.0, -5.0])
def test_an_age_out_of_range_is_refused(toy_grid, track, age):
    """A missing, infinite, zero or negative age is an error, also for a Baraffe track, which
    takes its first age for a missing one."""
    light = _light(toy_grid, track)
    for call in (
        light.spectrum,
        lambda age: light.outdated(10.0, age),
        lambda age: StarLight(track(), toy_grid, age),
    ):
        with pytest.raises(ValueError, match='age'):
            call(age)


@pytest.mark.physics_invariant
def test_a_changed_result_does_not_change_the_star(toy_grid):
    """A caller can convert the units of a returned spectrum in place; the next spectrum of the
    star and of the grid is the same as before."""
    light = _light(toy_grid)
    for spectrum in (lambda: light.spectrum(10.0), lambda: toy_grid.spectrum(5800.0, 4.5)):
        first = [column.copy() for column in spectrum()]
        changed = spectrum()
        for column in changed:
            column *= 10.0
        assert changed[0][0] > 5 * first[0][0]
        np.testing.assert_array_equal(spectrum(), first)
