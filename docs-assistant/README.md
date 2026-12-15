# docs-assistant

Project 7 of the AI Engineer roadmap: a **documentation assistant that combines RAG and MCP**. It answers questions about [FastAPI](https://fastapi.tiangolo.com/) from its documentation, issues and code, cites the sources it used, and works from inside the editor: a TypeScript MCP server exposes the search, and a VS Code extension asks the questions.

Plain language: a librarian who has read one software project's manuals and support threads. Ask a question in your editor and the librarian finds the right pages, answers from them, and tells you which pages it used so you can check. MCP is the standard way the editor and the librarian talk, so any MCP client (Claude Desktop, Claude Code, the extension) can use the same librarian.

## Why this project

- **MCP and RAG together.** Earlier projects built RAG from scratch (`rag/`) and a small MCP server (`nonprofit-agent/`). This one makes retrieval a set of tools a model chooses to call, served over MCP to real clients.
- **Python and TypeScript, each where it fits.** Python does what its ecosystem is best at: ingestion and evals. TypeScript does what it is best at: the MCP server (the official TypeScript SDK) and an editor extension. The two halves meet at one shared contract, a PostgreSQL + pgvector index that Python writes and TypeScript reads.
- **Build vs. adopt, measured.** The same gold set scores a hand-built hybrid search on pgvector against Azure AI Search (hybrid search plus its semantic ranker).
- **Answers that can be checked.** FastAPI's answered GitHub discussions become a gold set of real questions with known answers, split into dev and held-out.

## Plan

Each step is merged on its own; numbers are measured, not assumed.

| Step | What | Language |
|---|---|---|
| 0 | Scaffolding: a Python project and a TypeScript workspace, with lint, tests, a dependency audit and CI for both | both |
| 1 | Design doc and corpus: FastAPI's docs pinned to one release, and a gold set of questions from answered GitHub discussions, split into dev and held-out | Python |
| 2 | Ingestion: Markdown-aware chunking, embeddings, the shared pgvector schema, and the same chunks loaded into an Azure AI Search index | Python |
| 3 | Retrieval and evals: hybrid search and reranking on pgvector, against Azure AI Search on the same gold set: recall@k, latency and cost | Python |
| 4 | The MCP server: the retrieval in TypeScript, with both backends behind one interface, checked against step 3's scores | TypeScript |
| 5 | Answers with citations, and an eval of the agent's searches | both |
| 6 | The VS Code extension, as an MCP client | TypeScript |
| 7 | Remote and safe: Streamable HTTP, OAuth, prompt injection in issue text, deployment (AWS or Azure Container Apps, decided then) | TypeScript |
| Final | Write-up, cost report, release `docs-assistant-v1.0.0` | |

## Step 0: scaffolding

Two independent toolchains side by side, each with its own lock file:

- **`python/`**, managed by uv: Python 3.14, ruff for lint and formatting, pytest, and `security/audit.sh` (pip-audit on the locked production dependencies, failing on any advisory not listed with a reason in `security/accepted-vulnerabilities.txt`). Modules live flat in `src/`; `[tool.pytest.ini_options]` in `pyproject.toml` puts `src/` on the import path for tests.
- **`ts/`**, a pnpm workspace: one folder holding several packages that install together and can depend on each other by name. `packages/server` is the MCP server (a placeholder function for now); the VS Code extension joins it in step 6. Shared settings live at the workspace root:
  - `tsconfig.base.json`: strict TypeScript 6.0 for Node 24, ESM (`nodenext`), with index access checked for `undefined`. TypeScript is pinned to 6.0.3 because typescript-eslint doesn't support 7.0 yet.
  - `eslint.config.js`: ESLint's flat config with JavaScript's and typescript-eslint's recommended rules, run once over the whole workspace.
  - Each package has two TypeScript configs: `tsconfig.json` type-checks everything, tests included, and emits nothing; `tsconfig.build.json` compiles only the source into `dist/`.
- **CI** (`.github/workflows/docs-assistant-ci.yml`): a `changes` job decides whether `docs-assistant/` was touched, then `docs-assistant-python` (lock check, lint, tests, audit) and `docs-assistant-ts` (install from the lock file, lint, type-check, tests, build, `pnpm audit`). Every action is pinned to a commit hash.
- **Dependabot** watches both lock files weekly, with security fixes grouped per language.

## Setup

```powershell
cd docs-assistant\python
uv sync                    # creates .venv with the locked dependencies
uv run pytest
uv run ruff check . ; uv run ruff format --check .
bash security/audit.sh     # known vulnerabilities in locked dependencies (Git Bash)

cd ..\ts
pnpm install               # every package in the workspace
pnpm lint ; pnpm typecheck ; pnpm test ; pnpm build
pnpm audit --audit-level=moderate
```

Tools: uv, Node.js 24 and pnpm (the version in `ts/package.json`'s `packageManager` field).

## Layout

```
docs-assistant/
  python/                     ingestion and evals (uv)
    src/paths.py              where the project keeps its files (data/ gitignored, results/ committed)
    tests/
    security/                 dependency audit and accepted advisories
    pyproject.toml, uv.lock
  ts/                         MCP server and, later, the VS Code extension (pnpm workspace)
    packages/server/          the MCP server
    package.json, pnpm-workspace.yaml, pnpm-lock.yaml
    tsconfig.base.json, eslint.config.js
```
