# DecisionLens engineering and research handoff

Use Start-Here.cmd on the prepared Windows machine. From the repository root use ../../work/.venv/Scripts/python.exe for commands below. Source rollback is ../DL-v2-checkpoint.zip. The original, historical pilot and bench_v2 are unchanged. A new evaluation cannot be compared numerically to the previous 14-question pilot as a before/after experiment.

## Reproduction and annotation

Use the supplied dev.json and test.json. build.py records construction on Windows CPython 3.11.9. CPython-LICENSE.txt accompanies shortened, whitespace-normalized standard-library docstrings from math, os, itertools, time, re, shutil and calendar. Remaining documents are fictional engineering operations, warehousing, education and transit notes. Six development examples use random. preflight.json is an earlier unused construction artifact. frozen1 failed on a Windows process handle before test scoring. frozen2 contains the only held-out run. Use python -m study.run replication01 and python -m study.report replication01 with a fresh output name. No generation or evaluator model is used. Frozen file hashes include server files subsequently changed for persistence. The final retrieval implementation adds an optional persistence path, disabled in the benchmark.

153 unique case-insensitive prompts cover 77 factual, 40 inverse, eight follow-ups, eight unanswerable, four each numerical, ambiguous, conflicting, multi-document and wider comparisons. All gold strings were checked against named sources. Labels and templates are code-generated with AI assistance, with no independent review. The inverse questions quote a definition and withhold the identifier. Direct lookups often name the API. These are strong lexical cues. No gold list goes to the retriever. Exact duplicate filtering does not guarantee semantic independence. The 159 short documents are indexed directly by the engine, exceeding the web workspace limit of 20. No claim about long or enterprise corpora follows.

Seven complete configurations plus eight context-off calls yielded 1,079 raw records. The 141 answerable items supply document recall and binary nDCG at three, reciprocal rank over returned passages, all-gold document coverage and macro fraction of labelled strings found in the right file. Strict success requires all strings and no extra rows, or empty output for 12 unclear/absent questions. Citation precision and completeness use matching rows and labelled facts respectively. Every displayed quote was checked against its indexed chunk. Semantic correctness remains unmeasured. Requiring whole clauses penalizes sentence splitting and extra relevant quotes. Four version pairs count as differences, not proven contradictions. Abstention means zero rows. See frozen2/table.md and raw.jsonl. Paired.json uses 2,000 seeded paired question resamples with percentile 95% intervals. Shared templates, small subgroups and overlapping evidence make these exploratory.

## Findings and decisions

Adaptive started at three, averaged 11.38 extra probes, recovered 137/141 complete sets versus hybrid 134/141. The paired difference was +2.13 percentage points with interval -0.71 to +5.67. Reranking increased MRR from .9574 to .9645 at greater latency without a completion gain. Hybrid six reached 139/141, using more context. Follow-up strict scores were 7/8 with and without history. Adaptive conflict flags matched four of four, but only four of twelve unclear or absent questions triggered abstention. Strict score was 31/153. Prioritize human-reviewed paraphrase labels and abstention errors on fresh examples before changing retrieval. Do not retune on these questions.

Use SQLite instead of a separate vector service for this single-user machine. Local persistence is opt-in because extracted text is unencrypted. One inference slot with a three-second queue timeout bounds CPU contention. A 120-second HTTP timeout cannot terminate native work. Logs contain status and elapsed time, without document text. Instruction filtering is heuristic. Extractive answers and no document tools reduce risk. Keep Qwen optional given historical failure. No identity provider, encrypted database, durable backup, malicious PDF sandbox or distributed workers. Avoid shared deployment.

## Capacity and cost

Frozen2/scale.json records file count, indexing milliseconds, mean of five warm hybrid queries and cumulative process peak MiB. At 10/50/159 files indexing took 549/2848/5084 ms and peaks were 452/597/620 MiB. Models were warm. All query configurations shared one process, so separate memory rankings are unavailable. Sequential timing and caches can explain why six appeared faster than three. Performance dashboard computes active kWh from measured balanced query and indexing times times assumed watts divided by 3.6 billion for milliseconds. Monthly local cost adds electricity, hardware and maintenance. Cloud usage is illustrative and excludes operations. At defaults 159 documents and 1,000 calls cost about $25 locally including $10 hardware and one $15 hour, versus $10.32 hypothetical usage. At 10,000 calls cloud usage becomes $100.32. Neither forecast is a vendor quote or a measured electricity bill.

Use cases include an engineer checking specification changes and an operations lead comparing service terms. Suggested gates before a supervised trial are at least 95% complete evidence, 90% abstention recall and 90% independently reviewed claim support on new representative files. Current evidence falls short.

## Verification

26 pytest tests passed with one AnyIO warning. Tests include three workers uploading six isolated 100 KB files, mock-vector disk reuse, real snapshot restoration, injection text and invalid files. node --check static/app.js and pip check passed. python -m study.browser passed with headless Brave and Playwright after replacing a CSP-blocked test predicate. It restarted Uvicorn, recovered four files, checked four passages, cast a temporary test vote and verified the dashboard recalculation. No adoption data. Offline pip dry-run without an index found no Altair distribution. A fresh install remains unverified. No sustained load or hard-timeout test.

## CV

- Extended a local multi-document RAG system with opt-in SQLite recovery, cached embeddings and three retrieval presets.
- Evaluated seven retrieval configurations and a follow-up ablation across 1,079 calls, reporting paired bootstrap intervals and failure cases.
- Built a dashboard relating evidence recovery to latency, memory and cost, and verified restart recovery in a headless browser.

## SOP

Developing DecisionLens taught me to evaluate technical choices through their operational consequences. In a 153-question study, a simpler hybrid search recovered more complete evidence than my adaptive approach, while strict answer quality remained low. I built a dashboard to examine latency, resource use and operating assumptions alongside quality. That experience shaped my interest in Engineering Management and in deciding when an AI system has enough evidence to justify a supervised deployment.