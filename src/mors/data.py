from __future__ import annotations

import dataclasses
import logging
import os
import tempfile
import zipfile
from pathlib import Path

import platformdirs

log = logging.getLogger('fwl.' + __name__)

FWL_DATA_DIR = Path(os.environ.get('FWL_DATA', platformdirs.user_data_dir('fwl_data')))

# The stellar evolution tracks are fetched through fwl-io into the versioned layout
# (star/tracks/<dataset>/r<record-id>); mors_manifest.toml holds the location and the
# Zenodo and DataverseNL pins, and fwl-io derives the location from the table key.
_BARAFFE_KEY = 'star.tracks.baraffe_2015'
_SPADA_KEY = 'star.tracks.spada_2013'

# The PHOENIX spectra are declared in the manifest that fwl-io ships for all modules. A second
# entry in mors_manifest.toml would conflict with it, and fwl-io then drops both manifests.
_PHOENIX_KEY = 'star.spectra.phoenix'

# Top-level directory inside the Spada archive.
_SPADA_GRID = 'fs255_grid'

# The manifest schema the shipped manifest is written against. An fwl-io older
# than this reads the manifest as malformed rather than as a version mismatch,
# so the load names which side is out of date. Keep in step with the fwl-io
# requirement in pyproject.toml; test_data.py pins the two together.
_FWL_IO_FLOOR = '26.10.12'


def _fwl_io_derives_the_location() -> bool:
    """Report whether the installed fwl-io derives a dataset location from its key.

    The question is whether ``subdir`` is still a manifest field, so the answer
    is read off the dataset fields rather than off how the attribute happens to
    be implemented. Only positive evidence of the older schema counts: an fwl-io
    that cannot be introspected is reported as current, so the caller never
    blames a version mismatch it cannot demonstrate.
    """
    try:
        from fwl_io.manifest import Dataset

        return 'subdir' not in {field.name for field in dataclasses.fields(Dataset)}
    except Exception:
        return True


def manifest_path() -> Path:
    """Entry-point target: the MORS dataset manifest read by fwl-io."""
    return Path(__file__).parent / 'data' / 'mors_manifest.toml'


def _dataset(key: str):
    """Return the dataset ``key``: a track from the shipped manifest, others from that of fwl-io.

    An fwl-io older than the manifest schema rejects the shipped manifest as
    malformed, which points the reader at a file they should not edit, so that
    case is reported as the version mismatch it is. A manifest error under a
    current fwl-io is a real error in the shipped file and propagates unchanged.
    """
    from fwl_io import load_manifest

    path = manifest_path()
    if key not in (_BARAFFE_KEY, _SPADA_KEY):
        from fwl_io.manifest import shared_manifest_path

        path = shared_manifest_path()
    try:
        datasets = {ds.key: ds for ds in load_manifest(path)}
    except ValueError as exc:
        if _fwl_io_derives_the_location():
            raise
        raise RuntimeError(
            f'fwl-io could not read the manifest MORS ships ({exc}); the installed '
            f'fwl-io predates the manifest schema: upgrade to fwl-io>={_FWL_IO_FLOOR}.'
        ) from exc
    return datasets[key]


def _fetcher(key: str, data_root=None):
    """Build an fwl-io fetcher for the dataset ``key`` from its manifest pin."""
    from fwl_io import create_fetcher

    ds = _dataset(key)
    return create_fetcher(
        subdir=ds.subdir,
        zenodo=ds.zenodo,
        dataverse=ds.dataverse,
        registry=ds.registry(),
        data_root=data_root or GetFWLData(),
        extract=ds.extract,
    )


def _versioned_dir(key: str, label: str, data_root=None) -> Path:
    """Return the version directory that holds the files of dataset ``key``.

    A fetcher without a version_dir resolves the bare location, which would put
    the files one directory above where every reader looks for them.
    """
    fetcher = _fetcher(key, data_root)
    if getattr(fetcher, 'version_dir', None) is None:
        raise RuntimeError(
            f'fwl-io resolved an unversioned {label} directory {fetcher.target_dir}; '
            'the files are expected under an r<record-id> version directory.'
        )
    return fetcher.target_dir


def baraffe_data_dir() -> Path:
    """Return the versioned directory that holds the Baraffe track files.

    The ``r<record-id>`` version segment is resolved by fwl-io from the pinned
    manifest, so the layout stays a single source of truth. Resolving the path
    creates the ``FWL_DATA`` root if absent (an fwl-io side effect) but does not
    download the tracks; call ``DownloadEvolutionTracks("Baraffe")`` (or
    ``mors download baraffe``) to populate it.
    """
    return _versioned_dir(_BARAFFE_KEY, 'Baraffe')


def spada_data_dir() -> Path:
    """Return the directory that holds the Spada model grid.

    This is the ``fs255_grid`` directory inside the versioned fwl-io location of
    the Spada archive. Resolving the path does not download the tracks; call
    ``DownloadEvolutionTracks("Spada")`` (or ``mors download spada``) to populate it.
    """
    return _versioned_dir(_SPADA_KEY, 'Spada') / _SPADA_GRID


def phoenix_composition(FeH: float, alpha: float) -> str:
    """Composition in the names of the PHOENIX files, 'FeH-0.0_alpha+0.0' for the Sun."""
    return f'FeH{FeH or -0.0:+.1f}_alpha{alpha or 0.0:+.1f}'


def phoenix_data_dir(FeH: float = 0.0, alpha: float = 0.0, data_root=None) -> Path:
    """Return the directory that holds the PHOENIX spectra of one composition.

    Resolving the path does not download the spectra; call ``DownloadPhoenix`` (or
    ``mors download phoenix``) to populate it.
    """
    return _versioned_dir(_PHOENIX_KEY, 'PHOENIX', data_root) / phoenix_composition(FeH, alpha)


def GetFWLData() -> Path:
    """
    Get path to FWL data directory on the disk
    """
    return Path(FWL_DATA_DIR).absolute()


def DownloadEvolutionTracks(fname=''):
    """
    Download evolution track data

    Inputs :
        - fname (optional) :    folder name, "Spada" or "Baraffe"
                                if not provided download both

    Both grids are fetched through fwl-io into the versioned data layout. The
    Spada grid is a single archive, which fwl-io unpacks into its directory.
    """

    # If no folder name specified download both Spada and Baraffe
    if not fname:
        folder_list = ('Spada', 'Baraffe')
    elif fname in ('Spada', 'Baraffe'):
        folder_list = [fname]
    else:
        raise ValueError(f'Unrecognised folder name: {fname}')

    if 'Baraffe' in folder_list:
        _fetch_baraffe()
    if 'Spada' in folder_list:
        _fetch_spada()

    return


def _fetch_baraffe():
    """Fetch the Baraffe tracks through fwl-io (idempotent, hash-verified)."""
    _fetcher(_BARAFFE_KEY).fetch_all()


def _fetch_spada():
    """Fetch and unpack the Spada grid through fwl-io (idempotent, hash-verified)."""
    _fetcher(_SPADA_KEY).fetch_all()


def DownloadPhoenix(
    FeH: float = 0.0, alpha: float = 0.0, force: bool = False, data_root=None
) -> Path:
    """Fetch the PHOENIX spectra of one composition and unpack them.

    Nothing is fetched when the spectra are on the disk. The library has one zip file per
    composition, 282 MB for the solar one, which stays beside the unpacked directory.

    Parameters
    ----------
    FeH, alpha : float
        [Fe/H] and [alpha/M], a grid point of the library (see ``mors.phoenix.phoenix_to_grid``).
    force : bool
        Fetch and unpack the spectra again.
    data_root : Path | str | None
        Data directory; by default that of ``GetFWLData``.

    Returns
    -------
    Path
        Directory of the spectra.

    Raises
    ------
    ValueError
        The library has no spectra of this composition.
    """
    folder = phoenix_data_dir(FeH, alpha, data_root)
    if any(folder.glob('LTE_T*.txt')) and not force:
        return folder

    fetcher = _fetcher(_PHOENIX_KEY, data_root)
    archive = f'{folder.name}_phoenixMedRes_R05000.zip'
    if archive not in fetcher.registry:
        raise ValueError(
            f'The PHOENIX library has no spectra with [Fe/H]={FeH}, [alpha/M]={alpha}'
        )
    if force:
        (fetcher.target_dir / archive).unlink(missing_ok=True)
    log.info(f'Fetching PHOENIX spectra: {archive}')
    path = fetcher.fetch(archive)

    # Unpack apart, so no killed or parallel call leaves a part of the spectra under the final
    # name. `tmp` has mode 0700; a new directory inside it gets the usual mode.
    with tempfile.TemporaryDirectory(prefix=f'{folder.name}.', dir=folder.parent) as tmp:
        new = Path(tmp) / folder.name
        with zipfile.ZipFile(path) as spectra:
            spectra.extractall(new)
        if force and folder.exists():
            folder.rename(Path(tmp) / 'old')
        try:
            new.rename(folder)
        except OSError:
            if not any(folder.glob('LTE_T*.txt')):  # else a parallel call was first
                raise
    return folder
