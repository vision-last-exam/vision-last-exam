# Authoring Notes — `forensics-paleography-scribes-001` (v4)

## Positioning & Motivation

- **Domain:** `D12 Forensics & Authentication`
- **Capability:** `II. Hyper-Capacity` (globally coupled equivalence-class partitioning across 72 historical Latin manuscript folios with unknown scribe count $K$ and variable multiplicity `{1, 2, 3}`)
- **Modality:** `multi_image` (`72` anonymous `512 × 512` 1-bit PNGs, ~`0.9 MiB` total asset footprint, `strict_zero_face`)
- **Design Revision from v3 → v4 (Addressing `TASK_DESIGN.md §2.1 #2` Review Feedback):**
  - On v3 (1-to-1 matching of 36 labeled exemplars against 36 questioned folios), a controlled ablation revealed that strong classical descriptors already achieved high independent page-by-page Top-1 retrieval (`Quill+Hinge`: `26/36` independent vs `24/36` Hungarian; 5-feature ensemble: `25/36` independent vs `26/36` Hungarian, only `+1` net bijection gain), confirming reviewer feedback that 1-to-1 reference pairing retained static-classification character.
  - **v4 removes all reference exemplars, removes the 1-to-1 bijection constraint, hides both the true scribe count $K$ and per-scribe multiplicities (`1`, `2`, or `3` folios per scribe), and requires full unlabeled equivalence-class partitioning across all 72 anonymous folios.**
  - Recovering the exact partition requires **cross-excerpt evidence beyond using each label once**:
    1. **Transitive 3-folio bridging:** Several 3-folio hands exhibit real cross-date pen-nib / ink-weight drift whose weakest direct pair falls below `5–25` cross-scribe confuser edges in strong feature space (`W201`, `W196`, `W1320`, `W2934`), requiring multi-folio allograph chaining through the bridging folio.
    2. **Corpus-wide open-set boundary calibration:** With `12` singletons, `12` pairs, and `12` triplets coexisting at unknown $K$, deciding whether a borderline folio is an isolated singleton or a nib-shifted member of a multi-folio hand requires weighing subtle idiosyncratic allographs (`g`, `d`, `s`, `p`, `q`, ligatures, abbreviations, capitals) across the full dossier.

## Provenance & Anti-Shortcut Curation

- **Dataset:** ScriptNet ICDAR2017 Competition on Historical Document Writer Identification (`Historical-WI`, Basel University Library archival manuscripts, `zenodo:1324999`, `CC-BY-SA-4.0`, file `icdar17-historicalwi-training-binarized.zip`).
- **Objective + anti-shortcut curation (zero solver-based cherry-picking or reverse-filtering):**
  1. **Zero paper/color/illumination shortcut:** Clean 1-bit binarized black ink on pure white background.
  2. **Zero font-size/line-spacing/DPI shortcut:** Every page's inter-line pitch is estimated via horizontal ink-projection autocorrelation and normalized to an identical `48 px` line pitch inside a `512 × 512` body-text window.
  3. **100% visually audited monolingual Latin corpus (all 108 candidate pages audited):** Excludes non-Latin scripts and mixed-script writers (specifically replacing `W1033`, whose page 2 switched from Gothic chancery to humanist Latin, with pure-Latin 3-page humanist scribe `W171`), excludes the split Amerbach letterbook collision cluster (`W1812`–`W1841`), and verifies all 72 released folios are free of signatures, dates, and colophons.
  4. **Objective fixed-seed multiplicity assignment (`SEED = 20261231`):** Shuffles the 36 audited scribes into `12` triplets (`p0, p1, p2`), `12` pairs (`p0, p2`), and `12` singletons (`p0`) totaling 72 folios, then shuffles folio IDs independently (`folio_01`..`folio_72`).

## Classical CV & Forensic Paleography Baselines (v4)

Measured by `authoring/check.py` on the exact final 72 anonymous `512 × 512` PNG folios (`0.87 MiB`):

| Method | Pred $K$ | Exact Groups / 36 | ARI | Pairwise F1 | Reward |
|---|---:|---:|---:|---:|---:|
| NOP (no file) | — | 0 / 36 | 0.000 | 0.000 | 0 |
| Blind all-singletons | 72 | 12 / 36 | 0.000 | 0.000 | 0 |
| Blind single-cluster | 1 | 0 / 36 | 0.000 | 0.037 | 0 |
| Blind sequential pairs | 36 | 1 / 36 | 0.008 | 0.024 | 0 |
| File-size-only clustering (`OracleK=36`) | 36 | 0 / 36 | 0.030 | 0.052 | 0 |
| Ink + Stroke + CC (`AutoK-Sil Avg`) | 17 | 2 / 36 | 0.029 | 0.057 | 0 |
| Gabor-36 (`AutoK-Sil Avg`) | 15 | 1 / 36 | 0.243 | 0.266 | 0 |
| Dense-RootSIFT BoVW (`AutoK-Sil Avg`) | 11 | 2 / 36 | 0.155 | 0.182 | 0 |
| 2D-FFT Angular (`AutoK-Sil Avg`) | 21 | 5 / 36 | 0.399 | 0.415 | 0 |
| HOG-36 (`AutoK-Sil Avg`) | 27 | 10 / 36 | 0.488 | 0.500 | 0 |
| Quill + Contour-Hinge (`AutoK-Sil Avg`) | 25 | 10 / 36 | 0.451 | 0.465 | 0 |
| Quill + Contour-Hinge (`OracleK=36`, avg/comp/sing/spec) | 36 | 11–15 / 36 | 0.307–0.597 | 0.326–0.604 | 0 |
| Dense-RootSIFT VLAD (`AutoK-Sil Avg`) | 41 | 15 / 36 | 0.584 | 0.591 | 0 |
| Dense-RootSIFT VLAD (`OracleK=36`, avg/comp/sing/spec) | 36 | 10–13 / 36 | 0.281–0.569 | 0.300–0.577 | 0 |
| 5-Feature Z-Ensemble (`AutoK-Sil Avg`) | 32 | 14 / 36 | 0.635 | 0.643 | 0 |
| 5-Feature Z-Ensemble (`OracleK=36`, avg/comp/sing/spec) | 36 | 18–19 / 36 | 0.520–0.700 | 0.531–0.706 | 0 |
| 5-Feature Z-Ensemble + CSLS (`AutoK-Sil Avg`) | 18 | 5 / 36 | 0.435 | 0.451 | 0 |
| 5-Feature Z-Ensemble + CSLS (`OracleK=36`, avg/comp/sing/spec) | 36 | 15–21 / 36 | 0.630–0.695 | 0.638–0.701 | 0 |
| **Oracle (`solution/solve.sh`)** | **36** | **36 / 36** | **1.000** | **1.000** | **1** |

## Reproduction

```bash
python3 authoring/build.py
python3 authoring/check.py
python3 authoring/test_verifier_regressions.py
```
