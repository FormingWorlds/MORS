# The spectrum of a star at any age

This page answers one question: **which light does a star give at each wavelength, and how does that light change with its age?**

The short answer: MORS starts from the spectrum of the star today. At each wavelength it multiplies this flux by a factor for the change of the star between today and the wanted age. It then scales the total to the luminosity of the evolution track. The factor comes from the track and from the PHOENIX library of model spectra. So a young star has the brightness and also the colour of its own temperature. The class for this is `mors.StarLight`.

**Why it matters.** The Sun at 10 Myr had a surface temperature of about 4,430 K, against 5,840 K today on the same track. Its light was redder. Gas molecules scatter blue light much more than red light, and H$_2$O, CO$_2$ and CH$_4$ absorb mostly in the infrared. The colour of the star therefore decides which share of its light a planet absorbs.

## Terms used on this page

- **Spectrum** $F(\lambda, t)$: the flux of the star per wavelength $\lambda$ at a distance of 1 au (astronomical unit), at the star age $t$, in erg s$^{-1}$ cm$^{-2}$ nm$^{-1}$.
- **Today**: the age `age_now` at which the star has its known spectrum $F_0(\lambda)$. The index 0 marks each value of today.
- **Evolution track**: the effective temperature $T$ (in K), the radius $R$, the surface gravity $g$ and the total luminosity $L$ of the star against its age. $\log_{10} g$ takes $g$ in cm s$^{-2}$. MORS has 2 sets of tracks. The Spada tracks of Spada et al. (2013)[^cite-spada2013] have X-ray and extreme-ultraviolet light. The Baraffe tracks of Baraffe et al. (2015)[^cite-baraffe2015] do not.
- **PHOENIX**: a library of model spectra $S(\lambda; T, g)$ at the surface of a star, from Husser et al. (2013)[^cite-husser2013].
- **Composition**: \[Fe/H\] is the abundance of iron relative to hydrogen, and \[α/M\] that of the alpha elements (such as oxygen, magnesium and silicon) relative to iron. Both are base-10 logarithms of the ratio to the Sun. Husser et al. (2013) write the second one as \[α/Fe\].
- **Bands**: X-ray (below 12.5 nm), EUV1 (12.5 to 32 nm) and EUV2 (32 to 92 nm). EUV means extreme ultraviolet. The luminosities of the Spada track have slightly different limits: X-ray 0.517 to 12.4 nm, EUV1 10 to 36 nm and EUV2 36 to 92 nm.

## How the spectrum is made

The flux at each age is the flux today times a factor per wavelength, $q$, and times one number for all wavelengths, $k$:

$$F(\lambda, t) = k(t)\, q(\lambda, t)\, F_0(\lambda)$$

The factor $q$ has 4 parts in wavelength. Each part uses the best source for its wavelengths:

| Wavelength | Factor $q$ | Reason |
|---|---|---|
| below 92 nm, Spada track | ratio of the light of the track in the X-ray, EUV1 or EUV2 band | this light comes from the hot outer layers, which weaken as the rotation of the star slows |
| below 92 nm, Baraffe track | $L / L_0$ | these tracks have no X-ray or extreme-ultraviolet light |
| 92 to 300 nm | $L / L_0$ | the library starts at 300 nm, and MORS has no better source for this range ([limits](#the-light-from-92-to-300-nm-of-a-young-star)) |
| 300 nm to 2.5 μm | $(R / R_0)^2\, S(\lambda; T, g) / S(\lambda; T_0, g_0)$ | the light of the visible surface; the library covers it |
| above 2.5 μm | the ratio of 2 black bodies of $T$ and $T_0$, at the median level of the factor from 2.36 to 2.5 μm | the library ends at 2.5 μm |

The number $k$ makes the sum over all wavelengths equal to the light of the track, $L / (4 \pi a^2)$ with $a$ = 1 au. For a PHOENIX star of solar composition with 2,300 K or more, $k$ is close to 1, between 0.92 and 1.09 on both sets of tracks. A difference above 10 % is an error there: the track and the library do not belong together. For an observed star, $k$ also holds the difference in brightness between the star and its track, and a large one gives only a warning.

At $t$ = today, $q$ is 1 at every wavelength. An observed star then keeps its colours, but its total is that of the track. For the Sun, each flux is 1.075 times the observed one ([test](../Validation/photosphere.md#an-observed-star-keeps-its-observed-colours-today)).

Claire et al. (2012)[^cite-claire2012] use the same idea for the visible surface of the Sun: the present solar spectrum times the ratio of 2 model spectra, there from ATLAS9.

### The spectrum of today above its last point

The spectrum of today can end before 1 mm. A black body of the temperature $T_0$ then continues it from its last point with light to 1 mm. It has the median level of the points with light in the last 6 % in wavelength. This black body is part of $F_0$, apart from the one in the factor $q$.

An observed spectrum must have light up to 1,000 nm at least, otherwise MORS stops with an error. The end of a spectrum in the visible does not give the level of the infrared light: the spectrum of Proxima Centauri cut at 700 nm would get 7 times too much visible and X-ray light. Cut at 1,000 nm, it gets 10 % too much.

## Between and beyond the library files

The files have steps of 100 K in $T$ (200 K above 7,000 K) and 0.5 in $\log_{10} g$. MORS averages each file in 422 bins from 300 nm to 2.5 μm. It interpolates the logarithm of the flux in $T$ and in $\log_{10} g$. Outside the library it does this, without a warning:

- $T$ outside 2,300 to 12,000 K: the edge of the library times the ratio of 2 black bodies.
- $\log_{10} g$ outside 3.0 to 6.0: the edge of the library.

A star has one composition at all ages, the grid point of \[Fe/H\] and \[α/M\] nearest to the values you give. The library has files with \[α/M\] other than 0 for a part of its temperatures and metallicities only. When it has none for the metallicity or for one of the temperatures you name, MORS logs a warning and uses \[α/M\] = 0.

## Example: the Sun at 10 Myr

On the track of a star of 1 solar mass:

- $R / R_0$ = 1.152, so the surface is 1.33 times larger than today;
- $T / T_0$ = 0.759, so each surface element gives $0.759^4$ = 0.331 times the light;
- the total light is 1.33 × 0.331 = 0.44 times that of today.

The factor is far from 0.44 at most wavelengths. It is 0.19 at 500 nm, 0.53 at 1 μm and 0.91 at 2 μm. The light below 700 nm falls from 47 % to 25 % of all light, and the light above 2.5 μm rises from 3.6 % to 7.6 %.

![Light of a star of 1 solar mass at 10 Myr against the colour of today](../assets/star/star_light_factor.avif#only-light){ width="100%" }
![Light of a star of 1 solar mass at 10 Myr against the colour of today](../assets/star/star_light_factor_dark.avif#only-dark){ width="100%" }

*(a) The light of the star at 10 Myr (solid) and the spectrum of today scaled to the same total (dashed). (b) The flux at 10 Myr over the flux today. One factor for all wavelengths would be the dashed line; the dotted line marks 2.5 μm.*

## Stars of different mass and age

A star of 0.1 to 0.3 solar masses keeps nearly the same temperature while it shrinks, so mostly its brightness changes. A star of 0.8 to 1.2 solar masses is 1,000 to 1,350 K cooler at 10 Myr than at 100 Myr, so its colour changes strongly. The spectral types in the figures belong to the temperature of the track, after Tables 4 and 6 of Pecaut & Mamajek (2013)[^cite-pecaut2013].

![Spectra of stars of 0.1, 0.3 and 0.6 solar masses at 6 ages](../assets/star/star_light_cool.avif#only-light){ width="90%" }
![Spectra of stars of 0.1, 0.3 and 0.6 solar masses at 6 ages](../assets/star/star_light_cool_dark.avif#only-dark){ width="90%" }

![Spectra of stars of 0.8, 1.0 and 1.2 solar masses at 6 ages](../assets/star/star_light_warm.avif#only-light){ width="90%" }
![Spectra of stars of 0.8, 1.0 and 1.2 solar masses at 6 ages](../assets/star/star_light_warm_dark.avif#only-dark){ width="90%" }

*Wavelength times flux at 1 au for 6 ages, from faint (3 Myr) to full colour (4.6 Gyr). The shaded and open bands mark the parts of the table above; L marks the part that follows the total light. A star whose spectrum today is a PHOENIX spectrum has no light below 300 nm.*

A star with an observed spectrum also has the light below 300 nm:

![Spectra of the Sun, Proxima Centauri and HIP 67522 at 6 ages](../assets/star/star_light_observed.avif#only-light){ width="90%" }
![Spectra of the Sun, Proxima Centauri and HIP 67522 at 6 ages](../assets/star/star_light_observed_dark.avif#only-dark){ width="90%" }

*The same for the Sun, for Proxima Centauri (MUSCLES survey) and for the young star HIP 67522. The steps above 10 μm in panel (a) come from the few points of the observed solar file at those wavelengths.*

## When a star needs a new spectrum

A model that steps through the life of a star does not need a new spectrum at each step. `StarLight.outdated` compares 2 ages and is true when 1 of these holds:

- the effective temperature changed by more than 50 K;
- $\log_{10} g$ changed by more than 0.1.

By this rule, a star of 1 solar mass needs 29 spectra between 3 Myr and 1 Gyr when each time step makes it 1.2 % older, and 34 with very small time steps. In both cases, all spectra come before 100 Myr. The [tutorial](../Tutorials/young_star.md) counts the 29.

This rule covers the light of the visible surface only. The X-ray and extreme-ultraviolet light follows the rotation, which goes on to slow down. From 40 Myr to 1 Gyr, a star of 1 solar mass needs no new spectrum by this rule, but its X-ray light falls by a factor of 5.7. For a star of 0.6 solar masses, this factor is 53 from 200 Myr to 4.6 Gyr. The total light can also change by up to 31 % while the rule asks for no new spectrum. A model that needs this light must also set a longest time between 2 spectra, or take the light of each band from the track with `Star.Value`.

## Accuracy and limits

- **The method itself.** For a PHOENIX star at 10 Myr, the result can be compared with the PHOENIX spectrum of the young star, from 300 nm to 2.5 μm. In 6 wide bands, each band has the same share of the light in this range within 0.02 percentage points. In 60 narrow bands, the share of each band agrees within 2 % of its value, and within 3.5 % in the band next to 300 nm. The flux itself agrees within 3 %. A [test](../Validation/photosphere.md#the-star-of-10-myr-has-the-library-spectrum-of-that-age) checks these limits.
- **The light above 2.5 μm.** The energy of the star gives an estimate of this light. A star emits $\sigma T^4$ per area in total, where $\sigma$ is the Stefan-Boltzmann constant. These stars have very little light below 300 nm, and the library gives the light from 300 nm to 2.5 μm. So the rest of $\sigma T^4$ estimates the light above 2.5 μm. At 10 Myr the share of the light above 2.5 μm agrees with this estimate within 0.8 percentage points for stars of 0.1 to 1.0 solar masses. The age of the known spectrum matters little: for 1 solar mass, a known spectrum of 10 Myr instead of 4.567 Gyr changes the light above 2.5 μm by up to 1.2 % of its value.
- **The track.** The colour is right for the temperature of the track, but the track can be wrong. Real cool stars are larger and cooler than their tracks: Spada et al. (2013)[^cite-spada2013] discuss this radius discrepancy.
- **No light below 300 nm for a PHOENIX star.** The files start at 300 nm. The X-ray and extreme-ultraviolet light of the track is in `Star.Value`, not in this spectrum.

### The light from 92 to 300 nm of a young star

An observed star gets the factor $L / L_0$ from 92 to 300 nm, which is wrong in both directions:

- Near 300 nm it is most likely too high. With the observed solar spectrum, MORS gives the Sun at 10 Myr 7.0 W m$^{-2}$ at 1 au from 200 to 300 nm. Its visible surface of 4,430 K alone would give about 0.2 to 0.3 W m$^{-2}$.
- In the far ultraviolet it is too low, because this light comes from the hot outer layers, which are more active in a young star. At 0.1 Gyr the Lyman-α line (121.6 nm) of the Sun is about 16 times as strong as today, but the factor here is 0.70. The 16 follows from Claire et al. (2012), equation 2 and Figure 2. Their fit is less certain before 0.6 Gyr.

The range has only 1.1 % of the light of the Sun at 10 Myr. Do not trust it for photochemistry when the star is much younger than its known spectrum.

### Steps at 300 nm and at 2.5 μm

The parts of the factor come from different sources, so the flux can have a step where 2 parts meet.

- **The step at 300 nm.** The factor changes from $L / L_0$ to the ratio of the library there. For Proxima Centauri at 10 Myr the step is 12 %. For the Sun at 10 Myr the factor falls from 0.42 to about 0.01, because the photosphere at 4,430 K gives very little light below 400 nm. Real young stars have extra ultraviolet light from their active outer layers, so the true value most likely lies between the two.
- **The join at 2.5 μm.** Above 2.5 μm the factor from the black bodies has the median level of the factor from 2.36 to 2.5 μm. In cool stars, a water band lowers the flux at the end of the files, which gives a step. For 0.1 solar masses it is 19 % at 10 Myr, as in the figure below. For 0.3 solar masses it is 32 % at 3 Myr and 26 % at 10 Myr. The PHOENIX spectrum of today has a step of 14 to 19 % for 0.1 to 0.6 solar masses. A black body from the last point on would have no step, but too little light. For 0.8 solar masses at 10 Myr it would put 8.7 % of the light above 2.5 μm. The energy balance gives 9.9 %, and the median level 10.2 %.

![Steps at 300 nm and at 2.5 μm at an age of 10 Myr](../assets/star/star_light_joins.avif#only-light){ width="100%" }
![Steps at 300 nm and at 2.5 μm at an age of 10 Myr](../assets/star/star_light_joins_dark.avif#only-dark){ width="100%" }

*(a, c) Flux at 10 Myr over the flux today near 300 nm (dashed line). (b, d) Flux at 10 Myr near 2.5 μm (dashed line) and the black body (dotted). Each title gives the size of the step.*

## Band fluxes without a spectrum

`mors.synthesis.GetProperties` gives the light of a Spada star in 6 bands without a spectrum, and `mors.synthesis.FitModernProperties` uses it to estimate how fast a star rotates. Both have known faults, so do not use their results without a check. The [reference page of `mors.synthesis`](../Reference/api/synthesis.md) lists them.

## Where to go next

- [Calculate the spectrum of a star](../How-to/stellar_spectrum.md): choose the spectrum of today, the composition and the track.
- [Tutorial: the light of a young star](../Tutorials/young_star.md): follow a star from 3 Myr on.
- The functions in [`mors.photosphere`](../Reference/api/photosphere.md), [`mors.phoenix`](../Reference/api/phoenix.md) and [`mors.spectrum`](../Reference/api/spectrum.md).

**Where this is checked.** [Light of a star at any age](../Validation/photosphere.md) compares the total light, the colours and the change of the spectrum with tracks and observations.

[^cite-husser2013]: T.-O. Husser, S. Wende-von Berg, S. Dreizler, D. Homeier, A. Reiners, T. Barman, P. H. Hauschildt, *[A new extensive library of PHOENIX stellar atmospheres and synthetic spectra](https://doi.org/10.1051/0004-6361/201219058)*, Astronomy & Astrophysics, 553, A6, 2013. [SciX](https://scixplorer.org/abs/2013A%26A...553A...6H/abstract).

[^cite-claire2012]: M. W. Claire, J. Sheets, M. Cohen, I. Ribas, V. S. Meadows, D. C. Catling, *[The evolution of solar flux from 0.1 nm to 160 μm: Quantitative estimates for planetary studies](https://doi.org/10.1088/0004-637X/757/1/95)*, The Astrophysical Journal, 757, 95, 2012. [SciX](https://scixplorer.org/abs/2012ApJ...757...95C/abstract).

[^cite-pecaut2013]: M. J. Pecaut, E. E. Mamajek, *[Intrinsic colors, temperatures, and bolometric corrections of pre-main-sequence stars](https://doi.org/10.1088/0067-0049/208/1/9)*, The Astrophysical Journal Supplement Series, 208, 9, 2013. [SciX](https://scixplorer.org/abs/2013ApJS..208....9P/abstract).

[^cite-spada2013]: F. Spada, P. Demarque, Y.-C. Kim, A. Sills, *[The Radius Discrepancy in Low-mass Stars: Single versus Binaries](https://doi.org/10.1088/0004-637X/776/2/87)*, The Astrophysical Journal, 776, 87, 2013. [SciX](https://scixplorer.org/abs/2013ApJ...776...87S/abstract).

[^cite-baraffe2015]: I. Baraffe, D. Homeier, F. Allard, G. Chabrier, *[New evolutionary models for pre-main sequence and main sequence low-mass stars down to the hydrogen-burning limit](https://doi.org/10.1051/0004-6361/201425481)*, Astronomy & Astrophysics, 577, A42, 2015. [SciX](https://scixplorer.org/abs/2015A%26A...577A..42B/abstract).
