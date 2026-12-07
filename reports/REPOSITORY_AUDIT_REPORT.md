# Repository Audit Report — Mavenex Finance

- **Date/time:** 2026-12-06 04:05 (+05:00)
- **Audited:** `main` @ `f1d0d8d` (baseline commit), 23 tracked files
- **Method:** full manual inspection of every tracked file; programmatic verification where
  measurable; no changes made during the audit phase itself

## 1. Project identity (Agent 1)

Mavenex Finance is a **curated engineering resource collection** about billing/payments systems,
with community automation around it. It is not a deployed application: there is no server code,
no database, no frontend. The "software" surface is exactly two things:

1. The curated list (`README.md`) plus its assets and contribution system.
2. One Python service (`.github/sponsor_link.py`) plus the seven GitHub Actions workflows that
   run it and the project's QA pipeline.

## 2. Phase 3-A — Sponsor monitoring issue lifecycle (CONFIRMED DEFECT, fixed locally)

**Verification against the local implementation:** `GitHub.report()` opened an issue on drift,
commented when the evidence fingerprint changed, and — confirmed by reading the code and by two
failing tests — **never closed the issue when the link returned to the agreed destination**. A
recovered sponsor link therefore left a permanently open "stopped redirecting" issue.

**Correction implemented (local, uncommitted):**

- New `GitHub.close_issue()`: `PATCH /issues/{n}` with `state=closed`, `state_reason=completed`.
- `report()` now closes the open issue in both recovery paths (new evidence after recovery, and
  repeated-fingerprint recovery), returning the issue URL because the run did write to GitHub.
- Historical behaviour preserved: evidence records on `sponsor-link-log` are untouched; duplicate
  issues are still avoided via the issue marker; comments still only fire on fingerprint change.
- Regression tests: `test_recovery_after_new_evidence_closes_the_issue`,
  `test_recovery_with_identical_evidence_still_closes`,
  `test_repeated_drift_makes_no_duplicate_comment` — all pass after the fix.

## 3. Phase 3-B — Sponsorship policy and editorial independence (FINDING — recommendation only)

**What the repository currently says** (`.github/contributing.md`, "How can I force a link into
the list?"):

> "If your contribution has been declined, there is a way to bypass the curation rules. Purchase a
> sponsorship … and you get: your product, logo and link at the **top of this repository** …;
> a dedicated entry placed at the **top of the section** that matches your product …; a **waiver
> on the 💸 licensing marker**: your entry appears without the commercial-vendor tag."

**Assessment:** this is still live, intentional upstream policy text (inherited from
kdeldycke/awesome-billing, with the funding/slot links still pointing at the original author).
It grants paid sponsors preferential placement *and* exemption from the commercial-vendor
disclosure marker, which trades editorial independence and disclosure consistency for revenue.

**Recommendation (NOT implemented — awaiting owner approval, per the directive):**

1. Decide explicitly whether Mavenex Finance wants paid preferential placement at all.
2. If yes: keep placement, but **remove the 💸-waiver clause** — the marker exists so readers can
   tell commercial listings from independent curation; selling the waiver undermines every
   unmarked entry's credibility and the PR template/issue form that explain the marker.
3. Repoint the sponsorship purchase link at the MavenexFinance organization's own funding channel
   (currently `github.com/sponsors/kdeldycke`) or remove the mechanism.
4. Update the README sponsor slot, `.github/funding.yml` (already removed locally during the
   earlier rebrand workstream), and both contributing guides together.

**Resolution (owner-approved 2026-12-07, implemented):** recommendation 2 and 4 were adopted —
the 💸-waiver clause is deleted from both contribution guides; paid placement is retained,
required to be labelled as sponsored, and explicitly barred from waiving the inclusion criteria;
the purchase link now points at `github.com/sponsors/MavenexFinance` (the org's own funding
channel). The README sponsor slot and the Whop partner block are unchanged and remain
disclosed. Free curation and the marker system are untouched.

## 4. Phase 3-C — Documentation accuracy (verified; defects fixed)

| Claim audited | Finding | Action |
|---|---|---|
| FEATURES.md "277 curated entries" | Did not reproduce. Reproducible method: entry links outside the mdformat TOC = **228**; total list items outside TOC = 243; TOC itself = 49 navigation links. 277 = 228 + 49 — the old figure included the TOC. | **Fixed** — FEATURES.md now states 228 with the method documented |
| "assets directory contains seven files" | Confirmed: exactly 7 files, all referenced by the docs. | No change needed |
| "Instructions refer to translated README files" | Confirmed: `readme.*.md` is referenced in both contributing guides and the PR template, but **no translated README exists**; the only translation is `contributing.zh.md` (the Chinese contributing guide). | **Fixed** in 3 files (see register) |
| "README positioning may not describe a curated collection" | Partially true: the README banner carries the tagline "A Financial Solution for your business", which reads as a product/solution pitch; the body and About description do describe a curated list. | **Recommendation only** — tagline is a branding/editorial decision |

## 5. Phase 3-D — Workflow consistency (audited; stale paths fixed)

All seven workflows: SHA-pinned third-party actions (`kdeldycke/repomatic@a86e2f8a…` reusable
workflows, `actions/checkout@3d3c42e5…`, `astral-sh/setup-uv@68559e99…`), dependency cooldowns
(`NPM_CONFIG_MIN_RELEASE_AGE=7`, `UV_EXCLUDE_NEWER=1 week`), `persist-credentials: false` in the
one self-contained workflow.

**Confirmed defect:** `docs.yaml` triggered on six non-existent paths — `AGENTS.md`,
`changelog.md`, `citation.cff`, `docs/**`, `readme.*.md`, `uv.lock`. **Fixed:** triggers now list
only paths that exist (`.github/workflows/docs.yaml`, `LICENSE`, `README.md`, `pyproject.toml`,
`**/*.py`). Workflow, security settings and pins untouched.

**Reported, not changed (do-not-weaken assessment):** 6 of 7 workflows declare no top-level
`permissions: {}` and no `timeout-minutes` (the sponsor-link workflow has both). These are
reusable-workflow calls where repomatic manages scopes internally; hardening the callers is a
repomatic-compatibility decision for the maintainer, not a silent local change.

## 6. Phase 3-E — Contributor experience (findings + recommendations)

- `blank_issues_enabled: true` alongside the structured form allows unstructured intake that
  bypasses the licensing-marker and affiliation disclosures. **Recommendation:** set to `false`
  (one-line change, maintainer decision).
- Issue form, PR template and both contributing guides are otherwise consistent with the actual
  repository after this workstream's translation-reference fixes.
- Bilingual coverage: contributing guides EN/ZH in sync after the fix; no translated README.
- Duplicate handling is guideline-based (search before submitting) plus duplicate-check
  checklists; automated duplicate detection is absent. **Recommendation:** leave as-is unless
  volume grows.

## Issue register summary

| ID | Finding | Severity | Status |
|----|---------|----------|--------|
| A-1 | Sponsor monitor never closes issue on recovery | High | Fixed (local) |
| A-2 | Unhandled KeyError crash when GITHUB_TOKEN absent | Medium | Fixed (local) |
| C-1 | FEATURES.md entry count 277 → 228 | Medium (docs) | Fixed (local) |
| C-2 | Stale `readme.*.md` translation references ×3 files | Low | Fixed (local) |
| D-1 | docs.yaml triggers on 6 non-existent paths | Low | Fixed (local) |
| B-1 | Paid sponsorship grants placement + 💸-marker waiver | Governance | **Fixed (local, owner-approved 2026-12-07)** — see §3 resolution |
| C-3 | Tagline reads as product pitch, not curated collection | Editorial | Recommendation only |
| D-2 | 6/7 workflows lack top-level permissions/timeout | Low | Recommendation only |
| E-1 | blank_issues_enabled: true | Low | Recommendation only |