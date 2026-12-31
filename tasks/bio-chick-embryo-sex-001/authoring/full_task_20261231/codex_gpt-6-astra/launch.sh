#!/bin/bash
cd /tmp/hshen14_sexing_vle_20261231/env_codex || exit 2
/home/hshen14/.local/bin/codex exec --skip-git-repo-check -c sandbox_mode=\"workspace-write\" -c model_reasoning_effort=\"xhigh\" -o /tmp/codex-runs-hshen14/20261230-133254-9340.last.md - < /tmp/codex-runs-hshen14/20261230-133254-9340.prompt.md > /tmp/codex-runs-hshen14/20261230-133254-9340.log 2>&1
