# Coupling to PROTEUS

[PROTEUS](https://proteus-framework.org/PROTEUS) is a coupled planetary evolution framework that simulates the long-term evolution of rocky planets, including their interior, atmosphere, and the stellar environment they orbit in. A schematic of PROTEUS components and corresponding modules is shown below; click any module in the diagram to open its documentation. Please find a description of the PROTEUS architecture [here](https://proteus-framework.org/PROTEUS/Explanations/model.html). <br>
<br>

<object type="image/svg+xml" data="https://cdn.jsdelivr.net/gh/FormingWorlds/PROTEUS@main/docs/assets/proteus_modules_schematic.svg" class="mod-diagram mod-diagram--light" aria-label="PROTEUS module schematic (light mode)">PROTEUS module schematic (light mode)</object>
<object type="image/svg+xml" data="https://cdn.jsdelivr.net/gh/FormingWorlds/PROTEUS@main/docs/assets/proteus_modules_schematic_darkmode.svg" class="mod-diagram mod-diagram--dark" aria-label="PROTEUS module schematic (dark mode)">PROTEUS module schematic (dark mode)</object>

<p style="text-align: center;"><strong>Schematic of PROTEUS components and corresponding modules.</strong></p>

## MORS in PROTEUS

The host star is not static in PROTEUS simulations; its luminosity, radius, temperature, and high-energy emission all change significantly over geological timescales, and these changes directly affect the planet's atmospheric escape, photochemistry, and surface conditions. MORS is the stellar evolution module within PROTEUS responsible for tracking how the star changes over time. At each iteration of the PROTEUS simulation loop, MORS provides:

- The **stellar radius and effective temperature** at the current age, used to compute the planetary energy budget
- The **bolometric instellation** at the planet's orbital distance, which drives the atmospheric energy balance
- The **XUV flux** (X-ray + EUV) as a function of stellar age and rotation, which drives atmospheric escape
- The **stellar spectrum** at the current age, from the spectrum of the star today and the difference of the star between the 2 ages

MORS is selected by setting `star.module = 'mors'` in the PROTEUS configuration file.

This page explains how MORS behaves inside a coupled run: the track options, the rotation and spectrum inputs, and the quantities it updates each iteration. For the practical configuration recipe, with the exact `[star]` and `[star.mors]` TOML blocks, see [Coupling to PROTEUS (how-to)](../How-to/proteus_coupling.md).

## Track options

PROTEUS supports two sets of stellar evolution tracks through MORS, selected via `star.mors.tracks`:

| Setting | Tracks | Mass range | Time unit | XUV |
|---|---|---|---|---|
| `'spada'` | Spada et al. (2013)[^cite-spada2013] | 0.10 to 1.25 Msun | Myr | Yes |
| `'baraffe'` | Baraffe et al. (2015)[^cite-baraffe2015] | 0.01 to 1.40 Msun | yr | No |

!!! warning "Mass clipped outside valid range"
    If the configured stellar mass falls outside the valid range for the chosen tracks, PROTEUS clips it to the nearest limit and logs a warning. Note the difference from standalone MORS: called on its own, `mors.Star` raises for an out-of-range mass. The clipping happens in the PROTEUS star wrapper, before MORS is called.

## Rotation

Rotation drives the high-energy evolution on Spada tracks and is set with one of two options in the configuration:

- `star.mors.rot_pcntle`: rotation percentile in the 1 Myr distribution. When set, the reference age is fixed at 1 Myr, consistent with the assumptions in `mors.Percentile()`.
- `star.mors.rot_period`: rotation period in days at the current stellar age (`star.mors.age_now`).

Exactly one of the two carries a value; `rot_pcntle` defaults to the 50th (median) percentile, so a configuration that sets neither is accepted and uses the median rotation. Setting both is rejected for any track set. Baraffe tracks have no rotation model, so the value is validated but does not affect the evolution.

## Spectrum of today

PROTEUS needs the spectrum of the star at its age of today, `star.mors.age_now`. This can be your own spectrum at 1 au, or a downloaded one. There are 3 automatic options, configured via `star.mors.spectrum_source`:

| Setting | Behaviour |
|---|---|
| `'solar'` | Use the spectrum of the Sun, today or at another age |
| `'muscles'` | Use [MUSCLES](https://archive.stsci.edu/hlsp/muscles) observed spectrum |
| `'phoenix'` | Generate a [PHOENIX](https://phoenix.astro.physik.uni-goettingen.de/) synthetic spectrum from stellar parameters |

More information on stellar spectra in PROTEUS can be found [here](https://proteus-framework.org/PROTEUS/Reference/data.html#stellar-spectra).

## Quantities updated during the simulation loop

At each PROTEUS iteration, `update_stellar_quantities` updates the following:

| Quantity | Spada | Baraffe |
|---|---|---|
| Stellar radius | `star.Value(age, 'Rstar')` | `BaraffeStellarRadius(age)` |
| Effective temperature | `star.Value(age, 'Teff')` | `BaraffeStellarTeff(age)` |
| Bolometric instellation | From `Lbol` track | `BaraffeSolarConstant(age, sep)` |
| XUV instellation | From `Lx + Leuv` tracks | Not available (set to 0) |

Ages are passed in years to Baraffe methods and in Myr to Spada methods.

## Spectrum during the simulation

This section applies to PROTEUS versions that require a MORS version later than 26.10.6 (`fwl-mors` in their `pyproject.toml`). Other PROTEUS versions only change the brightness of the spectrum of today: of 5 wavelength bands with a Spada track, and of the whole spectrum with a Baraffe track. They need the PHOENIX files only for `spectrum_source = 'phoenix'`.

`mors.StarLight` gives the spectrum at each age, for Spada and for Baraffe tracks. [The spectrum of a star at any age](spectral_synthesis.md) explains the method. For each part of the spectrum it uses:

| Wavelength | Spada | Baraffe |
|---|---|---|
| X-ray and extreme ultraviolet, below 92 nm | `Lx`, `Leuv1` and `Leuv2` of the track | total light of the track |
| 92 to 300 nm | total light of the track | total light of the track |
| above 300 nm | PHOENIX spectra at the temperature and gravity of the track, a black body above 2.5 μm | the same |

The sum over all wavelengths is the bolometric instellation of the track. PROTEUS scales the spectrum to the orbit of the planet. Each star needs the PHOENIX files of its composition, also a star with an observed spectrum.

## See also

- [Coupling to PROTEUS (how-to)](../How-to/proteus_coupling.md): the practical TOML recipe for configuring MORS inside a PROTEUS run.
- [PROTEUS documentation](https://proteus-framework.org/PROTEUS): the coupled framework that MORS plugs into.

[^cite-spada2013]: F. Spada, P. Demarque, Y.-C. Kim, A. Sills, *[The Radius Discrepancy in Low-mass Stars: Single versus Binaries](https://doi.org/10.1088/0004-637X/776/2/87)*, The Astrophysical Journal, 776, 87, 2013. [SciX](https://scixplorer.org/abs/2013ApJ...776...87S/abstract).

[^cite-baraffe2015]: I. Baraffe, D. Homeier, F. Allard, G. Chabrier, *[New evolutionary models for pre-main sequence and main sequence low-mass stars down to the hydrogen-burning limit](https://doi.org/10.1051/0004-6361/201425481)*, Astronomy & Astrophysics, 577, A42, 2015. [SciX](https://scixplorer.org/abs/2015A%26A...577A..42B/abstract).
