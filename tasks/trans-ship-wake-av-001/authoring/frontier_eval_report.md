# Frontier Offline Blind Evaluation Report (`trans-ship-wake-av-001`)

Both frontier agents ran **100% offline (`web_search = 0`)**, strictly isolated to the 16 anonymized media files with full Python DSP tools (`numpy`, `scipy`, `cv2`, `ffmpeg`) and zero time pressure. Audio labels reflect the lossless zero-fixed-point packaging rename (`audio_01..08`).

## Summary Scorecard
| Model | Effort | Runtime | Pair Accuracy | Exact Match (`EM`) | Verdict |
|---|---|---|---|---|---|
| **Claude Opus 5.6** | `xhigh` | ~11 min | **`3/8 (37.5%)`** | **`0`** | **GO** |
| **GPT-6.3 Astra** | `xhigh` | ~15 min | **`3/8 (37.5%)`** | **`0`** | **GO** |
| Inter-model agreement | — | — | `2/8` (`video_08` HIT, `video_03` MISS) | Union HITs: **`5/8 (62.5%)`** | §3.1 Solvable |

## Per-Clip Comparison
| Video | GT Audio | Claude Opus 5.6 | GPT-6.3 Astra | Source Author |
|---|---|---|---|---|
| `video_01` | `audio_05` | `audio_05` (HIT) | `audio_06` (MISS) | `Спасимир` |
| `video_02` | `audio_06` | `audio_01` (MISS) | `audio_05` (MISS) | `Jan Ainali` |
| `video_03` | `audio_07` | `audio_08` (MISS) | `audio_08` (MISS) | `火車柏` |
| `video_04` | `audio_01` | `audio_07` (MISS) | `audio_01` (HIT) | `FkMohr` |
| `video_05` | `audio_04` | `audio_04` (HIT) | `audio_07` (MISS) | `Hương Lúa . MT` |
| `video_06` | `audio_08` | `audio_02` (MISS) | `audio_04` (MISS) | `Kauko Helavuo` |
| `video_07` | `audio_02` | `audio_06` (MISS) | `audio_02` (HIT) | `Benoît Prieur` |
| `video_08` | `audio_03` | `audio_03` (HIT) | `audio_03` (HIT) | `Leonhard Weese` |

## Key Findings
- **Zero shortcut exploitation**: Both models verified uniform headers and found no flux-envelope, kymograph, or cepstral shortcuts.
- **Complementary §3.1 solvability**: Both nailed `video_08 -> audio_03` (Foilcat `1.4/2.8 kHz` waterjet + pass-by Doppler); Opus solved `video_01` (barge low-freq displacement) and `video_05` (`25.2 Hz` river diesel comb); GPT-6.3 Astra solved `video_04` (car ferry emerging wake + `50/150 Hz` machinery) and `video_07` (planing motorboat bow-spray hiss).
- **Red-team evolution**: R1 freight rail (`Opus 8/8`) surfaced `Gate 8`; R2 jet aircraft (`Opus 8/8`) surfaced `Gate 9` (Lloyd's Mirror cepstral delay); R3 horizontal maritime cruising (`12/12` gates pass) holds both flagships to `37.5%` / `EM = 0`.
