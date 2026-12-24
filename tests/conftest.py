"""Shared fixtures for the MORS test suite.

Provides process-wide state isolation so tests stay order-independent regardless
of which files run before them.
"""

from __future__ import annotations

import copy

import pytest
from toy_star import write_phoenix_files

from mors import parameters
from mors.phoenix import PhoenixGrid


def pytest_sessionstart(session):
    """Build the matplotlib font cache before the first plotting test and its time limit."""
    from matplotlib import font_manager  # noqa: F401


@pytest.fixture(autouse=True)
def _restore_params_default():
    """Snapshot and restore the shared default-parameter dictionary around each test.

    ``mors.parameters.paramsDefault`` is a module-level dictionary that several
    entry points use as a default argument. A test that constructs a real
    ``Star`` or ``Cluster`` (or otherwise writes into a parameter dictionary that
    aliases the default) could leave the default altered for later tests that
    derive their parameters from it. Restoring the snapshot after every test
    keeps the suite deterministic no matter the collection order.
    """
    snapshot = copy.deepcopy(parameters.paramsDefault)
    yield
    parameters.paramsDefault.clear()
    parameters.paramsDefault.update(snapshot)


@pytest.fixture
def toy_grid(tmp_path):
    """Toy PHOENIX grid for every age of the toy star, plus the cool and the hot edge."""
    write_phoenix_files(tmp_path, (2300, 2400, 11800, 12000), (3.0, 3.5, 4.0, 5.5, 6.0))
    return PhoenixGrid(
        write_phoenix_files(tmp_path, range(3700, 5901, 100), (4.0, 4.5)), 0.0, 0.0
    )
