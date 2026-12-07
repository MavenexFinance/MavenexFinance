# Mavenex Finance — Complete Features Description

> **What this project is.** Mavenex Finance is a curated, open-source knowledge base and community
> platform for software engineers who build money-handling systems: billing, pricing, invoicing,
> payments, accounting, marketplace settlement, fraud detection and business intelligence. It
> combines a deeply structured resource list (the `README.md`), an automated quality-assurance
> toolchain, a sponsor-link monitoring service, and a contribution workflow that is open to
> everyone.

- **Repository:** https://github.com/MavenexFinance/MavenexFinance (organization-owned, public)
- **Legacy URL:** https://github.com/thejabar/MavenexFinance (permanent 301 redirect)
- **License:** MIT — © 2026 Mavenex Finance
- **Local clone:** `D:\Mavenex Finance` (branch `main`)

---

## 1. Content — the knowledge base

The core deliverable is `README.md`: **228 hand-curated link entries** (243 list items in total,
of which 15 are unlinked editorial notes) across **19 top-level sections** (52 headings including
sub-sections), each entry reviewed against a published editorial policy and annotated with an
editorial summary or an original quote. The count is reproducible: 228 entry links outside the
auto-generated table of contents, whose own 49 navigation links are excluded (the previously
published figure of 277 was that TOC-inclusive count).

### 1.1 Section coverage

| # | Section | What it covers |
|---|---------|----------------|
| 1 | **Basics** | Foundational reads on why billing systems are hard, money-representation pitfalls (floats vs decimals), cloud cost management overviews |
| 2 | **Pricing** | Monetization strategy: usage-based metering, subscription plans, hybrid tariffs, pricing psychology, market research, SaaS pricing explorers |
| 3 | **Product Catalog** | SKU/product-catalog modeling and metadata management |
| 4 | **Calculator** | Invoice simulators and cloud cost estimate tools (Terraform-aware) |
| 5 | **Cost Forecast** | Consumption forecasting, FinOps frameworks, time-series ML references |
| 6 | **Marketplace** | Marketplace economics: bid/ask matching, auctions, commission/rake design; Cloud resources and Online ads sub-markets |
| 7 | **Accounting** | Double-entry model, bookkeeping, ledger implementations, multi-currency handling, reconciliation practice |
| 8 | **Finance** | Financial statements, FinOps vocabulary, metrics for finance teams |
| 9 | **Contracts** | Enterprise entitlement structures, committed-use discounts, license models |
| 10 | **Coupons and Vouchers** | Credit systems, promo-code abuse, regulatory treatment of vouchers |
| 11 | **Taxes** | VAT/GST on digital services, rate databases, EU VAT specifics |
| 12 | **Invoice** | Immutability, structure, generators, extractors, e-invoicing standards, cryptographic integrity (OpenTimestamps) |
| 13 | **Payments** | Receipts, credit cards, bank accounts, online payment rails |
| 14 | **Fraud** | Card fraud, trust scoring, fraud statistics, fraud-focused billing controls |
| 15 | **UX/UI** | Customer-facing billing interface design |
| 16 | **Business Intelligence** | Metrics, customer lifetime value, data engineering for billing data, BI tooling |
| 17 | **Competitive Analysis** | Structured comparisons of cloud provider pricing models |
| 18 | **History** | Historical perspective on the pricing of computation (spot markets, POCs) |
| 19 | **Humour** | Engineering war stories and field humor |

### 1.2 Editorial and curation features

- **Licensing posture markers** — every tool, dataset and project entry is flagged `💸`
  (commercial vendor selling a paid tier) or `🆓` (fully open-source); articles, papers and curation
  lists are left unmarked. The marker definitions are enforced through the issue form and PR
  template so submitters classify their own entries.
- **Curated summaries** — each entry carries a distilled description or a verbatim quote selected
  for information density; `TL;DR:` prefixes are stripped by the automation.
- **Upstream-quality filters** — new GitHub projects must have ≥ 50 stars, not be archived, and
  show activity within 3 years, with documented exceptions for static reference material.
- **Attribution discipline** — every quoted source is linked; image credits are recorded in the
  Footnotes section (e.g. the header photo credit).
- **Bilingual governance docs** — contribution guidelines in English and Chinese
  (`.github/contributing.md`, `.github/contributing.zh.md`).
- **Sponsored slot** — a clearly disclosed, partner-linked sponsor block (Whop) with a
  marked commission disclosure, monitored for integrity by automation (§4.1).
- **Sponsorship policy** — paid placement at the top of the list and of a section is available,
  but it is always labelled as sponsored and never waives the 💸 commercial-vendor marker or the
  inclusion criteria; editorial independence is preserved.

### 1.3 Media assets

| Asset | Purpose |
|-------|---------|
| `assets/mavenex-finance-header.jpg` | Primary banner; linked from the README header (light/default) |
| `assets/mavenex-finance-header.png` | Raster variant of the banner |
| `assets/mavenex-finance-header.xcf` | Editable GIMP source of the banner (full design file) |
| `assets/billing-cropped.png` | Cropped illustration used in editorial content |
| `assets/cloud-software-stack-billing.jpg` | Cloud software-stack diagram embedded in the Basics section |
| `assets/whop-logo-light-background.svg` / `-dark-background.svg` | Sponsor logos, light/dark theme aware (`<picture>` + `prefers-color-scheme`) |

---

## 2. Automation — GitHub Actions workflows

All workflow logic is consumed from the shared `kdeldycke/repomatic` workflow library, pinned to an
immutable commit SHA with a supply-chain cooldown (`UV_EXCLUDE_NEWER`, `NPM_CONFIG_MIN_RELEASE_AGE`),
so every run is reproducible and dependency-fresh-typos years from now remain auditable.

| Workflow | Trigger | Function |
|----------|---------|----------|
| **🧹 Lint** (`lint.yaml`) | push to `main` (non-image paths), pull requests | Runs the awesome-list linter plus the full `pyproject.toml` toolchain (typos, lychee link check, gitleaks, formatting) in one job |
| **📚 Docs** (`docs.yaml`) | push to `main` (content/config paths), monthly cron `43 6 15 * *`, manual | Builds and deploys documentation; wired with Cloudflare R2 secrets for artifact storage |
| **🔗 Sponsor link** (`sponsor-link.yaml`) | daily cron `17 7 * * *`, manual, push to the script | Runs `.github/sponsor_link.py` end-to-end: probes the sponsor redirect, records evidence, files/updates issues |
| **🏷️ Labels** (`labels.yaml`) | push to `main`, issues opened, PR opened | Automatically labels new issues and pull requests |
| **🪛 Autofix** (`autofix.yaml`) | push to `main`, pull requests | Commits automatic formatting/config fixes back to the branch |
| **🔒 Autolock** (`autolock.yaml`) | schedule | Locks dormant threads to keep the tracker healthy |
| **✖️ Cancel runs** (`cancel-runs.yaml`) | push, pull request | Cancels superseded workflow runs to save CI minutes |

---

## 3. Quality toolchain (declared in `pyproject.toml`)

| Tool | Configuration highlights |
|------|--------------------------|
| **gitleaks** | Default secret-detection ruleset with a documented allowlist for known false positives (archived Twitter-status IDs) |
| **lychee** | Link checker with ~25 surgical exclusions: bot-blocked domains (Medium, npmjs, Gusto, Towards Data Science…), rate-limited hosts, JS-only pages, archive/sci-hub mirrors, GitHub CDN release downloads, anchored `x.com` handling that avoids swallowing look-alike domains |
| **typos** | Spell checking over tracked files including hidden ones; custom proper-noun dictionary (Github→GitHub, IOS→iOS, Javascript→JavaScript, MacOS→macOS, PATCHed, PNGs, PyPy→PyPI, Typescript→TypeScript) and project vocabulary (`astroid`, `certifi`, `sur`) |

---

## 4. Sponsor-link integrity service (`.github/sponsor_link.py`)

A zero-dependency Python 3.11+ script (single file, stdlib only, run via `uv run --script`) that
guards the commercial integrity of the sponsor link. Features:

- **Multi-client probing** — requests `https://go.nli.one/billing` as three distinct client
  profiles (desktop browser with the Mavenex Finance `Referer`, mobile browser, and a monitor
  bot) to detect **cloaking** (a server that answers bots differently than humans).
- **Redirect forensics** — follows chains up to 10 hops without auto-following past the agreed
  target, recording per-hop status, headers (with cookies redacted), body SHA-256, page title and
  timing.
- **Verdict classification** — `as-agreed`, `changed-target`, `no-redirect`, `server-error`,
  `network-error`, collapsed into a single run verdict that fails the job on drift.
- **Evidence trail** — each run appends one immutable JSON record (schema v1) to the
  `sponsor-link-log` orphan branch under `records/<year>/<UTC-timestamp>.json`, including DNS
  resolution, TLS certificate fingerprint (issuer, validity, SHA-256), GitHub Actions run context
  and run URL.
- **Self-managing issue** — opens a marker-commented issue when the link drifts, comments on each
  change with a 16-hex fingerprint so repeats are de-duplicated, and closes silently when the link
  recovers.
- **CI integration** — writes the GitHub Actions job summary and `::error` annotations; exits
  non-zero on any verdict other than `ok`.
- **`--dry-run` mode** — probes and prints the full record + report locally without touching
  GitHub, for on-demand verification.
- **Retry policy** — 3 attempts, 30-second backoff, 20-second timeouts.

---

## 5. Community & contribution system

- **Open to all** — no code of conduct and no gatekeeping membership requirements; the repository
  is public with issues enabled and forkable by anyone.
- **`Add new link` issue form** (`.github/ISSUE_TEMPLATE/new-link.yaml`) — structured intake with
  required URL, motivation, affiliation declaration (author / company / random reader), a licensing
  marker dropdown (`💸` / `🆓` / not applicable) with in-form definitions, and self-checks.
- **Pull-request template** — Motivation, Affiliation, Licensing marker, and self-checks including
  "changes applied to all translations".
- **Contributing guides (EN + ZH)** — curation philosophy ("equilibrium state: curation over
  accumulation"), one item per commit, one commit per PR with squashing, formatting rules (ASCII
  apostrophes, no trailing whitespace, spaces over tabs), rejection criteria (duplicates, marketing
  copy, SEO juicing), and translation-propagation workflow.
- **Automated labeling** of new issues/PRs for triage.

---

## 6. Repository & hosting configuration

| Setting | Value |
|---------|-------|
| Owner | Organization: `MavenexFinance` (account type: Organization) |
| Visibility | `public` — not a fork, not archived, not a template |
| Issues / Wiki | Issues enabled; Wiki enabled |
| Forking | Allowed |
| Description | "A curated list of billing and payment engineering resources" |
| Topics | `accounting`, `awesome-list`, `billing`, `finance`, `finops`, `fintech`, `invoicing`, `payments`, `pricing`, `subscriptions` |
| Default branch | `main` |
| Commit identity | `Mavenex Finance <mavenexfinance@users.noreply.github.com>` (no personal PII in history) |
| Local remotes | `origin` → `MavenexFinance/MavenexFinance`; `upstream` → `kdeldycke/awesome-billing` (keeps the ability to pull upstream curation updates) |
| README rendering | Bootstrap-free GitHub-flavored Markdown with `<!--lint disable awesome-heading-->` guard, centered responsive media, dark/light-aware sponsor picture, auto-generated table of contents (`mdformat-toc` markers) |

---

## 7. Design principles

1. **Content first** — every automation exists to keep the list accurate, formatted and link-healthy.
2. **Reproducible infrastructure** — workflows pinned by SHA with cooldowns; audit trail over
   mutable action tags.
3. **Transparency in monetization** — the sponsor slot is disclosed, labeled and machine-verified.
4. **Low-maintenance governance** — open contribution, strict intake, automated triage, no
   ceremonies.
5. **Neutral ownership** — project-branded identity across code, commits and metadata.