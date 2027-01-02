# Provenance & Verification Notes — `ind-bimanual-wrist-exo-sync-001`

## Executive Summary

`ind-bimanual-wrist-exo-sync-001` (`D04 Industrial Engineering` x `III. Super-Decoding` x `silent_video`, `strict_zero_face`) benchmarks 3D ego-to-exo kinematic relinking in a bimanual robotic assembly cell (`lerobot/aloha_static_battery`, `Apache-2.0`). From consecutive episodes `0..15` (`0` reverse-filtering, `0` masks, `0` synthetic warps), we package 16 staggered `8.40 s` (`210`-frame, `25.0 fps`, `480x360`) overhead clips (`exo_A`..`exo_P`) and 12 shuffled `1.80 s` (`45`-frame) moving 6-DoF wrist snippets (`wrist_01`..`wrist_12`, 6 left + 6 right undisclosed, `6.68 MiB` total) via exact even-frame `50->25 Hz` clock decimation. Solvers output `wrist_to_exo` (`12-to-16` injective) and `exo_offset_sec` (`+/-0.28 s` across `[0.28, 6.28] s`). In airgapped blind eval (`--network=none`, `web_search=0`, `vle-pinned-cv413:latest` `numpy==2.2.6`, `scipy==1.15.2`, `opencv==4.13.0.92`), `Gemini Neon (High)` (`42.3 min`, `169` tool calls) scored `reward = 0` (`3/12` link, `4/12` offset, `3/12` joint); 50-Hz clock & uniqueness audits verify `12/12` and 11 CV/LOOCV-Ridge ablations score `reward = 0` (`<= 1/12` joint).

## 1. Upstream Dataset & License

- **Dataset:** `lerobot/aloha_static_battery` (`https://huggingface.co/datasets/lerobot/aloha_static_battery`)
- **License:** `Apache-2.0` (permissive commercial & benchmark redistribution; attributed in `NOTICE`)
- **Raw Upstream Checksums (SHA-256):**
  - `data/chunk-000/file-000.parquet`: `0e3bd584b8f4f442d84458f3a4f27ed8c6b1fc6557911bcedf55c345ff3a17d4`
  - `videos/observation.images.cam_high/chunk-000/file-000.mp4`: `d3e6f500bb739ff9fcca72562705d352463cec936347bc05cb914ff635584018`
  - `videos/observation.images.cam_left_wrist/chunk-000/file-000.mp4`: `cc2eb02f406407d7f0412041ee00f64a3938e09dd171d74be679341155f420c6`
  - `videos/observation.images.cam_right_wrist/chunk-000/file-000.mp4`: `7579103ac38764d18e4a119bf347f34a91dee76ea20fae4c76aefaa162c61194`
- **Deterministic Sampling (`Gate 3` & `Gate 18`):**
  - Episodes `0..15` (`600` frames/episode at `50.0 Hz`, `total_tasks = 1`) selected strictly by consecutive index (`0..11` matched with deterministic alternating `cam_left_wrist` on even episodes and `cam_right_wrist` on odd episodes; `12..15` same-cell distractors). Zero human segmentation masks, clicks, or labels exist or were touched.

## 2. Solvability Reason

Each `1.80 s` (`45`-frame) wrist snippet captures decisive 3D physical transitions in the upper non-jaw scene ROI (`y < 240 px`) and jaw cavity—episode-specific white battery-holder guide-rail overhang, Duracell stripe & spring-contact seating geometry, partner-gripper entry/retraction frames, and 6-DoF approach/lift/press-down inflections—simultaneously visible in the `480x360` top-down `exo` stream. Resolving each snippet requires first identifying which manipulator (`left` stabilization arm vs. `right` battery-insertion arm) recorded the clip from 3D perspective, matching episode-unique table placement (`min_pairwise_RMS = 20.61` gray levels across `exo_A`..`exo_P`), and locking contact keyframes across views. Exact even-frame `50 -> 25 Hz` hardware decimation yields `0.000 s` inter-stream drift, and the `+/-0.28 s` (`+/-7` frames at `25.0 fps`) tolerance is `7x` wider than `0.04 s` single-frame quantization while spanning a `21.4x` (`6.00 s`) offset dynamic range.

## 3. Packaged Asset Manifest & Hardware Clock Mapping

| Asset Path | Source Episode & Camera | Raw 50-Hz Window | Offset GT | Bytes | SHA-256 |
|---|---|---:|---:|---:|---|
| `exo/exo_A.mp4` | `ep 10` (`cam_high`) | `[170, 590)` | — | 358,574 | `c31456761bb3475e895280e03050bda498d2b88a4f0db6b21e5191c45c27ffa2` |
| `exo/exo_B.mp4` | `ep 11` (`cam_high`) | `[170, 590)` | — | 372,140 | `c091dca73ed8f770d937fc53d25ddd622817457623d2619627dfb31fd86e8ce5` |
| `exo/exo_C.mp4` | `ep 01` (`cam_high`) | `[106, 526)` | — | 342,356 | `a448480feac6e203f5f2b1332e9296055f5c484b000520323a96f4c08b331ca7` |
| `exo/exo_D.mp4` | `ep 09` (`cam_high`) | `[168, 588)` | — | 366,122 | `dd5bb0c56bc9604f541059614294214ef27b369f9d08a2e2d269827f28204484` |
| `exo/exo_E.mp4` | `ep 08` (`cam_high`) | `[150, 570)` | — | 365,677 | `a07fe00f2b142fab6cc62f531a020026bd77928dce1ca998a40012764be34bf1` |
| `exo/exo_F.mp4` | `ep 02` (`cam_high`) | `[108, 528)` | — | 339,156 | `8d5ef6b7165e53ca4ab0a9ae6cf616c149ef1c7567615cd6d134f61d1c71402c` |
| `exo/exo_G.mp4` | `ep 07` (`cam_high`) | `[170, 590)` | — | 368,825 | `b01bcddd489976f5bdc13d8a3f062cc23be041bd3dc186a1cb6a9cf47d861ee9` |
| `exo/exo_H.mp4` | `ep 15` (`cam_high`, dist) | `[164, 584)` | — | 372,887 | `5be90c9c9240a31b763ab0312f35649562258400f35fec1c1b77793a372b43ab` |
| `exo/exo_I.mp4` | `ep 14` (`cam_high`, dist) | `[136, 556)` | — | 374,464 | `8cba27c35c9f4a5a400df6cf98600d9a858b6b46343790fdc9a04c9c370ae608` |
| `exo/exo_J.mp4` | `ep 12` (`cam_high`, dist) | `[72, 492)` | — | 336,087 | `e1af00f6013ae5dd0bdb1f99fafd7de966a551f54d9ec919842e019eddf6991b` |
| `exo/exo_K.mp4` | `ep 13` (`cam_high`, dist) | `[104, 524)` | — | 352,925 | `70cac433c37ec1412f513538b49f665b50f54eb35d6fb890dc2020198a400c43` |
| `exo/exo_L.mp4` | `ep 03` (`cam_high`) | `[170, 590)` | — | 343,735 | `f57bb2ae2bdb2e154dbee49ff562b244d9e3afe61fd6ecc0940ab9baea63fcf0` |
| `exo/exo_M.mp4` | `ep 04` (`cam_high`) | `[170, 590)` | — | 351,528 | `f8b9172bda79e1996993119f3d80f2cc2c089300e1e9c5dd5101f5573f5c7885` |
| `exo/exo_N.mp4` | `ep 05` (`cam_high`) | `[108, 528)` | — | 353,366 | `d08b940d63f97c170a42268ed2a5f412fe608d37a04fb766b2602ad967c60c4f` |
| `exo/exo_O.mp4` | `ep 06` (`cam_high`) | `[170, 590)` | — | 361,057 | `fe1313aab8688cb85398ef2f02bd86c8ee3c0d131d179ca85f7adcf5e9236eb7` |
| `exo/exo_P.mp4` | `ep 00` (`cam_high`) | `[98, 518)` | — | 350,601 | `2e4625ba5f086b2101ca673e61cb46af228c1b30fc3392ff13340899f658870f` |
| `wrist/wrist_01.mp4` | `ep 07` (`cam_right_wrist`) | `[266, 356)` | `exo_G @ 1.92 s` | 135,648 | `d4d39ad6556b64f9d0003a0bb5cc8ffd96f5856d36c23c74a47f637cccc97bc2` |
| `wrist/wrist_02.mp4` | `ep 02` (`cam_left_wrist`) | `[150, 240)` | `exo_F @ 0.84 s` | 101,526 | `c22b0ad6e773c3b9b332e39768f841a8088fa4c2b22902db677923d42cc1ef8c` |
| `wrist/wrist_03.mp4` | `ep 08` (`cam_left_wrist`) | `[164, 254)` | `exo_E @ 0.28 s` | 110,121 | `f83443bad14f5b9895eadbe5e4e504bf1b01ec2ceafe6440be50f687b9a7075d` |
| `wrist/wrist_04.mp4` | `ep 00` (`cam_left_wrist`) | `[166, 256)` | `exo_P @ 1.36 s` | 106,497 | `a41651735ca3a48cd4af617a8a72e814835f64c5ab404da178eb04df15d840af` |
| `wrist/wrist_05.mp4` | `ep 05` (`cam_right_wrist`) | `[340, 430)` | `exo_N @ 4.64 s` | 101,229 | `262d25ff793d2a459ea87516c7524c1edf36ae8cb04601495ed56e3ac2685e27` |
| `wrist/wrist_06.mp4` | `ep 04` (`cam_left_wrist`) | `[430, 520)` | `exo_M @ 5.20 s` | 83,695 | `73a01119131b0757c329b081016e1ae256cf0cb4a7e2ea30979b3eaa14c53d2e` |
| `wrist/wrist_07.mp4` | `ep 10` (`cam_left_wrist`) | `[484, 574)` | `exo_A @ 6.28 s` | 90,498 | `b0b97efcff8e477672438dd5d26bd3a7eb4f69d561924b5c9921837a2adc49ad` |
| `wrist/wrist_08.mp4` | `ep 11` (`cam_right_wrist`) | `[294, 384)` | `exo_B @ 2.48 s` | 117,172 | `0d7571b23d7efc5ef7a5f0d60b86067ac4a407542b4b5a2dd670bd0c23843b81` |
| `wrist/wrist_09.mp4` | `ep 03` (`cam_right_wrist`) | `[320, 410)` | `exo_L @ 3.00 s` | 135,193 | `6f399c49a1ef92a85ff608da4fc375a5361443ecc0045fad3c244ab3fe9abd65` |
| `wrist/wrist_10.mp4` | `ep 01` (`cam_right_wrist`) | `[312, 402)` | `exo_C @ 4.12 s` | 105,041 | `6c1177f09ea8a13f2fee0b304ebd729b86ededcfd5f58709eeef94c2b6b97fbe` |
| `wrist/wrist_11.mp4` | `ep 06` (`cam_left_wrist`) | `[458, 548)` | `exo_O @ 5.76 s` | 88,910 | `78d124c6dabac1a26b892ca14bc59cb879daefa3b2893a8efcd730763bc632fb` |
| `wrist/wrist_12.mp4` | `ep 09` (`cam_right_wrist`) | `[346, 436)` | `exo_D @ 3.56 s` | 121,479 | `b4d1ab73c65f00ea3549e0943d88e14eab01d4c87817a728725c80f066dc7a42` |

## 4. Verification & Anti-Shortcut Summary

- `authoring/independent_second_estimator_audit.py`: verifies `12/12` exact 50-Hz global frame-clock GT derivation (`0.000 s` diff), stream/metadata hygiene across all 28 MP4s, pairwise overhead physical distinctness (`min_pairwise_RMS = 20.61 >= 18.0`), `12/12` active 3D wrist dynamics across `0.85x..1.15x` threshold perturbations, and `0.0` score on blank media (supports `--task-root`, `--assets-dir`, and `--workspace`).
- `authoring/ablation_baselines.py`: all 11 classical CV & latent-projection shortcuts (`metadata`, `RGB+HSV histogram`, `SIFT+D4 RANSAC`, `ORB+RANSAC`, `global frame-diff`, `split L/R frame-diff`, `Farneback flow`, `white-area curve`, `spatial-grid PCA`, `oracle 11-pair LOOCV Ridge`, and `constant midrange/median/zero`) score `reward = 0` (`<= 2/12` joint), plus exact `Decimal` boundary probes (`+/-0.28 -> 1`, `+/-0.2801 -> 0`).

## 5. Airgapped Frontier Blind Evaluation (`authoring/frontier_self_eval.json`, `authoring/blind_eval_failure_analysis.md`)

- **Model & Container:** `Gemini Neon (High)` (`gemini-4-neon-high`) inside `--network=none` `vle-pinned-cv413:latest` (`python:3.11-slim`, `numpy==2.2.6`, `scipy==1.15.2`, `pillow==11.1.0`, `opencv-python-headless==4.13.0.92`), `web_search_calls = 0`, `outside_workspace_reads = 0`.
- **Effort & Score:** `2,539 s` (`42.3 min`), `72` turns, `169` tool calls (`77` `read_file`, `46` `run_command`, `42` `write_file`) -> **`reward = 0`**, **`wrist_to_exo_hits = 3/12` (`25.0%`)**, **`exo_offset_hits = 4/12` (`33.3%`)**, **`items_joint_passed = 3/12` (`25.0%`)** (falsely assigned distractors `exo_H, exo_I`; omitted `exo_G, exo_N`; failed offset errors `0.20..1.36 s`, mean `0.85 s > 3x` tolerance).
