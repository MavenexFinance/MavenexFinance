# Phase 2 QA & Release Readiness Report — Mavenex Finance

- **Date:** 2026-12-07
- **Baseline confirmed before any work:** `git status` clean; `HEAD = 4f1099e5a24581adac21b5852420178bbd606d91` (matches the mandated baseline); `origin = https://github.com/MavenexFinance/MavenexFinance.git`
- **Constraints honoured:** no commit, no push, no remote change, no workflow trigger, no redesign, no application functionality added. Tool installation was approved by the owner and executed locally (winget + npx); no project dependency changed.
- **Uncommitted artefacts from this cycle** (awaiting commit approval): `tests/test_sponsor_link_phase2.py`, `reports/PHASE2_QA_REPORT.md`, and the `FEATURES.md` spelling fix (WP1-1).

---

## WP1 — QA tooling: EXECUTED (all four tools)

Installed with owner approval: typos 1.53.0 (`Crate-CI.Typos`), lychee 0.24.2 (`lycheeverse.lychee`),
gitleaks 8.30.1 (`Gitleaks.Gitleaks`), awesome-lint (npx). No project dependencies touched.

| Tool | Config honoured | Command | Result |
|------|----------------|---------|--------|
| **typos** | `pyproject.toml [tool.typos]` | `typos` | **5 errors → fixed → exit 0** (see WP1-1) |
| **lychee** | `pyproject.toml [tool.lychee]` (`--config pyproject.toml` accepted) | `lychee --config pyproject.toml README.md .github/contributing.md .github/contributing.zh.md .github/pull_request_template.md FEATURES.md` | 406 links checked: 357 OK, 6 errors, 5 timeouts, 38 excluded, 49 redirects — classified below |
| **gitleaks** | default rules (history scan) | `gitleaks git "D:\Mavenex Finance" --redact` | **546 commits scanned, `no leaks found`**, exit 0 |
| **awesome-lint** | defaults | `npx awesome-lint@latest` | **1 error** (missing `awesome` GitHub topic — WP5 P1-2), **1 warning** (false positive — WP5 P2-5) |

### WP1-1 — typos defect (VERIFIED, FIXED locally)

typos flagged 5 occurrences in `FEATURES.md` §3 (line 107): my own prose quoted the typos
dictionary's correction pairs using their uncorrected spelling, which the config forces to the
corrected forms — i.e. the repo's own configured spell-checker failed on committed content. The
line was reworded so it names only the corrected forms; `typos` now exits 0 on the full tree
**and** on the untracked `tests/` + `reports/`. The fix is local, pending commit approval.

### WP1-2 — lychee findings, classified (evidence-based, no guessing)

| Class | URLs | Evidence | Verdict |
|-------|------|----------|---------|
| **Genuinely broken** | `avalara.com/vatlive/en/global-vat-gst-on-digital-e-services.html` (README Taxes) | 404 from three independent clients (code-mode fetch: `title "404 \| Avalara"` after redirect to `/us/en/…`; server-side fetch 404; PowerShell 404). lychee's single check passed — edge-cache variance | **P1-1: verified broken link** |
| Environmental block (local egress resets these hosts) | `developer.apple.com` ×2 | Local: `os error 10054`; **server-side fetch of the same URL returns the full 200 page** → not a content defect | Not a defect |
| Bot/TLS protection | `tomtunguz.com` ×2 | forcibly-closed locally *and* transport error server-side (non-browser TLS fingerprint) | Not a defect; re-verify from a CI runner |
| Bot challenge | `openlibrary.org/isbn/*` ×4 | lychee timeouts after redirect to `verify_human` | Not a defect; consider archive.org fallback link or a pyproject exclude |
| Slow/host down | `webee.technion.ac.il` PDF ×1 | request timed out | Not a defect; re-check later |
| Documentation PDFs | `web.stanford.edu/class/cs349d/*.pdf` ×2 | forcibly-closed locally; stanford.edu is up | Not a defect |

**Separate lychee consideration (P2-2):** when tests are passed as inputs, lychee flags the mock
URLs inside the test fixtures (`api.github.com/repos/x{path}`, `example/rec.json`, `h/`, `127.0.0.1:8765`,
`github.com/x/issues/{number}`…) — 12+ findings. These are intentional test doubles, not content.
If repomatic's CI lychee step scans the whole tree, it would fail on them. Recommendation: scope
lychee to documentation inputs (README + guides + FEATURES) in the repo's own config usage, or add
fixture exclusions — decision for the maintainer.

---

## WP2 — Sponsor monitor: INDEPENDENTLY REVIEWED AND EXTENDED

- **New suite:** `tests/test_sponsor_link_phase2.py` — 12 tests, fully mocked; no GitHub issue was
  created, modified or closed; no external network call.
- **Combined result:** `python -m unittest discover -s tests` → **Ran 35 tests … OK** (23 committed
  + 12 new); also OK under `python -W error::ResourceWarning`.

New coverage beyond Phase 1: GitHub API 429 on evidence write and on comments (clean failure, exit
1, no traceback), 403 while closing during recovery (no half-closed state), comment failure during
recovery (close correctly not attempted — verify the comment→close ordering), credential/cookie
redaction inside stored evidence, fingerprint stability against volatile fields (elapsed time,
checked_at), ISO-8601 UTC timestamps, fingerprint marker round-trip, log-branch created exactly
once, year-partitioned record paths, dry-run under drift.

**Review conclusions:** the monitor is sound — bounded redirects, timeouts, identity-honest UA,
least-privilege token scopes, deny-by-default verdicts, redaction, dry-run, and the Phase-1
lifecycle fixes are all correctly wired. Residual accepted risk: `probe()` may spend up to 2 × 30 s
retrying a persistent 5xx (harmless for a daily job). **No verified defects in the monitor.**

---

## WP3 — GitHub Actions security audit (all 7 workflows)

| Workflow | Triggers | Pins (SHA + version) | Permissions | Concurrency | Timeout | Secrets |
|----------|----------|----------------------|-------------|-------------|---------|---------|
| lint 🧹 | push (non-image), PR | repomatic `a86e2f8a…` v8.1.0 | inherited | — | — | CLOUDFLARE×3, REPOMATIC_PAT, REPOMATIC_NOTIFICATIONS_PAT, VIRUSTOTAL_API_KEY |
| docs 📚 | push (existing paths), monthly cron | repomatic `a86e2f8a…` v8.1.0 | inherited | — | — | CLOUDFLARE×3 |
| sponsor-link 🔗 | daily cron, push (script), manual | checkout `3d3c42e5…` v7.0.1, setup-uv `68559e99…` v10.3.3 | **`{}` top-level + `contents/issues: write`** | workflow-ref group, no cancel | **15 min** | job token |
| labels 🏷️ | push, PR opened, issue opened | repomatic `a86e2f8a…` v8.1.0 | inherited | — | — | — |
| autofix 🪄 | push, weekly cron | repomatic `a86e2f8a…` v8.1.0 | inherited | — | — | CLOUDFLARE×3, REPOMATIC_PAT, REPOMATIC_NOTIFICATIONS_PAT, VIRUSTOTAL_API_KEY |
| autolock 🔒 | weekly cron | repomatic `a86e2f8a…` v8.1.0 | inherited | — | — | — |
| cancel-runs ✂️ | PR closed | repomatic `a86e2f8a…` v8.1.0 | inherited | — | — | — |

Verified: every third-party reference is an immutable SHA with a version comment; no mutable tags;
no `pull_request_target`/`workflow_run`; no `run:` step consuming untrusted input (expression
injection surface nil); no secret values in the repo (gitleaks full-history: none);
`persist-credentials: false` in the self-contained workflow; cooldowns set. **Nothing weakened,
nothing modified.** Carried-over recommendation (P3): caller-level `permissions: {}` /
`timeout-minutes` on the six repomatic callers — repomatic-compatibility decision.

---

## WP4 — Documentation validation

| Check | Tool/method | Result |
|-------|-------------|--------|
| README structure: anchors, headings, duplicate slugs, ToC markers, badge, image alt | `mvnx_verify.py` | PASS (0 broken anchors incl. HTML-id anchors; 0 duplicates) |
| Relative links, image refs, 7/7 assets referenced | `mvnx_verify.py` | PASS |
| Editorial rules: whitespace, tabs, ASCII apostrophes, no `TL;DR:`, entry format | `mvnx_docs_check.py` | PASS |
| Licensing markers present across README + guides + templates; usage counts | `mvnx_docs_check.py` | PASS — **11 💸 / 31 🆓** |
| Bilingual parity: 7 H2 sections each; zh anchors covered by EN slugs; both carry the sponsorship policy | `mvnx_docs_check.py` | PASS |
| Spelling | typos (repo config) | PASS after local fix (WP1-1) |
| List conventions | awesome-lint | 1 error (topic — P1-2), 1 false-positive warning (P2-5) |
| Entry count claim (FEATURES.md 228) reproduces | documented method | PASS |
| External link health | lychee (repo config) | see WP1-2 — 1 broken link (P1-1) |

---

## WP5 — Prioritised findings register

### P1 — verified defects (action required)

| ID | Finding | Evidence | Fix | Blocked by |
|----|---------|----------|-----|------------|
| P1-1 | README Taxes entry links to a 404 (Avalara "Global VAT & GST on digital services") | 404 from 3 independent clients; lychee single pass noted as edge variance | Replace entry URL with an authoritative equivalent (OECD / EC VAT portal) or replace the entry — editorial choice | Owner decision (content edit + commit) |
| P1-2 | awesome-lint error: repository lacks the bare `awesome` GitHub topic (has `awesome-list` only) | `awesome-lint` output; topics verified via API: accounting, awesome-list, billing, finance, finops, fintech, invoicing, payments, pricing, subscriptions | Add topic `awesome` | Remote change — needs approval this cycle |

### P2 — verified, safe, pending

| ID | Finding | Action |
|----|---------|--------|
| P2-1 | typos failed on committed `FEATURES.md` (WP1-1) | **Fixed locally**, exit 0 — needs the commit |
| P2-2 | lychee flags mock URLs in `tests/` if it scans the tree | Scope lychee inputs to docs, or add fixture exclusions — maintainer decision |
| P2-3 | openlibrary bot-challenge timeouts ×4 | Consider archive.org fallback link, or a `[tool.lychee]` exclusion |
| P2-4 | Environmental blocks (apple ×2, stanford ×2, tomtunguz ×2, technion ×1) | Re-verify from the CI runner (GitHub egress differs); no repo change needed if they pass there |
| P2-5 | awesome-lint warning "SWIFT should be Swift" at `README.md:553` | **False positive** — entry is about SWIFT/BIC banking codes; no change |

### P3 — optional / accepted with documented risk

| ID | Note |
|----|------|
| P3-1 | Six repomatic-caller workflows lack top-level `permissions: {}` / `timeout-minutes` — confirm compatibility, then apply |
| P3-2 | Third-party reusable workflows (`kdeldycke/repomatic`) — SHA-pinned; consider vendoring into org control |
| P3-3 | `probe()` retry cost on persistent 5xx (≤ 2 × 30 s) — acceptable for a daily job |
| P3-4 | `blank_issues_enabled: true` — maintainer may prefer `false` |

---

## Release readiness

- [x] Baseline verified; no commit/push/remote/workflow changes this cycle
- [x] All four configured QA tools now installed and executed with real results
- [x] gitleaks: 546 commits, no leaks (strongest available secret evidence)
- [x] Sponsor monitor: 35/35 tests pass; lifecycle, rate-limits, evidence integrity independently verified
- [x] Documentation, markers, bilingual parity, structure: all pass (typos defect fixed locally)
- [x] Workflow security audit completed; nothing weakened
- [x] Findings separated: P1 ×2, P2 ×5, P3 ×4, each with evidence and a proposed action
- [ ] P1-1 broken link resolved (owner decision on replacement)
- [ ] P1-2 `awesome` topic added (remote change — approval requested)
- [ ] Commit approval for: typos fix, phase-2 tests, this report

**Release readiness: READY WITH TWO BLOCKERS — one broken outbound link (editorial decision) and
one GitHub topic (one-click setting once approved). No code, security or test failures outstanding.**