"""Toy PHOENIX spectra and a toy star with known values, for the unit tests of the star light."""

from __future__ import annotations

import numpy as np

from mors.baraffe import BaraffeTrack
from mors.data import phoenix_composition, phoenix_data_dir

TOY_WL = np.geomspace(300.012, 2499.776, 700)  # wavelengths of the toy files [nm]
H_C_K = 1.4387768e7  # h c / k [nm K]
AU_CM = 1.495979e13


def black_body(wl, teff):
    """Black body at the stellar surface [erg s-1 cm-2 nm-1] at `wl` [nm] and `teff` [K]."""
    return 3.7417718e23 / wl**5 / np.expm1(H_C_K / (wl * teff))


def toy_surface(wl, teff, logg):
    """Toy flux at the stellar surface [erg s-1 cm-2 nm-1] at `wl` [nm]: a black body with an
    absorption at 500 nm that is deeper for a cooler star and a higher log g, and a band from
    2350 nm that grows to the end of the file and is deeper for a cooler star."""
    depth = 0.15 * (4500.0 / teff) * (logg / 4.5) * np.exp(-((wl / 100 - 5) ** 2))
    band = 0.22 * (4500.0 / teff) ** 3 * np.clip((wl - 2350.0) / 150.0, 0.0, 1.0) ** 2
    return black_body(wl, teff) * (1 - depth - np.minimum(band, 0.5))


def write_phoenix_files(root, teffs=(5800,), loggs=(4.0, 4.5, 5.0), FeH=0.0, alpha=0.0):
    """Write toy PHOENIX files below the data root `root` and return their folder."""
    folder = phoenix_data_dir(FeH, alpha, root)
    folder.mkdir(parents=True, exist_ok=True)
    for teff in teffs:
        for logg in loggs:
            composition = phoenix_composition(FeH, alpha)
            name = f'LTE_T{teff:05d}_logg{logg:.2f}_{composition}_phoenixMedRes_R05000.txt'
            data = np.column_stack([TOY_WL, toy_surface(TOY_WL, teff, logg)])
            np.savetxt(folder / name, data, header='toy spectrum', fmt='%.8e')
    return folder


def toy_star_at(age):
    """Teff [K], radius [Rsun] and luminosity [erg s-1] of the toy star at `age` [Myr]: a star of
    1 solar mass that warms and contracts from 1 Myr to 1 Gyr."""
    x = np.clip(np.log10(age / 10) / 2, -0.5, 1.0)  # 0 at 10 Myr, 1 from 1 Gyr on
    teff, radius = 4400 + 1400 * x, 1.4 - 0.4 * x
    return teff, radius, 4 * np.pi * (radius * 6.957e10) ** 2 * 5.670374419e-5 * teff**4


class ToyStar:
    """The toy star with the calls of `mors.Star`; its X-ray and extreme-ultraviolet light fall
    faster than all light."""

    Mstar = 1.0

    def Value(self, age, name):
        """Property `name` at `age` [Myr]."""
        teff, radius, lum = toy_star_at(age)
        xuv = lum * 1e-3 * age**-0.5
        values = {'Teff': teff, 'Rstar': radius, 'Lbol': lum}
        values |= {'Lx': xuv, 'Leuv1': 0.5 * xuv * age**0.2, 'Leuv2': 0.1 * lum**0.5}
        return values[name]


class ToyBaraffeTrack(BaraffeTrack):
    """The toy star with the calls of `mors.BaraffeTrack`, with ages in yr."""

    def __init__(self):
        self.mstar = 1.0

    def BaraffeStellarTeff(self, tstar):
        return toy_star_at(tstar / 1e6)[0]

    def BaraffeStellarRadius(self, tstar):
        return toy_star_at(tstar / 1e6)[1]

    def BaraffeLuminosity(self, tstar):
        return toy_star_at(tstar / 1e6)[2] / 3.828e33
