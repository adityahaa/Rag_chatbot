# DecisionLens — Advanced Multi-Document RAG System

The internship project was a Streamlit PDF chatbot with LangChain, Chroma and Google models. Post-internship work added local document parsing, source review and comparison. Version 2 adds conversational evidence retrieval, reranking and bounded comparative search. The main interface is FastAPI plus the existing HTML/CSS/JavaScript frontend. The Streamlit companion retains its earlier workflow.

I wanted to compare claims spread across different files and trace each answer back to its source. I built the original PDF chatbot during my internship. In later work, I added a multi-document workspace that links answers to exact excerpts, shows gaps or differing values, and restores opted-in document libraries from SQLite.

[Setup](#launch-on-windows) · [Architecture](#architecture) · [Reliability results](#final-reliability-check) · [Portfolio case study](https://adityahaa.github.io/projects/decisionlens/)

![DecisionLens answering a question about two versions of a fictional document](docs/screenshots/rag.webp)

## Interface

| Inspect the source | Compare retrieval trade-offs |
|---|---|
| ![Expanded passages showing source wording](docs/screenshots/citations.webp) | ![Benchmark and cost dashboard](docs/screenshots/performance.webp) |

## Launch on Windows

On the prepared machine double-click Start-Here.cmd or run
`powershell -NoProfile -ExecutionPolicy Bypass -File .\Start.ps1` and visit http://127.0.0.1:8765.
For a new Windows environment use Python 3.11 x64 and run
`powershell -NoProfile -ExecutionPolicy Bypass -File .\Setup.ps1` first. Append -WithGenerator for optional Qwen. Setup downloads packages and models using requirements-lock.txt, scripts/prepare_models.py and scripts/models_v2.py. The pinned dependencies were verified in a fresh Windows environment using cached models. Runtime uses local files, CPU and no API key. Keyword mode works without models.

## Try it

Load demo and ask “Compare price and SSO”. Expand the numbered passages. Compare ForgeFlow's USD 18 and USD 20 quotations against the dates in forgeflow.md and forgeflow-addendum.md. Ask “What about support?” or select one file. Export conversation JSON before resetting. The comparison matrix below chat still allows manual review. Manual changes do not rewrite source passages. All demo companies are fictional.

Upload text PDF, TXT, MD, DOCX, CSV or JSON. Use the same group for versions, separate groups for unrelated documents. Blank group uses file stem. Select an individual file for precise scope. Limits include 10 MB per file, ten per batch, twenty per session, 200 PDF pages, two million extracted characters and 5,000 chunks. Scans need external OCR. Complex tables and prose may lose structure.

## Architecture

```mermaid
flowchart LR
 A[Local documents] --> B[Page and heading chunks]
 B --> C[MiniLM + BM25]
 C --> D[Reciprocal rank fusion]
 D --> E[TinyBERT reranking]
 E --> F[Three passages + bounded gap searches]
 F --> G[Exact quotations and source IDs]
 G --> H[Chat, review and JSON export]
 G --> I[Optional Qwen value check]
```

The optional adaptive mode reranks up to 16 candidates and starts with three passages. Up to 12 extra scoped searches inspect five candidates each, retaining at most ten passages. Terms, labels and limited aliases drive gap checks. Follow-ups can reuse previous document scope and terms. The last ten turns are session-local and cleared on source changes. Sessions expire after an idle hour or restart. To reuse vectors after re-upload, set DL_CACHE=1 before launch. This stores hashes and embeddings in .cache/vectors.sqlite across sessions, potentially sensitive even without raw text. Default is memory only. Remove that file with server stopped to clear persistent embeddings.

TinyBERT ms-marco-TinyBERT-L-2-v2 and Qwen2.5-0.5B-Instruct use Apache-2.0 checkpoints pinned in scripts/models_v2.py. Qwen uses native checkpoint precision, 768 input tokens and at most 36 new tokens. Only a single labelled result with no lexical gaps qualifies. The model value must match the extracted value exactly. Documents cannot invoke tools. Quotes still require user review. Original FLAN results remain in research/.

## Final reliability check

Balanced hybrid retrieval is selected in the dashboard and API. The default answer uses numbered excerpts and conservative field matching. Numeric comparisons require comparable units. Inspect the source rows for ambiguous or partial matches.

|Method|Strict passes|Fact spans|Relevant rows|Correct abstentions / abstentions|Absent caught|False refusals|Median ms|
|---|---|---|---|---|---|---|---|
|old6|23/42|36/46|36/56|4/14|4/9|10|23.35|
|new6|37/42|41/46|41/42|9/13|9/9|4|24.04|
|adaptive|37/42|41/46|41/42|9/13|9/9|4|58.02|

Old6 and new6 use six-passage hybrid search before and after the extraction changes. The revised adaptive mode started at three. These are automated reference-span checks on 42 fresh questions. Four answerable questions were refused and one response included a distractor. Human review remains open. See [method and diagnosis](reliability/NOTES.md) and [review sheet](reliability/heldout/review.csv).

## Earlier 153-question study and local operations

Open Performance for the 153-question benchmark, indexing profile and editable cost assumptions. Fast uses BM25 at three, Balanced uses hybrid at six, Thorough uses adaptive retrieval starting at six. Balanced hybrid search with six passages is the default. Adaptive starts at three when explicitly selected. Feedback is optional and stored locally as a hashed answer identifier and a binary vote.

Save library opts into a seven-day parsed-document snapshot, restored by the same browser cookie. Saving or adding documents refreshes snapshot expiry. Delete the saved copy before clearing browser cookies. Reset and demo replacement delete that snapshot. Expired records are purged on library access. Unsaved work, history and reviews remain temporary. Saved semantic indexes reuse local SQLite embeddings after another search. Deleting a snapshot does not erase cached vectors or votes. Use only on a trusted personal computer.

Read [current study and operating notes](study/HANDOFF.md), [metrics](study/frozen2/table.md) and [paired intervals](study/frozen2/paired.json). The strongest document recovery was hybrid at six (139/141), with only 31/153 strict reference passes. Review source text before relying on any answer.

## Historical 2.0 evidence and limits

|Method|R@3|MRR across returned list|Complete docs|Fact recall|ms|Chars|Probes|Conflict TP/FP|Correct abstain / false abstain|Reference hits / rows|
|---|---|---|---|---|---|---|---|---|---|---|
|semantic|0.964|0.939|0.909|0.918|15.274|796.286|0|2/1|3/0|20/34|
|keyword|0.964|0.939|0.909|0.918|0.349|919.857|0|2/1|3/0|20/34|
|hybrid|0.964|0.939|0.909|0.918|13.634|822.857|0|2/1|3/0|20/34|
|rerank|0.964|0.955|0.909|0.918|33.221|839.214|0|2/1|3/0|20/34|
|adaptive|0.964|0.955|1|0.955|41.744|846.786|4.643|2/1|3/0|24/42|

See [evaluation notes](bench_v2/NOTES.md) for denominators and failure analysis. No broad accuracy or statistical superiority claim. Retrieval can find paraphrases that lexical extraction misses. Comparison shows source rows, without reliable arithmetic, date resolution or semantic contradiction classification. A matching quote can be irrelevant. No production security claim.

Historical [v1 instructions](docs/V1_README.md), [pilot](research/RESULTS.md) and original code under legacy/ are preserved.

## Repository guide

- `decisionlens/` and `static/` contain the API, retrieval and answer logic, and browser workspace.
- `study/` contains the 153-question retrieval benchmark. `reliability/` contains the 42-question reliability benchmark and manual annotation materials.
- `research/` preserves the original pilot, including unsuccessful generation and diversification results.
- `legacy/` preserves the internship chatbot. See [licensing and attribution](licenses/NOTICES.md) and the [legacy pipeline guide](docs/LEGACY_PIPELINE_GUIDE.md).

On the 153-question study, hybrid retrieval at six passages recovered all reference documents for 139 of 141 answerable questions. In the separate reliability study, revised hybrid and adaptive search both passed 37 of 42 strict evidence checks. Median response times were 24.04 ms and 58.02 ms respectively on the test machine. The default is six-passage hybrid search.

Validation recorded 29 passing tests in an isolated Windows installation using cached models. Browser checks covered citations, feedback, performance views and document recovery after restart. Additional API expenditure was zero.
