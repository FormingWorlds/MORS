# Calculate the spectrum of a star

Get the light of a star at each wavelength, at any age of its evolution track. [The spectrum of a star at any age](../Explanations/spectral_synthesis.md) explains the method, and the [tutorial](../Tutorials/young_star.md) follows one star in steps.

## Prerequisites

Install MORS, then download the evolution tracks and the PHOENIX spectra of solar composition. The download of the spectra has 282 MB; the archive and the unpacked files together take about 1 GB on the disk:

```bash
pip install fwl-mors
mors download all
mors download phoenix
```

!!! info "Units"
    Ages are in **Myr**, wavelengths in **nm**, and fluxes in **erg s$^{-1}$ cm$^{-2}$ nm$^{-1}$ at 1 au**.

Run the Python blocks in one session, from the top. Later blocks use names from earlier ones.

---

## Option 1: a star without an observed spectrum

Give the track, the PHOENIX spectra and the age of the star today:

```python
import mors

star = mors.Star(Mstar=0.8, percentile=50.0)
grid = mors.LoadPhoenixGrid()
light = mors.StarLight(star, grid, age_now=4567.0)

wavelength, flux = light.spectrum(10.0)
```

The spectrum starts at 300 nm, where the PHOENIX files start, and ends at 1 mm.

## Option 2: a star with an observed spectrum

Give the wavelength and the flux of today as 2 arrays, with light up to 1,000 nm at least. The result has these wavelengths in increasing order, each once, up to the last one with light. If that one lies before 1 mm, a black body continues the spectrum to 1 mm. The light below 300 nm is that of your file, changed with the age. This example fetches the observed spectrum of the Sun. The command needs the environment variable [`FWL_DATA`](installation.md#changing-the-data-directory):

```bash
fwl-io cache fetch --key star.spectra.solar
```

```python
import numpy as np

path = next(mors.data.GetFWLData().glob('star/spectra/solar/*/sun.txt'))
wavelength_now, flux_now = np.loadtxt(path, usecols=(0, 1), unpack=True)

sun = mors.Star(Mstar=1.0, percentile=50.0)
light = mors.StarLight(sun, grid, 4567.0, wavelength_now, flux_now)
wavelength, flux = light.spectrum(100.0)
```

MORS scales the total to the light of the track. It logs a warning when the total before the scaling differs by more than 10 % from that of the track, which is common for a real star. A very large difference means that the mass, the age or the unit of the flux is wrong.

## Choose the composition

`LoadPhoenixGrid` takes \[Fe/H\] from -4 to 1 and \[α/M\] from -0.2 to 1.2, uses the nearest grid point of the library, and downloads it when it is missing:

```python
teffs = star.Tracks['Teff']  # at all ages of the track
grid = mors.LoadPhoenixGrid(FeH=-0.5, alpha=0.0, teffs=teffs)
print(grid.FeH, grid.alpha)
```

The library has \[α/M\] other than 0 only for \[Fe/H\] from -3 to 0 and for temperatures from 3,500 to 8,000 K (from 4,000 K for \[Fe/H\] = -3). Name the temperatures of your star in `teffs`; when one of them is outside, MORS logs a warning and uses \[α/M\] = 0. To download a composition beforehand:

```bash
mors download phoenix --feh -0.5 --alpha 0.0
```

## Use a Baraffe track

A Baraffe track goes down to 0.01 solar masses. It has no X-ray or extreme-ultraviolet light, so all light below 300 nm follows the total light:

```python
track = mors.BaraffeTrack(0.08)
light = mors.StarLight(track, mors.LoadPhoenixGrid(), 1000.0)
```

The PHOENIX files start at 2,300 K. A cooler star gets the spectrum of 2,300 K times the ratio of 2 black bodies, which is a rough estimate.

## Scale to another distance

The flux falls with the square of the distance. For a planet at 0.05 au:

```python
flux_planet = flux / 0.05**2
```

## Update the spectrum only when the star changed

`outdated` compares 2 ages. It is true when the effective temperature changed by more than 50 K or $\log_{10} g$ by more than 0.1:

```python
if light.outdated(age_last=10.0, age=12.0):
    wavelength, flux = light.spectrum(12.0)
```

The rule covers the visible surface only. The X-ray and extreme-ultraviolet light can fall by a factor of 10 and more before `outdated` is true ([why](../Explanations/spectral_synthesis.md#when-a-star-needs-a-new-spectrum)). For escape or chemistry, also set a longest time between 2 spectra, or take the light of a band from the track, for example `star.Value(12.0, 'Lx')` in erg s$^{-1}$.

## Errors

| Message | Cause |
|---|---|
| `PHOENIX spectra not found` | `LoadPhoenixGrid(download=False)` and the composition is not on the disk; run `mors download phoenix` with its values |
| `... is missing in ...` | a file of the composition is missing; run the command in the message, which fetches the composition again |
| `The stellar spectrum of today has a wavelength or flux out of range` | the spectrum has no light, a wavelength that is 0, negative or not finite, or a flux of plus infinity. A flux that is missing or not above 0 is no error: it gets the value 1e-20 |
| `The stellar spectrum of today ends at ... nm` | the last wavelength with light is below 1,000 nm, too early to set the level of the infrared light |
| `The total of the stellar spectrum is ... times that of the track` | an error for a PHOENIX spectrum of solar composition at 2,300 K or more: the track and the library do not belong together, for example after a change of the track. For any other spectrum it is only a warning |
| `The track has a light of ... at ... Myr` | a value of the Spada track is missing, infinite or not above 0, for example after a change of the track files |
| `The age of a star must be above 0 Myr` | an age of 0 or below, or one that is missing or infinite |
| `input age ... is not within limits of ...` | the age is outside the Spada track; a Baraffe track uses its first or last age with a warning |
