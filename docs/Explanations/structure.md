# MORS model overview

MORS computes the rotational spin-down and high-energy (X-ray, EUV, Ly-$\alpha$) emission history of low-mass stars with masses between $0.1$ and $1.25\,M_\odot$, from 1 Myr to the end of the stellar track (with the default composition and mixing length, 13 Gyr up to $0.95\,M_\odot$ and about 5 Gyr at $1.25\,M_\odot$). The model is described in full in Johnstone et al. (2021)[^cite-johnstone2021] and consists of a rotational evolution model and a high-energy emission model, found in the sidebar. It also calculates habitable zone fluxes, and gives the [spectrum of a star at any age](spectral_synthesis.md) from the spectrum of today, the evolution track and PHOENIX model spectra.

Above $1.20\,M_\odot$, the default Spada tracks end at 4930.71 Myr. When you create a `Star`, MORS calculates the habitable zone at `AgeHZ`, which defaults to 5000 Myr. For these masses, pass `params=mors.NewParams(AgeHZ=4900.0)` to `mors.Star` to place that calculation within the track.

A model parameter reference can be found [here](../Reference/parameters.md).

## Stellar structure

All time-dependent internal stellar properties (radius, luminosity, effective temperature, core and envelope moments of inertia and their rates of change, convective turnover time, core radius and mass) are taken from the pre-computed grids of Spada et al. (2013)[^cite-spada2013]. The grid spans 24 mass bins from $0.1$ to $1.25\,M_\odot$ and is loaded once at startup by `stellarevo.StarEvo`. When a stellar mass falls between two grid points, a bilinear interpolation in mass and log-age is performed transparently by `stellarevo._ValueSingle`.

The relevant solar calibration values hard-coded in `constants.py` are:

| Quantity | Symbol | Value |
|---|---|---|
| Solar rotation rate | $\Omega_\odot$ | $2.67 \times 10^{-6}$ rad s$^{-1}$ |
| Solar bolometric luminosity | $L_\odot$ | $3.828 \times 10^{33}$ erg s$^{-1}$ |
| Solar convective turnover time | $\tau_\odot$ | $28.436$ days |
| Solar Rossby number | $Ro_\odot$ | $P_{\mathrm{rot},\odot} / \tau_\odot$ |

The Rossby number is defined throughout the code as

$$Ro = \frac{P_\mathrm{rot}}{\tau_\mathrm{conv}}$$

where $P_\mathrm{rot}$ is the surface rotation period in days and $\tau_\mathrm{conv}$ is the convective turnover time from the Spada models, both evaluated at the same mass and age.

[^cite-johnstone2021]: C. P. Johnstone, M. Bartel, M. Güdel, *[The active lives of stars: A complete description of the rotation and XUV evolution of F, G, K, and M dwarfs](https://doi.org/10.1051/0004-6361/202038407)*, Astronomy & Astrophysics, 649, A96, 2021. [SciX](https://scixplorer.org/abs/2021A%26A...649A..96J/abstract).

[^cite-spada2013]: F. Spada, P. Demarque, Y.-C. Kim, A. Sills, *[The Radius Discrepancy in Low-mass Stars: Single versus Binaries](https://doi.org/10.1088/0004-637X/776/2/87)*, The Astrophysical Journal, 776, 87, 2013. [SciX](https://scixplorer.org/abs/2013ApJ...776...87S/abstract).
