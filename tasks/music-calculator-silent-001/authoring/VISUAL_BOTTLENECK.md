# Visual bottleneck and originality

The silent overhead video shows five musical desktop calculators, four AR-7778 models and one Deli No. 1526. The performer moves both hands across adjacent keypads. At around 4.5 s, the moving hand overlaps the central and adjacent keypad; around 14.5 s, three neighboring keypad regions are occupied by hands. Finger occlusion conceals individual button legends and contact points, making a hovering finger visually similar to a depressed key.

A solver must identify the correct physical device, recover the local key event from neighboring frames, and interpret recurrent gestures and timing in the context of each device's musical mode. Distinct keypad geometries and instrument-dependent pitch mappings prevent directly treating all five calculators as a standard keyboard. The target is the composition, not a prescribed transcription of every press.

## Comparison with existing VLE tasks

| Existing task | Core difference |
| --- | --- |
| [Silent piano](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/music-piano-silent-002) | One standard, globally ordered pitch layout; note or onset-group transcription. Here the solver must resolve separate devices and local keypad relationships first. |
| [Pen-click song](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/music-pen-click-song-001) | A single retractable pen encodes timing and gaps. Multiple spatially distinct pitch-producing interfaces provide additional pitch-related visual cues here. |
| [Silent penbeat](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/music-penbeat-silent-001) | Percussion strike timing, type and hand; no device-dependent pitch mapping. |
| [Silent erhu](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/music-erhu-silent-001) / [rolling-shutter guitar](https://github.com/vision-last-exam/vision-last-exam/tree/main/tasks/music-guitar-rollingshutter-001) | Fretless geometry or optical string-vibration inference rather than discrete actions on multiple nonstandard keypads. |

The completed [GPT-6.3-Astra xhigh run](FRONTIER_SELF_EVALUATION.md) applied optical flow and localized motion analysis but misidentified the composition. The agent identified temporal repetitions but could not reliably resolve the actuation and device-specific pitch relationships needed to identify the composition.
