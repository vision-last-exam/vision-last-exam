# Independent blind evaluations

The original runs used [the earlier prompt](original-instruction.md). After the repeat and gap were documented, GPT-6.3 Astra xhigh ran once more in a fresh context with the corrected [instruction](../../instruction.md). All runs used the same public images, probe coordinates, answer key and verifier. Each had shell access, Python, image inspection and a 90-minute budget in a separate offline Docker container with no host mounts. Web search was disabled. Each solver submitted a single answer with no grading feedback.

Docker requested two CPUs and 6 GiB. The wrapper set two-CPU affinity and a 6 GiB address-space limit per process. Aggregate memory enforcement was not independently verified.

## Revised prompt

Astra submitted a valid partition and scored 0. It recovered 82/111 groups exactly, including 78/97 two-probe groups and 4/14 larger groups. It recovered 147/211 true links, missed 64 and added 63 false links. Of the 31 s38 links verifiable wholly within s04–s40, it recovered 17 and missed 14. Both Astra runs paired 108 with 121 correctly and assigned 50 to 106 in error. They recovered 72 of the same groups exactly. Each recovered ten additional groups that the other missed. There was one run per prompt, so the comparison does not isolate the effect of the prompt change.

See the revised [submission](revised/answer.json), [report](revised/report.json), [run metadata](revised/trial.json) and [per-probe comparison](revised/by-probe.tsv). The original runs are recorded in [trials.json](trials.json) and [by-probe.tsv](by-probe.tsv).

## Replay

Run from the task directory with the environment dependencies installed. The original trials reference [original-inputs.sha256](original-inputs.sha256) and [as-tested.sha256](as-tested.sha256). The latter predates the task rename from `bio-neurite-continuity-001`. The revised run references [inputs.sha256](inputs.sha256) and [grading-at-rerun.sha256](grading-at-rerun.sha256). The current [grading manifest](grading.sha256) differs from the rerun manifest only in the hash of `task.toml`, whose description now counts images. The solvers did not receive that metadata. The replay below checks all three submissions against the current verifier.

```sh
set -eu
dir=authoring/blind
sha256sum -c "$dir/inputs.sha256"
sha256sum -c "$dir/grading.sha256"
sed 's|  instruction.md$|  authoring/blind/original-instruction.md|' "$dir/original-inputs.sha256" | sha256sum -c -
for run in "$dir"/gpt-* "$dir/revised"; do
  work=$(mktemp -d)
  cp "$run/answer.json" "$work/"
  VLE_WORKSPACE_DIR="$work" VLE_LOG_DIR="$work" bash tests/test.sh
  cmp "$run/report.json" "$work/report.json"
done
```

## Original prompt results

Two IDs form a link if they are in the same group. A ten-probe group contributes 45 links, so the separate count for the 97 two-probe processes tests whether one large group accounts for the failures. The remaining 14 groups include multiple probes on at least one section.

| Trial | Exact groups | Probes in exact groups | Exact pairs among 97 two-probe groups | Larger groups exact | True links found | False joins | Missed links |
|---|---:|---:|---:|---:|---:|---:|---:|
| Astra xhigh | 82/111 | 164/252 | 82/97 | 0/14 | 141/211 | 52 | 70 |
| Sol high | 45/111 | 90/252 | 45/97 | 0/14 | 79/211 | 98 | 132 |

Astra xhigh separated probes 30 and 143, at (666, 138, 38) and (943, 596, 2) in (column, row, section) coordinates. Their projected separation is 535.3 pixels. The submission grouped the first with [199] and the second with [105, 217]. The ten connected tips were distributed over 4 predicted groups.

Sol high separated probes 174 and 211, at (32, 546, 38) and (566, 800, 2) in (column, row, section) coordinates. Their projected separation is 591.3 pixels. The submission grouped the first with [54, 74, 239] and the second with [114, 235]. The ten connected tips were distributed over 8 predicted groups.

Both runs missed 68 of the same true links and shared 8 incorrect joins. The ten-tip reference group contains [69, 78, 106, 110, 116, 118, 124, 145, 193, 235]. See [per-probe comparison](by-probe.tsv) for all 252 decisions, including the other members of every predicted group.

To inspect a common miss, use `python authoring/audit.py /path/to/snemi.zip --probe 30 --output ./inspect` from the task directory. Follow the core through intermediate sections to probe 143.
