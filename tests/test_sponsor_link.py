#!/usr/bin/env python3
"""Isolated regression tests for .github/sponsor_link.py.

Everything is mocked: no network, no DNS, no TLS, no GitHub API, no secrets.
Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import atexit
import contextlib
import email.message
import io
import os
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / ".github"))

import sponsor_link as sl  # noqa: E402

# No test ever needs a real 30-second backoff.
_SLEEP_PATCH = mock.patch.object(sl.time, "sleep", lambda s: None)
_SLEEP_PATCH.start()
atexit.register(_SLEEP_PATCH.stop)

EXPECTED = sl.EXPECTED_LOCATION
SPONSOR_URL = sl.SPONSOR_LINK


# ---------------------------------------------------------------------------
# Fake HTTP layer
# ---------------------------------------------------------------------------

class FakeHeaders(email.message.Message):
    def get_content_type(self) -> str:  # type: ignore[override]
        return self.get("Content-Type", "text/html").split(";")[0]


class FakeResponse:
    """Minimal context-manager response object."""

    def __init__(self, status: int, location: str | None = None, body: bytes = b"<title>x</title>"):
        self.status = status
        self.reason = "OK" if status < 400 else "Error"
        self.headers = FakeHeaders()
        if location is not None:
            self.headers["Location"] = location
        self.headers["Content-Type"] = "text/html"
        self._body = body

    def read(self, limit: int = -1) -> bytes:
        return self._body[:limit] if limit and limit > 0 else self._body

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *exc) -> bool:
        return False


class FakeOpener:
    """Answers requests according to a per-URL queue of responses/exceptions."""

    def __init__(self, script: dict[str, list] | None = None):
        self.script = script or {}
        self.requests: list[str] = []

    def open(self, request, timeout: int | None = None):  # noqa: ANN001
        self.requests.append(request.full_url)
        queue = self.script.get(request.full_url)
        if not queue:
            raise OSError(f"no scripted response for {request.full_url}")
        response = queue.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def http_error(code: int, url: str = SPONSOR_URL) -> urllib.error.HTTPError:
    """A closed-over HTTPError; the BytesIO fp keeps addinfourl from opening a temp file."""
    return urllib.error.HTTPError(url, code, "Error", {}, io.BytesIO(b""))


def patched_module(opener: FakeOpener):
    """Patch every network/side-effecting dependency of the module."""
    return mock.patch.multiple(
        sl,
        PROBE_OPENER=opener,
        SPONSOR_LINK=SPONSOR_URL,
        resolve=lambda host: {"host": host, "addresses": ["203.0.113.10"]},
        certificate=lambda host: {
            "host": host, "tls_version": "TLSv1.3",
            "sha256": "ab" * 32, "issuer": {"organizationName": "Test CA"},
            "not_before": "2026-01-01", "not_after": "2027-01-01",
            "serial_number": "1", "subject_alt_names": [host],
        },
    )


def one_hop(status: int, location: str | None) -> FakeOpener:
    """One response per client, since build_record() probes every client."""
    return FakeOpener({SPONSOR_URL: [FakeResponse(status, location)] * len(sl.CLIENTS)})


def desktop_client() -> sl.Client:
    return sl.CLIENTS[0]


# ---------------------------------------------------------------------------
# Fake GitHub API
# ---------------------------------------------------------------------------

class FakeGitHub(sl.GitHub):
    """Records every call; serves canned issue/comment/branch data."""

    def __init__(self):
        super().__init__(token="test-token", repository="MavenexFinance/MavenexFinance",
                         api_url="https://api.github.com", server_url="https://github.com")
        self.calls: list[tuple[str, str]] = []
        self.issues: list[dict] = []            # open monitor issues
        self.comments: dict[int, list[str]] = {}
        self.closed: list[int] = []
        self.next_number = 100
        self.fail_writes = False

    def call(self, method: str, path: str, payload: dict | None = None):
        self.calls.append((method, path))
        if self.fail_writes and method in ("POST", "PATCH", "PUT"):
            raise http_error(500, f"https://api.github.com/repos/x{path}")
        if method == "GET" and path.startswith("/branches/"):
            raise http_error(404, f"https://api.github.com/repos/x{path}")
        if method == "GET" and path.startswith("/issues?state=open"):
            return self.issues
        if method == "GET" and "/comments" in path:
            number = int(path.split("/issues/")[1].split("/")[0])
            return [{"body": b} for b in self.comments.get(number, [])]
        if method == "POST" and path == "/issues":
            self.next_number += 1
            issue = {
                "number": self.next_number,
                "html_url": f"https://github.com/MavenexFinance/MavenexFinance/issues/{self.next_number}",
                "body": (payload or {}).get("body", ""),
            }
            self.issues.append(issue)
            return issue
        if method == "PATCH" and path.startswith("/issues/"):
            number = int(path.split("/")[2])
            self.closed.append(number)
            return {"html_url": f"https://github.com/x/issues/{number}"}
        if method == "POST" and "/comments" in path:
            number = int(path.split("/issues/")[1].split("/")[0])
            self.comments.setdefault(number, []).append((payload or {}).get("body", ""))
            return {"html_url": "https://github.com/x/issues/1#comment"}
        if method == "POST" and path == "/git/trees":
            return {"sha": "tree-sha"}
        if method == "POST" and path == "/git/commits":
            return {"sha": "commit-sha"}
        if method == "POST" and path == "/git/refs":
            return {"ref": "refs/heads/sponsor-link-log"}
        if method == "PUT" and path.startswith("/contents/"):
            return {"content": {"html_url": "https://github.com/x/records/rec.json"}}
        raise AssertionError(f"unexpected call: {method} {path}")


def fake_github_env() -> dict[str, str]:
    return {
        "GITHUB_TOKEN": "fake-token-not-a-secret",
        "GITHUB_REPOSITORY": "MavenexFinance/MavenexFinance",
    }


def run_main(gh: FakeGitHub, record: dict | None = None,
             argv: list[str] | None = None) -> tuple[int, str]:
    """Run sl.main() end-to-end against a FakeGitHub; return (exit code, output)."""
    buf = io.StringIO()
    patches = [
        mock.patch.dict(os.environ, fake_github_env()),
        mock.patch.object(sl.GitHub, "from_environment", classmethod(lambda cls: gh)),
        mock.patch.object(sl, "write_step_summary", lambda text: None),
        mock.patch.object(sys, "argv", ["sponsor_link.py", *(argv or [])]),
        contextlib.redirect_stdout(buf),
    ]
    if record is not None:
        patches.append(mock.patch.object(sl, "build_record", lambda: record))
    with contextlib.ExitStack() as stack:
        for p in patches:
            stack.enter_context(p)
        code = sl.main()
    return code, buf.getvalue()


# ---------------------------------------------------------------------------
# 1-8: verdict classification and redirect forensics
# ---------------------------------------------------------------------------

class TestVerdictClassification(unittest.TestCase):
    def test_01_expected_destination_is_agreed(self):
        with patched_module(one_hop(301, EXPECTED)):
            record = sl.build_record()
        self.assertEqual(record["probes"][0]["outcome"], sl.AGREED)
        self.assertEqual(record["verdict"], "ok")
        self.assertEqual(record["probes"][0]["hops"][0]["location"], EXPECTED)

    def test_02_unexpected_destination_is_changed_target(self):
        with patched_module(one_hop(301, "https://evil.example/redirect")):
            record = sl.build_record()
        self.assertEqual(record["probes"][0]["outcome"], sl.CHANGED_TARGET)
        self.assertEqual(record["verdict"], "changed")

    def test_03_no_redirect_is_no_redirect(self):
        with patched_module(one_hop(200, None)):
            record = sl.build_record()
        self.assertEqual(record["probes"][0]["outcome"], sl.NO_REDIRECT)
        self.assertEqual(record["verdict"], "changed")

    def test_04_http_4xx_classifies_no_redirect(self):
        self.assertEqual(sl.classify({"status": 404}), sl.NO_REDIRECT)

    def test_05_http_5xx_classifies_server_error(self):
        with patched_module(one_hop(503, None)):
            self.assertEqual(sl.classify({"status": 503}), sl.SERVER_ERROR)

    def test_06_network_failure_retries_and_reports_network_error(self):
        opener = FakeOpener({SPONSOR_URL: [OSError("dns down")] * sl.ATTEMPTS})
        with patched_module(opener):
            record = sl.build_record()
        probe = record["probes"][0]
        self.assertEqual(probe["outcome"], sl.NETWORK_ERROR)
        self.assertEqual(probe["attempts"], sl.ATTEMPTS)
        self.assertEqual(len(probe["errors"]), sl.ATTEMPTS)

    def test_07_redirect_loop_is_bounded(self):
        a, b = "https://a.example/", "https://b.example/"
        opener = FakeOpener({
            SPONSOR_URL: [FakeResponse(302, a)],
            a: [FakeResponse(302, b)] * 30,
            b: [FakeResponse(302, a)] * 30,
        })
        with patched_module(opener):
            hops = sl.follow(desktop_client())
        self.assertLessEqual(len(hops), sl.MAX_HOPS)

    def test_08_chain_over_limit_is_truncated(self):
        urls = {SPONSOR_URL: [FakeResponse(302, "https://h0.example/")]}
        urls.update({f"https://h{i}.example/": [FakeResponse(302, f"https://h{i + 1}.example/")]
                     for i in range(20)})
        with patched_module(FakeOpener(urls)):
            hops = sl.follow(desktop_client())
        self.assertEqual(len(hops), sl.MAX_HOPS)

    def test_evidence_redacts_cookies(self):
        resp = FakeResponse(200)
        resp.headers["Set-Cookie"] = "session=secret-value"
        cookie = dict(sl.recorded_headers(resp.headers))["Set-Cookie"]
        self.assertNotIn("secret-value", cookie)
        self.assertIn("<redacted>", cookie)


# ---------------------------------------------------------------------------
# 9: client cloaking detection
# ---------------------------------------------------------------------------

class TestCloaking(unittest.TestCase):
    def test_09_different_answers_per_client_changes_verdict(self):
        per_client = {}
        for client in sl.CLIENTS:
            if client.label == "monitor":
                per_client[client] = [FakeResponse(301, EXPECTED)]
            else:
                per_client[client] = [
                    FakeResponse(301, "https://elsewhere.example/"),
                    FakeResponse(200, None),  # the destination browsers land on
                ]

        class RoutingOpener(FakeOpener):
            def open(self, request, timeout=None):  # noqa: ANN001
                ua = request.headers.get("User-agent", "")
                client = next(c for c in sl.CLIENTS
                              if dict(c.headers)["User-Agent"] == ua)
                return per_client[client].pop(0)

        with patched_module(RoutingOpener()):
            record = sl.build_record()
        self.assertEqual(record["verdict"], "changed")
        outcomes = {p["client"]: p["outcome"] for p in record["probes"]}
        self.assertEqual(outcomes["monitor"], sl.AGREED)
        self.assertEqual(outcomes["desktop browser"], sl.CHANGED_TARGET)
        self.assertEqual(outcomes["mobile browser"], sl.CHANGED_TARGET)


# ---------------------------------------------------------------------------
# 10-11: fingerprint stability and change detection
# ---------------------------------------------------------------------------

class TestFingerprints(unittest.TestCase):
    def _probes(self) -> list[dict]:
        with patched_module(one_hop(301, EXPECTED)):
            return sl.build_record()["probes"]

    def test_10_identical_evidence_same_fingerprint(self):
        self.assertEqual(sl.fingerprint_of(self._probes()),
                         sl.fingerprint_of(self._probes()))

    def test_11_changed_evidence_different_fingerprint(self):
        with patched_module(one_hop(301, "https://other.example/")):
            bad = sl.build_record()["probes"]
        self.assertNotEqual(sl.fingerprint_of(self._probes()), sl.fingerprint_of(bad))


# ---------------------------------------------------------------------------
# 10b, 12-13: issue lifecycle through the real report() logic
# ---------------------------------------------------------------------------

class TestIssueLifecycle(unittest.TestCase):
    @staticmethod
    def _record(ok: bool = True) -> dict:
        if ok:
            with patched_module(one_hop(301, EXPECTED)):
                return sl.build_record()
        with patched_module(one_hop(301, "https://drifted.example/")):
            return sl.build_record()

    def test_drift_opens_a_single_issue(self):
        drifted = self._record(ok=False)
        gh = FakeGitHub()
        code, _out = run_main(gh, drifted)
        self.assertEqual(code, 1)
        self.assertEqual(len(gh.issues), 1)
        self.assertEqual(gh.closed, [])

    def test_recovery_after_new_evidence_closes_the_issue(self):
        drifted = self._record(ok=False)
        gh = FakeGitHub()
        run_main(gh, drifted)
        number = gh.issues[0]["number"]
        run_main(gh, self._record(ok=True))
        self.assertEqual(gh.closed, [number],
                         "monitor must close the issue once the sponsor link recovers")

    def test_recovery_with_identical_evidence_still_closes(self):
        drifted = self._record(ok=False)
        gh = FakeGitHub()
        run_main(gh, drifted)
        number = gh.issues[0]["number"]
        gh.comments[number] = [sl.FINGERPRINT_MARKER.format(drifted["fingerprint"])]

        # identical drift again: no duplicate comment, still open
        run_main(gh, drifted)
        self.assertEqual(len(gh.comments[number]), 1)
        self.assertEqual(gh.closed, [])

        # recovery while the fingerprint repeats: must still close
        recovered = self._record(ok=True)
        recovered["fingerprint"] = drifted["fingerprint"]
        run_main(gh, recovered)
        self.assertEqual(gh.closed, [number])

    def test_repeated_drift_makes_no_duplicate_comment(self):
        drifted = self._record(ok=False)
        gh = FakeGitHub()
        run_main(gh, drifted)
        run_main(gh, drifted)
        self.assertEqual(len(gh.issues), 1)
        self.assertEqual(gh.comments.get(gh.issues[0]["number"], []), [])

    def test_github_write_failure_is_handled(self):
        gh = FakeGitHub()
        gh.fail_writes = True
        code, out = run_main(gh, self._record(ok=True))
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", out)
        self.assertIn("failed", out)

    def test_no_secret_in_step_output(self):
        gh = FakeGitHub()
        with patched_module(one_hop(301, EXPECTED)):
            code, out = run_main(gh)
        self.assertIn(code, (0, 1))
        self.assertNotIn("fake-token-not-a-secret", out)


# ---------------------------------------------------------------------------
# 14-15: main() entry-point behaviour
# ---------------------------------------------------------------------------

class TestMainEntryPoint(unittest.TestCase):
    def _run_main(self, argv: list[str], env: dict) -> tuple[int, str]:
        buf = io.StringIO()
        with mock.patch.dict(os.environ) as m:
            m.clear()
            m.update(env)
            with mock.patch.object(sl, "write_step_summary", lambda t: None), \
                 mock.patch.object(sys, "argv", ["sponsor_link.py", *argv]), \
                 contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                code = sl.main()
        return code, buf.getvalue()

    def test_dry_run_never_touches_github(self):
        with patched_module(one_hop(301, EXPECTED)):
            code, out = self._run_main(["--dry-run"], fake_github_env())
        self.assertEqual(code, 0)
        self.assertIn("verdict `ok`", out)
        self.assertNotIn("Traceback", out)

    def test_dry_run_exit_code_reflects_drift(self):
        with patched_module(one_hop(301, "https://drift.example/")):
            code, _ = self._run_main(["--dry-run"], fake_github_env())
        self.assertEqual(code, 1)

    def test_missing_credentials_fails_cleanly(self):
        with patched_module(one_hop(301, EXPECTED)):
            code, out = self._run_main([], {})
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", out,
                         "a missing token must be a clean failure, not a crash")
        self.assertIn("GITHUB_TOKEN", out)

    def test_absent_link_is_a_noop(self):
        with mock.patch.object(sl, "README_PATH", Path(__file__)):
            code, out = self._run_main(["--dry-run"], fake_github_env())
        self.assertEqual(code, 0)
        self.assertIn("nothing to check", out)


# ---------------------------------------------------------------------------
# Report rendering: no sensitive material
# ---------------------------------------------------------------------------

class TestReportRendering(unittest.TestCase):
    def test_report_contains_no_credentials(self):
        with patched_module(one_hop(301, EXPECTED)):
            record = sl.build_record()
        text = sl.render_report(record, "https://example/rec.json")
        for banned in ("fake-token", "session=", "Authorization", "Bearer"):
            self.assertNotIn(banned, text)


if __name__ == "__main__":
    unittest.main(verbosity=2)