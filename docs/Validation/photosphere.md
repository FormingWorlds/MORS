# Validation: `src/mors/photosphere.py`

## What this page checks

This page checks the spectrum of a star at any age, from `mors.StarLight` in `src/mors/photosphere.py` and the PHOENIX spectra in `src/mors/phoenix.py`.
The code multiplies the spectrum of today by the change of the star between the 2 ages, and makes the total equal to the luminosity of the track.
Validation means that a test runs the code on real data and compares the result with a known right answer.
The answers come from the tracks, the library, published colours of stars, published spectra of the young Sun and the observed solar spectrum.
If this part is wrong, a planet of a young star gets light of the wrong colour or the wrong amount, and its atmosphere absorbs a wrong share of it.
Each case below says why the check exists, what it tests, how we know the right answer and why it matters. A box "Test details" ends each case.

[The spectrum of a star at any age](../Explanations/spectral_synthesis.md) explains the method.

## The spectrum holds the light of the track

**Why this check exists.** The spectrum is put together from parts with different sources. A wrong unit or a wrong distance gives a planet the wrong amount of energy.

**What it tests.** The test sums the flux $F(\lambda)$ of the spectrum over all wavelengths for 5 stars at 6 ages from 5 Myr to 4.567 Gyr. The star of 0.2 solar masses has a Baraffe track, and those of 0.1, 0.6, 1.0 and 1.2 solar masses have Spada tracks. The sum must be $L / (4 \pi a^2)$, with $L$ the luminosity of the track and $a$ = 1 au.

**How we know the right answer.** This is energy conservation: the light through a sphere around the star is its luminosity. The test reads $L$ from the track and not from the spectrum code.

**Why it matters.** The total sets the energy that reaches a planet.

![Total light of the spectrum against age for 5 stars](../assets/validation/mors_photosphere_total_light.svg#only-light){ width="80%" }
![Total light of the spectrum against age for 5 stars](../assets/validation/mors_photosphere_total_light_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The x-axis is the age of the star in Myr and the y-axis the light at 1 au in W m$^{-2}$, both on log scales. Each line is the luminosity of a track over $4 \pi a^2$. The circles are the sums over the spectra, which the test asserts. A pass means that each circle lies on its line. The tolerance of 1e-6 is too small to see.

**Known limit.** The code scales each spectrum to the luminosity of the track, so a spectrum with a missing band also passes this test. The other cases test how the light is spread over the wavelengths.

??? info "Test details"
    - Reference: luminosity of the evolution track, Spada et al. (2013)[^cite-spada2013] or Baraffe et al. (2015)[^cite-baraffe2015], an analytical identity.
    - Tolerance: relative 1e-6 on the sum. The astronomical unit of the test and that of `mors.constants` differ by 2e-7, so 4e-7 of the tolerance is used.
    - Test id: `tests/test_photosphere.py::test_the_light_of_the_spectrum_is_the_luminosity_of_the_track`
    - Command: `pytest -m reference_pinned tests/test_photosphere.py --validation-plots`

## The star of 10 Myr has the library spectrum of that age

**Why this check exists.** The code never puts the PHOENIX spectrum of the young star into the result. It multiplies the spectrum of today by a ratio of 2 averaged library spectra. A wrong ratio, or bins that are too wide, would change the colour.

**What it tests.** The test uses 6 stars of 0.1 to 1.2 solar masses. Each star has the PHOENIX spectrum of its age of 4.567 Gyr as its known spectrum. The test compares its light at 10 Myr, from 300 nm to 2.5 μm, with the PHOENIX spectrum at the temperature and $\log_{10} g$ of 10 Myr. It has 4 limits:

- In 6 wide bands, each band must have the same share of this light, to 0.0002.
- In 60 narrow bands, the share of each band must agree within 2 % of its value, and within 3.5 % in the first one.
- The flux in each narrow band must agree within 3 %, with the radius of the track at 10 Myr.
- The share of all light above 2.5 μm must agree with the energy balance within 0.01, for the 5 stars up to 1 solar mass.

The spectrum of today must miss the first limit by a factor of more than 10, so the test can tell the 2 ages apart.

**How we know the right answer.** The library spectrum of the young star is the right answer for a star whose spectrum today comes from the same library, Husser et al. (2013)[^cite-husser2013]. The library ends at 2.5 μm. A star of the temperature $T$ emits $\sigma T^4$ per area in total, so the light above 2.5 μm is what the library leaves of $\sigma T^4$. The star of 1.2 solar masses has too much light below 300 nm for this estimate.

**Why it matters.** This case checks the method itself, apart from the quality of the library and of the tracks.

![Difference of 6 stars at 10 Myr from the PHOENIX spectrum against wavelength](../assets/validation/mors_photosphere_library.svg#only-light){ width="80%" }
![Difference of 6 stars at 10 Myr from the PHOENIX spectrum against wavelength](../assets/validation/mors_photosphere_library_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The x-axis is the wavelength in nm and the y-axis the difference of the share of each narrow band from that in the library, in %. Each line is a star, named by its mass. The dotted lines are the limits of the test. A pass means that no line crosses them. The plot does not show the other limits.

**Known limit.** Below 400 nm the flux of a cool star changes strongly from one wavelength to the next, so the averaged ratio is least exact there. The largest difference of a share is 3.0 % in the first band and 1.8 % in the others.

??? info "Test details"
    - Reference: PHOENIX spectrum at the temperature and gravity of the track at 10 Myr, record [10.5281/zenodo.17674612](https://doi.org/10.5281/zenodo.17674612).
    - Tolerance: absolute 0.0002 on the share in 6 wide bands; relative 0.02 on the share in 60 narrow bands, 0.035 in the first; relative 0.03 on the flux in these bands; absolute 0.01 on the share above 2.5 μm.
    - Test id: `tests/test_photosphere.py::test_a_phoenix_star_at_10_myr_has_the_library_spectrum_of_that_age`
    - Command: `pytest -m reference_pinned tests/test_photosphere.py --validation-plots`

## Colour of stars of 10 Myr

**Why this check exists.** A young star is cooler than the same star today, so its light is redder. If the code only makes the star of today brighter or fainter, the total is right but the colour is wrong.

**What it tests.** The colour V-K$_s$ is the brightness in green light (V, 550 nm) minus that in the near infrared (K$_s$, 2.16 μm), in magnitudes; a larger value means a redder star. The test computes it from the spectrum of 6 stars of 0.1 to 1.2 solar masses at 10 Myr. It compares it with the published colour at the effective temperature of the track. The colour of the same stars today must miss the published value by more than 0.2 mag, so the test can tell a young star from an old one.

**How we know the right answer.** Pecaut & Mamajek (2013)[^cite-pecaut2013] measured the colours of stars of 5 to 30 Myr. The zero point of the colour scale comes from the observed V-K$_s$ of the Sun, 1.560 mag in Casagrande et al. (2012)[^cite-casagrande2012].

**Why it matters.** The colour decides which share of the light an atmosphere scatters back to space and which share it absorbs.

![V-Ks colour of 6 stars at 10 Myr against effective temperature](../assets/validation/mors_photosphere_colour_10_myr.svg#only-light){ width="80%" }
![V-Ks colour of 6 stars at 10 Myr against effective temperature](../assets/validation/mors_photosphere_colour_10_myr_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The x-axis is the effective temperature of the track at 10 Myr and the y-axis the colour V-K$_s$. The line is the published sequence, with bars of 0.10 mag at the 6 stars, the tolerance of the test. The circles are the model at 10 Myr; the largest difference is 0.05 mag. The crosses are the same 6 stars today; they lie 0.27 to 1.47 mag below the line. A pass means that each circle lies within its bar and no cross within 0.2 mag of the line.

**Known limit.** The comparison is at the temperature of the track, so it does not test the track. Real cool stars are larger and cooler than their tracks; [the limits of the method](../Explanations/spectral_synthesis.md#accuracy-and-limits) name this.

??? info "Test details"
    - Reference: Pecaut & Mamajek (2013), Table 6, in `tests/validation/data/star_light/pecaut_mamajek_2013_table6.csv`.
    - Tolerance: absolute 0.10 mag; more than 0.2 mag for the star of today.
    - Test id: `tests/test_photosphere.py::test_a_star_of_10_myr_has_the_colour_of_real_young_stars`
    - Command: `pytest -m reference_pinned tests/test_photosphere.py --validation-plots`

## Colours of the Pleiades and of the Sun

**Why this check exists.** The track or the spectrum could give a real star the wrong colour or the wrong brightness. This case compares both with the stars of one cluster: it reads the colour of the cluster at the brightness V of the model star.

**What it tests.** The test places the model star of 100 Myr at the distance of the Pleiades cluster from Melis et al. (2014)[^cite-melis2014], 136.2 pc, and dims its V by the dust in front of the cluster. It reads the colours of the cluster at this V and removes the reddening by the dust, 0.04 mag in B-V. The colours B-V (blue minus green) and V-K$_s$ of the model must agree with them. The star of 1 solar mass at 4.567 Gyr must have the observed colours of the Sun.

**How we know the right answer.** Kamai et al. (2014)[^cite-kamai2014] give the sequence of single stars of the Pleiades. The observed colours of the Sun are B-V = 0.653 from Ramírez et al. (2012)[^cite-ramirez2012] and V-K$_s$ = 1.560 from Casagrande et al. (2012).

**Why it matters.** The cluster checks track and spectrum together with real stars of one age, without a temperature scale between them.

![B-V and V-K of 4 stars at 100 Myr against the Pleiades](../assets/validation/mors_photosphere_pleiades.svg#only-light){ width="100%" }
![B-V and V-K of 4 stars at 100 Myr against the Pleiades](../assets/validation/mors_photosphere_pleiades_dark.svg#only-dark){ width="100%" }

**How to read the plot.** The x-axis is the brightness V, bright stars on the left. The left panel has B-V and the right panel V-K$_s$, with the axis label V-K. The lines are the Pleiades without reddening, with bars of 0.10 mag, the tolerance. The circles are the model stars of 0.6, 0.8, 1.0 and 1.2 solar masses, from right to left. A pass means that each circle lies within its bar. The largest difference is 0.034 mag.

![V-Ks colour of 6 stars against age with published colours](../assets/validation/mors_photosphere_colour_over_age.svg#only-light){ width="80%" }
![V-Ks colour of 6 stars against age with published colours](../assets/validation/mors_photosphere_colour_over_age_dark.svg#only-dark){ width="80%" }

**How to read the plot.** This plot puts both colour checks on one axis of age (context). Each solid line is V-K$_s$ of a star in the model, and the dotted line of the same hue is its colour today. The open circles at 10 Myr are the colours of Pecaut & Mamajek (2013), and the open squares at 100 Myr those of the Pleiades. The dotted line is also the colour that the star would have at every age if only its brightness changed.

**Known limit.** At 100 Myr a star of 0.6 to 1.2 solar masses has nearly the temperature of today. A model that changes only the brightness of a star, and never its colour, also passes this case. The case of 10 Myr tests the change of colour. The observed colours of the Sun also set the zero points of all model colours on this page. The comparison with the Sun therefore tests only the shape of the model spectrum against the observed solar spectrum. The colours of the Pleiades are independent data, so an error in the zero points would show there.

??? info "Test details"
    - Reference: Kamai et al. (2014), Table 2, in `tests/validation/data/star_light/kamai_2014_table2.csv`; Melis et al. (2014) for the distance; Kamai et al. (2014) for the dust, 0.12 mag in V; Rieke & Lebofsky (1985)[^cite-rieke1985] for its effect on V-K; Ramírez et al. (2012) and Casagrande et al. (2012) for the Sun.
    - Tolerance: absolute 0.10 mag.
    - Test id: `tests/test_photosphere.py::test_a_star_of_100_myr_has_the_colours_of_the_pleiades`
    - Command: `pytest -m reference_pinned tests/test_photosphere.py --validation-plots`

## The young Sun against published spectra

**Why this check exists.** The colours above are wide averages. An error in the ratio of 2 library spectra in one part of the range, such as swapped files or a wrong interpolation, can hide in them.

**What it tests.** The test divides the light of the Sun 3.8, 1.8 and 0.6 Gyr ago by the light today, in 11 bands from 300 to 2,390 nm. The start is the solar spectrum `SunModern`.

**How we know the right answer.** Claire et al. (2012)[^cite-claire2012] published spectra of the Sun at these ages. They use ATLAS9 model atmospheres instead of PHOENIX and the solar track of Bahcall et al. (2001)[^cite-bahcall2001] instead of Spada et al. (2013), so the two results are independent.

**Why it matters.** The Sun is the star for which the change of the spectrum was studied in most detail.

![Flux of the Sun at 3 ages over the flux today against wavelength](../assets/validation/mors_photosphere_young_sun.svg#only-light){ width="80%" }
![Flux of the Sun at 3 ages over the flux today against wavelength](../assets/validation/mors_photosphere_young_sun_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The x-axis is the wavelength in nm and the y-axis the flux over the flux today. The lines are the published spectra and the circles the model, with bars of 2 % of the model. The test allows 2 % of the published value, so a pass means that each bar meets its line, or misses it by less than 0.1 %. The largest difference is 1.96 %, for the oldest Sun. The Sun of 3.8 Gyr ago is fainter at each wavelength, and more so in blue light.

**Known limit.** The Sun of 0.6 Gyr ago has nearly the colour of today, so one factor for all wavelengths would also pass at that age. The Sun of 3.8 Gyr ago has another colour: the published ratio changes by 0.10 from blue to infrared light, and the test requires that this published change is more than 0.05.

??? info "Test details"
    - Reference: Claire et al. (2012), spectra `SunModern`, `Sun0.6Ga`, `Sun1.8Ga` and `Sun3.8Ga` in `FWL_DATA`.
    - Tolerance: relative 0.02 in each of 11 bands.
    - Test id: `tests/test_photosphere.py::test_the_young_sun_agrees_with_claire_et_al`
    - Command: `pytest -m reference_pinned tests/test_photosphere.py --validation-plots`

## An observed star keeps its observed colours today

**Why this check exists.** The code multiplies an observed spectrum by a factor from the library. At the age of today that factor must be 1 at each wavelength, or the model would change the observation.

**What it tests.** The test divides the spectrum of the Sun at `age_now` by the observed solar spectrum. The ratio must be one number for all wavelengths, and that number must be 1.075. The test also makes the spectrum of the Sun at 10 Myr. From today to 10 Myr, the light from 92 to 299 nm must change by the factor of all light of the track, before the scaling to the total. The X-ray light and the 2 bands of extreme-ultraviolet light must change by their own factors of the track.

**How we know the right answer.** The first part follows from the definition of the factor. The number is the luminosity of the track at 4.567 Gyr, 1.08 solar luminosities, over the total of the observed spectrum. The factors below 92 nm are the light of the Spada track in each band at 10 Myr over that at 4.567 Gyr; from 92 to 299 nm it is the factor of all light. The X-ray factor is above 50 and the last one below 2, so a wrong band shows.

**Why it matters.** A user who gives the spectrum of a real star expects its colours in the result.

![Flux of the Sun in the model over the observed flux against wavelength](../assets/validation/mors_photosphere_sun_today.svg#only-light){ width="80%" }
![Flux of the Sun in the model over the observed flux against wavelength](../assets/validation/mors_photosphere_sun_today_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The x-axis is the wavelength and the y-axis the flux of the model over the observed flux. The points are a sample of the wavelengths. The dashed line is 1, the observed level (context). A pass means that all points have the same height, 1.075.

??? info "Test details"
    - Reference: observed solar spectrum `sun` in `FWL_DATA`.
    - Tolerance: relative 1e-12 between the wavelengths; absolute 0.005 on 1.075; relative 1e-9 on the change from 92 to 299 nm; relative 0.02 on the change of the 3 other bands over that one.
    - Test id: `tests/test_photosphere.py::test_the_spectrum_today_is_the_observed_one_times_one_number`
    - Command: `pytest -m reference_pinned tests/test_photosphere.py --validation-plots`

## Related code

- `src/mors/photosphere.py`: `StarLight` and `StarState`.
- `src/mors/phoenix.py`: `PhoenixGrid`, `LoadPhoenixGrid`, `log_g` and `ln_planck_ratio`. The cases above run all of them; `tests/test_phoenix.py` also compares `ln_planck_ratio` with Planck's law, up to 1 mm and down to the wavelength where the law gives numbers too small for a computer.
- `src/mors/spectrum.py`: the band limits and the Planck function; see [spectrum.md](spectrum.md).
- `tests/test_photosphere_unit.py` and `tests/test_phoenix.py`: the same code with small made-up spectra and a made-up star, on every pull request.

[^cite-baraffe2015]: I. Baraffe, D. Homeier, F. Allard, G. Chabrier, *[New evolutionary models for pre-main sequence and main sequence low-mass stars down to the hydrogen-burning limit](https://doi.org/10.1051/0004-6361/201425481)*, Astronomy & Astrophysics, 577, A42, 2015. [SciX](https://scixplorer.org/abs/2015A%26A...577A..42B/abstract).

[^cite-spada2013]: F. Spada, P. Demarque, Y.-C. Kim, A. Sills, *[The radius discrepancy in low-mass stars: Single versus binaries](https://doi.org/10.1088/0004-637x/776/2/87)*, The Astrophysical Journal, 776, 87, 2013. [SciX](https://scixplorer.org/abs/2013ApJ...776...87S/abstract).

[^cite-husser2013]: T.-O. Husser, S. Wende-von Berg, S. Dreizler, D. Homeier, A. Reiners, T. Barman, P. H. Hauschildt, *[A new extensive library of PHOENIX stellar atmospheres and synthetic spectra](https://doi.org/10.1051/0004-6361/201219058)*, Astronomy & Astrophysics, 553, A6, 2013. [SciX](https://scixplorer.org/abs/2013A%26A...553A...6H/abstract).

[^cite-pecaut2013]: M. J. Pecaut, E. E. Mamajek, *[Intrinsic colors, temperatures, and bolometric corrections of pre-main-sequence stars](https://doi.org/10.1088/0067-0049/208/1/9)*, The Astrophysical Journal Supplement Series, 208, 9, 2013. [SciX](https://scixplorer.org/abs/2013ApJS..208....9P/abstract).

[^cite-casagrande2012]: L. Casagrande, I. Ramírez, J. Meléndez, M. Asplund, *[The infrared colors of the Sun](https://doi.org/10.1088/0004-637x/761/1/16)*, The Astrophysical Journal, 761, 16, 2012. [SciX](https://scixplorer.org/abs/2012ApJ...761...16C/abstract).

[^cite-kamai2014]: B. L. Kamai, F. J. Vrba, J. R. Stauffer, K. G. Stassun, *[New BVI$_C$ photometry of low-mass Pleiades stars: Exploring the effects of rotation on broadband colors](https://doi.org/10.1088/0004-6256/148/2/30)*, The Astronomical Journal, 148, 30, 2014. [SciX](https://scixplorer.org/abs/2014AJ....148...30K/abstract).

[^cite-melis2014]: C. Melis, M. J. Reid, A. J. Mioduszewski, J. R. Stauffer, G. C. Bower, *[A VLBI resolution of the Pleiades distance controversy](https://doi.org/10.1126/science.1256101)*, Science, 345, 1029-1032, 2014. [SciX](https://scixplorer.org/abs/2014Sci...345.1029M/abstract).

[^cite-ramirez2012]: I. Ramírez, R. Michel, R. Sefako, M. Tucci Maia, W. J. Schuster, F. van Wyk, J. Meléndez, L. Casagrande, B. V. Castilho, *[The UBV(RI)$_C$ colors of the Sun](https://doi.org/10.1088/0004-637x/752/1/5)*, The Astrophysical Journal, 752, 5, 2012. [SciX](https://scixplorer.org/abs/2012ApJ...752....5R/abstract).

[^cite-claire2012]: M. W. Claire, J. Sheets, M. Cohen, I. Ribas, V. S. Meadows, D. C. Catling, *[The evolution of solar flux from 0.1 nm to 160 μm: Quantitative estimates for planetary studies](https://doi.org/10.1088/0004-637X/757/1/95)*, The Astrophysical Journal, 757, 95, 2012. [SciX](https://scixplorer.org/abs/2012ApJ...757...95C/abstract).

[^cite-bahcall2001]: J. N. Bahcall, M. H. Pinsonneault, S. Basu, *[Solar models: Current epoch and time dependences, neutrinos, and helioseismological properties](https://doi.org/10.1086/321493)*, The Astrophysical Journal, 555, 990-1012, 2001. [SciX](https://scixplorer.org/abs/2001ApJ...555..990B/abstract).

[^cite-rieke1985]: G. H. Rieke, M. J. Lebofsky, *[The interstellar extinction law from 1 to 13 microns](https://doi.org/10.1086/162827)*, The Astrophysical Journal, 288, 618, 1985. [SciX](https://scixplorer.org/abs/1985ApJ...288..618R/abstract).
