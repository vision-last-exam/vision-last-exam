# Official validator and Harbor results (DGX Spark, 2026-12-28; re-run 2026-12-29)

## 2026-12-30/31 recheck on latest main (submission branch)

- Task tree added to a fresh clone of VLE main `4bdf83b997ac2f07816acea11ae6242510161c59` (branch
  `task/bio-chick-embryo-sex-001`). `python3 scripts/validate_tasks.py tasks/bio-chick-embryo-sex-001` gave
  **Validation PASSED (1 task(s) checked, 0 warning(s), v0.1 registry=122 frozen tasks)**.
- Harbor 0.31.0 (`uvx --from harbor==0.31.0`, siai-0, Docker 29.1.3): **oracle mean 1.000** (job
  `2026-12-30__20-26-03`, 1 trial, 0 exceptions), **nop mean 0.000** (job `2026-12-30__20-27-03`, 1 trial,
  0 exceptions). Logs: `harbor_oracle_20261231.log`, `harbor_nop_20261231.log`.
- `scripts/check_verifier_robustness.py`: all 10 probes PASS (`verifier_robustness_20261231.txt`).
- `environment/`, `tests/`, `solution/`, `instruction.md` and `task.toml` are unchanged from commit `ba4614e`.

## 2026-12-29 recheck after policy response

- Rebased the task commit onto updated VLE main `f562e0b00e572a00b4fc67d43f6fb105f665f6bc` (which adds the new
  §2.1 #2/#5 prescreen gates) and ran the **updated** `scripts/validate_tasks.py`:
  **Validation PASSED (1 task(s) checked, 0 warning(s), v0.1 registry=122 frozen tasks).**
- Harbor 0.31.0 re-run on the updated branch: **oracle mean 1.000** (job `2026-12-29__19-44-42`, 1 trial, 0
  exceptions), **nop mean 0.000** (same date, job status DONE at 19:45:17). Logs: `harbor_oracle_20261229.log`,
  `harbor_nop_20261229.log`; status `/home/antares/sexing_vle_sprint/harbor_results/status.txt`.
- Task assets/GT/evaluator were not changed by the 2026-12-29 response work.

- VLE repo: `vision-last-exam/vision-last-exam`, main HEAD `81a6630` (cloned 2026-12-28; includes docs/CONTRIBUTING.md,
  docs/TASK_DESIGN.md, scripts/validate_tasks.py).
- `python3 scripts/validate_tasks.py tasks/bio-chick-embryo-sex-001` → **Validation PASSED (1 task(s) checked, 0 warning(s), v0.1 registry=122 frozen tasks)**. (Run after final assets + authoring copied.)
- Harbor CLI 0.31.0 in `/home/antares/sexing_vle_sprint/harbor_venv`; Docker engine on DGX.
  Docker Hub IPv6 pull timed out initially; `docker pull mirror.gcr.io/library/python:3.11-slim` worked and was
  tagged locally as `python:3.11-slim`; subsequent builds ran normally. (This is a local infrastructure workaround,
  not a task change.)
- **oracle**: `harbor run -p tasks/bio-chick-embryo-sex-001 --agent oracle` → reward mean **1.000** (1 trial, 0
  exceptions; job `/home/antares/sexing_vle_sprint/harbor_results/jobs_oracle/2026-12-28__08-44-52/`).
- **nop**: `--agent nop` → reward mean **0.000** (1 trial, 0 exceptions; job `/home/.../jobs_nop/2026-12-28__08-46-15/`).
  Logs: `harbor_results/oracle.log`, `harbor_results/nop.log`.
- First oracle/nop attempt (2026-12-28 08:43) failed only because Docker Hub pull timed out; those failed job
  directories are not used as evidence. Successful jobs are the 08:44:52 oracle and 08:46:15 nop runs.

## Verifier edge-case tests (local Python, tests/evaluate.py)

oracle → reward 1; nop/missing → 0; all-A (single wrong pair) → 0; duplicate key → 0; extra key → 0; lowercase
letter → 0; missing pair → 0; boolean value → 0; empty file → 0. All invalid inputs exit 0 with reward 0 and
report.json written (never crash). See `authoring/edge_case_test.txt`.
