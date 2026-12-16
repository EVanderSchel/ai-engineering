# docs-assistant: design

The decisions behind the docs assistant: what it knows, how it's checked, and how its parts fit. Written in step 1; later steps add to the decisions at the end. Last updated: 2026-12-15.

## 1. Purpose and users

**Who:** a developer using FastAPI, working in their editor (VS Code) or in an MCP client such as Claude Desktop or Claude Code.

**What they ask:** how-to and why questions about FastAPI itself: "how do I return a different status code from a dependency?", "why is my form field `None`?", "how do I stream server-sent events?". The kind of question people post in FastAPI's GitHub discussions.

**A good answer:**
- is correct for the FastAPI version the corpus is pinned to;
- cites the docs pages it used, with links, so the reader can check;
- includes code only when the docs show it, adapted, not invented;
- says plainly when the docs don't cover the question, instead of guessing.

**Not in scope:** general Python help, other frameworks, debugging the user's own code beyond what the docs explain, and versions other than the pinned one.

## 2. The corpus

**Facts (checked 2026-12-15):** FastAPI 0.168.1, released 2026-12-14, MIT license. The English docs are 159 Markdown pages in `docs/en/docs/`. Many pages pull in example code from 493 Python files in `docs_src/` through include lines, not copies. An include can carry options: `{* ../../docs_src/body/tutorial001.py hl[5:9] *}` shows that file with lines 5-9 highlighted on the website. One page is an outlier: `release-notes.md` is 748 KB, a changelog for every version.

**What's indexed:**
- the 159 English pages, at tag `0.168.1`;
- with their includes **expanded**: each include line is replaced by the code it points to (its display options, like `hl[...]`, dropped), so a chunk holds the explanation and its example together, as a reader sees them on the website. Indexed without expansion, a chunk about request bodies would contain only a file path.

**What's not, and why:**
- **translations** (`docs/<lang>/`): the same content in other languages; they would crowd search results with duplicates;
- **the library's source code** (`fastapi/`): the docs are the intended explanation, and source code would mostly answer questions no user asked. Reconsidered after step 3 if recall on "how does X work internally" questions is poor;
- **GitHub discussions and issues**: see section 3.

## 3. Data leakage

The gold set's questions come from GitHub discussions (section 4), so **discussions are never indexed**. If they were, the assistant could retrieve a question's own accepted answer, and the scores would measure copying the answer key, not searching the docs.

The same applies to anything derived from a gold question: no tuning on held-out questions, no examples from them in prompts, and no "fixes" made after looking at a held-out failure.

If discussions become searchable later (a possible extension), only those created before a cutoff date are indexed, and gold questions come only from after it.

## 4. The gold set

**Source:** answered discussions in FastAPI's "Questions" category, from GitHub's GraphQL API. 3,977 are answered (2026-12-15). In a sample of the newest 100, 14 accepted answers link a docs page, so about 550 are expected to be usable.

**Labels:** a docs link in the accepted answer marks the page that answers the question. Each link is mapped to its file at the pinned tag (`https://fastapi.tiangolo.com/tutorial/body/` → `docs/en/docs/tutorial/body.md`). A question is dropped when:
- its answer links only the release notes (a changelog, not an explanation);
- a linked page doesn't exist at the pinned tag (pages get moved and renamed);
- it links only an anchor on a very long page in a way that can't be resolved (decided case by case in stage 1c and recorded).

**These labels are "silver", not gold.** An answer may link one page when another would also do, or link a page that only half answers. A random sample of 30 dev questions is checked by hand, and the share whose label is right is recorded. Retrieval scores are read in that light: if a third of the labels are incomplete, a perfect retriever can't score 100%.

**Splits, by date:** the older questions are **dev**, used for every choice in steps 2-5. The newest (about the last fifth) are **held-out**, scored once, at the end. A date split mimics real use: the assistant answers questions asked after it was built.

## 5. What gets committed

| What | Committed? | Why |
|---|---|---|
| The docs | No: downloaded into `python/data/` (gitignored), re-fetchable | Re-downloadable at any time from the pinned tag |
| A corpus manifest | Yes | The tag, its commit SHA, and a SHA-256 per file: proves what was indexed and detects a changed download |
| Discussion text | No: fetched into `python/data/` at eval time | Other people's writing, under GitHub's terms, not ours to republish |
| The gold set | Yes: discussion numbers, dates, split, gold page paths, and the hand-check result | Enough to rebuild every eval exactly, with no one else's text in the repo |
| Eval results | Yes, under `python/results/` | Scores, with the configuration that produced them |

## 6. Metrics

**Retrieval (step 3), per backend:**
- **recall@5 and recall@10:** the share of questions with a gold page among the top k results. A result counts as a hit when its chunk comes from a gold page (page level, since the labels are pages);
- **MRR@10:** how high the first gold page ranks (1 for first place, 1/2 for second, 0 if outside the top 10);
- **latency** (p50 and p95) and **cost per 1,000 queries**.

**Answers (step 5):**
- **faithfulness:** the share of an answer's claims supported by the chunks it cites, graded by a judge model that is itself checked against hand labels first;
- **citation precision:** the share of cited pages that actually support the answer;
- **correct refusals:** on a small set of questions the docs don't cover, the share answered with "the docs don't cover this".

No pass marks are set in advance: step 3 measures first, and the CI gate (as in `rag/`) is set from those measurements and their run-to-run noise.

## 7. Architecture and the shared contract

```
FastAPI docs (pinned) --> Python ingestion --> PostgreSQL + pgvector  <-- TypeScript MCP server <-- MCP clients
                                          \--> Azure AI Search       <--/                         (VS Code extension,
gold set (discussions) --> Python evals --------------------------------^                          Claude Desktop/Code)
```

**Python writes the index; TypeScript only reads it.** The contract between them is the database schema, versioned with migrations (as in ai-gateway):

| Table | Columns |
|---|---|
| `corpus_versions` | `id`, `tag`, `commit_sha`, `fetched_at`, `embedding_model`, `embedding_dims` |
| `pages` | `path` (e.g. `tutorial/body.md`), `url`, `title`, `sha256`, `corpus_version` |
| `chunks` | `id` (stable: page path + heading path + position), `page_path`, `heading_path` (the section titles above it), `position`, `text`, `token_count`, `embedding` (pgvector), `text_search` (a generated `tsvector` for full-text search), `corpus_version` |

**Azure AI Search** gets the same chunks, with the same IDs and fields, in an index loaded by the same Python pipeline, so step 3 compares the search engines, not two different sets of chunks.

## 8. The MCP surface

A first sketch, settled in step 4:
- **Tools:**
  - `search_docs(query, k)`: the top k chunks, each with its page title, section, URL and text;
  - `get_page(path)`: a whole page, for when a chunk isn't enough.
- **Resources:** one per page (`docs://tutorial/body`), so a client can attach a page to a conversation directly.
- **Prompts:** `answer_with_citations`: answer only from retrieved docs, cite each page used, and say when the docs don't cover the question.

Text from the corpus is treated as untrusted data in tool results, never as instructions, as in nonprofit-agent.

## 9. Constraints

- **Paid runs** (embeddings, Claude, Azure) are estimated first and run only after the user approves.
- **The held-out split** is scored once, at the end.
- **Secrets** never go in the repo or in chat; `.env` is gitignored.
- **Azure:** the subscription is read-only since the free trial ended (2026-11-01). It must be upgraded to pay-as-you-go before step 2's Azure AI Search work, and the tier's limits and price are checked first.
- **This PC:** 8 GB of RAM, shared with Docker. The corpus is small (159 pages), so the index fits easily in a local PostgreSQL container.

## 10. Numbered decisions

1. **Two languages, split by strength.** Python for ingestion and evals; TypeScript for the MCP server and the VS Code extension. They meet only at the database schema.
2. **Corpus: FastAPI 0.168.1, English docs with their code includes expanded.** One pinned version makes every score reproducible; expanded includes keep explanations and their examples in the same chunk.
3. **Translations and library source code are not indexed.** Translations duplicate content; the source mostly answers questions nobody asked. Revisited after step 3 if needed.
4. **Discussions are the exam, never the corpus.** Indexing them would let the assistant retrieve the answer key.
5. **Gold labels are the docs pages linked by accepted answers, at the pinned tag.** Free and real, but silver: a hand-checked sample of 30 measures how often they're right.
6. **Splits by date: older questions dev, the newest held-out, scored once.** It mimics answering questions asked after the assistant was built.
7. **Only discussion numbers and labels are committed, never their text.** The docs aren't committed either; a manifest with checksums records exactly what was indexed.
8. **Relevance is judged per page.** The labels are pages, so a retrieved chunk counts when it comes from a gold page.
9. **PostgreSQL with pgvector and full-text search is the shared index; Azure AI Search gets the same chunks.** One chunking feeds both, so step 3 compares search engines alone.
10. **Python writes the index, TypeScript only reads it.** One writer, one schema, versioned with migrations.

## Open questions

- **Azure AI Search's tier:** whether the free tier holds the index and includes the semantic ranker, or what Basic costs per month. Checked before step 2, after the subscription upgrade.
- **The embedding model:** Voyage, Azure OpenAI, or a local model. Chosen in step 2 on dev recall and cost per million tokens.
- **The chunking unit:** a whole section under a heading, or fixed-size windows inside long sections. Measured in steps 2-3.
- **The release notes:** at 748 KB, `release-notes.md` is likely larger than every other page together, so indexed as-is it could crowd out real explanations in search results. Options: leave it out, index it in a separate collection searched only for "when was X added/changed" questions, or index it normally and measure the effect on dev recall. Settled in step 2.
- **The held-out cutoff date:** set in stage 1c once the usable questions are counted, so held-out has at least about 100.
- **Anchors in links:** whether a link to `page/#section` should label the section rather than the whole page. Page level for now (decision 8); section level is a possible refinement.
