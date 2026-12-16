# Changelog

All notable changes to this project are documented here, following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) conventions. This project uses [Semantic Versioning](https://semver.org/) (`MAJOR.MINOR.PATCH`). Releases are tagged `docs-assistant-vX.Y.Z`.

## [Unreleased]

### Added

- Step 0: project scaffolding. `python/`: a uv project on Python 3.14 with ruff, pytest and a dependency audit (`security/audit.sh`, pip-audit with an accepted-advisories list). `ts/`: a pnpm workspace with strict TypeScript 6.0.3 for Node 24 (ESM), ESLint's flat config with typescript-eslint, Vitest, and a first package, `packages/server`. CI (`docs-assistant-ci.yml`) with change detection, a Python job (lock check, lint, tests, audit) and a TypeScript job (lint, type-check, tests, build, audit); weekly Dependabot updates for both lock files.

- Step 1, stage 1a: design doc (docs/design.md): corpus, data leakage, gold set, metrics, shared schema, MCP surface