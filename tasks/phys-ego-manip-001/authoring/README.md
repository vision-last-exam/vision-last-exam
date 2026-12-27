# Authoring & Validation Notes — `phys-ego-manip-001`

- **Domain:** `D01 Physical Sciences`
- **Capability:** `III. Super-Decoding`
- **Modality:** `silent_video` (`8` silent `640x640` `15 FPS` `5.0 s` H.264 MP4 clips, `0` audio streams, `14 MiB` total, `strict_zero_face`)
- **Source:** `bop-benchmark/hot3d` (`CC-BY-SA-4.0`, Meta Project Aria + OptiTrack mm 6DoF GT)

## Solvability Reason

Decisive physical cues reside in the stationary room background texture across all 75 upright pinhole frames (`camera.json`: `fx = fy = 340.0`, `cx = cy = 319.5`) combined with the visible 3D trajectory and rigid orientation of each clip's asymmetric manipulated object across the 16 `checkpoint_frames`. Static-background SfM decouples 6-DoF head ego-motion `R_cam(t), C_cam(t)` (up to global scale) so stationary tabletop objects remain fixed in world coordinates while manipulated objects exhibit true world-frame motion; because both `path_tortuosity_ratio` (`sum ||p_m - p_{m-1}|| / ||p_15 - p_0||`) and `net_rotation_deg` (`geodesic(R_74 R_0^T)`) are strictly scale-invariant, global metric scale cancels out identically without requiring external scale bars or object dimensions. All 8 clips maintain strictly separated moved (`>= 12 cm`) vs. stationary (`<= 1.5 cm`) sets, widely spaced tortuosity ratios (`1.02` to `9.85`, minimum gap `>= 0.21`), and asymmetric targets (`vis >= 0.71` at endpoints) anchored against millimeter OptiTrack motion-capture ground truth.

## Airgapped Frontier Model Failure Attribution (`--network none`)

| Model | Effort | Turns | Elapsed | Valid JSON | Checks Passed | Ranking | Max Tort Rel Err | Max Rot Err | Reward |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `GPT-6.3 Astra` (`gpt-6.3-astra-azure`) | `xhigh` | 24 | 1401.0 s | Yes (`err=None`) | **21 / 25** | Fail | `54.0%` | `6.76°` | **0** |
| `Claude Opus 5.6` (`claude-opus-5-6-official`) | `xhigh` | 24 | 853.0 s | Yes (`err=None`) | **9 / 25** | Fail | `91.0%` | `85.44°` | **0** |

`GPT-6.3 Astra xhigh` passed `8/8` `moved_objects`, `8/8` `net_rotation_deg` (`max err = 6.76°`), and `5/8` tortuosity ratios (confirming unambiguous prompt clarity and well-posedness), but failed full-trajectory 3D tracking under hand occlusion on 3 clips (`clip_02` pouring loop err `3.03`, `clip_05` slide err `0.42`, `clip_08` back-and-forth err `1.22`) and failed `tortuosity_ranking`. `Claude Opus 5.6 xhigh` produced schema-valid JSON but scored `9/25` (`reward = 0`).
