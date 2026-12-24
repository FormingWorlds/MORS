"""PHOENIX model spectra of the surface of a star, at any effective temperature and gravity.

The library of Husser et al. (2013), https://doi.org/10.1051/0004-6361/201219058, has 1 folder per
composition and 1 file per grid point, from 300 nm to 2.5 um at a resolution of 5000.
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
from scipy.integrate import cumulative_trapezoid

import mors.constants as const
from mors.data import DownloadPhoenix, phoenix_composition, phoenix_data_dir

log = logging.getLogger('fwl.' + __name__)

FEH_GRID = np.array([-4.0, -3.0, -2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0])  # [Fe/H]
ALPHA_GRID = np.arange(-1, 7) / 5  # [alpha/M]
TEFF_GRID = np.append(
    np.arange(2300.0, 7001.0, 100.0), np.arange(7200.0, 12001.0, 200.0)
)  # [K]
LOGG_GRID = np.arange(3.0, 6.1, 0.5)  # the log g of the library that a star of a track can need
WL_BINS = np.geomspace(300.5, 2499.0, 423)  # edges of bins of resolution 200 in the files [nm]
WL_MID = np.sqrt(WL_BINS[1:] * WL_BINS[:-1])  # their centres [nm]


def log_g(mass: float, radius: float) -> float:
    """Surface gravity log10(g [cm s-2]) of a star of `mass` [Msun] and `radius` [Rsun]."""
    g = const.GravConstant * mass * const.Msun / (radius * const.Rsun) ** 2
    return float(np.log10(g))


def ln_planck_ratio(wl, teff: float, teff_ref: float):
    """ln of the ratio of the black bodies at `teff` and `teff_ref` [K] at `wl` [nm].

    Written with the difference of the exponents, so it stays finite at short wavelengths.
    """
    x, x_ref = (
        const.h_SI * const.c_SI / (const.k_SI * T * wl * 1e-9) for T in (teff, teff_ref)
    )
    return x_ref - x + np.log(np.expm1(-x_ref) / np.expm1(-x))


def light_between(wl, fl, edges) -> np.ndarray:
    """Light [erg s-1 cm-2] between each pair of `edges` [nm] of the flux `fl` per nm at `wl`."""
    return np.diff(np.interp(edges, wl, cumulative_trapezoid(fl, wl, initial=0)))


def phoenix_to_grid(FeH: float, alpha: float, teffs=()) -> tuple[float, float]:
    """[Fe/H] and [alpha/M] of the library that are nearest to `FeH` and `alpha`.

    The library has [alpha/M] other than 0 for [Fe/H] of -3 to 0 and for effective temperatures
    of 3500 to 8000 K only (from 4000 K for [Fe/H] = -3). When it has none for `FeH` or for any
    of the temperatures `teffs` [K], [alpha/M] is 0 and a warning is logged.
    """
    if not np.isfinite([FeH, alpha]).all():
        raise ValueError(f'PHOENIX needs a finite [Fe/H] and [alpha/M], got {FeH} and {alpha}')
    FeH = float(FEH_GRID[np.abs(FEH_GRID - FeH).argmin()])
    alpha = float(ALPHA_GRID[np.abs(ALPHA_GRID - alpha).argmin()])
    coolest = 4000.0 if FeH == -3.0 else 3500.0
    if alpha != 0 and not (-3 <= FeH <= 0 and all(coolest <= T <= 8000.0 for T in teffs)):
        log.warning(
            f'PHOENIX has no spectra with [alpha/M] = {alpha:+.1f} for [Fe/H] = {FeH:+.1f} and '
            'the temperatures of this star. Using [alpha/M] = 0.'
        )
        alpha = 0.0
    return FeH, alpha


def _weights(grid, value):
    """Grid points with positive interpolation weight for a value inside the grid."""
    i = min(np.searchsorted(grid, value, side='right') - 1, len(grid) - 2)
    x = (value - grid[i]) / (grid[i + 1] - grid[i])
    return [(grid[j], w) for j, w in ((i, 1 - x), (i + 1, x)) if w > 0]


class PhoenixGrid:
    """PHOENIX spectra at the stellar surface for one composition, at any Teff and log g.

    ln(flux) is linear in Teff and in log g between the four nearest files. Outside the
    grid it is the value at the edge times the ratio of two black bodies.

    Parameters
    ----------
    folder : Path
        Folder with the files of this composition.
    FeH, alpha : float
        [Fe/H] and [alpha/M] of the files.
    """

    def __init__(self, folder: Path, FeH: float, alpha: float):
        self.folder, self.FeH, self.alpha = Path(folder), FeH, alpha
        self._files: dict = {}

    def _read(self, teff: float, logg: float) -> dict:
        """Wavelengths [nm], ln(flux), and ln(mean flux) in WL_BINS, of the file at a grid point."""
        composition = phoenix_composition(self.FeH, self.alpha)
        name = f'LTE_T{teff:05.0f}_logg{logg:.2f}_{composition}_phoenixMedRes_R05000.txt'
        if name not in self._files:
            if not (self.folder / name).is_file():
                raise FileNotFoundError(
                    f'{name} is missing in {self.folder}. Fetch the spectra again with '
                    f'`mors download phoenix --feh {self.FeH} --alpha {self.alpha} --force`. '
                    'For [alpha/M] other than 0 the library has 3500 to 8000 K only (from 4000 K '
                    'for [Fe/H] = -3): name the temperatures of the star in `teffs` of '
                    '`LoadPhoenixGrid`.'
                )
            wl, fl = np.loadtxt(self.folder / name, comments='#', usecols=(0, 1), unpack=True)
            bins = light_between(wl, fl, WL_BINS) / np.diff(WL_BINS)
            ln_flux = np.log(np.maximum(fl, 1e-30))
            self._files[name] = {'wl': wl, 'spectrum': ln_flux, 'bins': np.log(bins)}
        return self._files[name]

    def _interpolate(self, teff: float, logg: float, key: str) -> tuple[np.ndarray, np.ndarray]:
        """Wavelengths [nm] and ln(flux) at `teff` [K] and `logg`."""
        if not (0 < teff < np.inf and np.isfinite(logg)):
            raise ValueError(f'PHOENIX needs a Teff above 0 and a log g, got {teff} and {logg}')
        edge = np.clip(teff, TEFF_GRID[0], TEFF_GRID[-1])
        temperatures = _weights(TEFF_GRID, edge)
        gravities = _weights(LOGG_GRID, np.clip(logg, LOGG_GRID[0], LOGG_GRID[-1]))
        files = [(self._read(t, g), a * b) for t, a in temperatures for g, b in gravities]
        wl = files[0][0]['wl'] if key == 'spectrum' else WL_MID
        ln_flux = sum(weight * file[key] for file, weight in files)
        return wl, ln_flux + ln_planck_ratio(wl, teff, edge)

    def ln_bins(self, teff: float, logg: float) -> np.ndarray:
        """ln of the mean flux [erg s-1 cm-2 nm-1] in each of WL_BINS."""
        return self._interpolate(teff, logg, 'bins')[1]

    def spectrum(self, teff: float, logg: float) -> tuple[np.ndarray, np.ndarray]:
        """Wavelengths [nm] and flux [erg s-1 cm-2 nm-1] at the resolution of the files."""
        wl, ln_flux = self._interpolate(teff, logg, 'spectrum')
        return wl.copy(), np.exp(ln_flux)


def LoadPhoenixGrid(
    FeH: float = 0.0, alpha: float = 0.0, teffs=(), data_root=None, download: bool = True
) -> PhoenixGrid:
    """PHOENIX spectra of the composition nearest to `FeH` and `alpha`, fetched when missing.

    Parameters
    ----------
    FeH, alpha : float
        [Fe/H] (-4 to 1) and [alpha/M] (-0.2 to 1.2) of the star.
    teffs : iterable of float
        Effective temperatures of the star on its track [K]. A star has 1 composition at all
        ages, so [alpha/M] is 0 when the library has no such spectra for one of them.
    data_root : Path | str | None
        Data folder; by default that of `mors.data.GetFWLData`.
    download : bool
        Fetch a missing composition; with False it is an error.

    Returns
    -------
    PhoenixGrid
        Spectra of that composition.

    Raises
    ------
    FileNotFoundError
        The composition is not on the disk and `download` is False.
    ValueError
        `FeH` or `alpha` is not finite.
    """
    FeH, alpha = phoenix_to_grid(FeH, alpha, teffs)
    log.info(f'PHOENIX: Using grid [Fe/H] = {FeH:+.1f}, [alpha/M] = {alpha:+.1f}')
    folder = phoenix_data_dir(FeH, alpha, data_root)
    if download:
        DownloadPhoenix(FeH, alpha, data_root=data_root)
    elif not any(folder.glob('LTE_T*.txt')):
        raise FileNotFoundError(
            f'PHOENIX spectra not found: {folder}. '
            f'Fetch them with `mors download phoenix --feh {FeH} --alpha {alpha}`.'
        )
    return PhoenixGrid(folder, FeH, alpha)
