"""Output ages from src/mors/rotevo.py with Spada tracks from stellarevo.py."""

from __future__ import annotations

import numpy as np
import pytest

import mors

pytestmark = [pytest.mark.integration, pytest.mark.timeout(300)]


@pytest.mark.reference_pinned
@pytest.mark.physics_invariant
def test_spada_output_ages(validation_plot):
    """Check t_out = t_requested and elapsed time on the Spada et al. (2013) solar track."""
    star = mors.StarEvo()
    targets = np.array([45.0, 3000.0, 4999.0, 5000.0, 10600.0])
    saved = []
    for request in (targets[0], targets[1], targets[2:4]):
        track = mors.EvolveRotation(Mstar=1.0, Omega0=1.0, AgesOut=request, StarEvo=star)
        expected = np.append(1.0, request)
        assert track['Age'].shape == expected.shape
        assert np.all(np.diff(track['Age']) > 0)
        assert np.all(track['Age'] <= expected)
        saved.extend(track['Age'][1:])

    dense = mors.EvolveRotation(Mstar=1.0, Omega0=1.0, AgeMax=targets[-1], StarEvo=star)
    age = dense['Age']
    saved.append(age[-1])
    residual = np.array(saved) - targets
    assert np.all(np.abs(residual) <= 2 * np.spacing(targets))
    assert age[-1] <= targets[-1]
    assert np.all(np.diff(age) > 0)
    assert dense['dAge'][0] == 0
    assert np.all(np.abs(np.diff(age) - dense['dAge'][1:]) <= 2 * np.spacing(age[1:]))
    assert targets[-1] - age[-2] > 2 * np.spacing(targets[-1])

    def figure():
        """Plot each requested age separately so adjacent samples remain distinct."""
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots()
        ax.plot(np.arange(len(targets)), residual, 'o')
        ax.set_xticks(np.arange(len(targets)), targets.astype(int))
        ax.set(xlabel='Requested age [Myr]', ylabel='Saved age minus requested age [Myr]')
        fig.tight_layout()
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        points = ax.transData.transform(ax.lines[0].get_xydata())
        for label in [
            ax.xaxis.label,
            ax.yaxis.label,
            *ax.get_xticklabels(),
            *ax.get_yticklabels(),
        ]:
            box = label.get_window_extent(renderer)
            assert not any(box.contains(x, y) for x, y in points)
        return fig

    validation_plot(figure, 'mors_rotevo_output_ages')
