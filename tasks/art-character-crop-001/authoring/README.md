# art-character-crop-001

A single 366 × 1308 crop removes the face, scene and captions. The key operation is tracing two nearly overlapping weapons through one closed hand, then connecting their construction and handling to the depicted character.

## Solvability Reason

Below the fist, two distinct metal end caps terminate two dark grips, while two long blade outlines diverge above the guard. Following the inner and outer edges past the overlap explains the narrow V as two separate straight swords held together in one hand. For anyone familiar with *Romance of the Three Kingdoms*, the paired swords readily bring Liu Bei to mind. The dark cuff and the way he holds both swords in one hand further support the identification even though the crop hides his face.

## Ground Truth Provenance

I identified the original scene and episode. The supplied crop comes from a third-party still found through image search. A separate episode still shows the same grip and costume together with the character’s face, providing an independent identity check. The original hosting page and redistribution terms for the search result have not been established.

The [episode 36 still at about 39:26](https://cdn.subku.app/images/36/0435.webp) from the 2010 series Three Kingdoms shows Liu Bei addressing his troops. The two pommels, fingers, guard and dark cuff align with the crop.

## Frontier Model Self-Evaluation

GPT-6.3 Astra xhigh · 2026-12-29 UTC · `web_search = 0` · `reward = 1` · 334.31 s · valid JSON · completed.

A fresh Codex CLI session received the submitted asset and instructions. Search and external connectors were disabled. Linux Landlock restricted file access and seccomp denied sockets for both local tools. The inference client stayed connected. The solver ran 8 commands and received 8 images. The 7200-second limit was inherited from the task.

The solver enlarged the grip, changed the contrast and inspected a mirrored, rotated view. It identified paired weapons and explicitly described its answer as a best guess. The answer was correct.

[Original tool calls, visible messages and answer](trajectory.md)

## Grading

The verifier accepts one name in `character` in the original script or a listed romanization. Extra fields and multiple guesses score zero. The prompt now states the existing 4096-byte limit and normalization rules. The recorded trial used the earlier wording shown in the transcript. The image and scoring code are unchanged. The verifier normalizes Unicode compatibility forms, case and whitespace. Scoring is categorical.

## AI usage disclosure

Codex assisted with metadata removal, task wording, source comparison, verifier code, tests and this draft. Earlier exploratory trials used Astra and Sol. A separate model session performed the recorded self-evaluation. I supplied the crop, identified the television production, episode and scene, and clarified how the still was found.
