"""Validation of the light of a star at any age, with real PHOENIX spectra and evolution tracks.

Source under test: ``src/mors/photosphere.py`` with ``src/mors/phoenix.py``. Invariants: the
light of the spectrum is the bolometric flux of the track; the colour of a young star is that of
real young stars; the spectrum today is the observed one. The reference tables are in
``tests/validation/data/star_light/``. Anchor: docs/Validation/photosphere.md.
"""

from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest

import mors
from mors import data

pytestmark = [pytest.mark.integration, pytest.mark.timeout(300)]

TABLES = Path(__file__).parent / 'validation' / 'data' / 'star_light'
AU_CM = 1.495978707e13
PC_CM = 3.0856775814913673e18
L_SUN = 3.828e33  # erg s-1
TODAY = 4567.0  # Myr

# Stars


@lru_cache
def _solar(name):
    """Wavelength [nm] and flux at 1 au [erg s-1 cm-2 nm-1] of a published solar spectrum."""
    path = data._fetcher('star.spectra.solar').fetch(f'{name}.txt')
    return np.loadtxt(path, usecols=(0, 1)).T


@lru_cache
def _light(mass, spectrum=None, age_now=TODAY, tracks='Spada'):
    """Light of a star of `mass` [Msun] with the solar spectrum `spectrum` or, without it, the
    PHOENIX spectrum at `age_now` [Myr]."""
    mors.DownloadEvolutionTracks(tracks)
    baraffe = tracks == 'Baraffe'
    track = mors.BaraffeTrack(mass) if baraffe else mors.Star(Mstar=mass, percentile=50.0)
    given = () if spectrum is None else _solar(spectrum)
    return mors.StarLight(track, mors.LoadPhoenixGrid(), age_now, *given)


def _luminosity(light, age):
    """Luminosity [erg s-1] of the track at `age` [Myr], read from the track."""
    if isinstance(light.track, mors.BaraffeTrack):
        return float(light.track.BaraffeLuminosity(age * 1e6)) * L_SUN
    return float(light.track.Value(age, 'Lbol'))


# Colours


@lru_cache
def _table(name):
    """Columns of a reference table as arrays; text columns stay text."""
    with open(TABLES / name) as handle:
        rows = list(csv.DictReader(line for line in handle if not line.startswith('#')))
    out = {}
    for key in rows[0]:
        values = [row[key] for row in rows]
        try:
            out[key] = np.array(values, dtype=float)
        except ValueError:
            out[key] = np.array(values)
    return out


ZERO_POINT = {'B': 6.132683e-08, 'V': 3.627081e-08, 'K': 4.269310e-10}  # erg s-1 cm-2 nm-1


def _mag(wl, fl, band):
    """Magnitude of a spectrum in the band B, V or K (2MASS Ks), against Vega."""
    table = _table('filters.csv')
    use = table['band'] == band
    response = np.interp(wl, table['wavelength_nm'][use], table['response'][use], 0, 0)
    mean = np.trapezoid(response * fl, wl) / np.trapezoid(response, wl)
    return -2.5 * np.log10(mean / ZERO_POINT[band])


@lru_cache
def _sun_offset(red):
    """Observed colour of the Sun minus that of the observed solar spectrum, B-V or V-Ks [mag].

    B-V = 0.653 from Ramirez et al. (2012), https://doi.org/10.1088/0004-637X/752/1/5;
    V-Ks = 1.560 from Casagrande et al. (2012), https://doi.org/10.1088/0004-637X/761/1/16.
    """
    wl, fl = _solar('sun')
    blue, observed = {'V': ('B', 0.653), 'K': ('V', 1.560)}[red]
    return observed - (_mag(wl, fl, blue) - _mag(wl, fl, red))


def _colour(wl, fl, red):
    """B-V (`red` = 'V') or V-Ks ('K') [mag], on the scale where the Sun has its observed colour."""
    return _mag(wl, fl, {'V': 'B', 'K': 'V'}[red]) - _mag(wl, fl, red) + _sun_offset(red)


def _colour_of_young_stars(teff):
    """V-Ks [mag] of stars of 5 to 30 Myr at `teff` [K], Pecaut & Mamajek (2013), Table 6."""
    table = _table('pecaut_mamajek_2013_table6.csv')
    return np.interp(teff, table['teff_K'][::-1], table['V_Ks'][::-1])


def _light_between(wl, fl, edges):
    """Light [erg s-1 cm-2] between each pair of `edges` [nm]."""
    total = np.append(0.0, np.cumsum(0.5 * (fl[1:] + fl[:-1]) * np.diff(wl)))
    return np.diff(np.interp(edges, wl, total))


def _legend(fig, ax, **options):
    """Put the legend of `ax` above it, and check that it covers no line, tick or axis label.

    The ticks and the label of each axis are measured on their own, because `ax.get_tightbbox`
    leaves out a label that is longer than its axis in some versions of matplotlib."""
    fig.tight_layout()
    legend = ax.legend(loc='lower center', bbox_to_anchor=(0.45, 1.01), **options)
    fig.tight_layout()
    fig.canvas.draw()
    boxes = [ax.get_window_extent(), ax.xaxis.get_tightbbox(), ax.yaxis.get_tightbbox()]
    assert not legend.get_window_extent().count_overlaps(boxes)


# Cases


@pytest.mark.reference_pinned
@pytest.mark.physics_invariant
def test_the_light_of_the_spectrum_is_the_luminosity_of_the_track(validation_plot):
    """The integral of the spectrum is L / (4 pi a^2) within 1e-6 for 5 stars at 6 ages.

    The luminosity L comes from the track itself. The star of 0.2 solar masses has a Baraffe
    track, the others have Spada tracks. Baraffe et al. (2015), Spada et al. (2013).
    """
    ages, curves = (5.0, 10.0, 50.0, 100.0, 1000.0, TODAY), {}
    for mass, tracks in ((0.1, 'Spada'), (0.2, 'Baraffe'), (0.6, 'Spada'), (1.0, 'Spada'),
                         (1.2, 'Spada')):  # fmt: skip
        light, total = _light(mass, tracks=tracks), []
        for age in ages:
            wl, fl = light.spectrum(age)
            total.append(np.trapezoid(fl, wl))
            flux = _luminosity(light, age) / (4 * np.pi * AU_CM**2)
            assert total[-1] == pytest.approx(flux, rel=1e-6), (mass, age)
            assert wl[-1] == pytest.approx(1e6, rel=1e-6) and fl.min() >= 0
        fine = np.geomspace(ages[0], ages[-1], 60)
        lum = np.array([_luminosity(light, age) for age in fine])
        curves[mass] = fine, lum / (4e3 * np.pi * AU_CM**2), np.array(total) * 1e-3

    def figure():
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7.0, 4.8))
        for mass, (fine, track, total) in curves.items():
            (line,) = ax.loglog(fine, track)
            ax.loglog(ages, total, 'o', color=line.get_color(), label=f'{mass}')
        ax.set(xlabel='Age [Myr]', ylabel='Light at 1 au [W m$^{-2}$]')
        _legend(fig, ax, ncols=5, title=r'Mass [M$_\odot$]')
        return fig

    validation_plot(figure, 'mors_photosphere_total_light')


@pytest.mark.reference_pinned
@pytest.mark.physics_invariant
def test_a_phoenix_star_at_10_myr_has_the_library_spectrum_of_that_age(validation_plot):
    """The light at 10 Myr of a star whose known spectrum is that of 4.567 Gyr agrees with the
    PHOENIX spectrum at the Teff and log g of 10 Myr (Husser et al. 2013): the share of the light
    below 2.5 um within 2e-4 in each of 6 wide bands, the share in each of 60 narrow bands within
    2 % (3.5 % in the first), and the flux in these bands within 3 %. The colour of today misses
    the first limit by a factor above 10. The share of all light above 2.5 um is what the library
    leaves of sigma Teff^4 within 0.01, for the stars up to 1 solar mass, which have little light
    below 300 nm."""
    wide = np.array([300.1, 400, 500, 700, 1000, 1500, 2499.7])
    narrow = np.geomspace(300.1, 2499.7, 61)

    def shares(wl, fl, edges):
        return _light_between(wl, fl, edges) / _light_between(wl, fl, edges[[0, -1]])

    errors = {}
    for mass in (0.1, 0.3, 0.6, 0.8, 1.0, 1.2):
        light = _light(mass)
        star = light.state(10.0)
        library = light.grid.spectrum(star.teff, star.logg)
        young, today = light.spectrum(10.0), light.spectrum(TODAY)
        assert np.abs(shares(*young, wide) - shares(*library, wide)).max() < 2e-4, mass
        assert np.abs(shares(*today, wide) - shares(*library, wide)).max() > 2e-3, mass
        error = shares(*young, narrow) / shares(*library, narrow) - 1
        assert abs(error[0]) < 0.035 and np.abs(error[1:]).max() < 0.02, mass
        flux = _light_between(*library, narrow) * (star.radius * 6.957e10 / AU_CM) ** 2
        np.testing.assert_allclose(_light_between(*young, narrow), flux, rtol=0.03)
        rest = 1 - np.trapezoid(library[1], library[0]) / (5.670374419e-5 * star.teff**4)
        above = _light_between(*young, [2500, 1e6])[0] / np.trapezoid(young[1], young[0])
        assert mass > 1 or above == pytest.approx(rest, abs=0.01), mass
        errors[mass] = 100 * error

    def figure():
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7.0, 4.8))
        middle = np.sqrt(narrow[1:] * narrow[:-1])
        for mass, error in errors.items():
            ax.plot(middle, error, lw=1.2, label=f'{mass}')
        limit = np.where(np.arange(middle.size) == 0, 3.5, 2.0)
        for sign in (-1, 1):
            ax.step(middle, sign * limit, ':', where='mid', color=plt.rcParams['text.color'])
        ax.set(xscale='log', xlabel='Wavelength [nm]', ylabel='Difference [%]')
        ax.set_xticks([300, 500, 1000, 2000], ['300', '500', '1000', '2000'])
        ax.minorticks_off()
        _legend(fig, ax, ncols=6, columnspacing=1.0, title=r'Mass [M$_\odot$]')
        return fig

    validation_plot(figure, 'mors_photosphere_library')


@pytest.mark.reference_pinned
@pytest.mark.physics_invariant
def test_a_star_of_10_myr_has_the_colour_of_real_young_stars(validation_plot):
    """V-Ks at 10 Myr agrees within 0.10 mag with Pecaut & Mamajek (2013), Table 6, at the Teff
    of the track, for 6 stars of 0.1 to 1.2 solar masses. The colour of the same stars today
    misses it by more than 0.2 mag, so the test can tell the two apart."""
    table = _table('pecaut_mamajek_2013_table6.csv')
    stars = [_light(mass) for mass in (0.1, 0.4, 0.6, 0.8, 1.0, 1.2)]
    teff = np.array([light.state(10.0).teff for light in stars])
    colour, today = (
        np.array([_colour(*light.spectrum(age), 'K') for light in stars])
        for age in (10.0, TODAY)
    )
    published = _colour_of_young_stars(teff)
    np.testing.assert_allclose(colour, published, atol=0.10, rtol=0)
    assert np.abs(today - published).min() > 0.2

    def figure():
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7.0, 4.8))
        use = (table['teff_K'] > 2800) & (table['teff_K'] < 6200)
        (line,) = ax.plot(
            table['teff_K'][use], table['V_Ks'][use], label='Pecaut & Mamajek (2013)'
        )
        ax.errorbar(teff, published, 0.10, fmt='none', color=line.get_color(), capsize=3)
        ax.plot(teff, colour, 'o', ms=4, label='10 Myr')
        ax.plot(teff, today, 'x', ms=6, label='4.6 Gyr, same star')
        ax.set(xlabel=r'$T_\mathrm{eff}$ at 10 Myr [K]', ylabel='V $-$ K$_s$ [mag]')
        _legend(fig, ax, ncols=3, columnspacing=1.2)
        return fig

    validation_plot(figure, 'mors_photosphere_colour_10_myr')


@pytest.mark.reference_pinned
@pytest.mark.physics_invariant
def test_a_star_of_100_myr_has_the_colours_of_the_pleiades(validation_plot):
    """B-V and V-K at 100 Myr agree within 0.10 mag with the single-star sequence of the Pleiades
    (Kamai et al. 2014, Table 2) at the V magnitude of the model, for 0.6 to 1.2 solar masses;
    1 solar mass today has the observed B-V and V-Ks of the Sun.

    Distance 136.2 pc (Melis et al. 2014). Dust of A_V = 0.12 mag, as in Kamai et al.: E(B-V) =
    A_V / 3.1, and E(V-K) = 2.75 E(B-V) from Rieke & Lebofsky (1985).
    """
    table, e_bv, stars = _table('kamai_2014_table2.csv'), 0.04, []
    masses = (0.6, 0.8, 1.0, 1.2)
    for mass in masses:
        wl, fl = _light(mass).spectrum(100.0)
        v = _mag(wl, fl * (AU_CM / (136.2 * PC_CM)) ** 2, 'V') + 3.1 * e_bv
        b_v = np.interp(v, table['V'], table['B_V']) - e_bv
        v_k = np.interp(v, table['V'], table['V_K']) - 2.75 * e_bv
        stars.append((v, _colour(wl, fl, 'V'), _colour(wl, fl, 'K'), b_v, v_k))
        assert stars[-1][1:3] == pytest.approx((b_v, v_k), abs=0.10), mass
    sun = _light(1.0).spectrum(TODAY)
    assert _colour(*sun, 'V') == pytest.approx(0.653, abs=0.10)
    assert _colour(*sun, 'K') == pytest.approx(1.560, abs=0.10)
    stars = np.array(stars).T

    def figure():
        import matplotlib.pyplot as plt

        fig, axes = plt.subplots(1, 2, figsize=(9.0, 4.4))
        red = {'B_V': e_bv, 'V_K': 2.75 * e_bv}
        use = (table['V'] > stars[0].min() - 0.5) & (table['V'] < stars[0].max() + 0.5)
        for ax, key, i in zip(axes, red, (1, 2)):
            (line,) = ax.plot(table['V'][use], table[key][use] - red[key], label='Pleiades')
            ax.errorbar(
                stars[0], stars[i + 2], 0.10, fmt='none', color=line.get_color(), capsize=3
            )
            ax.plot(stars[0], stars[i], 'o', ms=4, label='model, 100 Myr')
            ax.set(xlabel='V [mag]', ylabel=key.replace('_', ' $-$ ') + ' [mag]')
        fig.legend(*axes[0].get_legend_handles_labels(), loc='upper center', ncols=2)
        fig.tight_layout(rect=(0, 0, 1, 0.92))
        return fig

    validation_plot(figure, 'mors_photosphere_pleiades')
    _plot_colour_over_age(validation_plot, dict(zip(masses, stars[4])))


def _plot_colour_over_age(validation_plot, pleiades):
    """Plot V-Ks from 3 Myr to today for 6 stars, with the published colours at 10 and 100 Myr;
    `pleiades` maps mass [Msun] to V-K [mag] at 100 Myr."""
    ages = np.append(np.geomspace(3.0, 4000.0, 60), TODAY)

    def figure():
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7.0, 5.4))
        for mass in (0.1, 0.4, 0.6, 0.8, 1.0, 1.2):
            light = _light(mass)
            colour = np.array([_colour(*light.spectrum(age), 'K') for age in ages])
            (line,) = ax.plot(ages, colour, label=f'{mass}')
            style = {'color': line.get_color(), 'mfc': 'none', 'ms': 8, 'ls': 'none'}
            ax.plot(ages[[0, -1]], [colour[-1]] * 2, ':', lw=1.2, color=line.get_color())
            ax.plot(10, _colour_of_young_stars(light.state(10.0).teff), 'o', **style)
            if mass in pleiades:
                ax.plot(100, pleiades[mass], 's', **style)
        ax.set(xscale='log', xlabel='Age [Myr]', ylabel='V $-$ K$_s$ [mag]')
        _legend(fig, ax, ncols=6, columnspacing=1.0, title=r'Mass [M$_\odot$]')
        return fig

    validation_plot(figure, 'mors_photosphere_colour_over_age')


@pytest.mark.reference_pinned
@pytest.mark.physics_invariant
def test_the_young_sun_agrees_with_claire_et_al(validation_plot):
    """The flux of the young Sun over that of the Sun today agrees within 2 % with the spectra of
    Claire et al. (2012), https://doi.org/10.1088/0004-637X/757/1/95, in 11 bands from 300 to
    2390 nm, 3.8, 1.8 and 0.6 Gyr ago."""
    edges = np.array([300, 350, 400, 450, 500, 600, 700, 850, 1000, 1300, 1700, 2390.0])
    light = _light(1.0, 'SunModern', 4560.0)
    now = _light_between(*light.spectrum(4560.0), edges)
    claire_now = _light_between(*_solar('SunModern'), edges)
    ratios = {}
    for name, ago in (('Sun3.8Ga', 3800.0), ('Sun1.8Ga', 1800.0), ('Sun0.6Ga', 600.0)):
        claire = _light_between(*_solar(name), edges) / claire_now
        ratio = _light_between(*light.spectrum(4560.0 - ago), edges) / now
        np.testing.assert_allclose(ratio, claire, rtol=0.02, err_msg=name)
        ratios[f'{ago / 1e3} Gyr ago'] = ratio, claire
    # One factor for all wavelengths does not pass: the oldest Sun has another colour.
    assert np.ptp(ratios['3.8 Gyr ago'][1]) > 0.05

    def figure():
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7.0, 4.8))
        middle = np.sqrt(edges[1:] * edges[:-1])
        for name, (ratio, claire) in ratios.items():
            (line,) = ax.plot(middle, claire)
            ax.errorbar(
                middle, ratio, 0.02 * ratio, fmt='o', ms=4, color=line.get_color(), label=name
            )
        ax.set(xscale='log', xlabel='Wavelength [nm]', ylabel='Flux over the flux today')
        ax.set_xticks([300, 500, 1000, 2000], ['300', '500', '1000', '2000'])
        ax.minorticks_off()
        _legend(fig, ax, ncols=3, columnspacing=1.2)
        return fig

    validation_plot(figure, 'mors_photosphere_young_sun')


@pytest.mark.reference_pinned
@pytest.mark.physics_invariant
def test_the_spectrum_today_is_the_observed_one_times_one_number(validation_plot):
    """At `age_now` the light of the Sun is the observed solar spectrum times one number, within
    1e-12, so no wavelength of an observed star changes its share. From today to 10 Myr the light
    from 92 to 299 nm changes as all light of the track, before the scaling to the total. The
    X-ray, EUV1 and EUV2 light changes as that of the track, X-ray by a factor above 50."""
    observed, light = _solar('sun'), _light(1.0, 'sun')
    wl, fl = light.spectrum(TODAY)
    np.testing.assert_array_equal(wl, observed[0])
    ratio = fl / observed[1]
    np.testing.assert_allclose(ratio, np.median(ratio), rtol=1e-12)
    # The Spada track has 1.08 solar luminosities at this age
    assert np.median(ratio) == pytest.approx(1.075, abs=0.005)
    young, edges = light.spectrum(10.0)[1], [0, 12.5, 32, 92, 299]
    change = _light_between(wl, young, edges) / _light_between(wl, fl, edges)
    star = light.track
    track = [
        star.Value(10.0, n) / star.Value(TODAY, n) for n in ('Lx', 'Leuv1', 'Leuv2', 'Lbol')
    ]
    np.testing.assert_allclose(change / change[-1], np.array(track) / track[-1], rtol=0.02)
    before_scaling = light.change(light.state(10.0))[(wl > 92) & (wl < 299)]
    np.testing.assert_allclose(before_scaling, track[-1], rtol=1e-9)
    assert track[0] > 50 > 2 > change[-1]

    def figure():
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7.0, 4.8))
        shown = np.unique(
            np.searchsorted(wl, np.geomspace(wl[0], wl[-1], 50)).clip(0, wl.size - 1)
        )
        ax.plot(wl[shown], ratio[shown], 'o', ms=3, label='model at the age of today')
        ax.axhline(1.0, ls='--', lw=1, label='observed spectrum')
        ax.set(xscale='log', xlabel='Wavelength [nm]', ylabel='Flux over the observed flux')
        ax.set_ylim(0.95, 1.15)
        _legend(fig, ax, ncols=2, columnspacing=1.2)
        return fig

    validation_plot(figure, 'mors_photosphere_sun_today')


@pytest.mark.physics_invariant
def test_a_gap_of_an_observed_spectrum_keeps_the_flux_floor_after_the_scaling():
    """The solar spectrum with 2 times its light and a gap from 150 to 160 nm scales down to the
    track. The gap keeps the floor of 1e-20 erg s-1 cm-2 nm-1, and the total stays L / (4 pi a^2)
    within 1e-6, today and at 10 Myr."""
    wl, fl = _solar('sun')
    gap = (wl > 150) & (wl < 160)
    given = np.where(gap, 0.0, 2 * fl)
    light = mors.StarLight(_light(1.0).track, mors.LoadPhoenixGrid(), TODAY, wl, given)
    assert gap.sum() > 5
    for age in (TODAY, 10.0):
        wl_out, out = light.spectrum(age)
        np.testing.assert_array_equal(wl_out, wl)
        assert np.median(out[~gap] / given[~gap]) < 1, age  # the scaling lowers the flux
        assert out.min() >= 1e-20, age
        flux = _luminosity(light, age) / (4 * np.pi * AU_CM**2)
        assert np.trapezoid(out, wl_out) == pytest.approx(flux, rel=1e-6), age
