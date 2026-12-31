# STOP MASS FETCH — wrap up now (lead decision, ~12:24 UTC 2026-12-27)

Lead: "Do not spend 1–1.5h mass-fetching all 2060 images; stop/cancel the range fetch gracefully after current needed evidence is verified. Deliver concise final REPORT/DONE with licence+label verification, probe evidence, explicit design-level conclusion, and whether any different objective task from the released data is plausibly solvable (not called sexing). No submission/packet. Keep artifacts accessible."

Actions taken by parent: the background `fetch_cache.py` was terminated with SIGTERM. Do NOT restart the full fetch. You already have >=138 cached HH19 images (~1.5 GB npz) — enough for the bounded blind probe + power analysis. Use what you have (if you need HH25 for a mini-experiment, fetch at most a small fixed number, not all). 

Please now:
1. Write PREREG.md (hash) for your bounded probe, run it once, log honestly (no cherry-pick; failures included).
2. Write concise REPORT.md + DONE + updated STATE.md covering: licence/provenance/label direction (CC-BY-4.0; Znodo 20316359; PLOS CC-BY; GT gonad+PCR; typo in Zenodo Readme), the updated VLE docs/queue facts (new-task queue OPEN now; auto_assign includes new-task; docs/TASK_DESIGN.md §3.1 ideal-observer standard; §3.4 unsolvable anti-patterns; >=1 flagship model failure gate; random-guess <5%; Jan 10 2027 authorship deadline), direct-sex-classification design-level NO-GO, the power/pass-probability analysis, blind result(s), and a short note on whether any other objective task from the same released data is plausibly solvable (e.g. same-egg cross-stage matching / stage classification — clearly NOT sexing; note licence CC-BY allows derivative but confirm scope with Mahler if pivoting; do not build a packet).
3. No submission/PR/upload. Finish within a few minutes; parent is waiting to relay.

Parent also ran an independent blind probe (Claude Opus 5.5, 4 refs + 12 HH19 queries balanced 6F/6M): 6/12 = chance, reward 0, stored in `blind_parent_independent/`. Do not delete. You may cite it as independent corroboration but your own probe should be your own.
