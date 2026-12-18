"""Live check that each committed track registry matches its Zenodo record.

Nightly/slow tier only; needs network. A republished or edited Zenodo deposit is
caught here instead of by a user's failing fetch.

The fetch is retried a few times, and the check is skipped when zenodo.org stays
unreachable, rate-limits, answers with a server error, refuses the client with an
error page, or breaks off the response body, so an outage upstream does not read
as registry drift. Every other outcome fails: a checksum that disagrees with the
committed registry, a partial API response, a body that is not JSON, a record that
is gone or restricted, and a deposit that lists no files.
"""

from __future__ import annotations

import time

import pytest
import requests

pytestmark = [pytest.mark.slow, pytest.mark.timeout(3600)]

# Number of files each committed registry pins: 30 Baraffe mass tracks plus the
# combined structure file, and the single Spada archive.
FILE_COUNTS = {'star.tracks.baraffe_2015': 31, 'star.tracks.spada_2013': 1}

# Statuses that mean zenodo.org is busy or unwell rather than the pinned record
# being wrong: 429 is rate limiting, the 5xx entries are gateway and backend
# failures.
TRANSIENT_STATUSES = frozenset({429, 500, 502, 503, 504})

# Attempts per check, spaced by RETRY_BACKOFF_S * 2**attempt seconds. The retry
# absorbs a short stall; a sustained outage is what the skip is for, so raising
# this does not ride one out.
FETCH_ATTEMPTS = 3
RETRY_BACKOFF_S = 5.0


def _is_json(response: requests.Response) -> bool:
    """Whether the response body parses as JSON."""
    try:
        response.json()
    except ValueError:
        return False
    return True


def _upstream_failure(exc: Exception) -> str | None:
    """Report zenodo.org being unavailable, or None for anything else.

    A stalled Zenodo API surfaces as a timeout when the client's own clock
    expires first and as an HTTP 5xx when the gateway answers first, so both
    shapes describe the same condition.
    """
    # A body that broke off mid-transfer carries no status and says nothing
    # about the deposit, so it is weather like the rest.
    if isinstance(
        exc,
        (requests.exceptions.ChunkedEncodingError, requests.exceptions.ContentDecodingError),
    ):
        return 'zenodo.org sent an incomplete response body'
    if isinstance(exc, requests.exceptions.HTTPError):
        status = getattr(exc.response, 'status_code', None)
        if status in TRANSIENT_STATUSES:
            return f'zenodo.org returned HTTP {status}'
        # The Zenodo API refuses a restricted record in JSON. An error page comes
        # from the traffic filter in front of it, which judges the client only.
        if status == 403 and not _is_json(exc.response):
            content_type = exc.response.headers.get('Content-Type', 'no content type')
            return f'zenodo.org refused the client with HTTP 403 ({content_type})'
        return None
    if isinstance(exc, requests.exceptions.Timeout):
        return 'zenodo.org did not answer before the request timed out'
    if isinstance(exc, requests.exceptions.ConnectionError):
        return 'zenodo.org could not be reached'
    return None


def _fetch_live_registry(doi: str) -> dict[str, str]:
    """Return a Zenodo record's registry, retrying while the API is stalled.

    Skips the calling test once the attempts are spent on an unavailable
    zenodo.org. Every other failure propagates: a missing or restricted record, a
    concept DOI, a body that is not JSON, and a deposit that lists no files are
    defects rather than weather.
    """
    from fwl_io.sync import fetch_zenodo_registry

    failure = ''
    for attempt in range(FETCH_ATTEMPTS):
        try:
            return fetch_zenodo_registry(doi)
        except requests.exceptions.RequestException as exc:
            reason = _upstream_failure(exc)
            if reason is None:
                raise
            failure = reason
            if attempt < FETCH_ATTEMPTS - 1:
                time.sleep(RETRY_BACKOFF_S * 2**attempt)
    pytest.skip(f'{failure} on all {FETCH_ATTEMPTS} attempts, so nothing was compared')


@pytest.mark.parametrize('key', sorted(FILE_COUNTS))
def test_committed_registry_matches_live_zenodo(key):
    """The committed checksums of each track dataset equal the live Zenodo record's."""
    import mors.data as data

    ds = data._dataset(key)
    committed = ds.registry()
    live = _fetch_live_registry(ds.zenodo)
    expected = FILE_COUNTS[key]
    # Guard against a vacuous match on an empty/partial API response.
    assert len(live) == len(committed) == expected, (
        f'Zenodo record {ds.zenodo} listed {len(live)} files against {len(committed)} '
        f'committed; FILE_COUNTS expects {expected} of each'
    )
    # Every committed checksum matches the live deposit; any drift fails here.
    assert live == committed, f'{key} registry has drifted from Zenodo record {ds.zenodo}'
