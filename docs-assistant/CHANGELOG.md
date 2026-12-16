# Changelog

All notable changes to this project are documented here, following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) conventions. This project uses [Semantic Versioning](https://semver.org/) (`MAJOR.MINOR.PATCH`). Releases are tagged `docs-assistant-vX.Y.Z`.

## [Unreleased]

### Added

- Step 0: project scaffolding. `python/`: a uv project on Python 3.14 with ruff, pytest and a dependency audit (`security/audit.sh`, pip-audit with an accepted-advisories list). `ts/`: a pnpm workspace with strict TypeScript 6.0.3 for Node 24 (ESM), ESLint's flat config with typescript-eslint, Vitest, and a first package, `packages/server`. CI (`docs-assistant-ci.yml`) with change detection, a Python job (lock check, lint, tests, audit) and a TypeScript job (lint, type-check, tests, build, audit); weekly Dependabot updates for both lock files.
- Step 1, stage 1a: the design doc (`docs/design.md`): the corpus and what's left out, data leakage (discussions are the exam, never indexed), the silver-labelled gold set split by date, what's committed, metrics, the shared database schema, a first MCP surface, and ten numbered decisions. Dependabot no longer proposes new majors of `@types/node` (it tracks Node 24) or `typescript` (typescript-eslint supports up to 6.0).
- Step 1, stage 1b: `src/fetch_docs.py` downloads FastAPI's docs at tag 0.168.1 (commit `37949d8ed5ff`) into `data/` (gitignored): one archive of that commit, only `docs/en/docs/` and `docs_src/` extracted, safely (`filter="data"` refuses paths that climb out of the target). `corpus/manifest.json` records the tag, the commit and a SHA-256 for each of the 908 files kept (159 English pages, 493 Python examples, and the site's images and assets); a second run checks every file against it and downloads nothing. `httpx` is the first production dependency. 11 tests, none touching the network.
