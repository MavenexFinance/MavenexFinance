# Local Baseline Report — Mavenex Finance

- **Date/time:** 2026-12-06 04:05 (+05:00)
- **Working directory:** `D:\Mavenex Finance` (the directive named `D:\MavenexFinance`; that path does **not** exist and no duplicate was created — the existing repository at the spaced path is the project)
- **Baseline branch:** `main`
- **Baseline commit:** `f1d0d8dda9886b2aeebfb417b7411468eea738a1` (`f1d0d8d` — "Add complete features description")
- **Baseline tree state:** clean — `git status --short` empty, 0 untracked files
- **Remotes (no credentials exposed):**
  - `origin` → `https://github.com/MavenexFinance/MavenexFinance.git`
  - `upstream` → `https://github.com/kdeldycke/awesome-billing.git`

## Repository identity

Curated documentation project ("awesome"-style knowledge list) with supporting automation —
not a conventional application. Contents: a Markdown resource list, MIT `LICENSE`, tool
configuration (`pyproject.toml`), seven GitHub Actions workflows, an issue/PR contribution
system, seven media assets, and one Python service script (`.github/sponsor_link.py`).

## Repository structure (baseline, 23 tracked files)

```
.github/ISSUE_TEMPLATE/config.yml          blank_issues_enabled: true
.github/ISSUE_TEMPLATE/new-link.yaml       structured "Add new link" form
.github/contributing.md                    English contribution guide
.github/contributing.zh.md                 Chinese contribution guide
.github/pull_request_template.md           PR checklist
.github/sponsor_link.py                    sponsor-redirect monitor (stdlib only)
.github/workflows/{autofix,autolock,cancel-runs,docs,labels,lint,sponsor-link}.yaml
.gitignore
FEATURES.md                                feature description document
LICENSE                                    MIT, © 2026 Mavenex Finance
README.md                                  the curated list (793 lines)
assets/                                   7 files (header ×3, diagram, cropped, 2 sponsor logos)
pyproject.toml                             gitleaks / lychee / typos configuration
```

## Available runtimes and tools

| Tool | Version | Status |
|------|---------|--------|
| python / python3 | 3.14.3 | available |
| pip | 26.3 | available |
| node | v24.14.0 | available |
| npm / npx | 11.20.0 | available |
| git | 2.56.1.windows.2 | available |
| PyYAML (python module) | 6.0.3 | available |
| python `markdown` module | — | NOT installed |
| uv | — | NOT installed |
| gitleaks | — | NOT installed |
| lychee | — | NOT installed |
| typos | — | NOT installed |

Nothing was installed (installation requires approval per the directive).

## Baseline defects identified (before remediation)

1. `FEATURES.md` published count of 277 entries did not reproduce (actual: 228 link entries).
2. Contribution guides and PR template referenced `readme.*.md` translations that do not exist.
3. `docs.yaml` workflow triggered on six paths that do not exist in the repository.
4. `.github/sponsor_link.py` never closes its monitor issue when the sponsor link recovers.
5. `.github/sponsor_link.py` crashes with an unhandled `KeyError` when `GITHUB_TOKEN` is absent.
6. No automated tests of any kind existed in the repository.

## Preserved user modifications

None — the baseline tree was clean. Every change made during this workstream is enumerated in
`REMEDIATION_REGISTER.md` and visible via `git status`; nothing pre-existing was overwritten.