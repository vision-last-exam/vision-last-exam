# Authoring Notes: `bio-dendro-rings-001`

## Provenance & Construction
- **Source:** [UruDendro v2](https://zenodo.org/records/15110647) (Marichal, Passarella & Randall, Concept DOI `10.5281/zenodo.15110646`, `CC-BY-4.0`) — real macroscopic transverse cross-section photographs of *Pinus taeda* L. trees with manual annual growth-ring delineations by 2 to 5 independent dendrochronologists per disc.
- **Selection & sanitization:** 12 discs from 12 distinct trees (`F02b`, `F03e`, `F04b`, `F09b`, `F10a`, `L02b`, `L03a`, `L04a`, `L07a`, `L08b`, `L09a`, `L11b`) where all independent annotators achieved 100% unanimous consensus on the exact annual ring count (`15` to `23` rings per disc, `226` rings total). Identifiers are shuffled into `D01..D12`, rotated by independent lossless quarter-turns, uniformly resized to `896x896` RGB PNGs (eliminating physical diameter shortcuts), and stripped of metadata.

## Closed Solvability Proof (`verify_solvability.py`)
Running `python3 authoring/verify_solvability.py` on the final 12 PNGs under `environment/assets/discs/`:
- Automatically initializes each disc center from the wood-mask centroid, extracts 72 radial red-channel profiles (suppressing fungal blue-stain interference), rejects rays intersecting dark radial drying cracks (`p2 < 40`), detects outward latewood-to-earlywood transitions via Gaussian-smoothed (`sigma = 2.0`) MAD-normalized radial derivative (`distance = 7`, `prominence = 3.95`), and aggregates the 65th-percentile clean ray count.
- **Result:** `12 / 12` pass within `+/- 1` ring (`5 / 12` exact `err = 0`, `7 / 12` `|err| = 1`), achieving `reward = 1` with zero external metadata. Sensitivity sweep confirms a broad stable diagonal (`7` distinct `(prominence, percentile)` pairs across `prominence in [3.70, 3.95]` and `percentile in [55, 70]` achieve `12 / 12`).

## Anti-Shortcut Audits
- **Random-guess baseline:** With plausible counts spanning `[13..25]` (13 integers), a `+/- 1` window covers at most `3 / 13 = 0.231` per disc; across 12 independent discs, random-guess pass probability is `(3/13)^12 = 2.27e-8` (`<< 5%`).
- **Blind text-only baseline:** `0 / 12` (`reward = 0`); synthetic prompt example values are all at least `+/- 2` away from ground truth.
- **Scale/resolution shortcut:** All 12 discs are normalized to `896x896` without scale bars, so disc pixel diameter does not leak age (`corr(wood_area, gt) = +0.353`, `corr(mean_rgb, gt) = +0.503`, `0` PNG metadata chunks).

## Frontier Model Self-Evaluation
- **Model:** `gpt-6.1-sol` (Codex CLI `0.166.0`, reasoning effort `medium`, strictly airgapped workspace-write sandbox, `web_search = 0`).
- **Outcome:** `reward = 0` (`9 / 12` discs within `+/- 1` ring; runtime `3m45s`).
- **Failure analysis:** The agent wrote custom Python image-processing scripts to estimate pith centers and count concentric rings, passing 9 discs but miscounting `D01` (`18` vs GT `16`, `+2` due to false intra-annual peaks), `D07` (`19` vs GT `22`, `-3` due to missed compressed outer latewood bands), and `D08` (`20` vs GT `23`, `-3` due to knot/stain interference and compressed outer rings). *(Note: executed prior to replacing `D05` from `F08c` to `F04b` [same GT `23`] and removing the exact prompt range hint; all three failing discs `D01`, `D07`, `D08` are unchanged, and removing the range hint strictly increases difficulty.)*
