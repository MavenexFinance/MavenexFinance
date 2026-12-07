# Local Testing Report — Mavenex Finance

- **Date/time:** 2026-12-06 04:05 (+05:00)
- **Branch / commit at test time:** `main` @ `f1d0d8d` (baseline; remediation in progress, uncommitted)
- **Environment:** Windows, Python 3.14.3, Node 24.14.0, git 2.56.1, PyYAML 6.0.3

## Phase 1 — Local preview (localhost only)

**Method chosen:** Python stdlib static server — no framework, no backend, no database, nothing
installed. Bound to loopback only; not exposed beyond localhost.

**Startup command:**

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory "D:\Mavenex Finance"
```

**Local URL:** http://127.0.0.1:8765/README.md  (directory listing at http://127.0.0.1:8765/)

**Verification results (actual fetches):**

| Request | Result |
|---------|--------|
| `GET /README.md` | 200, 77 168 bytes |
| `GET /assets/mavenex-finance-header.jpg` | 200, 82 924 bytes |
| `GET /LICENSE` | 200 |

**Shutdown:** server process stopped by PID after the checks (no lingering process).

**Rendering limitation (reported, not claimed):** the stdlib server serves raw Markdown source.
No GitHub-style renderer is available offline (python `markdown` module not installed; installing
one requires approval per the directive). Structural rendering checks were therefore performed
programmatically instead (below); browser visual verification was not possible and is **not**
claimed.

## Phase 2 — Full repository QA

Each check was executed locally; classification follows the directive's four categories.

| # | Check | Command | Exit | Classification |
|---|-------|---------|------|----------------|
| 1 | README structural verification (entries, anchors, refs, assets) | `python D:\UBOS\.temp\opencode\mvnx_verify.py` | 0 | **Validated** — PASS. 228 entry links (243 list items incl. 15 unlinked notes; TOC's 49 links excluded), 0 broken anchors, 1 relative ref resolves, 7/7 assets referenced, 0 missing |
| 2 | Python syntax, sponsor monitor | `python -m py_compile .github/sponsor_link.py` | 0 | **Validated** — PASS |
| 3 | YAML syntax, all workflows + templates | `python -c "yaml.safe_load(...)"` over 9 files | 0 | **Validated** — 9/9 parse |
| 4 | Secret-value scan (GitHub/AWS/Slack/JWT/PEM patterns across 9 tracked text files) | `Select-String` | 0 hits | **Validated** — no credential values in repo |
| 5 | Line-ending consistency | `git ls-files --eol` | 0 | **Validated** — index LF everywhere; CRLF only in Windows working copies |
| 6 | awesome-lint | `npx awesome-lint` | — | **Not executed — tool unavailable offline; installing requires approval** |
| 7 | lychee link check (per `pyproject.toml`) | — | — | **Not executed — tool not installed** |
| 8 | typos spelling check (per `pyproject.toml`) | — | — | **Not executed — tool not installed** |
| 9 | gitleaks secret scan (per `pyproject.toml`) | — | — | **Not executed — tool not installed**; check 4 covers the same class of risk locally |

No network-dependent check was executed: no external hosts were contacted. No lint rule was
changed to hide a failure.

## Phase 4 — Sponsor monitor test suite (new)

| Item | Result |
|------|--------|
| File | `tests/test_sponsor_link.py` (23 tests, stdlib `unittest`, all I/O mocked) |
| Command | `python -m unittest discover -s tests` |
| Run 1 (against unfixed code) | `FAILED (failures=7, errors=4)` — recovery-close ×2, missing-credentials, plus 9 test-harness defects found and corrected |
| Run 2 (test harness fixed, code unfixed) | `FAILED (failures=5)` — remaining failures were the 2 real defects + 3 harness issues |
| Final run (after remediation) | `Ran 23 tests … OK` (also passes with `-W error::ResourceWarning`, exit 0) |

All 15 directive scenarios are covered: expected destination, unexpected destination, no redirect,
HTTP 4xx, HTTP 5xx, DNS/connection failure, redirect loop, chain over limit, per-user-agent
differences (cloaking), repeated identical evidence, changed evidence, recovery after failure,
GitHub API write failure, missing credentials, dry-run.