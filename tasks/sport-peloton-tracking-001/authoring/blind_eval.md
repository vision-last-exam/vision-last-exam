# Blind Evaluation & Verification Log — `sport-peloton-tracking-001`

## 1. Local Static, Verifier, Oracle & Shortcut Checks (Revised `22.0 px + Voronoi` Bundle)

- `scripts/validate_tasks.py tasks/sport-peloton-tracking-001`: **PASSED** (`0` errors, `0` warnings).
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan`: **PASSED** (`10/10` probes including `empty_file`, `malformed_json`, `null_root`, `wrong_root_type`, `nan`/`inf`/`-inf`, top-level & nested duplicate keys, and `huge_integer` `10^350` overflow — all exit `0`, `reward = 0`).
- `authoring/test_verifier_regressions.py`: **PASSED** (rejects both reviewer-identified swaps `rider_04`/`rider_05` [24.67 px] and `rider_07`/`rider_12` [24.18 px], close `mid_center` swaps `rider_08`/`rider_12`, midpoint collapses, wrong Voronoi half, and `10^350` integer overflow).
- Blind text-only shortcut probe (copying `init_center` without reading video): **`reward = 0`** (`0/14` riders, `1/28` checkpoints, `max_mid_err = 490.05 px`, `max_final_err = 452.47 px`).
- `Nop`: `reward = 0`; Bit-exact non-ML `Oracle` (`solution/solve.sh`): `reward = 1` (`14/14` riders, `28/28` checkpoints, `max_mid_err = 17.17 px`, `max_final_err = 12.67 px`, minimum nearest-other Voronoi margins `6.88 px` mid / `7.38 px` final).

## 2. Ground Truth Provenance & Visual Media Audit

- **Authoritative source:** ETH Zürich **BikeZ-ETH** controlled mass-cycling experiment ([`zenodo:18098714`](https://doi.org/10.5281/zenodo.18098714), `DJI_20240906110432_0012_D.MP4`, `CC-BY-4.0`), 501 nadir-view frames (`960×540 @ 25.0 fps`, `20.04 s`, zero audio streams, metadata stripped).
- **Seeded identities & visual checks:** 14 of 17 visible cyclists are seeded (`path_px` = `955.9–1,536.4 px`, `0.64–1.15` laps). Visual inspection of frames `0`, `250`, and `500` confirms high-altitude nadir perspective (~15–25 px cyclist silhouettes, 100% faceless -> `strict_zero_face`), zero watermarks/counters/overlays, and genuine sunlit-to-building-shadow transitions and pack overtakes.

## 3. Airgapped Multi-Turn Frontier Blind Evaluation (`web_search = 0`)

| Model (Effort) | Bundle Version | Airgapped | Reward | Stop Reason | Turns | Wall Time | Tokens | Result Breakdown |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `claude-opus-5-5` (`xhigh`) | Revised `22.0 px + Voronoi` (`v0.2.0`) | Yes (`web_search=0`) | **0** | `stop` | `25` | `442.39 s` | `438,024` | **`13 / 14` riders (`27 / 28` checkpoints):** Passed all 14 riders at `mid_center` (`max_mid_err = 18.74 px`) and 13/14 at `final_center`, but suffered a **`206.91 px` identity loss / track swap on `rider_11`** (`mid_err = 18.12 px`, `final_err = 206.91 px`, `final_nearest_own = false`) during the second half-lap across building-shadow transitions and overtakes. |
| `gpt-6.3-astra` (`xhigh`) | Earlier `25.0 px` (`1948f5d`) | Yes (`web_search=0`) | **1** | `stop` | — | — | — | Historical run on earlier `25.0 px` non-Voronoi version (`28/28`, confirming zero ground-truth ambiguity). |
| `claude-opus-5-6` (`xhigh`) | Earlier `25.0 px` (`1948f5d`) | Yes (`web_search=0`) | **1** | `stop` | — | — | — | Historical run on earlier `25.0 px` non-Voronoi version (`28/28`). |

*(Prior local wall/turn-limit runs of `mimo` and `deepseek-v4.1-flash` are excluded and not counted as visual failures.)*
