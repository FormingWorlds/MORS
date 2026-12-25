# API overview

This is a detailed overview of MORS' API for the user's reference. If you want to understand the underlying model, please visit the [model overview](../../Explanations/structure.md).

| Module | Description |
|---|---|
| **User-facing classes** | |
| [`mors.star`](star.md) | `Star` class: full rotation and XUV evolutionary tracks for a single star |
| [`mors.cluster`](cluster.md) | `Cluster` class: vectorised `Star` evolution for an array of stars |
| **Physical model** | |
| [`mors.physicalmodel`](physicalmodel.md) | Torque equations, X-ray/EUV/Ly-α emission, HZ boundaries, ODE right-hand side |
| [`mors.rotevo`](rotevo.md) | ODE solvers (RK4, RKF, Rosenbrock) and `FitRotation` bisection |
| **Stellar structure** | |
| [`mors.stellarevo`](stellarevo.md) | Spada et al. (2013) grid loading, interpolation, and `StarEvo` class |
| [`mors.baraffe`](baraffe.md) | Baraffe et al. (2015) track loading and interpolation |
| **Stellar spectra** | |
| [`mors.photosphere`](photosphere.md) | `StarLight` class: spectrum of a star at any age of its track |
| [`mors.phoenix`](phoenix.md) | PHOENIX model spectra at any effective temperature and gravity |
| [`mors.spectrum`](spectrum.md) | `Spectrum` class: continuous stellar spectra and band integration |
| [`mors.synthesis`](synthesis.md) | Band fluxes of a star, and its rotation percentile from a spectrum |
| **Utilities** | |
| [`mors.miscellaneous`](miscellaneous.md) | `Load`, `ModelCluster`, `ActivityLifetime`, `IntegrateEmission` |
| [`mors.parameters`](parameters.md) | Default parameter dictionary, `NewParams`, `PrintParams` |
| [`mors.constants`](constants.md) | Physical constants and solar reference values (CGS) |
| [`mors.data`](data.md) | Downloads of the evolution tracks and the PHOENIX spectra (fwl-io) |
| [`mors.cli`](cli.md) | Command-line interface (`mors download`, `mors env`) |

---

## Source tree

```
src/mors
├── __init__.py           # Public API, re-exports all user-facing functions and classes
├── constants.py          # Physical constants and solar reference values (CGS units)
├── parameters.py         # Default model parameter dictionary and NewParams/PrintParams helpers
├── data.py               # Downloads of the evolution tracks and the PHOENIX spectra (fwl-io)
├── data/
│   └── ModelDistribution.dat  # Built-in 1 Myr rotation distribution (masses + Omega)
├── stellarevo.py         # Spada et al. (2013) grid loading, interpolation, and StarEvo class
├── baraffe.py            # Baraffe et al. (2015) track loading and interpolation
├── physicalmodel.py      # Torques, X-ray/EUV/Ly-α emission, HZ boundaries, ODE right-hand side
├── rotevo.py             # ODE solvers (RK4, RKF, Rosenbrock) and FitRotation bisection
├── star.py               # Star class: full rotation + XUV evolutionary tracks for one star
├── cluster.py            # Cluster class: vectorised Star evolution for an array of stars
├── spectrum.py           # Spectrum class: continuous stellar spectra and band integration
├── photosphere.py        # StarLight class: spectrum of a star at any age of its track
├── phoenix.py            # PHOENIX model spectra at any effective temperature and gravity
├── synthesis.py          # Band fluxes of a star, and its rotation percentile from a spectrum
├── miscellaneous.py      # Load, ModelCluster, ActivityLifetime, IntegrateEmission utilities
├── logs.py               # Logging setup (setup_logger)
└── cli.py                # Command-line interface (mors download, mors env)
```
