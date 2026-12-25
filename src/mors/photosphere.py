"""Spectrum of a star at any age, from its spectrum today and its evolution track.

The flux at 1 au, wavelength wl and age t is ``F(wl, t) = k(t) F_now(wl) q(wl, t)``:

- ``F_now`` is the spectrum of the star today, continued to 1 mm as a black body;
- ``q`` is the change of the star since then. From 300 nm to 2.5 um it is the ratio of two
  PHOENIX spectra, ``(R / R0)**2 S(wl; Teff, log g) / S(wl; Teff0, log g0)``; above 2.5 um it
  goes on as the ratio of two black bodies, at the median level of the last 6 % in wavelength;
  below 300 nm it is the ratio of the light of the track in the X-ray and extreme-ultraviolet
  bands, and of the total light from 92 to 300 nm;
- ``k`` sets the integral to the bolometric flux of the track, ``L / (4 pi a**2)``.

Claire et al. (2012), https://doi.org/10.1088/0004-637X/757/1/95, scale the photosphere of the
present Sun with the ratio of two model spectra in the same way.
"""

from __future__ import annotations

import logging
from typing import NamedTuple

import numpy as np

import mors.constants as const
from mors.baraffe import BaraffeTrack
from mors.phoenix import TEFF_GRID, WL_MID, PhoenixGrid, ln_planck_ratio, log_g
from mors.spectrum import PlanckFunction_surf, ScaleTo1AU, bands_limits

log = logging.getLogger('fwl.' + __name__)

WL_XUV = [bands_limits[band][1] for band in ('xr', 'e1', 'e2')]  # upper ends of 3 bands [nm]
WL_PHOT = 300.0  # the ratio of two PHOENIX spectra starts at this wavelength [nm]
WL_PHOENIX_END = 2500.0  # and ends here [nm]
WL_END = 1.0e6  # every spectrum reaches 1 mm [nm]
JOIN_WINDOW = 1.06  # a black body has the median level of this last factor in wavelength
DLN_FAR = 0.015  # step in ln(wavelength) of the black body
WL_LAST_MIN = 1000.0  # a given spectrum must have light up to this wavelength at least [nm]
TOTAL_DIFF_MAX = 0.1  # difference in total light between spectrum and track that is an error
FLUX_MIN = 1.0e-20  # floor of the flux today, as in `Spectrum` [erg s-1 cm-2 nm-1]
DTEFF_MAX = 50.0  # change of Teff that needs a new spectrum [K]
DLOGG_MAX = 0.1  # change of log10(g) that needs a new spectrum [dex]


class StarState(NamedTuple):
    """The star at one age, from its evolution track."""

    teff: float  # effective temperature [K]
    radius: float  # radius [Rsun]
    logg: float  # surface gravity, log10(g [cm s-2])
    # Flux at 1 au [erg s-1 cm-2] in the bands X-ray, EUV1 and EUV2 (NaN when the track has none)
    # and of all light
    flux: np.ndarray


class StarLight:
    """Spectrum of a star at 1 au at any age of its evolution track.

    Parameters
    ----------
    track : mors.Star or mors.BaraffeTrack
        Evolution track of the star. A Baraffe track has no X-ray or extreme-ultraviolet
        light, so all light below 300 nm follows its total light.
    grid : PhoenixGrid
        PHOENIX spectra of the composition of the star, from `mors.LoadPhoenixGrid`.
    age_now : float
        Age at which the star has the spectrum `wl`, `fl` [Myr].
    wl, fl : np.ndarray, optional
        Spectrum today at 1 au: wavelength [nm] and flux [erg s-1 cm-2 nm-1], with light up to
        1000 nm at least. Without them it is the PHOENIX spectrum of the star at `age_now`.

    Attributes
    ----------
    now : StarState
        The star at `age_now`.
    wl, fl_now : np.ndarray
        Spectrum today with its black body, before the scaling to the light of the track.
    wl_black_body : float
        Wavelength above which the spectrum today is a black body [nm].

    Raises
    ------
    ValueError
        The spectrum has no light, a wavelength or flux out of range or ends too early, or an
        age is not above 0.
    """

    def __init__(self, track, grid: PhoenixGrid, age_now: float, wl=None, fl=None):
        self.track, self.grid = track, grid
        self.now = self.state(age_now)
        self.total_must_match = wl is None and grid.FeH == grid.alpha == 0  # see _check_total
        if wl is None and fl is None:
            wl, fl = grid.spectrum(self.now.teff, self.now.logg)
            fl = ScaleTo1AU(fl, self.now.radius * const.Rsun / 100)

        if np.shape(wl) != np.shape(fl):
            raise ValueError(f'{np.size(wl)} wavelengths and {np.size(fl)} fluxes were given')
        wl, first = np.unique(wl, return_index=True)  # increasing, each wavelength once
        fl = np.fmax(np.asarray(fl)[first], FLUX_MIN)
        lit = fl > FLUX_MIN
        if not (lit.any() and wl[0] > 0 and np.isfinite(wl).all() and np.isfinite(fl).all()):
            raise ValueError(
                'The stellar spectrum of today has a wavelength or flux out of range'
            )
        end = self.wl_black_body = wl[lit][-1]  # above the last light it is a black body [nm]
        if end < WL_LAST_MIN:
            raise ValueError(
                f'The stellar spectrum of today ends at {end:.4g} nm; it must reach '
                f'{WL_LAST_MIN:.0f} nm to set the level of the infrared light'
            )
        self.wl, self.fl_now = wl[wl <= end], fl[wl <= end]
        if end < WL_END:
            join = lit & (wl >= end / JOIN_WINDOW)
            level = np.median(fl[join] / PlanckFunction_surf(wl[join], self.now.teff))
            n_far = int(np.ceil(np.log(WL_END / end) / DLN_FAR))
            far = np.geomspace(end, WL_END, n_far + 1)[1:]
            self.wl = np.append(self.wl, far)
            self.fl_now = np.append(
                self.fl_now, level * PlanckFunction_surf(far, self.now.teff)
            )

    def state(self, age: float) -> StarState:
        """The star at `age` [Myr]."""
        if not 0 < age < np.inf:
            raise ValueError(f'The age of a star must be above 0 Myr, got {age}')
        track = self.track
        if isinstance(track, BaraffeTrack):
            mass, years = track.mstar, age * 1e6
            teff, radius = track.BaraffeStellarTeff(years), track.BaraffeStellarRadius(years)
            lum = [np.nan] * 3 + [track.BaraffeLuminosity(years) * const.LbolSun]
        else:
            mass, names = track.Mstar, ('Teff', 'Rstar', 'Lx', 'Leuv1', 'Leuv2', 'Lbol')
            teff, radius, *lum = (track.Value(age, name) for name in names)
            if not all(0 < light < np.inf for light in lum):
                raise ValueError(
                    f'The track has a light of {[float(light) for light in lum]} erg s-1 (X-ray, '
                    f'EUV1, EUV2, all) at {age:.4g} Myr; each must be finite and above 0'
                )
        flux = np.array(lum) / (4 * np.pi * (100 * const.AU_SI) ** 2)
        return StarState(float(teff), float(radius), log_g(mass, radius), flux)

    def outdated(self, age_last: float, age: float) -> bool:
        """Whether Teff or log g changed so much from `age_last` to `age` [Myr] that the
        photosphere needs a new spectrum. The X-ray and extreme-ultraviolet light, which follows
        the rotation, can change by a factor of 50 while this is False."""
        last, new = self.state(age_last), self.state(age)
        return abs(new.teff - last.teff) > DTEFF_MAX or abs(new.logg - last.logg) > DLOGG_MAX

    def change(self, star: StarState) -> np.ndarray:
        """Flux of `star` over the flux today at the wavelengths `wl`, before the scaling to L."""
        now, wl = self.now, self.wl
        ln_bins = self.grid.ln_bins(star.teff, star.logg) - self.grid.ln_bins(
            now.teff, now.logg
        )
        area = (star.radius / now.radius) ** 2
        ratio = area * np.exp(np.interp(np.log(wl), np.log(WL_MID), ln_bins))
        far, join = wl > WL_PHOENIX_END, WL_MID > WL_PHOENIX_END / JOIN_WINDOW
        level = np.median(ln_bins[join] - ln_planck_ratio(WL_MID[join], star.teff, now.teff))
        ratio[far] = area * np.exp(ln_planck_ratio(wl[far], star.teff, now.teff) + level)
        below = wl < WL_PHOT
        light = star.flux / now.flux
        if isinstance(self.track, BaraffeTrack):  # no X-ray and ultraviolet light of its own
            light[:3] = light[-1]
        ratio[below] = light[np.searchsorted(WL_XUV, wl[below], side='right')]
        return ratio

    def spectrum(self, age: float) -> tuple[np.ndarray, np.ndarray]:
        """Wavelength [nm] and flux at 1 au [erg s-1 cm-2 nm-1] at `age` [Myr]."""
        star = self.state(age)
        fl = self.fl_now * self.change(star)
        k = star.flux[-1] / np.trapezoid(fl, self.wl)
        self._check_total(k, min(star.teff, self.now.teff))
        fl = np.maximum(fl * k, FLUX_MIN)
        total = np.trapezoid(fl, self.wl)
        if not (fl.min() >= 0 and np.isclose(total, star.flux[-1], rtol=1e-6, atol=0)):
            raise ValueError(
                f'The stellar spectrum at {age:.4g} Myr has a flux below 0 or a total of '
                f'{total:.6g} erg s-1 cm-2, and the track has {star.flux[-1]:.6g}'
            )
        return self.wl.copy(), fl

    def _check_total(self, k: float, teff: float) -> None:
        """Compare the total light before the scaling, 1 / `k`, with that of the track.

        For a PHOENIX star of solar composition with the Teff, radius and log g of its track
        (`total_must_match`) both agree within 9 % above 2300 K, the coolest file. For another
        spectrum `k` holds its own calibration.
        """
        if abs(1 / k - 1) <= TOTAL_DIFF_MAX:
            return
        text = f'The total of the stellar spectrum is {1 / k:.3g} times that of the track'
        if self.total_must_match and teff >= TEFF_GRID[0]:
            raise ValueError(text)
        log.warning(f'{text}. The spectrum is scaled to the track.')
