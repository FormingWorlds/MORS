# mors.synthesis

`mors.synthesis.GetProperties` gives the light of a Spada star in 6 bands without a spectrum: X-ray, EUV1, EUV2, ultraviolet, the Planck band and all light. It has 2 limits:

- It uses the rotation rate at 1 Myr for every age, so its X-ray and extreme-ultraviolet light is too strong for an older star. Use `mors.Star`, which follows the rotation, for those bands.
- The ultraviolet band is the rest of the total after the other bands. For a cool star this rest is smaller than the error of the Planck part, and it can be negative.

`mors.synthesis.FitModernProperties` uses `GetProperties` to estimate the rotation percentile of a star from its spectrum, so the same limits hold for its result. It also uses its argument `age` the wrong way round: it fits a given age, and without an age it uses 0.4 Myr. Nothing keeps the percentile between 0 and 100, and outside that range the function stops with an error. Do not use its result without a check.

::: mors.synthesis
    options:
      members: true
      inherited_members: false
      show_source: true
