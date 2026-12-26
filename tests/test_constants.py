"""Length conversions in src/mors/constants.py."""

from __future__ import annotations

import pytest

from mors import constants

pytestmark = [pytest.mark.unit, pytest.mark.timeout(30)]


def test_metre_in_cgs():
    """A metre spans 100 centimetres and a kilometre spans 1000 metres."""
    assert constants.m / constants.cm == pytest.approx(100, rel=0, abs=0)
    assert constants.km / constants.m == pytest.approx(1000, rel=0, abs=0)
