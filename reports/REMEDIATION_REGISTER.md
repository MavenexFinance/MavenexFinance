# Remediation Register — Mavenex Finance

- **Date/time:** 2026-12-06 04:05 (+05:00)
- **Baseline:** `main` @ `f1d0d8d` (clean tree)
- **Policy:** all remediation is local and **uncommitted** — committing/pushing requires owner
  approval per the directive. `git status --short` shows the complete change set.

| ID | Description | Severity | Evidence | Root cause | Correction | Files | Tests | Status |
|----|-------------|----------|----------|------------|------------|-------|-------|--------|
| R-1 | Monitor never closed its issue after the sponsor link recovered | High | Code read of `GitHub.report()`; tests `test_recovery_*` failed with `closed == []` | `report()` returned immediately after commenting; no PATCH path existed | Added `GitHub.close_issue()` (PATCH state=closed, reason=completed); `report()` closes on both recovery paths (new evidence and repeated fingerprint); docstring updated | `.github/sponsor_link.py` | 2 new tests, pass | **Implemented (local)** |
| R-2 | Unhandled `KeyError` crash when `GITHUB_TOKEN` missing | Medium | Test `test_missing_credentials_fails_cleanly` errored with a traceback | `GitHub.from_environment()` called unguarded in `main()` | Guarded construction; missing credential becomes a recorded failure with exit 1, no traceback | `.github/sponsor_link.py` | 1 new test, passes | **Implemented (local)** |
| R-3 | FEATURES.md published 277 entries; real count 228 | Medium (docs) | Reproducible count: 228 entry links outside the mdformat TOC (243 list items incl. 15 unlinked notes; TOC = 49 links); 277 = 228 + 49 | Original count included the auto-generated TOC | FEATURES.md now states 228 and documents the counting method | `FEATURES.md` | Verifier script reproduces counts | **Implemented (local)** |
| R-4 | Stale `readme.*.md` translation references (no translated README exists) | Low | Tree contains only `README.md` + `contributing.zh.md` | Inherited upstream text assuming README translations | All three files now reference the actual translation pair (`contributing.md` ↔ `contributing.zh.md`) | `.github/contributing.md`, `.github/contributing.zh.md`, `.github/pull_request_template.md` | Manual verify via `git diff` | **Implemented (local)** |
| R-5 | `docs.yaml` triggered on 6 non-existent paths | Low | `AGENTS.md`, `changelog.md`, `citation.cff`, `docs/**`, `readme.*.md`, `uv.lock` absent from tree | Inherited repomatic template defaults | Trigger path list replaced with existing paths only; pins/permissions untouched | `.github/workflows/docs.yaml` | YAML re-validates (9/9) | **Implemented (local)** |
| R-6 | Sponsorship policy sold preferential placement **and** a 💸-marker waiver | Governance (owner-approved 2026-12-07) | `.github/contributing.md` / `.github/contributing.zh.md` "How can I force a link into the list?" | Inherited upstream policy | Marker-waiver clause removed in both guides; paid placement retained and now required to be labelled as sponsored; every commercial vendor keeps 💸, sponsored or not; inclusion criteria unchanged; purchase link repointed at the MavenexFinance org | `.github/contributing.md`, `.github/contributing.zh.md`, `FEATURES.md` | Both guides edited; verified by diff review and consistency check | **Implemented (local)** |
| R-7 | No automated tests existed | — | Baseline tree had no tests | — | New isolated suite: 23 tests, fully mocked (no network/DNS/TLS/GitHub) | `tests/test_sponsor_link.py` (new) | Suite passes (23/23) | **Implemented (local)** |

## Changed-file list (complete, from `git status --short`)

```
 M .github/contributing.md
 M .github/contributing.zh.md
 M .github/pull_request_template.md
 M .github/sponsor_link.py
 M .github/workflows/docs.yaml
 M FEATURES.md
?? tests/
?? reports/
```

No unrelated file was modified; no pre-existing user change was touched (baseline tree was
clean).

## Rejected changes (evidence-based)

- Removing or weakening any workflow to silence the stale-path warnings — only the path list of
  `docs.yaml` was corrected; pins, permissions, cooldowns untouched.
- Re-pointing the sponsor destination — `EXPECTED_LOCATION` unchanged.
- Rewriting the sponsorship policy text — **reversed on 2026-12-07: owner approved R-6**, which was then implemented (waiver removed, labelled placement retained, criteria preserved).
- Disabling blank issues, adding workflow timeouts/permissions — reported as recommendations.
- Installing lychee/typos/gitleaks/awesome-lint — requires approval; not executed.