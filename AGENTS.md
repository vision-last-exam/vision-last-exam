# Instructions for Coding Agents

Read [CONTRIBUTING.md](CONTRIBUTING.md) ([中文](CONTRIBUTING_zh.md)) and [docs/TASK_DESIGN.md](docs/TASK_DESIGN.md) ([中文](docs/TASK_DESIGN_zh.md)) before making changes. Their rules apply to coding agents as well as human contributors.

## Repository Layout

```text
.
├── AGENTS.md                        # Coding-agent rules
├── CONTRIBUTING.md / _zh.md         # Task submission, CI, review, and attribution guide
├── docs/TASK_DESIGN.md / _zh.md     # 4-dimension task design & acceptance criteria
├── CONTRIBUTORS.md                  # Public multi-track contributor ledger
├── registry.json                    # Frozen v0.1 baseline (122 tasks + tree hashes)
├── tasks/<task-id>/                 # Harbor 1.4 tasks (environment/, solution/, tests/, optional authoring/)
├── scripts/                         # validate_tasks.py, stage_large_assets.py, update_contributors.py, check_stats.py
├── .agents/skills/vle-review-pr/    # Maintainer & reviewer PR audit runbook
└── .github/                         # Workflows, reviewers.toml, PR & Issue templates
```

## Human Review & Anti-Spam Rules

- Humans own every submission. Verify solvability with the user and make sure the human reads `instruction.md`, PR descriptions, and Issues before posting.
- If an agent drafts a PR, open it as a **Draft**, state which agent/model was used, and leave the PR checklist unchecked for the human to verify before marking it Ready.
- First-time contributors: open **1 PR** first to verify the pipeline instead of opening a batch at once.
- Do not scan `tasks/` to open per-task micro-PRs or Issues. Batch same-class repairs into **one** `task-fix` PR, and do not change intended `v0.1` grading rules.

## Scope, Titles & Required Commands

- New task (`1 PR = 1 Task`): touch only one `tasks/<domain>-<slug>-<nnn>/` folder. Title: `[Task] <task-id>: <short summary>`.
- Existing task fix (`task-fix`): touch only existing `v0.1` task folders (no mixed new tasks or outer repo files). Title: `[Fix] <scope>: <short summary>`.
- Infra / docs (`infra`): touch no `tasks/` files. Title: `[Infra] <short summary>`.
- Media `> 30 MiB` (never commit `> 30 MiB` to Git or use Git LFS):
  ```bash
  python3 scripts/stage_large_assets.py tasks/<task-id> <local-media-dir> --write-dockerfile
  ```
- Run locally before marking a **task PR** Ready:
  ```bash
  python3 scripts/validate_tasks.py tasks/<task-id>
  harbor run -p tasks/<task-id> --agent oracle   # must score 1.0
  harbor run -p tasks/<task-id> --agent nop      # must score 0.0
  ```
- For **infra/docs PRs**, run `python3 scripts/test_validate_tasks.py` and `python3 .github/scripts/test_sync_pr_queue.py`.

## Style & Reviewer Agents

- Keep code, comments, commit messages, and PR/Issue replies short and technical. No emojis or filler.
- Reviewer agents follow [.agents/skills/vle-review-pr/SKILL.md](.agents/skills/vle-review-pr/SKILL.md) and never post comments, approve, or merge without human confirmation.
