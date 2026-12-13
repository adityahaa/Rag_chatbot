# Final reliability checkpoint

Start with [diagnosis and reproduction](reliability/NOTES.md) and [new results](reliability/heldout/results.md). The clean environment passed the headless restart, citations, feedback and cost recalculation workflow using local Brave. Keep earlier study results frozen.

## CV bullets

- Improved strict extractive evidence matches from 23 to 37 of 42 fresh questions using source-aware filtering and cited comparisons.
- Reduced false refusals from ten to four across 33 answerable cases while detecting all nine insufficient-evidence cases in an internal benchmark.
- Verified a clean Windows installation with 29 passing tests and a headless browser check covering server restart and document recovery.

# Current DecisionLens handoff

Read [study/HANDOFF.md](study/HANDOFF.md) first. Prior checkpoint follows.

# DecisionLens 2.0 checkpoint

Start with README.md and bench_v2/NOTES.md. V1 context is archived in docs/V1_HANDOFF.md. Rollback of edited app sources and docs is available in ../DL-before-v2.zip. Setup.ps1 changes are separate from that ZIP. Original history and research remain in place.

Prepared interpreter ../../work/.venv/Scripts/python.exe. Main path decisionlens/server.py -> qa.py -> retrieval.py and local_v2.py. Frontend static/. Models installed locally. No push or deployment. Keep heldout1 unchanged. Use new cases for any future tuning. Next priorities are independently labelled long documents, better prose and table matching, and measured multi-step reasoning. No paper work requested.
