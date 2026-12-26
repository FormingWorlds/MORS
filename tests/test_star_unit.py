"""Habitable zone ages and grid selection in src/mors/star.py."""

from __future__ import annotations

import logging

import numpy as np
import pytest

from mors import star

pytestmark = [pytest.mark.unit, pytest.mark.timeout(30)]


class ShortGrid:
    """A solar mass track with a known last luminosity and temperature."""

    def __init__(self, **kwargs):
        self.ModelData = {1.0: {'Age': np.array([1.0, 2500.0])}}

    def LoadTrack(self, mass, ClearData):
        assert mass == 1.0 and ClearData

    def Lbol(self, mass, age):
        assert age <= 2500
        return age / 625

    def Teff(self, mass, age):
        return 5700.0


@pytest.mark.parametrize('requested, expected', [(1250, 1250), (2500, 2500), (5000, 2500)])
def test_star_uses_own_grid_at_available_age(monkeypatch, caplog, requested, expected):
    """Both the track calculation and the final distances use the same available age."""
    monkeypatch.setattr(star.SE, 'StarEvo', ShortGrid)
    monkeypatch.setattr(star.SE, 'Lbol', lambda mass, age: 1.0)
    monkeypatch.setattr(star.SE, 'Teff', lambda mass, age: 5700.0)
    monkeypatch.setattr(star, 'Percentile', lambda **kwargs: 50)
    monkeypatch.setattr(star.phys, 'QuantitiesUnits', lambda: {})

    def evolve(**kwargs):
        """Check the age sent to the flux calculation before returning a short track."""
        assert kwargs['params']['AgeHZ'] == expected
        return {'Age': np.array([1.0, 100.0])}

    monkeypatch.setattr(star.RE, 'EvolveRotation', evolve)
    params = star.params.NewParams(AgeHZ=requested)
    with caplog.at_level(logging.INFO):
        obj = star.Star(Mstar=1.0, Omega=1.0, AgesOut=100.0, params=params)
    reference = star.phys.aOrbHZ(Mstar=1.0, Age=expected, StarEvo=obj.StarEvo)
    assert obj.aOrbHZ == reference
    assert params['AgeHZ'] == requested
    notes = [msg for msg in caplog.messages if 'AgeHZ' in msg]
    assert len(notes) == int(requested > expected)
    if notes:
        assert '2500' in notes[0] and '5000' in notes[0]
