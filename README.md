# AI Engineering

Hands-on projects built while upskilling toward an AI Engineer role. Each folder is a self-contained project with its own README and dependencies.

| Project | Description | Key tools |
|---|---|---|
| [rag](rag/) | A retrieval-augmented generation service built from scratch and run in production (released as `rag-v1.0.0`): hybrid search with reranking, a streaming FastAPI API with API-key auth and rate limiting, retrieval and LLM-as-judge evals that gate every pull request plus a weekly generation eval, versioned prompts, per-request cost/latency logging and tracing, health probes and alerts, and approval-gated deploys to Azure | Python 3.14, uv, ChromaDB, Claude API, FastAPI, Docker, GitHub Actions, Azure Container Apps, Key Vault, Langfuse |
| [irs-990-extraction](irs-990-extraction/) | Structured data from charities' IRS Form 990 filings (page images only) with Claude's vision input, released as `irs-990-extraction-v1.0.0`: scored field by field against the IRS's own e-file XML (99.2% on held-out filings), multi-page table extraction, simulated scans, review rules and a review queue, batch and parallel processing, a model comparison, and an authenticated API deployed to Azure | Python 3.14, uv, Claude API (vision, structured outputs, Message Batches), Pydantic, FastAPI, Docker, GitHub Actions, Azure Container Apps |
| [nonprofit-agent](nonprofit-agent/) | A tool-using agent that researches US charities from public IRS data, released as `nonprofit-agent-v1.0.0`: an agent loop built by hand and compared with the SDK's Tool Runner, tools served over MCP, trajectory evals with a validated LLM judge (98.5% correct, 100% grounded), a code-level grounding guardrail, prompt-injection testing and defenses (0 of 60 attacks followed), and an authenticated, spend-capped API deployed to Azure | Python 3.14, uv, Claude API (tool use), MCP, FastAPI, Docker, GitHub Actions, Azure Container Apps, Key Vault |
| [ntee-classification](ntee-classification/) | Fine-tune vs. prompt on one task, nonprofit mission statement to NTEE category, released as `ntee-classification-v1.0.0`: a TF-IDF baseline, prompted Claude and LoRA fine-tuned Qwen2.5 models compared on held-out accuracy, latency and cost (a 1.5B model within a point of Claude Sonnet at 1/400th the cost), plus a data-size curve, a confidence cascade that matched Sonnet at 56% of its cost, and an error analysis with a blind label check | Python 3.14, uv, scikit-learn, Claude API, Hugging Face (PEFT/LoRA), Google Colab, matplotlib, GitHub Actions |
| [grant-review-workflow](grant-review-workflow/) | A multi-step agent workflow on AWS that reviews nonprofit grant applications, released as `grant-review-workflow-v1.0.0`: extraction, classification, research and scoring with Claude on Amazon Bedrock, orchestrated with LangGraph, with durable checkpoints, human review in a React UI behind Cognito sign-in, evals, infrastructure as code, and a measured comparison with Step Functions | Python 3.14, uv, Amazon Bedrock (Claude), LangGraph, AWS Step Functions, DynamoDB, AWS CDK (TypeScript), React, Cognito, API Gateway, CloudFront, GitHub Actions |
| [ai-gateway](ai-gateway/) | An AI gateway with self-hosted, optimized inference on Kubernetes, released as `ai-gateway-v1.0.0`: one OpenAI-compatible API in front of Claude (Anthropic API and Bedrock) and small self-hosted models, with routing and fallback, per-team keys, rate limits and budgets, guardrails, cost tracking, observability, eval-gated prompt changes, a measured comparison with LiteLLM, and the chart run on kind and Amazon EKS | Python 3.14, uv, FastAPI, PostgreSQL, Kubernetes (kind, Helm, Amazon EKS, eksctl), llama.cpp, vLLM, ONNX Runtime, OpenTelemetry, Prometheus, Grafana, k6 |
| [docs-assistant](docs-assistant/) | *In progress.* A documentation assistant that combines RAG and MCP: answers questions about FastAPI from its docs, issues and code with citations, through a TypeScript MCP server and a VS Code extension, fed by a Python ingestion and eval pipeline, with hand-built hybrid search on pgvector measured against Azure AI Search | Python 3.14, uv, TypeScript, Node.js, pnpm, MCP (TypeScript SDK), PostgreSQL, pgvector, Azure AI Search, VS Code extension API, Vitest, pytest |
| [ci-cd-workflow](ci-cd-workflow/) | A complete CI/CD pipeline built one stage at a time around a small FastAPI service: tests, lint gates, Docker, container registry, staged deployments with approval, and versioned releases | GitHub Actions, Docker, GHCR, Render, pytest, ruff |
| [skills-training](skills-training/) | Guided notebooks learning deep-learning frameworks side by side, from tensors and autograd to an MNIST classifier | TensorFlow, Keras, PyTorch, Jupyter |

**Hosting status (2026-11-01):** the three APIs that ran on Azure Container Apps (rag, irs-990-extraction, nonprofit-agent) are offline: the Azure free trial ended and the subscription is read-only. Their code, tests and container images are unchanged, and CI still publishes the images; deploys are switched off with the repository variable `AZURE_DEPLOY_ENABLED`. grant-review-workflow runs on AWS and is unaffected.

## Highlights from `rag`

- **Quality is measured, not eyeballed.** Every pull request runs a retrieval eval (Hit@k, MRR) against a committed baseline and can't merge if a score drops. A separate LLM-as-judge eval, run weekly, scores faithfulness, relevance, citation rate, refusals on questions the documents can't answer, and "trap" questions whose context holds a misleading look-alike fact.
- **Prompts are versioned like code.** Each version is an immutable, fingerprinted file, and eval results record which version produced them. Revisions raised the source-citation rate from 0% to 100% and trap resistance from 83% to 100%, with no loss in faithfulness.
- **Performance was profiled, not guessed.** p50 retrieval latency went from 274 ms to 42 ms after tracing the cost to the vector database reloading its embedding model on every query.
- **Deployed safely.** Merges to `main` publish a smoke-tested image and, after manual approval, deploy it to Azure Container Apps. GitHub logs in to Azure with OIDC (no stored credentials), secrets live in Key Vault, and the deploy only succeeds once `/health` reports the new commit. Health probes restart a hung container, and alerts email on server errors or repeated restarts.

## Highlights from `irs-990-extraction`

- **Scored against ground truth, not judged by eye.** The IRS publishes the same returns as page images and as e-file XML, so 60 real filings became answer keys automatically. Every run is scored field by field, errors are classified (blank read as 0, misread value, ...), and a held-out test split was scored only once, at the end: 99.2-99.3% on Part I.
- **Failures were traced to causes before anything was fixed.** EIN digits scrambled next to the dash came from asking the model to reformat while transcribing (fixed by copying as printed: 0 errors in 42 reads). A prompt change aimed at checkbox misreads made no difference over repeated runs, showing it was perception, not instructions. Repeated runs separated real effects from noise throughout.
- **Uncertainty is measured, not asked for.** The model's own "I'm unsure" flags caught 9% of its errors on clean pages; the form's arithmetic, how long the model thought, and disagreement between two runs caught 83-85% on unseen filings, reviewing 4-11% of fields.
- **Cost and speed were engineered.** Prompt caching cut cost 35%; batches about 40% more (not 50%: measured); 8 parallel workers took 21 filings from 3.5 minutes to 39 seconds. Claude Haiku 4.5 cost about the same as batched Sonnet 5 but made nine times as many errors.

## Highlights from `nonprofit-agent`

- **Behavior is measured, not just answers.** A 22-question eval (approved question by question) scores every run on correctness, by code for figures and by a Claude Opus 5 judge for written criteria, and on whether every figure is traceable to a tool result. The judge was validated before use: answers that must fail and must pass, plus a blind human sample (15 of 15 agreed). Expected answers are recomputed from a frozen copy of the data, so they can't drift.
- **Prompt rules weren't enough, so checks moved into code.** Rules fixed what they targeted, but the model kept computing or recalling figures elsewhere, once inventing a revenue figure that the judge passed. A grounding guardrail now sends back any draft whose figures no tool returned: grounded answers went from 92.4% to 100%.
- **Prompt injection was tested, not assumed away.** Planted instructions were ignored from the start, but a plausible false footnote got through a third of the time, passed on as "ProPublica's data indicates...", while accuracy metrics stayed at 100%. Marking outside text as unverified and a rule on how to report it took attacks followed from 7% to 0%, with no false alarms on normal data.
- **A framework compared on evidence.** The same agent on the SDK's Tool Runner behaved identically on the eval (same calls and cost within noise) but needed more code, because the cost limit, the guardrail and the trajectory had to be built around it.
- **Shipped with spending controls.** The public API checks its key, question length, a rate limit, a daily spend cap that can't be exceeded, and one question at a time, all before Claude is called, with a dedicated Anthropic workspace's spend limit as the backstop. The tools are also served over MCP and were used from Claude Code.

## Highlights from `ntee-classification`

- **One task, three approaches, the same yardstick.** A shared scorer measures every approach on accuracy, top-3, macro-F1, latency and cost per 1,000 predictions; all choices were made on a dev split and a held-out test split was scored once at the end.
- **Fine-tuning a small model nearly matched a frontier model.** Qwen2.5-1.5B with LoRA (trained on 0.4% of its parameters, 21 minutes on a free Colab T4) scored 60.8% against Claude Sonnet's 61.4% on test, at about 1/400th of the cost per prediction and 16 times faster; the 0.5B model matched Claude Haiku at a thousandth of the cost.
- **When fine-tuning pays off was measured.** A data-size curve showed the TF-IDF baseline winning below about 2,000 labels and the fine-tuned model ahead from about 4,000, while prompting needed none.
- **The two combined.** The small model's confidence turned out meaningful, so a cascade sent only its unsure missions to Sonnet: the same accuracy at 56% of the cost. Its threshold was chosen on half of dev; a small lead on dev didn't replicate on test, and the write-up says so.
- **Errors were traced to the labels.** A quarter of missions defeat every approach; a blind check found the IRS label disputed on 72% of those and none of the controls, putting the reachable accuracy near 80%.

## Layout

- Each project lives in its own top-level folder, with its own dependencies.
- GitHub Actions workflows live in [`.github/workflows/`](.github/workflows/), named `<project>-<workflow>.yml`. Pull requests start every project's CI workflow, and each one's first job (`<project>-changes`) skips the rest when that project wasn't touched, so the checks can be required without blocking unrelated changes. Pushes to `main` run only the affected project's workflow.
- Release tags are prefixed with the project name: `<project>-vX.Y.Z`, e.g. `rag-v1.0.0`.

## How changes land

`main` is protected: every change goes through a pull request, and merging requires each project's checks to pass:

- **rag:** `rag-test`, `rag-eval-gate`, `rag-lint` (ruff), `rag-audit` (known vulnerabilities in locked dependencies), and `rag-image`, which builds the Docker image and smoke-tests it (offline search, startup, auth); `rag-publish` repeats that test on the exact image before pushing it.
- **irs-990-extraction:** `irs-990-extraction-test`, `-lint`, `-audit`, and `-image`, which builds the API image and smoke-tests it (prompts, non-root user, no data, startup, auth); `-publish` repeats that test on the exact image before pushing it.
- **nonprofit-agent:** `nonprofit-agent-test`, `-lint`, `-audit`, and `-image`, which builds the API image and smoke-tests it (non-root user, no eval data, startup, auth, validation); `-publish` repeats that test on the exact image before pushing it.
- **ntee-classification:** `ntee-classification-test`, `-lint`, `-audit`.
- **grant-review-workflow:** `grant-review-workflow-test`, `-lint`, `-audit`.
- **ci-cd-workflow:** `ci-cd-workflow-lint`, `-test`, `-build`.
- **docs-assistant:** `docs-assistant-python` (lock check, lint, tests, audit) and `docs-assistant-ts` (lint, type-check, tests, build, audit).
- Plus each project's `-changes` job, and **CodeQL**: a pull request that introduces a new high or critical security finding can't merge.

Deployments to production environments additionally wait for manual approval.

## Security and maintenance

- **Pinned dependencies:** Python packages are locked to exact versions with checksums (`uv.lock`), Node packages likewise (`package-lock.json`, `pnpm-lock.yaml`), GitHub Actions are pinned to commit SHAs, and Docker base images to digests.
- **Dependabot** opens weekly update PRs for Python packages, Actions, and base images, plus immediate PRs for security fixes. Every update runs the full set of required checks.
- **Secret scanning with push protection** blocks pushes that contain credentials. Every workflow's token is read-only unless a job explicitly needs more.

## Roadmap

1. ~~**Productionize RAG**~~: done (`rag-v1.0.0`, see above).
2. ~~**Document extraction**~~: done (`irs-990-extraction-v1.0.0`, see above).
3. ~~**Tool-using agent**~~: done (`nonprofit-agent-v1.0.0`, see above).
4. ~~**Fine-tune vs. prompt**~~: done (`ntee-classification-v1.0.0`, see above).
5. ~~**Multi-step agent workflow on AWS**~~: done (`grant-review-workflow-v1.0.0`, see above).
6. ~~**AI gateway and self-hosted inference on Kubernetes**~~: done (`ai-gateway-v1.0.0`, see above).
7. **Documentation assistant with RAG and MCP, in Python and TypeScript**: in progress (see `docs-assistant`).

## License

MIT. See [LICENSE](LICENSE).
