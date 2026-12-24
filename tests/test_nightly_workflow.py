"""Tests for the data cache steps of ``.github/workflows/nightly.yml``.

The nightly keys, restores, checks, fetches and checks the MORS tracks and the solar
spectra with ``fwl-io cache``, and fetches the PHOENIX spectra of solar composition. A key over other data than the fetch fills, a fetch into another
tree than the tests read, or a check that is skipped or allowed to fail, fails
nothing: the nightly stays green and serves a stale tree. The test pins the cache
steps to their text, up to the actions/cache version and the outer whitespace of a run.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

yaml = pytest.importorskip('yaml')

pytestmark = [pytest.mark.unit, pytest.mark.timeout(30)]

REPO = Path(__file__).parents[1]


def test_nightly_keys_checks_fetches_and_checks_the_mors_datasets():
    """The nightly keys, restores, checks an exact hit, then fills and checks the MORS data."""
    workflow = yaml.safe_load(
        (REPO / '.github' / 'workflows' / 'nightly.yml').read_text(encoding='utf-8')
    )
    jobs = list(workflow['jobs'].values())
    steps = [step for job in jobs for step in job['steps']]
    sel = '--provider mors --key star.spectra.solar'
    phoenix, root = '--key star.spectra.phoenix', '${{ github.workspace }}/fwl_data'
    # Fixed step bodies: a shell, an extra command or flag, or another condition would let
    # an unchecked tree be saved, or a damaged exact hit pass.
    i = next(i for i, s in enumerate(steps) if s.get('run', '').startswith('fwl-io cache key'))
    key, cache, hit, fill, spectra = (
        {k: v.strip() if k == 'run' else v for k, v in s.items() if k != 'name'}
        for s in steps[i : i + 5]
    )
    assert key == {
        'id': 'cachekey',
        'run': f'fwl-io cache key --prefix mors-fwl-data- {sel} {phoenix}',
    }
    out = {k: f'${{{{ steps.cachekey.outputs.{k} }}}}' for k in ('key', 'restore-keys')}
    # A major-version tag or a full commit SHA of actions/cache, never a branch such as main.
    assert re.fullmatch(r'actions/cache@(v[0-9]+|[0-9a-f]{40})', cache.pop('uses', ''))
    assert cache == {'id': 'cache-fwl-data', 'with': {'path': root, **out}}
    assert hit == {
        'if': "steps.cache-fwl-data.outputs.cache-hit == 'true'",
        'run': f'fwl-io cache check {sel} --data-root {root}',
    }
    assert fill == {
        'run': '\n'.join(
            f'fwl-io cache {c} {sel} --data-root {root}' for c in ('fetch', 'check')
        )
    }
    # fwl-io has no command for one composition; the archive is not saved with the files.
    assert spectra == {
        'env': {'FWL_DATA': root},
        'run': 'mors download phoenix\n'
        'find "$FWL_DATA/star/spectra/phoenix" -name \'*.zip\' -delete',
    }
    # The tests read the tree the steps above filled, after them, on every run.
    tests = next(j for j, s in enumerate(steps) if s.get('run', '').count('pytest -m'))
    assert i + 4 < tests and steps[tests]['env']['FWL_DATA'] == root
    assert not {'if', 'continue-on-error'} & steps[tests].keys()
    for scope in (workflow, *jobs):
        assert not {'defaults', 'continue-on-error', 'if'} & scope.keys()
        assert 'FWL_DATA' not in scope.get('env', {})
