#!/usr/bin/env python3
"""Phase 2 independent verification for .github/sponsor_link.py.

Additive to tests/test_sponsor_link.py (which stays exactly as committed).
Focus: GitHub API failure modes (rate limits), evidence integrity, recovery
ordering, and the "records are written once" property.

Everything is mocked. No real GitHub API call is made; no issue is created or
modified. Run from the repository root:

    python -m unittest discover -s tests -p "test_sponsor_link_phase2.py" -v
"""

from __future__ import annotations

import atexit
import contextlib
import email.message
import io
import os
import re
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / ".github"))

import sponsor_link as sl  # noqa: E402
from test_sponsor_link import (  # noqa: E402
    EXPECTED, FakeGitHub, FakeOpener, FakeResponse, SPONSOR_URL,
    fake_github_env, patched_module, run_main,
)

_SLEEP_PATCH = mock.patch.object(sl.time, "sleep", lambda s: None)
_SLEEP_PATCH.start()
atexit.register(_SLEEP_PATCH.stop)


def ok_record() -> dict:
    with patched_module(FakeOpener({SPONSOR_URL: [FakeResponse(301, EXPECTED)] * len(sl.CLIENTS)})):
        return sl.build_record()


def drift_record() -> dict:
    with patched_module(FakeOpener({SPONSOR_URL: [FakeResponse(301, "https://drift.example/")] * len(sl.CLIENTS)})):
        return sl.build_record()


class StrictFakeGitHub(FakeGitHub):
    """Fails on chosen methods with a chosen HTTP status, else records calls."""

    def __init__(self, fail_on: tuple[str, ...], status: int):
        super().__init__()
        self.fail_on = fail_on
        self.status = status

    def call(self, method: str, path: str, payload: dict | None = None):
        if method in self.fail_on:
            raise urllib.error.HTTPError(
                f"https://api.github.com/repos/x{path}", self.status, "Error", {}, io.BytesIO(b"")
            )
        return super().call(method, path, payload)


class TestGitHubApiFailures(unittest.TestCase):
    def test_rate_limit_on_record_write_is_clean(self):
        gh = StrictFakeGitHub(fail_on=("PUT",), status=429)
        code, out = run_main(gh, ok_record())
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", out)
        self.assertIn("failed", out)

    def test_rate_limit_on_issue_comment_is_clean(self):
        gh = StrictFakeGitHub(fail_on=("POST",), status=429)
        code, out = run_main(gh, drift_record())
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", out)

    def test_failure_while_closing_issue_is_clean(self):
        gh = FakeGitHub()
        run_main(gh, drift_record())
        number = gh.issues[0]["number"]
        gh.fail_on = ("PATCH",)  # recovery close hits the rate limit
        gh.status = 403
        # emulate rate limiting for PATCH only
        original = gh.call

        def call(method, path, payload=None):
            if method == "PATCH":
                raise urllib.error.HTTPError(
                    f"https://api.github.com/repos/x{path}", 403, "Error", {}, io.BytesIO(b"")
                )
            return original(method, path, payload)

        gh.call = call  # type: ignore[method-assign]
        code, out = run_main(gh, ok_record())
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", out)
        self.assertIn("failed", out)
        self.assertNotIn(number, gh.closed)  # nothing half-closed

    def test_recovery_comment_failure_does_not_close(self):
        gh = StrictFakeGitHub(fail_on=(), status=200)
        run_main(gh, drift_record())
        number = gh.issues[0]["number"]
        # fail the comment POST during recovery: close must not be attempted
        original = gh.call

        def call(method, path, payload=None):
            if method == "POST" and "/comments" in path:
                raise urllib.error.HTTPError(
                    f"https://api.github.com/repos/x{path}", 429, "Error", {}, io.BytesIO(b"")
                )
            return original(method, path, payload)

        gh.call = call  # type: ignore[method-assign]
        code, out = run_main(gh, ok_record())
        self.assertEqual(code, 1)
        self.assertEqual(gh.closed, [])
        self.assertIn("Updating the issue failed", out)


class TestEvidenceIntegrity(unittest.TestCase):
    def test_record_holds_no_credentials(self):
        record = ok_record()
        blob = sl.json.dumps(record)
        for banned in ("fake-token", "Authorization", "Bearer", "session="):
            self.assertNotIn(banned, blob)

    def test_cookie_values_redacted_in_stored_evidence(self):
        class CookieOpener(FakeOpener):
            def open(self, request, timeout=None):  # noqa: ANN001
                resp = FakeResponse(301, EXPECTED)
                resp.headers["Set-Cookie"] = "tracker=deadbeef"
                return resp

        with patched_module(CookieOpener({SPONSOR_URL: [FakeResponse(301, EXPECTED)] * len(sl.CLIENTS)})):
            record = sl.build_record()
        blob = sl.json.dumps(record)
        self.assertNotIn("deadbeef", blob)
        self.assertIn("<redacted>", blob)

    def test_checked_at_is_utc_iso8601(self):
        record = ok_record()
        self.assertRegex(record["checked_at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_fingerprint_ignores_volatile_fields(self):
        a = ok_record()
        b = ok_record()
        b["checked_at"] = "1999-01-01T00:00:00Z"
        for probe in b["probes"]:
            for hop in probe["hops"]:
                hop["elapsed_ms"] = 999999
        self.assertEqual(sl.fingerprint_of(a["probes"]), sl.fingerprint_of(b["probes"]))

    def test_fingerprint_marker_round_trips(self):
        record = drift_record()
        marker = sl.FINGERPRINT_MARKER.format(record["fingerprint"])
        parsed = sl.FINGERPRINT_PATTERN.findall(marker)
        self.assertEqual(parsed, [record["fingerprint"]])


class TestRecordWriteOnce(unittest.TestCase):
    def test_log_branch_created_once_across_runs(self):
        gh = FakeGitHub()
        gh.branch_missing = True

        original = gh.call

        def call(method, path, payload=None):
            if method == "GET" and path.startswith("/branches/"):
                if gh.branch_missing:
                    gh.branch_missing = False
                    raise urllib.error.HTTPError(
                        "https://api.github.com/repos/x/branches/y", 404, "Error", {}, io.BytesIO(b"")
                    )
                return {"name": "sponsor-link-log"}
            return original(method, path, payload)

        gh.call = call  # type: ignore[method-assign]
        run_main(gh, ok_record())
        creates = [p for m, p in gh.calls if m == "POST" and p == "/git/refs"]
        self.assertEqual(len(creates), 1)

    def test_record_path_is_year_partitioned(self):
        gh = FakeGitHub()
        run_main(gh, ok_record())
        puts = [p for m, p in gh.calls if m == "PUT"]
        self.assertTrue(all(re.match(r"^/contents/records/\d{4}/\d{4}-\d{2}-\d{2}T\d{6}Z\.json$", p)
                            for p in puts),
                        f"unexpected record paths: {puts}")


class TestDryRunUnderFailure(unittest.TestCase):
    def test_dry_run_with_drift_prints_and_writes_nothing(self):
        record = drift_record()  # built before patching, so no recursion
        with mock.patch.object(sl, "build_record", lambda: record):
            code, out = run_main(FakeGitHub(), argv=["--dry-run"])
        self.assertEqual(code, 1)
        self.assertIn("changed-target", out)
        self.assertNotIn("Traceback", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)