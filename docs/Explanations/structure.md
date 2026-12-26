# MORS model overview

MORS computes the rotational spin-down and high-energy (X-ray, EUV, Ly-$\alpha$) emission history of low-mass stars with masses between $0.1$ and $1.25\,M_\odot$, from 1 Myr through the end of the main sequence. The model is described in full in Johnstone et al. (2021)[^cite-johnstone2021] and consists of a rotational evolution model and a high-energy emission model, found in the sidebar. It also calculates habitable zone fluxes, and gives the [spectrum of a star at any age](spectral_synthesis.md) from the spectrum of today, the evolution track and PHOENIX model spectra.

A model parameter reference can be found [here](../Reference/parameters.md).

## Stellar structure

MORS reads the stellar radius, luminosity, effective temperature and internal structure from the tracks of Spada et al. (2013)[^cite-spada2013]. The grid has 24 masses from $0.1$ to $1.25\,M_\odot$. See [track quantities](../How-to/track_quantities.md) for the units of each quantity.

At a given mass, MORS interpolates linearly in age between neighbouring rows. For a mass between tracks, it first interpolates in age on each track, then linearly in mass. When `StarEvo.LoadTrack` builds a track at an intermediate mass, it spaces the ages logarithmically. Interpolation between those ages is still linear in age.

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
