# Blind evaluation of the mean-shape revision

A fresh GPT-6.3 Astra xhigh agent received only the current prompt, 208 JPEGs and `records.json` in a Docker workspace with no network or host mounts. The files were hashed inside the container and compared with the [input manifest](inputs.sha256). The solver had shell, Python and image inspection, with web search disabled, a 90-minute limit and no access to the worked solution, source files or grading feedback. The host copied its final answer unchanged and replayed it with the [same verifier](grading.sha256).

Docker requested two CPUs and 6 GiB. The wrapper also set two-CPU affinity and a 6 GiB address-space limit per process. The nested Docker runtime did not establish a separate aggregate memory bound. [Trial metadata](trials.json) gives the command dispatch interval, file digests and software versions in Python, OpenCV, NumPy, SciPy and Pillow order.

## Result

**GPT-6.3 Astra xhigh scored 1** on this revision. It submitted 90 correct unordered pairs, placing all 180 photographs on their original records. The [answer](gpt-6.3-astra-xhigh/answer.json) reproduced the saved [report](gpt-6.3-astra-xhigh/report.json) byte for byte. [Row-by-row comparison](gpt-6.3-astra-xhigh/differences.csv) uses one-based IDs. The last two columns count distances and midpoint sites that do not reproduce the filed values when the investigator's source coordinates for the proposed photos are used after submission. Both counts are zero throughout.

The agent reported matching vein landmarks against calibration images, modeling registration uncertainty and optimizing jointly. It identified records 22 and 90 as its closest competition. Both were assigned correctly. Under the separate reference score, exchanging these intact specimens increases total cost by 9.82, comprising 4.38 from distances and 5.44 from midpoints. The morphology term is unchanged by reordering intact pairs. These are costs from the reference solver. The blind agent did not supply a numeric confidence.

**Why retain a solved task?** A single-template version with the same joint optimizer recovers 60/90. Even with the full reader, independent minima cover just 159 distinct photographs. For record 83 the independent minimum uses w056 and w163. The source pair w056 and w178 ranks 556th by local cost. The visual problem includes faint anatomical structures, shared errors introduced by pose estimation and competition for individual photographs across records. The successful trial is evidence of recoverability. One trial cannot establish a failure rate.

## Replay

From the task root with the task dependencies installed, run the following commands.

```bash
set -eu
sha256sum --quiet -c authoring/blind/{inputs,grading}.sha256
run=authoring/blind/gpt-6.3-astra-xhigh
work=$(mktemp -d)
cp "$run/answer.json" "$work/"
VLE_WORKSPACE_DIR="$work" VLE_LOG_DIR="$work" bash tests/test.sh
cmp "$run/report.json" "$work/report.json"
```

For earlier versions see the [development history](../README.md#earlier-designs). The two frontier results archived at [29f15dd](https://github.com/junhua-l/vision-last-exam/tree/29f15dd1a29237ac93ece445357c6585387d3455/tasks/bio-wing-asymmetry-001/authoring/blind) use distance-only records.
