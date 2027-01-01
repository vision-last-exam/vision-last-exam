# Provenance & Verification Notes: `game-magic-sleight-001`

## Sources & License

All 10 clips are excerpted from 3 public YouTube close-up coin-magic recordings (`source_license = "YouTube-Standard-Academic-Research"`), cropped neck-down (`strict_zero_face`), muted (`0` audio streams), and stripped of container/stream metadata (`-map_metadata -1 -map_chapters -1 -fflags +bitexact`).

| Clip | Label | Creator | Source Video | Raw Window | FPS | Decisive Cue Frames (0-indexed) | Objective Unedited Reveal (Source) |
| :--- | :--- | :--- | :--- | :--- | ---: | :--- | :--- |
| `clip_01.mp4` | `retained` | Hey Pete! | `https://www.youtube.com/watch?v=nzjbVBskNvQ` | `08:23.95–08:25.95` | 59.94 | `f=23–28` (`67 ms`): coin tilts back onto originating fingertips instead of seating in palm | `08:26.80` right empty; `08:28.51` left reveals coin |
| `clip_02.mp4` | `retained` | Hey Pete! | `https://www.youtube.com/watch?v=nzjbVBskNvQ` | `05:58.50–06:00.05` | 59.94 | `f=79–86` (`117 ms`): silver rim flashes inside retreating right hand (POV) | `06:01.50` left empty; `06:04.50` right reveals coin |
| `clip_03.mp4` | `transferred` | Kinsey | `https://www.youtube.com/watch?v=fYKlITqs7zM` | `00:01.00–00:02.66` | 50.00 | `f=49–51` (`40 ms`): coin tilts up into sweeping left palm; right palm empty at `f=63–68` | `00:04.80` right empty; `00:15.30` left displays coin |
| `clip_04.mp4` | `retained` | Dan Trix | `https://www.youtube.com/watch?v=oQkTPZSz8-s` | `01:44.55–01:46.45` | 50.00 | `f=23–26` (`60 ms`): coin remains pinned at originating fingertip above curling receiving fingers | `01:47.02` right opens empty |
| `clip_05.mp4` | `retained` | Hey Pete! | `https://www.youtube.com/watch?v=nzjbVBskNvQ` | `03:24.30–03:26.30` | 59.94 | `f=36–42` (`100 ms`): lower silver rim passes outside receiving pinky while fingers curl empty | `03:28.26` right empty; `03:28.51` left pops coin up |
| `clip_06.mp4` | `transferred` | Hey Pete! | `https://www.youtube.com/watch?v=nzjbVBskNvQ` | `08:36.68–08:37.92` | 59.94 | `f=14–22` (`133 ms`): coin enters and seats inside cupped open right palm before closure | `08:38.12` right opens showing coin |
| `clip_07.mp4` | `transferred` | Hey Pete! | `https://www.youtube.com/watch?v=nzjbVBskNvQ` | `08:00.10–08:02.10` | 59.94 | `f=47–51` (`67 ms`): coin detaches from originating fingertips and seats flat inside right palm | `08:02.80` right opens showing coin |
| `clip_08.mp4` | `retained` | Dan Trix | `https://www.youtube.com/watch?v=oQkTPZSz8-s` | `01:47.65–01:49.45` | 50.00 | `f=25–27` (`40 ms`): upper silver rim tilts into originating thumb-crotch/finger-curl | `01:49.90` right empty; `01:50.38` left reveals coin |
| `clip_09.mp4` | `transferred` | Kinsey | `https://www.youtube.com/watch?v=fYKlITqs7zM` | `01:51.30–01:52.70` | 50.00 | `f=32–35` (`60–80 ms`): silver coin leaves image-left palm and seats flat in cupped image-right palm before closure | `01:52.90` (`+0.20 s` after clip end, zero hand re-contact) image-right opens displaying coin |
| `clip_10.mp4` | `transferred` | Hey Pete! | `https://www.youtube.com/watch?v=nzjbVBskNvQ` | `08:20.65–08:22.45` | 59.94 | `f=31–35` (`67 ms`): coin drops squarely into receiving palm crease before finger closure | `08:22.85` right opens showing coin |

## Solvability Screening & Anti-Shortcut Balance

- Fully occluded front-angle French Drop clips (where the back of the receiving hand completely hides the coin drop with zero visible coin pixels) were audited at 60 fps and excluded to prevent irreversible occlusion.
- Matched visual scene (`nzjbVBskNvQ` maroon porch) contains 3 `transferred` (`clip_06, 07, 10`) and 2 `retained` (`clip_01, 05`) clips with identical performer, coin, crop, and post-transfer curled originating-hand posture.
- FPS balance is exact across labels: `59.94 fps` has 3 `transferred` / 3 `retained`; `50.00 fps` has 2 `transferred` / 2 `retained`.
- Both transfer directions are strictly 50/50 balanced across classes (`left`-start: 4 T / 4 R; `right`-start: 1 T / 1 R).
- Label order is shuffled non-periodically (`[R, R, T, R, R, T, T, R, T, T]`); unconstrained random-guess pass chance is `(1/2)^10 = 0.098%` (`1/252 = 0.397%` even with known 5/5 balance).
- Visual verification contact sheet of decisive cue frames is provided in `authoring/cue_frames_sheet.jpg`.
