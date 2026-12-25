"""Tests for src/mors/phoenix.py.

The files are toy spectra (``toy_star.py``) whose value at every Teff and log g is known. Invariants:
ln(flux) is linear between the grid points; the bins keep the light of the file; outside the grid the
edge changes as a black body; the composition is one that the library has. The real files are read in
``test_photosphere.py``.
"""

from __future__ import annotations

import logging

import numpy as np
import pytest

pytest.importorskip('hypothesis')
from hypothesis import example, given  # noqa: E402
from hypothesis import strategies as st  # noqa: E402
from toy_star import black_body, toy_surface, write_phoenix_files  # noqa: E402

import mors.data as data  # noqa: E402
import mors.phoenix as phoenix  # noqa: E402
from mors.phoenix import WL_BINS, WL_MID, PhoenixGrid, ln_planck_ratio  # noqa: E402

pytestmark = [pytest.mark.unit, pytest.mark.timeout(30)]


# Interpolation


@pytest.mark.physics_invariant
def test_the_spectrum_at_a_grid_point_is_the_file_and_between_them_ln_flux_is_linear(toy_grid):
    """At a grid point the grid returns the file; at a quarter of the way in Teff and a tenth in
    log g it returns the weighted mean of ln(flux) of the 4 files, not that of the flux."""
    wl, fl = toy_grid.spectrum(5000.0, 4.5)
    np.testing.assert_allclose(fl, toy_surface(wl, 5000.0, 4.5), rtol=1e-7)
    corners = [
        (0.75 * 0.9, 5000.0, 4.0),
        (0.25 * 0.9, 5100.0, 4.0),
        (0.75 * 0.1, 5000.0, 4.5),
        (0.25 * 0.1, 5100.0, 4.5),
    ]
    _, fl = toy_grid.spectrum(5025.0, 4.05)
    mean = np.exp(sum(w * np.log(toy_surface(wl, t, g)) for w, t, g in corners))
    np.testing.assert_allclose(fl, mean, rtol=1e-7)
    linear = sum(w * toy_surface(wl, t, g) for w, t, g in corners)
    assert np.abs(fl / linear - 1).max() > 2e-5


@pytest.mark.physics_invariant
def test_the_bins_hold_the_mean_flux_between_their_edges(toy_grid):
    """ln_bins is ln of the mean flux in each bin, which keeps the light of the file: the bins
    add up to the light between the outer edges."""
    wl = np.geomspace(WL_BINS[0], WL_BINS[-1], 40001)
    light = np.trapezoid(toy_surface(wl, 5000.0, 4.5), wl)
    bins = np.exp(toy_grid.ln_bins(5000.0, 4.5))
    assert (bins * np.diff(WL_BINS)).sum() == pytest.approx(light, rel=1e-5)
    np.testing.assert_allclose(bins, toy_surface(WL_MID, 5000.0, 4.5), rtol=5e-3)


@pytest.mark.physics_invariant
def test_a_line_narrower_than_a_bin_keeps_its_light(tmp_path):
    """A line of 0.5 nm that lies beside the centre of its bin adds its light to the mean flux of
    that bin and to no other. The flux at the centre of the bin does not see the line."""
    i = np.searchsorted(WL_BINS, 1000.0)
    start, width = WL_BINS[i] + 0.5, WL_BINS[i + 1] - WL_BINS[i]
    assert start + 0.5 < WL_MID[i] and width > 4
    wl = np.array([300, start, start + 1e-3, start + 0.5, start + 0.501, 2500])
    folder = write_phoenix_files(tmp_path, (5800,), (4.5,))
    (file,) = folder.iterdir()
    np.savetxt(file, np.column_stack([wl, [2e6, 2e6, 9e6, 9e6, 2e6, 2e6]]), fmt='%.8f')
    bins = np.exp(PhoenixGrid(folder, 0.0, 0.0).ln_bins(5800.0, 4.5))
    assert bins[i] == pytest.approx(2e6 + 7e6 * 0.5 / width, rel=1e-3)
    assert bins[i] > 1.3 * 2e6
    np.testing.assert_allclose(np.delete(bins, i), 2e6, rtol=1e-6)


@pytest.mark.physics_invariant
@pytest.mark.parametrize('teff, edge', [(1200.0, 2300.0), (15000.0, 12000.0)])
def test_outside_the_grid_the_edge_changes_as_a_black_body(toy_grid, teff, edge):
    """Below 2300 K and above 12000 K the spectrum is that of the edge times the ratio of two
    black bodies, and it has no jump at the edge."""
    wl, fl = toy_grid.spectrum(teff, 5.5)
    ratio = black_body(wl, teff) / black_body(wl, edge)
    np.testing.assert_allclose(fl, toy_surface(wl, edge, 5.5) * ratio, rtol=3e-4)
    outside = toy_grid.ln_bins(edge + 1e-6 * (teff - edge), 5.5)
    np.testing.assert_allclose(outside, toy_grid.ln_bins(edge, 5.5), atol=1e-3)


@pytest.mark.physics_invariant
def test_a_star_of_1_myr_gets_the_spectrum_of_its_own_low_gravity(toy_grid):
    """At log g 3.2, as for a star of 0.2 solar masses at 1 Myr, ln(flux) is between the files at
    3.0 and 3.5, not the file at 3.5."""
    wl, fl = toy_grid.spectrum(2300.0, 3.2)
    low, high = (toy_surface(wl, 2300.0, logg) for logg in (3.0, 3.5))
    np.testing.assert_allclose(fl, low**0.6 * high**0.4, rtol=2e-7)
    assert np.abs(fl / high - 1).max() > 1e-2


@pytest.mark.physics_invariant
@pytest.mark.parametrize('logg, edge', [(2.0, 3.0), (7.5, 6.0)])
def test_a_log_g_outside_the_grid_takes_the_edge(toy_grid, logg, edge):
    """A star larger or smaller than the grid covers gets the spectrum at log g 3 or 6."""
    wl, fl = toy_grid.spectrum(2300.0, logg)
    np.testing.assert_allclose(fl, toy_surface(wl, 2300.0, edge), rtol=1e-7)
    np.testing.assert_array_equal(
        toy_grid.ln_bins(2350.0, logg), toy_grid.ln_bins(2350.0, edge)
    )


@pytest.mark.physics_invariant
@pytest.mark.parametrize(
    'teff, logg', [(0.0, 4.5), (-5800.0, 4.5), (np.nan, 4.5), (np.inf, 4.5), (5800.0, np.nan)]
)
def test_a_star_without_a_valid_teff_or_log_g_is_refused(toy_grid, monkeypatch, teff, logg):
    """A Teff that is zero, negative or not finite, or a log g that is not finite, is an error
    before any file is read."""
    assert toy_grid.spectrum(5800.0, 4.5)[1].min() > 0
    monkeypatch.setattr(toy_grid, '_read', lambda *_: pytest.fail('a file was read'))
    with pytest.raises(ValueError, match='Teff above 0'):
        toy_grid.spectrum(teff, logg)


@pytest.mark.reference_pinned
@pytest.mark.physics_invariant
@given(
    wl=st.floats(0.5, 1e6),
    teff=st.floats(1000.0, 15000.0),
    ref=st.floats(1000.0, 15000.0),
)
def test_the_ratio_of_two_black_bodies_is_finite_and_exact(wl, teff, ref):
    """ln of the ratio of two black bodies is finite from 0.5 nm to 1 mm, where the black body
    itself is below the smallest number, 0 for one Teff, and equal to the ratio of Planck's law
    where that exists. A hotter star is brighter at every wavelength. Reference: Planck's law with
    the CODATA 2018 radiation constants, written out in `toy_star.black_body`."""
    ln_ratio = ln_planck_ratio(wl, teff, ref)
    assert np.isfinite(ln_ratio) and ln_ratio * (teff - ref) >= 0
    assert ln_planck_ratio(wl, ref, ref) == 0
    if wl * min(teff, ref) > 1.4388e7 / 500:
        direct = np.log(black_body(wl, teff) / black_body(wl, ref))
        # The constants of the source and of the test differ by 7e-6
        assert ln_ratio == pytest.approx(direct, rel=1e-5, abs=1e-9)


# Files


def test_a_missing_file_of_the_grid_names_the_way_to_repair_it(tmp_path):
    """A folder that holds only a part of the grid is an error at the first missing file, with the
    command that fetches the spectra again."""
    grid = PhoenixGrid(write_phoenix_files(tmp_path, (5700,), (4.5,)), 0.0, 0.0)
    assert grid.spectrum(5700.0, 4.5)[1].min() > 0
    command = 'LTE_T05800.*mors download phoenix --feh 0.0 --alpha 0.0 --force'
    with pytest.raises(FileNotFoundError, match=command):
        grid.spectrum(5750.0, 4.5)
    # The library has no such file, so the message also names `teffs`
    folder = write_phoenix_files(tmp_path, (3500,), (4.5,), alpha=0.4)
    limits = 'LTE_T03400.*3500 to 8000 K only .from 4000 K for .Fe/H. = -3.*`teffs`'
    with pytest.raises(FileNotFoundError, match=limits):
        PhoenixGrid(folder, 0.0, 0.4).spectrum(3450.0, 4.5)


def test_the_grid_reads_each_file_once(tmp_path):
    """The grid keeps a file it has read: the same spectrum comes back after the file is gone, and
    a new file is still an error."""
    folder = write_phoenix_files(tmp_path, (5700,), (4.5,))
    grid = PhoenixGrid(folder, 0.0, 0.0)
    first = grid.ln_bins(5700.0, 4.5)
    for path in folder.iterdir():
        path.unlink()
    np.testing.assert_array_equal(grid.ln_bins(5700.0, 4.5), first)
    with pytest.raises(FileNotFoundError, match='LTE_T05800'):
        grid.ln_bins(5800.0, 4.5)


# Composition


@pytest.mark.physics_invariant
@given(
    FeH=st.floats(-10, 10),
    alpha=st.floats(-10, 10),
    teffs=st.lists(st.floats(2000, 13000), max_size=3),
)
@example(FeH=-3.0, alpha=0.4, teffs=[3999.0])
def test_every_composition_has_an_archive_in_the_library(FeH, alpha, teffs):
    """Whatever the composition asked for, the grid point is the nearest [Fe/H] and names an
    archive of the library, so the download never asks for one that does not exist. [alpha/M]
    other than 0 comes only where the library has it at all temperatures of the star."""
    grid_FeH, grid_alpha = phoenix.phoenix_to_grid(FeH, alpha, teffs)
    name = data.phoenix_composition(grid_FeH, grid_alpha)
    assert f'{name}_phoenixMedRes_R05000.zip' in data._dataset(data._PHOENIX_KEY).registry()
    assert abs(grid_FeH - FeH) == np.abs(phoenix.FEH_GRID - FeH).min()
    if grid_alpha != 0:
        coolest = 4000 if grid_FeH == -3 else 3500
        assert -3 <= grid_FeH <= 0 and all(coolest <= t <= 8000 for t in teffs)
        assert abs(grid_alpha - alpha) == np.abs(phoenix.ALPHA_GRID - alpha).min()


@pytest.mark.parametrize(
    'FeH, alpha, teffs, point, warned',
    [
        (-0.12, 0.33, (5800.0,), (0.0, 0.4), False),
        (0.0, -0.9, (5800.0,), (0.0, -0.2), False),
        (0.0, 9.0, (5800.0,), (0.0, 1.2), False),
        (0.4, 0.6, (), (0.5, 0.0), True),
        (-4.0, 0.2, (), (-4.0, 0.0), True),
        (0.0, 0.4, (3499.0, 5800.0), (0.0, 0.0), True),
        (0.0, 0.4, (3500.0, 8000.0), (0.0, 0.4), False),
        (0.0, 0.4, (5800.0, 8001.0), (0.0, 0.0), True),
        (-3.0, 0.4, (3999.0,), (-3.0, 0.0), True),
        (-3.0, 0.4, (4000.0,), (-3.0, 0.4), False),
        (0.4, 0.05, (2300.0,), (0.5, 0.0), False),
    ],
)
def test_the_composition_is_the_nearest_with_spectra_at_all_ages(
    caplog, FeH, alpha, teffs, point, warned
):
    """[Fe/H] and [alpha/M] go to the nearest grid point. A star whose track leaves the
    temperatures of the [alpha/M] spectra gets [alpha/M] = 0 at all ages, with a warning."""
    with caplog.at_level(logging.WARNING, logger='fwl.mors.phoenix'):
        assert phoenix.phoenix_to_grid(FeH, alpha, teffs) == pytest.approx(point, abs=1e-12)
    assert ('Using [alpha/M] = 0' in caplog.text) is warned


@pytest.mark.parametrize(
    'FeH, alpha', [(np.nan, 0.0), (0.0, np.nan), (np.inf, 0.0), (0.0, -np.inf)]
)
def test_a_composition_that_is_not_finite_is_refused(FeH, alpha):
    """A missing [Fe/H] or [alpha/M] is an error and not the first point of the grid."""
    with pytest.raises(ValueError, match='finite'):
        phoenix.phoenix_to_grid(FeH, alpha)
    assert phoenix.phoenix_to_grid(0.0, 0.0) == (0.0, 0.0)


def test_loading_a_grid_that_is_not_on_the_disk(tmp_path, monkeypatch):
    """Without `download` a missing composition is an error that names its command, and nothing is
    fetched. With it the same composition is fetched into the given data root and read there."""
    calls = []

    def fetch(FeH, alpha, data_root):
        calls.append((FeH, alpha))
        write_phoenix_files(data_root, FeH=FeH, alpha=alpha)

    monkeypatch.setattr(phoenix, 'DownloadPhoenix', fetch)
    star = {'FeH': -0.6, 'alpha': 0.4, 'teffs': [4400.0, 5800.0], 'data_root': tmp_path}
    with pytest.raises(FileNotFoundError, match='mors download phoenix --feh -0.5 --alpha 0.4'):
        phoenix.LoadPhoenixGrid(**star, download=False)
    assert calls == []
    grid = phoenix.LoadPhoenixGrid(**star)
    assert calls == [(-0.5, 0.4)] and (grid.FeH, grid.alpha) == (-0.5, 0.4)
    np.testing.assert_allclose(
        grid.spectrum(5800.0, 4.5)[1],
        toy_surface(grid.spectrum(5800.0, 4.5)[0], 5800, 4.5),
        1e-7,
    )
    assert phoenix.LoadPhoenixGrid(**star, download=False).folder == grid.folder
    cool = phoenix.LoadPhoenixGrid(**star | {'teffs': [3000.0, 5800.0]})
    assert calls[1:] == [(-0.5, 0.0)] and cool.alpha == 0.0
