# game-shell-cups-001 · Follow a concealed ball through hand-occluded cup exchanges

## Historical model observations

GPT-6.3 Astra xhigh on the **30-game** version, `web_search=0`, normal stop, valid answer: reward 0, 28/30 in 30 turns. Games 01 and 21 were assigned the middle slot instead of opposite lateral slots. An earlier 15-game pilot was solved; it is not the same bundle. Content filtering is excluded.

These are prior observations, not a blind run on a newly frozen bundle. A timeout, filtering, a tool or provider error and a turn-limit stop are not scored visual failures. Reference solvers and baselines are not model trials.

## Evidence and remaining checks

[Xense Cup_Ball_Tracking_1028](https://huggingface.co/datasets/Xense/Cup_Ball_Tracking_1028), `observation.images.head`. The label comes from the ball exposed after the visible excerpt, not the inferred track. The key lists 30 separate episode IDs, lengths and table conditions; the local reveal sheet permits inspection of later frames. The builder balanced slots and retained cases solved by a development tracker, so 30/30 is a feasibility check, not an out-of-sample estimate. Reconfirm cut/reveal alignment against the full episodes for handoff.
