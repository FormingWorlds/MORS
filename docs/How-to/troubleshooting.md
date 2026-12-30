# Troubleshooting

This page collects the most common errors and how to fix them.  If you encounter errors that you cannot solve via the standard step-by-step guide or the advice below, [contact the developers](../Community/contact.md).

## Error index

| Error | Section |
|---|---|
| `FileNotFoundError` on `.track1` / `.track2` file | [Data and installation issues](#data-and-installation-issues) |
| Download fails or is incomplete | [Data and installation issues](#data-and-installation-issues) |
| `LTE_T... is missing in ...` | [Data and installation issues](#data-and-installation-issues) |
| `PHOENIX spectra not found` | [Errors of the spectrum](stellar_spectrum.md#errors) |
| `The stellar spectrum of today ...` | [Errors of the spectrum](stellar_spectrum.md#errors) |
| `The total of the stellar spectrum is ... times that of the track` | [Errors of the spectrum](stellar_spectrum.md#errors) |
| `ValueError: Unrecognised folder name` | [Data and installation issues](#data-and-installation-issues) |
| `stellar mass cannot be less than lower limit of 0.1 Msun` | [Stellar mass and age errors](#stellar-mass-and-age-errors) |
| `stellar mass cannot be greater than upper limit of 1.25 Msun` | [Stellar mass and age errors](#stellar-mass-and-age-errors) |
| `input age X is not within limits of Y to Z` | [Stellar mass and age errors](#stellar-mass-and-age-errors) |
| `input value X is not within limits of Y to Z` | [Stellar mass and age errors](#stellar-mass-and-age-errors) |
| `input stellar mass X is not within limits of Y to Z` | [Stellar mass and age errors](#stellar-mass-and-age-errors) |
| `must set either Omega or both OmegaEnv and OmegaCore as argument of Star` | [Rotation input errors](#rotation-input-errors) |
| `cannot set OmegaEnv and OmegaCore when Omega is set as argument of Star` | [Rotation input errors](#rotation-input-errors) |
| `cannot set both Omega and Prot as arguments of Star` | [Rotation input errors](#rotation-input-errors) |
| `cannot set both Age and OmegaCore as arguments of Star` | [Rotation input errors](#rotation-input-errors) |
| `cannot set both percentile and Omega` (or `OmegaEnv`, `OmegaCore`, `Prot`) | [Rotation input errors](#rotation-input-errors) |
| `if Age is set then must set either Omega or OmegaEnv as argument of Star` | [Rotation input errors](#rotation-input-errors) |
| `input rotation rate too low for given mass and age` | [Rotation fitting errors](#rotation-fitting-errors) |
| `input rotation rate too high for given mass and age` | [Rotation fitting errors](#rotation-fitting-errors) |
| `Age = ... Myr must be at least ... Myr to fit the rotation` | [Rotation fitting errors](#rotation-fitting-errors) |
| `Age = ..., AgeMin = ... and Omega = ... must be finite, and AgeMin positive` | [Rotation fitting errors](#rotation-fitting-errors) |
| `Omega0FitMin and Omega0FitMax must be positive, finite and in this order` | [Rotation fitting errors](#rotation-fitting-errors) |
| `input rotation rate in valid range for mass and age but solver was unable to fit track` | [Rotation fitting errors](#rotation-fitting-errors) |
| `need RoSatXray positive, RxSatXray between 0 and 1, and beta1Xray and beta2Xray finite` | [Parameter errors](#parameter-errors) |
| `fracBreakThreshold must be positive and finite` | [Parameter errors](#parameter-errors) |
| `C1Xray and C2Xray follow from RoSatXray, RxSatXray, beta1Xray and beta2Xray` | [Parameter errors](#parameter-errors) |
| `ending simulation due to bad data found` | [Numerical integration errors](#numerical-integration-errors) |
| `too many timesteps taken` | [Numerical integration errors](#numerical-integration-errors) |
| `invalid quantity` in `ActivityLifetime` | [Method and query errors](#method-and-query-errors) |
| `invalid Band` in `IntegrateEmission` | [Method and query errors](#method-and-query-errors) |
| `invalid aOrb` in `IntegrateEmission` | [Method and query errors](#method-and-query-errors) |
| `AgeMin not in range of evolutionary track` | [Method and query errors](#method-and-query-errors) |
| `Mstar and Omega have different lengths` | [Cluster-specific errors](#cluster-specific-errors) |
| Saved object has no callable quantity methods after loading | [Loading saved objects](#loading-saved-objects) |


If your issue is not listed here, please open an issue on [GitHub](https://github.com/FormingWorlds/MORS/issues) and include the full traceback and the inputs you used. You can also try to get more diagnostic information, as described [here](#getting-more-diagnostic-information).


---



## Data and installation issues

### `FileNotFoundError` on first run

**Symptom:** Python raises a `FileNotFoundError` when creating a `Star` or `Cluster` object, pointing to a `.track1` or `.track2` file inside the `star/tracks` directory of `FWL_DATA`.

**Cause:** The stellar evolution data has not been downloaded yet, or was downloaded to a different location than where MORS is looking.

**Fix:** Download the data:

```sh
mors download all
```

Then check where MORS expects the data to be:

```sh
mors env
```

If you have already downloaded the data to a custom location, point MORS to it with the `FWL_DATA` environment variable:

```sh
export FWL_DATA=/path/to/your/data
```

Or pass the path directly when creating an object:

```python
star = mors.Star(Mstar=1.0, Omega=1.0, starEvoDir="/path/to/tracks")
```

---

### Download fails or is incomplete

**Symptom:** `mors download` exits with an error, or the data directory exists but is empty or missing files.

**Cause:** Both track sets are fetched, hash-verified, through fwl-io from their Zenodo records, with their DataverseNL mirrors tried for any file Zenodo does not serve. When neither source serves a file, fwl-io raises a `DownloadError` that lists the failure from each source. A Baraffe file that fails its checksum is re-fetched on the next run; the Spada grid is checked only for the presence of its files, so a damaged Spada file stays until you remove the directory (below).

**Fix:** If the `DownloadError` shows a timeout, a connection error or an HTTP 429 or 5xx, wait a few minutes and retry. If both sources report a 404 or a checksum mismatch, retrying does not help: the record or the registry is wrong, so report it as an issue. To retry:

```sh
mors download spada
mors download baraffe
```

You can also download each track set independently. To force a clean re-fetch of a set, remove its directory and download again. When `FWL_DATA` is not set, the first command stops and the download does not start; `mors env` then prints the directory that MORS uses:

```sh
rm -rf "${FWL_DATA:?}/star/tracks/spada_2013" &&
mors download spada
```

```sh
rm -rf "${FWL_DATA:?}/star/tracks/baraffe_2015" &&
mors download baraffe
```

!!! note "Incomplete directory"
    fwl-io downloads the Spada archive (`fs255_grid.tar.gz`), verifies its checksum, unpacks it and removes the archive. The unpacked tree is moved into place in one step, so an interrupted download does not leave a partial grid.

!!! note "Compiled grid cache"
    The first `StarEvo` load of a track set compiles it into a pickle cached under `platformdirs.user_cache_dir("mors")` (for example `~/Library/Caches/mors` on macOS, `~/.cache/mors` on Linux), not inside the track directory. The cache key covers the track files' names, sizes and modification times, so re-fetching a track set after `rm -rf` produces a new key and a fresh compile; the old entry is simply unused rather than deleted. To reclaim the space, remove the `mors` folder under the cache directory above.

---

### PHOENIX spectra are missing or damaged

**Symptom:** `FileNotFoundError: LTE_T... is missing in ...`, or a PHOENIX file cannot be read.

**Cause:** The folder of the composition holds only a part of the files. MORS looks for the folder and does not check each file in it.

**Fix:** Run the command that the error message prints. `--force` replaces the folder. For solar composition it is:

```sh
mors download phoenix --feh 0.0 --alpha 0.0 --force
```

With \[α/M\] other than 0 the library has no files below 3,500 K (4,000 K for \[Fe/H\] = -3) or above 8,000 K. When the missing file is outside this range, a new download does not help: name the temperatures of the star in `teffs` of `LoadPhoenixGrid`, which then uses \[α/M\] = 0.

---

### `ValueError: Unrecognised folder name`

**Symptom:**
```
ValueError: Unrecognised folder name: <name>
```

**Cause:** `DownloadEvolutionTracks` was called with an invalid folder name. Only `"Spada"` and `"Baraffe"` are accepted (case-sensitive). Passing an empty string downloads both.

**Fix:**
```python
from mors.data import DownloadEvolutionTracks
DownloadEvolutionTracks("Spada")   # or "Baraffe", or "" for both
```

---

## Stellar mass and age errors

### Mass outside of supported range
- `stellar mass cannot be less than lower limit of 0.1 Msun`
- `stellar mass cannot be greater than upper limit of 1.25 Msun`

**Cause:** A `Star` needs a mass from **0.1 to 1.25 Msun**, the range of the Spada tracks (`MstarMin` and `MstarMax` in `star.py`). The Baraffe tracks cover 0.01 to 1.40 Msun, but they have no rotation, X-ray or extreme-ultraviolet model ([Baraffe tracks](track_quantities.md#baraffe-tracks)).

Above 1.20 Msun, the default Spada tracks end before the age at which MORS calculates the habitable zone. Pass `params=mors.NewParams(AgeHZ=4900.0)` to `mors.Star` for these masses.

**Fix:** Ensure your stellar mass is within the supported range before creating a `Star`:

```python
# Valid
star = mors.Star(Mstar=1.0, Omega=1.0)

# Invalid — will raise an exception
star = mors.Star(Mstar=1.5, Omega=1.0)
```

---

### `input age X is not within limits of Y to Z` or `input value X ...`

**Cause:** The requested age falls outside the age range of the stellar evolution track for this mass. With the default composition and mixing length, the tracks end at about 13 Gyr for a star of up to 0.95 M☉, 11 Gyr for 1 M☉ and 5 Gyr for 1.25 M☉. For an age that a `Star` does not cover, the message is `input value X is not within limits of Y to Z`: a `Star` starts at 1 Myr, and `AgesOut` can end it before the track ends.

If the message says `input age 5000.0` when you create a `Star`, check `AgeHZ`. This is the age in Myr at which MORS calculates the habitable zone. Above 1.20 Msun, the default Spada tracks end at 4930.71 Myr. Choose an earlier age for this calculation, even if you supply no age for the rotation fit.

```python
import mors

star = mors.Star(Mstar=1.25, Omega=1.0, params=mors.NewParams(AgeHZ=4900.0))
```

**Fix:** Use an age between the 2 limits in the message. For a `Star`, print them before the query:

```python
print(star.AgeTrack[0], star.AgeTrack[-1])  # start and end ages in Myr
```

---

### `input stellar mass X is not within limits of Y to Z`

**Cause:** Raised during 2D interpolation in `stellarevo.py` when the requested mass falls outside the range of masses currently loaded in `ModelData`. This can happen if `ClearData=True` was used when calling `StarEvo.LoadTrack` and a different mass is subsequently requested.

---

## Rotation input errors

### `must set either Omega or both OmegaEnv and OmegaCore as argument of Star`

**Cause:** No rotation rate was provided. `Star` requires either `Omega` (sets both envelope and core to the same value), or both `OmegaEnv` and `OmegaCore` explicitly.

**Fix:**
```python
# Option 1: single rotation rate (envelope = core)
star = mors.Star(Mstar=1.0, Omega=1.0)

# Option 2: separate envelope and core rates
star = mors.Star(Mstar=1.0, OmegaEnv=2.0, OmegaCore=1.5)
```

---

### `cannot set OmegaEnv and OmegaCore when Omega is set as argument of Star`

**Cause:** `Omega` was set alongside `OmegaEnv` or `OmegaCore`. These are mutually exclusive: `Omega` is a shorthand that sets both envelope and core to the same value.

---

### `cannot set both Omega and Prot as arguments of Star`

**Cause:** Both `Omega` (rotation rate in units of Ωsun) and `Prot` (rotation period in days) were provided. Only one may be specified.

---

### `cannot set both Age and OmegaCore as arguments of Star`

**Cause:** When `Age` is provided, MORS fits the evolutionary track to pass through the given surface rotation at that age. In this mode, the core rotation at the initial time is determined by the fit and cannot be set independently.

---

### `cannot set both percentile and Omega` (or `OmegaEnv`, `OmegaCore`, `Prot`)

**Cause:** `percentile` specifies the rotation rate via the empirical 1 Myr rotation distribution and is mutually exclusive with all direct rotation rate inputs.

**Fix:** Use one or the other:

```python
# Specify rotation directly
star = mors.Star(Mstar=1.0, Omega=5.0)

# Or use a percentile of the rotation distribution
star = mors.Star(Mstar=1.0, percentile=50.0)

# String shortcuts are also accepted
star = mors.Star(Mstar=1.0, percentile='slow')   # 5th percentile
star = mors.Star(Mstar=1.0, percentile='medium') # 50th percentile
star = mors.Star(Mstar=1.0, percentile='fast')   # 95th percentile
```

---

### `if Age is set then must set either Omega or OmegaEnv as argument of Star`

**Cause:** `Age` was provided (to fit the track to a known rotation at a known age) but no surface rotation rate was given. When `Age` is set, either `Omega` or `OmegaEnv` must also be set; `OmegaCore` cannot be used in this mode.

---

## Rotation fitting errors

`Star` raises these errors when MORS looks for the initial rotation rate that gives a set rotation at a set age.
For a rate that is too low or too high, the message also gives the slowest and the fastest rate that MORS can fit at that age. A direct call of `rotevo.FitRotation` returns -1 (too low), -2 (too high) or -3 (no fit found) instead of these 3 messages.

### `input rotation rate too low for given mass and age`

**Cause.** Even a star that starts at the lowest allowed rate (`params['Omega0FitMin']`, 0.1 Ωsun by default) rotates faster than the requested rate at this age.

---

### `input rotation rate too high for given mass and age`

**Cause:** The requested rotation rate at the given age is higher than what the fastest possible initial rotator (`params['Omega0FitMax']`, 50 Ωsun by default) would produce.

---

### `Age = ... Myr must be at least ... Myr to fit the rotation`

**Cause:** The age of the known rotation is before the start of the evolution, which is 1 Myr for a `Star`.

---

### `Age = ..., AgeMin = ... and Omega = ... must be finite, and AgeMin positive`

**Cause:** An age or the rotation rate is not a number or infinite, for example a rotation period that is NaN in a table of stars.

---

### `Omega0FitMin and Omega0FitMax must be positive, finite and in this order`

**Cause:** These 2 parameters are the slowest and the fastest initial rate that the fit tries, in units of the solar rate. The first must be above 0 and below the second.

**Fix:** Set both, for example `mors.NewParams(Omega0FitMin=0.5, Omega0FitMax=20.0)`.

---

### `input rotation rate in valid range for mass and age but solver was unable to fit track`

**Cause:** The requested rotation is within the fittable range but the bisection solver failed to converge within `params['nStepMaxFit']` = 1000 steps to within the tolerance `params['toleranceFit']` = 1 × 10⁻⁵. With the default parameters the search ends after fewer than 30 steps, so this needs another value of one of them.

**Fix:** If you hit this, try relaxing the tolerance or increasing the step limit via a custom parameter dictionary:

```python
import mors
import mors.parameters as params

my_params = params.NewParams(toleranceFit=1e-4, nStepMaxFit=5000)
star = mors.Star(Mstar=1.0, Age=100.0, Omega=10.0, params=my_params)
```

---

## Parameter errors

### `need RoSatXray positive, RxSatXray between 0 and 1, and beta1Xray and beta2Xray finite`

**Cause.** The saturation point or one of the slopes of the X-ray law is outside its allowed range.

**Fix.** Set all 4 parameters to finite values. Use a positive Rossby number `RoSatXray` and a luminosity ratio `RxSatXray` strictly between 0 and 1.

### `fracBreakThreshold must be positive and finite`

**Cause.** The threshold for the wind correction is zero, negative or nonfinite.

**Fix.** Set `fracBreakThreshold` to a positive, finite number. The default is `0.1`.

### `C1Xray and C2Xray follow from RoSatXray, RxSatXray, beta1Xray and beta2Xray`

**Cause:** The parameter dictionary holds a value for one of these 2 coefficients of the X-ray law. MORS computes both from the saturation point and the 2 exponents. It ignores the values of the default law, which a saved dictionary can hold.

**Fix:** Delete both keys, and set `RoSatXray`, `RxSatXray`, `beta1Xray` or `beta2Xray`:

```python
for name in ('C1Xray', 'C2Xray'):
    my_params.pop(name, None)
```

---

## Numerical integration errors

### `ending simulation due to bad data found`

**Cause:** The ODE solver produced a NaN, Inf, or non-positive rotation rate (OmegaEnv ≤ 0 or OmegaCore ≤ 0). This indicates the simulation has become numerically unstable. Possible causes include an extreme initial rotation rate or unusual parameter combinations.

**Fix:** Check your inputs. If using custom parameters, try reducing `dAgeMax` (the maximum allowed timestep) to improve stability:

```python
my_params = params.NewParams(dAgeMax=10.0)  # default is 50 Myr
```

---

### `too many timesteps taken`

**Cause:** The solver exceeded `params['nStepMax']` = 1,000,000 timesteps without reaching the end age. This should not occur with the default `RosenbrockFixed` solver under normal conditions.

---

## Method and query errors

### `invalid quantity` in `ActivityLifetime`

**Cause:** The `Quantity` argument is not in the list of supported quantities. The full list of valid values is:

`'Lx'`, `'Fx'`, `'Rx'`, `'FxHZ'`, `'Leuv1'`, `'Feuv1'`, `'Reuv1'`, `'Feuv1HZ'`, `'Leuv2'`, `'Feuv2'`, `'Reuv2'`, `'Feuv2HZ'`, `'Leuv'`, `'Feuv'`, `'Reuv'`, `'FeuvHZ'`, `'Lly'`, `'Fly'`, `'Rly'`, `'FlyHZ'`

Note that `Threshold='sat'` is a valid special value, which normalises the track to the saturation rotation rate and sets the threshold to 1.

---

### `invalid Band` in `IntegrateEmission`

**Cause:** The `Band` argument is not one of the supported wavelength bands. Valid values are:

`'XUV'`, `'Xray'`, `'EUV1'`, `'EUV2'`, `'EUV'`, `'Lyman'`, `'bol'`

---

### `invalid aOrb` in `IntegrateEmission`

**Cause:** A string was passed for `aOrb` that is not one of the recognised habitable zone boundaries. Valid string values are:

`'RecentVenus'`, `'RunawayGreenhouse'`, `'MoistGreenhouse'`, `'MaximumGreenhouse'`, `'EarlyMars'`, `'HZ'`

You can also pass a numerical value in AU directly.

---

### `AgeMin not in range of evolutionary track` / `AgeMax not in range of evolutionary track`

**Cause:** Raised by `IntegrateEmission` when either `AgeMin` or `AgeMax` falls outside the age range of the star's evolutionary track. Both must satisfy `Age[0] <= AgeMin <= Age[-1]` and `Age[0] <= AgeMax <= Age[-1]`.

---

## Cluster-specific errors

### `Mstar and Omega have different lengths`

**Cause:** When creating a `Cluster`, the `Mstar` and `Omega` (or `OmegaEnv` / `OmegaCore`) arrays must all have the same length. MORS checks each pair independently and raises a specific message for whichever mismatches.

**Fix:**
```python
import numpy as np
import mors

Mstar = np.array([0.5, 0.8, 1.0])
Omega = np.array([1.0, 2.0, 5.0])  # must be same length as Mstar

cluster = mors.Cluster(Mstar=Mstar, Omega=Omega)
```

---

## Loading saved objects

### Saved `Star` or `Cluster` has no callable quantity methods after loading

**Cause:** `pickle` does not restore the dynamically attached methods (e.g. `star.Lx(Age=...)`) that `Star` and `Cluster` set up at creation time. If you load a saved object with `pickle.load()` directly, these methods will be missing.

**Fix:** Always use `mors.miscellaneous.Load` instead of `pickle.load`:

```python
import mors.miscellaneous as misc

star = misc.Load("star.pickle")       # correct: re-attaches quantity functions
cluster = misc.Load("cluster.pickle") # correct
```

---

## Getting more diagnostic information

MORS uses Python's standard `logging` module under the logger name `fwl.*`. To enable debug output, configure the logger before running your script:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

Or use the convenience function provided in `mors.logs`:

```python
from mors.logs import setup_logger
log = setup_logger("DEBUG")
```

At this level, MORS reports which star of a cluster it loads, and each call that reads or writes a spectrum in a `.tsv` file. The spectrum routines also report when `CalcScaledSpectrumFromProps` scales a spectrum from stellar properties and when `FitModernProperties` fits stellar properties to the present-day spectrum. It does not report the PHOENIX files that it reads. The solver of the rotation equations reports only errors, such as a rotation rate that is negative or not a number.
