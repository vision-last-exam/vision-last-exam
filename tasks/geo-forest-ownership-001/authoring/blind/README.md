# Independent blind evaluations

Each model started in a fresh context. Its only task inputs were the prompt and public assets, checked against the input manifest inside a separate Docker container with no network or host mounts. Both agents had shell, Python, image inspection and up to 90 minutes. Web search was disabled. Each provided a single final submission and received no grading feedback. The host copied and graded each file without edits. Both saved answers reproduced their reports byte for byte on replay.

Docker requested two CPUs and 6 GiB per trial. The command wrapper also set two-CPU affinity and a 6 GiB address-space limit per process. The nested Docker runtime did not establish an independent aggregate memory bound. [Run metadata](trials.json) records the first and last command dispatch, the two file manifests, answer digests and software versions in Python, OpenCV, NumPy, SciPy and Pillow order.

## Replay both answers

Run in this task directory with the environment dependencies installed.

```sh
set -eu
sha256sum -c authoring/blind/inputs.sha256
sha256sum -c authoring/blind/grading.sha256
for run in authoring/blind/gpt-*; do
  work=$(mktemp -d)
  cp "$run/answer.json" "$work/"
  VLE_WORKSPACE_DIR="$work" VLE_LOG_DIR="$work" bash tests/test.sh
  cmp "$run/report.json" "$work/report.json"
done
```

The original manifests cover the instruction, the public files, the task configuration and the main grading files. The two private masks were checked separately against an independent rebuild from the source. Verify them with `sha256sum -c authoring/blind/masks.sha256`.

## Instance analysis

Astra xhigh matched 90/115 trees. Median best IoU was 0.738, with 12 trees below 0.25. Predicted label 74 included 13,518 of the 13,815 returns from tree 10, but also 327,864 from tree 9. Tree 10 reached only 0.039 IoU. Tree 79 has 93,131 returns. Its two largest fragments were 45,049 in label 8 and 17,853 in label 5. Its best IoU was 0.476.

Sol high matched 75/115 trees. Median best IoU was 0.645, with 17 trees below 0.25. Predicted label 1 included 30,759 of the 30,789 returns from tree 81, but also 54,792 from tree 79. Tree 81 reached only 0.265 IoU. Tree 79 has 93,131 returns. Its two largest fragments were 54,792 in label 1 and 31,708 in label 47. Its best IoU was 0.355.

Both missed 21 of the same reference trees. For 7 of these, neither run had even one candidate with IoU at least 0.25.

The [per-tree table](by-tree.tsv) lists each one-to-one match. For an unmatched tree it shows the label with greatest IoU, which may be part of a different match. All overlaps use individual returns. Label numbers refer to the original submissions and are independent across the two runs. The last column gives the full split of each reference tree across the predicted labels in descending count order.

## Threshold and size checks

The official decision uses IoU 0.50 and 110 matches. The following diagnostic varies the IoU cut only, keeping the full stand and both answers unchanged. Each row recomputes the maximum number of eligible matches via a sparse bipartite graph. The return-count bands use the original 0.50 threshold. A missed tree counts as fragmented if its largest piece contains less than 60% of its returns. It counts as absorbed if over 70% of its returns lie in a single cluster with a still larger contribution from another tree. Other errors need not fit either definition.

Reproduce by running `python authoring/analyze.py` from the task directory.

```text
gpt-6.1-sol-high
  IoU 0.25   92/115
  IoU 0.30   87/115
  IoU 0.40   79/115
  IoU 0.50   75/115
  IoU 0.60   64/115
  [0,1000) returns   11/20
  [1000,10000) returns   11/31
  [10000,100000) returns   45/56
  [100000,4522964) returns   8/8
  fragmented 13, absorbed 21
  all unmatched IDs [3, 14, 18, 21, 24, 38, 40, 41, 49, 50, 52, 59, 62, 63, 64, 67, 70, 71, 73, 75, 77, 78, 79, 80, 81, 83, 85, 86, 87, 91, 93, 97, 98, 100, 102, 104, 111, 112, 113, 114]
gpt-6.3-astra-xhigh
  IoU 0.25   102/115
  IoU 0.30   100/115
  IoU 0.40   97/115
  IoU 0.50   90/115
  IoU 0.60   81/115
  [0,1000) returns   11/20
  [1000,10000) returns   18/31
  [10000,100000) returns   53/56
  [100000,4522964) returns   8/8
  fragmented 5, absorbed 15
  all unmatched IDs [3, 10, 14, 18, 21, 24, 41, 49, 50, 59, 62, 63, 67, 70, 77, 79, 84, 85, 86, 87, 93, 95, 98, 101, 114]
Common misses [3, 14, 18, 21, 24, 41, 49, 50, 59, 62, 63, 67, 70, 77, 79, 85, 86, 87, 93, 98, 114]
```
