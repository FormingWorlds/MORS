# Tutorial: the light of a young star

In this tutorial you follow a star of 1 solar mass from 3 Myr to the age of the Sun.
You print its temperature and radius, add up its light in 3 parts of the spectrum, and draw the spectra.
Then you repeat one step with the observed spectrum of the Sun.

The star is 1,300 K cooler at 3 Myr than at 100 Myr, so its light is redder.
[The spectrum of a star at any age](../Explanations/spectral_synthesis.md) explains how MORS makes the spectrum.

## Prerequisites

Install MORS and download the evolution tracks and the PHOENIX spectra of solar composition (282 MB) once:

```bash
pip install fwl-mors
mors download spada
mors download phoenix
```

Run the Python blocks in one Python session, in the order of the steps. The full tutorial takes less than 1 minute after the download.

---

## Step 1: Make the star

`StarLight` needs 3 things: the evolution track, the PHOENIX spectra, and the age at which the star has its spectrum of today, in Myr.

```python
import numpy as np
import mors

star = mors.Star(Mstar=1.0, percentile=50.0)
grid = mors.LoadPhoenixGrid(FeH=0.0, alpha=0.0)
light = mors.StarLight(star, grid, age_now=4567.0)
```

`state` gives the star at any age:

```python
for age in (3, 10, 20, 30, 100, 1000, 4567):
    now = light.state(age)
    print(f'{age:5d} Myr: {now.teff:.0f} K, {now.radius:.3f} Rsun, log g {now.logg:.2f}')
```

```text
    3 Myr: 4411 K, 1.584 Rsun, log g 4.04
   10 Myr: 4433 K, 1.169 Rsun, log g 4.30
   20 Myr: 5068 K, 1.042 Rsun, log g 4.40
   30 Myr: 5802 K, 1.000 Rsun, log g 4.44
  100 Myr: 5722 K, 0.886 Rsun, log g 4.54
 1000 Myr: 5752 K, 0.909 Rsun, log g 4.52
 4567 Myr: 5844 K, 1.015 Rsun, log g 4.43
```

The star first shrinks at nearly the same temperature, and then warms by 1,370 K between 10 and 30 Myr.

---

## Step 2: Add up the light

`spectrum` returns the wavelength in nm and the flux at 1 au in erg s$^{-1}$ cm$^{-2}$ nm$^{-1}$.
This function adds up the light between given wavelengths, in W m$^{-2}$:

```python
def parts(age, edges=(0, 700, 2500, 1e7)):
    """Light between the edges [nm] at 1 au, in W m-2."""
    wl, fl = light.spectrum(age)
    total = np.append(0, np.cumsum(0.5 * (fl[1:] + fl[:-1]) * np.diff(wl)))
    return np.diff(np.interp(edges, wl, total)) * 1e-3

for age in (3, 10, 100, 4567):
    part = parts(age)
    share = 100 * part / part.sum()
    print(f'{age:5d} Myr: {part.sum():6.1f} W m-2; '
          f'below 0.7 um {share[0]:.1f} %, above 2.5 um {share[2]:.1f} %')
```

```text
    3 Myr: 1161.2 W m-2; below 0.7 um 24.6 %, above 2.5 um 7.7 %
   10 Myr:  645.9 W m-2; below 0.7 um 24.8 %, above 2.5 um 7.6 %
  100 Myr: 1029.9 W m-2; below 0.7 um 45.7 %, above 2.5 um 3.8 %
 4567 Myr: 1468.7 W m-2; below 0.7 um 47.3 %, above 2.5 um 3.6 %
```

At 3 Myr a planet gets more light than at 100 Myr, but only half the share of blue and visible light.
A gas scatters this part best, so the same atmosphere reflects less of the light of the young star.

The total is the luminosity of the track, spread over a sphere with a radius of 1 au. Check it for 10 Myr:

```python
L = star.Value(10.0, 'Lbol')  # erg s-1
print(f'{L / (4 * np.pi * 1.495979e13**2) * 1e-3:.1f} W m-2')
```

```text
645.9 W m-2
```

---

## Step 3: Draw the spectra

```python
import matplotlib.pyplot as plt

for age in (3, 10, 100, 4567):
    wl, fl = light.spectrum(age)
    plt.loglog(wl, wl * fl * 1e-3, lw=0.5, label=f'{age} Myr')
plt.xlim(300, 1e4)
plt.ylim(1, 2e3)
plt.xlabel('Wavelength [nm]')
plt.ylabel('Wavelength times flux [W m$^{-2}$]')
plt.legend()
plt.savefig('young_star.png')
```

The figure below shows the same 4 spectra as means over narrow bands, and the 2 shares of step 2 for more ages:

![Spectra of a star of 1 solar mass at 4 ages, and 2 parts of its light against age](../assets/star/young_star_light.avif#only-light){ width="100%" }
![Spectra of a star of 1 solar mass at 4 ages, and 2 parts of its light against age](../assets/star/young_star_light_dark.avif#only-dark){ width="100%" }

*(a) The light of the star at 1 au at 4 ages. (b) The share of the light below 700 nm (circles) and above 2.5 μm (squares) against the age of the star.*

---

## Step 4: Start from the observed Sun

A PHOENIX star has no light below 300 nm. With an observed spectrum of today, the result has that light too.
Download the solar spectra, a set that MORS itself does not need. The command needs the environment variable [`FWL_DATA`](../How-to/installation.md#changing-the-data-directory):

```bash
fwl-io cache fetch --key star.spectra.solar
```

Then give the spectrum as 2 arrays:

```python
path = next(mors.data.GetFWLData().glob('star/spectra/solar/*/sun.txt'))
wl_now, fl_now = np.loadtxt(path, usecols=(0, 1), unpack=True)
sun = mors.StarLight(star, grid, 4567.0, wl_now, fl_now)

wl, today = sun.spectrum(4567.0)
wl, young = sun.spectrum(10.0)
for low, high in ((1, 92), (92, 300), (300, 2500)):
    use = (wl >= low) & (wl < high)
    ratio = np.trapezoid(young[use], wl[use]) / np.trapezoid(today[use], wl[use])
    print(f'{low} to {high} nm: {ratio:.3g} times the light of today')
```

```text
1 to 92 nm: 23.4 times the light of today
92 to 300 nm: 0.424 times the light of today
300 to 2500 nm: 0.423 times the light of today
```

The young star rotates faster, so its X-ray and extreme-ultraviolet light is much stronger than today, while its total light is weaker.
The value from 92 to 300 nm only follows the total light; [the explanation page](../Explanations/spectral_synthesis.md#the-light-from-92-to-300-nm-of-a-young-star) says why you must not trust it for a young star.

---

## Step 5: Find the ages that need a new spectrum

A model that steps through time can keep a spectrum as long as the star changes little. `outdated` tells when it changed too much:

```python
ages = [3.0]
for age in np.geomspace(3, 1000, 500):
    if light.outdated(ages[-1], age):
        ages.append(age)
print(f'{len(ages)} spectra, the last at {ages[-1]:.0f} Myr')
```

```text
29 spectra, the last at 41 Myr
```

After 41 Myr the star changes by less than 50 K and less than 0.1 in $\log_{10} g$ until 1 Gyr. Its X-ray light still falls by a factor of 6 in this time, because the rotation slows down. `outdated` does not look at that light, so take new spectra more often when you need it.

## What to try next

- Change the mass to 0.3. The star keeps nearly its temperature while it shrinks, so its colour changes little and its light falls by a factor of 9 between 3 and 100 Myr.
- Use a metal-poor star with `mors.LoadPhoenixGrid(FeH=-1.0)`. [Calculate the spectrum of a star](../How-to/stellar_spectrum.md) lists the other choices.

**Where this is checked.** [Light of a star at any age](../Validation/photosphere.md) compares these spectra with tracks and with observed stars.

## Measure a short exposure

Calculate the X-ray energy between 2 samples of the stellar track.
The first half of the interval and the second half must add to the total.

```python
import mors
import numpy as np

star = mors.Star(Mstar=1.0, Omega=1.0, AgesOut=10.0)
t0, t1 = star.AgeTrack[:2]  # Myr
mid = (t0 + t1) / 2
energy = star.IntegrateEmission
total = energy(t0, t1, Band='Xray')
parts = energy(t0, mid, Band='Xray') + energy(mid, t1, Band='Xray')
np.testing.assert_allclose(parts, total, rtol=1e-12)
print(total)  # erg
```

[Energy between samples](../Explanations/activity.md#energy-between-samples) explains the interpolation.
