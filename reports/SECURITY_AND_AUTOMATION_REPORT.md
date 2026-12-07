# Security and Automation Report — Mavenex Finance

- **Date/time:** 2026-12-06 04:05 (+05:00)
- **Scope:** all seven workflows, `.github/sponsor_link.py`, template files, repository hygiene
- **No external GitHub writes occurred** during this audit; nothing was executed remotely.

## 1. Workflow inventory

| Workflow | Triggers | Third-party pin | Concurrency | Timeout | Secrets passed (names only) |
|----------|----------|-----------------|-------------|---------|------------------------------|
| `lint.yaml` | push→main (non-image paths), PR (excl. release branches) | repomatic `a86e2f8a…` v8.1.0 | — | — | CLOUDFLARE_API_TOKEN, CLOUDFLARE_R2_ACCESS_KEY_ID, CLOUDFLARE_R2_SECRET_ACCESS_KEY, REPOMATIC_NOTIFICATIONS_PAT, REPOMATIC_PAT, VIRUSTOTAL_API_KEY |
| `docs.yaml` | push→main (existing paths only after fix), monthly cron `43 6 15 * *`, manual | repomatic `a86e2f8a…` v8.1.0 | — | — | CLOUDFLARE_* (3) |
| `sponsor-link.yaml` | daily cron `17 7 * * *`, push→script, manual | self-contained; `actions/checkout@3d3c42e5…` v7.0.1, `astral-sh/setup-uv@68559e99…` v10.3.3 | group `${{ github.workflow }}-${{ github.ref }}`, cancel-in-progress false | 15 min | GITHUB_TOKEN (workflow token) |
| `labels.yaml` | push→main, PR opened, issue opened | repomatic `a86e2f8a…` v8.1.0 | — | — | — |
| `autofix.yaml` | push→main, PR | repomatic `a86e2f8a…` v8.1.0 | — | — | (inherits env) |
| `autolock.yaml` | schedule | repomatic `a86e2f8a…` v8.1.0 | — | — | — |
| `cancel-runs.yaml` | push, PR | repomatic `a86e2f8a…` v8.1.0 | — | — | — |

All pins are immutable commit SHAs with human-readable version comments — supply-chain posture is
good. Cooldowns (`NPM_CONFIG_MIN_RELEASE_AGE=7`, `UV_EXCLUDE_NEWER=1 week`) configured.

## 2. Findings — severity classified

### Confirmed (fixed locally)

| ID | Finding | Severity | Fix |
|----|---------|----------|-----|
| S-1 | `sponsor_link.py` `GitHub.from_environment()` raised an unhandled `KeyError` when `GITHUB_TOKEN`/`GITHUB_REPOSITORY` were absent — workflow crash with a raw traceback in logs | Medium | Credential load is now guarded; clean failure message, exit 1, no traceback (test: `test_missing_credentials_fails_cleanly`) |
| S-2 | Monitor issue stayed open forever after link recovery (stale false-alarm) | High | `close_issue()` + `report()` recovery paths (tests: 2 recovery tests) |

### Confirmed weaknesses — reported, intentionally not changed

| ID | Finding | Severity | Rationale for not changing unilaterally |
|----|---------|----------|------------------------------------------|
| W-1 | 6/7 workflows have no top-level `permissions: {}` and no `timeout-minutes` | Low–Medium | These are repomatic reusable-workflow callers; the shared library manages its own scopes. Restricting callers is a repomatic-compatibility decision |
| W-2 | 4 workflow files pass Cloudflare/R2 and repomatic secrets to the shared library by name; if the org never configures them the runs fail by design (design signal, not a leak) | Info | Secret values never appear in the repo (verified); nothing to remediate locally |
| W-3 | `blank_issues_enabled: true` allows unstructured intake bypassing the affiliation/licensing disclosures | Low | Governance/config decision for the maintainer |

### Potential risks (no confirmed exploit)

| ID | Risk | Notes |
|----|------|-------|
| P-1 | Reusable workflows pinned to a **third-party** repo (kdeldycke/repomatic) — an upstream compromise would flow into this repo's CI | Mitigations present (SHA pin + cooldown). Long-term: vendor the workflows or repoint to an org-controlled copy after review |
| P-2 | Daily sponsor monitor writes to the issue tracker using the default `GITHUB_TOKEN`; a buggy detector could spam issues | Fingerprint de-duplication + marker comments already prevent duplicates; closing behaviour now prevents stale alarms |
| P-3 | Link-rich README is a phishing-surface if the list is ever edited carelessly | `pyproject.toml` lychee config exists but lychee is not installed locally; recommend a CI schedule once approved |

## 3. sponsor_link.py security review (line-by-line, post-fix)

| Property | Status |
|----------|--------|
| Credentials read from environment only (`GITHUB_TOKEN`, `GITHUB_REPOSITORY`, `GITHUB_API_URL`, `GITHUB_SERVER_URL`, `GITHUB_STEP_SUMMARY`) | Verified — no literal secrets |
| Secrets in stdout / job summary / issue bodies | Verified absent (test: `test_no_secret_in_step_output`, `test_report_contains_no_credentials`) |
| Cookie redaction in recorded evidence (`Set-Cookie: <redacted>`) | Verified (test: `test_evidence_redacts_cookies`) |
| Redirect following bounded (MAX_HOPS=10), timeout 20s, retries 3×30s | Verified (tests 6–8) |
| Identity/user-agent honesty — monitor identifies itself as `MavenexFinance-sponsor-link-monitor/1` with project URL | Verified |
| Dry-run mode performs no writes | Verified (test: `test_dry_run_never_touches_github`) |
| GitHub API failures handled without data loss (records still probe; failures reported; exit 1) | Verified (test: `test_github_write_failure_is_handled`) |
| Expected destination hardcoded, not sponsor-controlled | Verified — only an owner-approved change may alter `EXPECTED_LOCATION` |

## 4. Secret-scan evidence

Pattern scan (GitHub tokens/PATs, AWS keys, Slack tokens, JWTs, PEM blocks) across all tracked
text files: **0 hits**. The only credential-shaped strings are environment variable *names*.