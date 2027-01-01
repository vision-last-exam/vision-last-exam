# Reproducing `sport-carom-cushions-001` (v3)

## Sources

Two professional dead-vertical overhead three-cushion carom billiards broadcasts on Bilibili (`strict_zero_face` tight table-only crops, zero scoreboards, zero watermarks):

1. `BV1iq4y1D7Rg` — 2016 Three-Cushion Champions Cup (Marco Zanetti vs Torbjorn Blomdahl, `852x480`, `29.97 fps`, 6 clips). Crop: `crop=592:322:126:76`.
2. `BV1NL4y1q7po` — PBA Team League (Lee Mi-rae vs Kim Se-yeon, `852x480`, `30.00 fps`, 4 clips). Crop: `crop=590:320:132:46,scale=592:322:flags=lanczos`.

Clips are shuffled with unique seed **`2026123111`**. Every clip starts strictly on the continuous overhead shot (verified backward frame-by-frame up to `2.0 s` before cue release), shows the white cue ball struck by the player (`10/10`), and ends strictly **`4` frames (`~130-140 ms`) before first cushion contact (`t_c1`)**.

## Calibrated Inner Cushion-Nose Rectangle (`592x322`)

Measured from the dark bevel transition on both source broadcasts:
- `BV1iq4y1D7Rg`: `x=[26, 567]`, `y=[26, 298]` (`541 x 272 px`)
- `BV1NL4y1q7po`: `x=[25, 567]`, `y=[25, 297]` (`542 x 272 px`)
- Shared `instruction.md` coordinate frame: `x_nose=[25.5, 567.0]`, `y_nose=[25.5, 297.5]` (`<= 0.5 px` / `<= 0.0018` max difference).

## Clip Manifest & Sub-Frame `c3_pos` Error Bounds

Each `c3_pos` is computed by fitting linear incoming (`4` pre-impact frames) and outgoing (`4` post-impact frames) white-ball centerlines and intersecting both with the 3rd cushion contact plane (`nose +/- 5.5 px` ball radius). Mean incoming-vs-outgoing discrepancy is **`0.0036`** (max **`0.0090`**, `5.5x` tighter than the `+/- 0.05` tolerance).

| Clip | Source BV | Shot ID | `t_start` | `t_cut` | `t_c3` | Seq3 | `c3_pos` | `disc_norm` |
| :--- | :--- | :--- | ---: | ---: | ---: | :---: | ---: | ---: |
| `clip_01` | `BV1NL4y1q7po` | `P09_W` | `369.967s` | `372.17s` | `373.97s` | `BRT` | `0.7470` | `0.0057` |
| `clip_02` | `BV1iq4y1D7Rg` | `Z69_W` | `2772.536s` | `2774.77s` | `2776.11s` | `BRT` | `0.9103` | `0.0040` |
| `clip_03` | `BV1iq4y1D7Rg` | `Z74_W` | `2914.178s` | `2915.50s` | `2916.78s` | `TLB` | `0.0947` | `0.0008` |
| `clip_04` | `BV1iq4y1D7Rg` | `Z41_W` | `1730.128s` | `1732.50s` | `1734.60s` | `BTR` | `0.2791` | `0.0049` |
| `clip_05` | `BV1iq4y1D7Rg` | `Z80_W` | `3071.001s` | `3072.03s` | `3074.51s` | `LTR` | `0.7310` | `0.0090` |
| `clip_06` | `BV1NL4y1q7po` | `P14_W` | `592.200s` | `595.67s` | `599.37s` | `LTB` | `0.8197` | `0.0020` |
| `clip_07` | `BV1NL4y1q7po` | `P16_W` | `714.867s` | `717.47s` | `719.37s` | `BRT` | `0.9481` | `0.0008` |
| `clip_08` | `BV1iq4y1D7Rg` | `Z16_W` | `659.759s` | `661.17s` | `662.36s` | `BLT` | `0.5824` | `0.0068` |
| `clip_09` | `BV1NL4y1q7po` | `P04_W` | `161.967s` | `164.53s` | `170.13s` | `RTL` | `0.7155` | `0.0017` |
| `clip_10` | `BV1iq4y1D7Rg` | `Z88_W` | `3287.351s` | `3289.87s` | `3293.26s` | `TBL` | `0.6451` | `0.0005` |

## Revision History

- **v2:** Replaced `clip_06` (`Z55_W`, yellow-struck + hair sliver) with `P14_W` (`LTB`, 100% white-struck, zero hair); corrected `clip_08` (`Z16_W`) GT from `BTR` to `BLT` via zero-suppression raw 1-frame blob inspection; clarified object-ball collision timing in `instruction.md`.
- **v3 (clearing `TASK_DESIGN.md §2.3`):** Upgraded per-clip target from sequence-only (`Opus 9/10` near-saturation) to **joint `(cushions, c3_pos)`** requiring both the exact ordered 3-cushion sequence and the normalized 3rd-cushion impact coordinate within **`+/- 0.05`** (`+/- 0.4` long-rail diamond / `+/- 27 px`, `+/- 0.2` short-rail diamond / `+/- 13.6 px`). No MP4 files were modified.

## Encoding & Audit

Exact frame trim (`trim=start:end,setpts=PTS-STARTPTS`), uniform `592x322`, `30 fps`, silent CBR `900 kbps` `libx264` (`yuv420p`, `-an -map_metadata -1 -fflags +bitexact -movflags +faststart`), `start_time = 0.000000`. Total asset size: `2294160 bytes` (`2.19 MiB`, `21.75 s`). Run `python authoring/shortcut_audit.py` to reproduce all 13 joint physics/prior/metadata baselines.
