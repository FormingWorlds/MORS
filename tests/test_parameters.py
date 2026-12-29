"""Tests for src/mors/parameters.py.

A new parameter dictionary is a copy of the defaults with the given values, and refuses the
coefficients that follow from other parameters.
"""

from __future__ import annotations

import pytest

from mors import parameters

pytestmark = [pytest.mark.unit, pytest.mark.timeout(30)]


def test_new_params_changes_only_the_given_values():
    """The copy holds the new value, and the shared defaults stay as they are."""
    defaults = parameters.paramsDefault
    params = parameters.NewParams(RxSatXray=1.0e-3)
    changed = {key for key in params if repr(params[key]) != repr(defaults[key])}
    assert changed == {'RxSatXray'}
    assert params.keys() == defaults.keys()


@pytest.mark.parametrize('name', ['C1Xray', 'C2Xray'])
def test_new_params_refuses_a_derived_xray_coefficient(name):
    """The coefficients of the X-ray law follow from its other parameters, so a value for one of
    them stops with a message that names the parameters to set."""
    assert name not in parameters.NewParams()
    with pytest.raises(ValueError, match=f'{name}.*RxSatXray'):
        parameters.NewParams(**{name: 1.0e-3})
