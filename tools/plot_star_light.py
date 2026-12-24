#!/usr/bin/env python3
"""Plot the light of stars of different mass and age, and write the numbers behind the plots.

Usage:
    python tools/plot_star_light.py --output output_files/star_light/ [--docs]

Every curve comes from `mors.StarLight`. The script needs the evolution tracks and the PHOENIX,
solar, MUSCLES and named spectra in FWL_DATA, and fetches what is missing. It writes a CSV with the
numbers, and a PDF and a PNG in the light and the dark style. With `--docs` it also writes the
figures of docs/Explanations/spectral_synthesis.md and docs/Tutorials/young_star.md to
docs/assets/star/. The figures:
    star_light_cool, star_light_warm  - spectra of 3 stars at 6 ages, PHOENIX spectrum today
    star_light_observed               - the same for 3 stars with an observed spectrum today
    star_light_joins                  - the steps at 300 nm and 2.5 um at an age of 10 Myr
    star_light_factor                 - the young Sun, and its flux over the flux today
    young_star_light                  - 4 spectra of 1 star, and 2 parts of its light against age
"""

from __future__ import annotations

import argparse
from functools import lru_cache
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb

import mors
from mors.data import _fetcher
from mors.photosphere import WL_PHOENIX_END, WL_PHOT, WL_XUV
from mors.spectrum import PlanckFunction_surf

ROOT = Path(__file__).resolve().parents[1]
AGES = (3.0, 10.0, 30.0, 100.0, 1000.0, 4600.0)  # Myr
AGE_LABELS = ('3 Myr', '10 Myr', '30 Myr', '100 Myr', '1 Gyr', '4.6 Gyr')
# Spectral types at 10 Myr and 4.6 Gyr: nearest Teff in Tables 6 and 4 of Pecaut & Mamajek (2013)
TYPES = {
    0.1: ('M4', 'M4'),
    0.3: ('M3', 'M3'),
    0.6: ('M1', 'K8'),
    0.8: ('K8', 'K2'),
    1.0: ('K4', 'G1'),
    1.2: ('K0', 'F8'),
}
# Mass [Msun], dataset, file name and age today [Myr]. Proxima: https://arxiv.org/abs/1704.08449;
# HIP 67522: https://arxiv.org/abs/2005.00013
OBSERVED = {
    'Sun': (1.0, 'solar', 'sun', 4567.0),
    'Proxima Centauri': (0.12, 'muscles', 'gj551', 4800.0),
    'HIP 67522': (1.2, 'named', 'HIP67522', 17.0),
}
EDGES = (1.0, *WL_XUV, WL_PHOT, WL_PHOENIX_END, 1e6)
PARTS = ('X-ray', 'EUV1', 'EUV2', 'L', 'PHOENIX', 'black body')


@lru_cache
def star_light(mass: float, dataset: str | None = None, name: str = '', now: float = 4567.0):
    """`StarLight` of a star of `mass` [Msun] whose spectrum at the age `now` [Myr] is the file
    `name` of the fwl-io dataset, or without a dataset the PHOENIX spectrum."""
    given = ()
    if dataset is not None:
        path = _fetcher(f'star.spectra.{dataset}').fetch(f'{name}.txt')
        given = np.loadtxt(path, usecols=(0, 1)).T
    mors.DownloadEvolutionTracks('Spada')
    track = mors.Star(Mstar=mass, percentile=50.0)
    return mors.StarLight(track, mors.LoadPhoenixGrid(), now, *given)


def light_between(wl, fl, edges):
    """Light [erg s-1 cm-2] between each pair of `edges` [nm]."""
    total = np.append(0.0, np.cumsum(0.5 * (fl[1:] + fl[:-1]) * np.diff(wl)))
    return np.diff(np.interp(edges, wl, total))


def smooth(wl, fl, edges):
    """Middle of each pair of `edges` [nm], and wavelength times mean flux there [W m-2]."""
    middle = np.sqrt(edges[1:] * edges[:-1])
    return middle, middle * light_between(wl, fl, edges) / np.diff(edges) * 1e-3


def _shade_parts(ax, empty: bool) -> None:
    """Shade every second part of the spectrum and name each part along the top of the panel."""
    neutral = plt.rcParams['text.color']
    for i, (lo, hi, name) in enumerate(zip(EDGES, EDGES[1:], PARTS)):
        if i % 2 == 0:
            ax.axvspan(lo, hi, color=neutral, alpha=0.08, lw=0)
        ax.text(np.sqrt(lo * hi), 0.985, name, ha='center', va='top', fontsize=9,
                transform=ax.get_xaxis_transform())  # fmt: skip
    if empty:
        ax.text(np.sqrt(EDGES[0] * WL_PHOT), 0.45, 'no light in the file\nof a PHOENIX star',
                ha='center', va='center', fontsize=11, transform=ax.get_xaxis_transform())  # fmt: skip


def _spectra(ax, light, empty: bool) -> dict:
    """Draw the spectrum of 1 star at AGES, in one hue from faint (young) to full (old)."""
    colour, surface = np.array(to_rgb('C1')), np.array(to_rgb(plt.rcParams['axes.facecolor']))
    edges, columns = np.geomspace(1.0, 1e6, 601), {}
    for age, label, weight in zip(AGES, AGE_LABELS, np.linspace(0.4, 1.0, len(AGES))):
        wl, fl = light.spectrum(age)
        middle, flux = smooth(wl, fl, edges)
        flux[middle < wl[0]] = np.nan
        ax.loglog(
            middle, flux, color=weight * colour + (1 - weight) * surface, lw=1.3, label=label
        )
        columns[label] = flux
    top = np.nanmax(list(columns.values()))
    ax.set(xlim=(1.0, 1e6), ylim=(2e-10 * top, 60 * top))
    _shade_parts(ax, empty)
    return {'wavelength_nm': middle, **columns}


def _rows(out_path, stars: dict, empty: bool):
    """Save a figure with 1 row per star and return the numbers behind it."""
    fig, axes = plt.subplots(len(stars), 1, figsize=(8.0, 9.6), sharex=True)
    table = {}
    for ax, letter, (title, arguments) in zip(axes, 'abc', stars.items()):
        data = _spectra(ax, star_light(*arguments), empty)
        ax.set_title(f'({letter}) {title}', fontsize=12, loc='left')
        table.update({f'{title}: {k}' if k in AGE_LABELS else k: v for k, v in data.items()})
    axes[1].set_ylabel('Wavelength $\\times$ flux at 1 au [W m$^{-2}$]')
    axes[-1].set_xlabel('Wavelength [nm]')
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.legend(*axes[0].get_legend_handles_labels(), loc='upper center', ncols=6, fontsize=11,
               columnspacing=1.2, handlelength=1.4)  # fmt: skip
    fig.savefig(out_path)
    return table


def make_grid(out_path, masses) -> dict:
    """Spectra of 3 stars of `masses` [M_sun] at 6 ages, with a PHOENIX spectrum today."""
    title = '{} M$_\\odot$: {} at 10 Myr, {} at 4.6 Gyr'
    stars = {title.format(m, *TYPES[m]): (m,) for m in masses}
    return _rows(out_path, stars, empty=True)


def make_observed(out_path) -> dict:
    """Spectra of 3 stars at 6 ages, with an observed spectrum today."""
    stars = {
        f'{name}, {star[0]:.2g} M$_\\odot$, today {star[3]:.0f} Myr old': star
        for name, star in OBSERVED.items()
    }
    return _rows(out_path, stars, empty=False)


def make_joins(out_path) -> dict:
    """Steps at the 2 joins at 10 Myr: the factor at 300 nm for 2 stars with an observed spectrum,
    and the last PHOENIX value against the black body at 2.5 um for 0.1 and 1 solar mass."""
    fig, axes = plt.subplots(2, 2, figsize=(10.0, 8.0))
    table = {}
    for row, letters, name, mass in zip(
        axes, ('ab', 'cd'), ('Proxima Centauri', 'Sun'), (0.1, 1.0)
    ):
        light = star_light(*OBSERVED[name])
        wl, fl = light.spectrum(10.0)
        factor = fl / light.spectrum(OBSERVED[name][3])[1]
        use, after = (wl > 270) & (wl < 330), np.searchsorted(wl, WL_PHOT)
        step = 100 * (factor[after] / factor[after - 1] - 1)
        row[0].plot(wl[use], factor[use], lw=1.2)
        row[0].axvline(WL_PHOT, ls='--', lw=1, color='C1')
        row[0].set_title(f'({letters[0]}) {name}, step {step:+.0f} %', fontsize=12, loc='left')
        row[0].set(xlabel='Wavelength [nm]', ylabel='Flux over today', ylim=(0, None))
        table |= {f'{name} wavelength_nm': wl[use], f'{name} factor': factor[use]}

        light = star_light(mass)
        wl, fl = light.spectrum(10.0)
        use, last = (wl > 2300) & (wl < 2800), np.searchsorted(wl, light.wl_black_body)
        black = PlanckFunction_surf(wl, light.state(10.0).teff)
        black *= fl[last + 1] / black[last + 1]
        step = 100 * (black[last] / fl[last] - 1)
        row[1].plot(wl[use], fl[use], lw=1.0)
        row[1].plot(wl[use], black[use], ':', lw=1.5, color='C1')
        row[1].axvline(light.wl_black_body, ls='--', lw=1, color='C1')
        title = f'({letters[1]}) {mass:.1f} M$_\\odot$, step {step:+.0f} %'
        row[1].set_title(title, fontsize=12, loc='left')
        row[1].set(xlabel='Wavelength [nm]', ylabel='Flux [erg s$^{-1}$ cm$^{-2}$ nm$^{-1}$]')
        table |= {f'{mass} wavelength_nm': wl[use], f'{mass} flux': fl[use]}
        table |= {f'{mass} black_body': black[use]}
    fig.tight_layout()
    fig.savefig(out_path)
    return table


def make_factor(out_path) -> dict:
    """A star of 1 solar mass at 10 Myr: its light against that of the star of today, scaled to
    the same total, and the flux over the flux today per wavelength."""
    light, edges = star_light(1.0), np.geomspace(WL_PHOT, 1e4, 181)
    wl, young = light.spectrum(10.0)
    today = light.spectrum(4567.0)[1]
    one = np.trapezoid(young, wl) / np.trapezoid(today, wl)
    names = [f'{light.state(age).teff:.0f} K' for age in (4567.0, 10.0)]
    middle, young = smooth(wl, young, edges)
    today = smooth(wl, today, edges)[1]
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.0, 5.4))
    left.plot(middle, one * today, '--', label=f'colour of today ({names[0]})')
    left.plot(middle, young, label=f'colour at 10 Myr ({names[1]})')
    left.set(ylabel='Wavelength $\\times$ flux [W m$^{-2}$]')
    right.plot(middle, np.full(middle.size, one), '--')
    right.plot(middle, young / today)
    right.axvline(WL_PHOENIX_END, ls=':', lw=1, color=plt.rcParams['text.color'])
    right.set(ylabel='Flux at 10 Myr over today', ylim=(0, 1.25))
    for x, text in (
        (WL_PHOT * WL_PHOENIX_END, 'PHOENIX'),
        (WL_PHOENIX_END * 1e4, 'black body'),
    ):
        right.text(x**0.5, 0.97, text, ha='center', va='top', fontsize=11,
                   transform=right.get_xaxis_transform())  # fmt: skip
    for ax, letter in ((left, 'a'), (right, 'b')):
        ax.set(xscale='log', xlabel='Wavelength [nm]', xlim=(WL_PHOT, 1e4))
        ax.set_xticks([300, 1000, 3000, 10000], ['300', '1000', '3000', '10$^4$'])
        ax.minorticks_off()
        ax.set_title(f'({letter})', fontsize=12, loc='left')
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.legend(*left.get_legend_handles_labels(), loc='upper center', ncols=2)
    fig.savefig(out_path)
    return {'wavelength_nm': middle, 'one_factor_W_m2': one * today, 'star_W_m2': young,
            'factor': young / today}  # fmt: skip


def make_young_star(out_path) -> dict:
    """The star of docs/Tutorials/young_star.md: 4 spectra, and 2 parts of its light against age."""
    light, fine = star_light(1.0), np.geomspace(300.1, 1e4, 181)
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.0, 5.4))
    for age in (3.0, 10.0, 100.0, 4567.0):
        left.plot(*smooth(*light.spectrum(age), fine), label=f'{age:.0f} Myr')
    ages = np.geomspace(3.0, 4567.0, 24)
    parts = np.array(
        [light_between(*light.spectrum(age), [0.0, 700.0, 2500.0, 1e7]) for age in ages]
    )
    blue, _, infrared = 100 * parts.T / parts.sum(axis=1)
    right.plot(ages, blue, 'o-', ms=4, label='below 700 nm')
    right.plot(ages, infrared, 's-', ms=4, label=r'above 2.5 $\mu$m')
    left.set(xscale='log', xlabel='Wavelength [nm]', xlim=(300, 1e4))
    left.set(ylabel='Wavelength $\\times$ flux [W m$^{-2}$]')
    left.set_xticks([300, 1000, 3000, 10000], ['300', '1000', '3000', '10$^4$'])
    left.minorticks_off()
    right.set(xscale='log', xlabel='Age of the star [Myr]', ylabel='Share of the light [%]')
    right.set_ylim(0, None)
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    for ax, letter in ((left, 'a'), (right, 'b')):
        ax.set_title(f'({letter})', fontsize=12, loc='left')
        ax.legend(loc='lower center', bbox_to_anchor=(0.5, 1.03), ncols=2, fontsize=11)
    fig.savefig(out_path)
    return {'age_Myr': ages, 'below_700_nm_percent': blue, 'above_2500_nm_percent': infrared}


FIGURES = {
    'star_light_cool': (make_grid, {'masses': (0.1, 0.3, 0.6)}),
    'star_light_warm': (make_grid, {'masses': (0.8, 1.0, 1.2)}),
    'star_light_observed': (make_observed, {}),
    'star_light_joins': (make_joins, {}),
    'star_light_factor': (make_factor, {}),
    'young_star_light': (make_young_star, {}),
}


def write_csv(path: Path, table: dict) -> None:
    """Write the columns of `table`; a short column ends with empty cells."""
    size = max(len(column) for column in table.values())
    cells = [
        [f'{x:.6g}' for x in column] + [''] * (size - len(column)) for column in table.values()
    ]
    header = ','.join(
        name.replace(',', ' ').replace('$', '').replace('_\\odot', 'sun') for name in table
    )
    path.write_text('\n'.join([header, *(','.join(row) for row in zip(*cells))]) + '\n')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--output', type=Path, required=True, help='folder of the figures')
    parser.add_argument('--docs', action='store_true', help='also write docs/assets/star/')
    args = parser.parse_args()
    import proteus_mpl
    from PIL import Image

    args.output.mkdir(parents=True, exist_ok=True)
    for style, end in (('light', ''), ('dark', '_dark')):
        proteus_mpl.use(style)
        for name, (maker, options) in FIGURES.items():
            for suffix in ('.pdf', '.png'):
                table = maker(args.output / f'{name}{end}{suffix}', **options)
                plt.close('all')
            write_csv(args.output / f'{name}.csv', table)
            if args.docs:
                target = ROOT / 'docs' / 'assets' / 'star' / f'{name}{end}.avif'
                target.parent.mkdir(exist_ok=True)
                with Image.open(args.output / f'{name}{end}.png') as image:
                    image.convert('RGB').save(target, quality=60)
            print(args.output / f'{name}{end}')


if __name__ == '__main__':
    main()
