# PR #305 closure (CoastCam sea-state), fetched 2026-12-29

- Repository: vision-last-exam/vision-last-exam
- PR: #305, title "[Task] geo-coastcam-seastate-fewshot-001: few-shot sea-state grading from coastal camera images"
- State: CLOSED; closedAt 2026-12-29T09:48:35Z; labels: new-task, ai:reject
- Maintainer comment (YihDu, COLLABORATOR, 2026-12-29T09:48:34Z):

> Hi @Henry-Hanyue-Shen, thank you for contributing to Vision's Last Exam!
>
> After reviewing this submission against our updated acceptance criteria in `docs/TASK_DESIGN.md` (`TASK_DESIGN.md §2.1 #2`), we are closing this PR as not selected for `v0.2`:
>
> - **Reason:** This task wraps routine static multi-image 3-class sea-state grading using provided same-camera reference anchors, where reported frontier model accuracy already reaches 20/24 (and up to 23/24–24/24 in reported settings).
>
> To keep VLE focused on genuinely superhuman visual and audiovisual intelligence, we do not accept standard static-image CV classification wrappers (e.g., bundling independent still photos from public classification datasets under all-N exact match), tasks solved end-to-end by generic classical CV/ML pipelines, or tasks relying on sample reverse-filtering / test-set parameter co-calibration.
>
> We appreciate the time and effort you put into this submission. If you believe we misread a key technical detail, please reply here and a maintainer will be happy to take another look. Future submissions with original real-world captures aligned with `docs/TASK_DESIGN.md` are always welcome!

Full PR JSON saved by root at `../coastcam/pr305_closed.json` (outside this folder). Main SHA at start: f562e0b00e572a00b4fc67d43f6fb105f665f6bc.
