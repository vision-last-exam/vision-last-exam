# Authoring Notes — `forensics-paleography-scribes-001`

## Positioning & Motivation

- **Domain:** `D12 Forensics & Authentication`
- **Capability:** `II. Hyper-Capacity` (fills a completely empty `D12 × II` cell in VLE; only 6 tasks total in `D12` on `main`, and zero handwriting/paleography tasks across all of VLE)
- **Modality:** `multi_image` (36 labeled reference exemplars + 36 independently shuffled questioned folios = 72 binarized `512 × 512` 1-bit PNGs, `0.87 MiB` assets / `0.92 MiB` total task size)
- **Originality:** First historical paleography / forensic handwriting scribe-attribution task in Vision's Last Exam. Requires fine-grained visual comparison of letterform allographs (`g`, `d`, `s`, `a`, `r`, `p`, `q`, `t`, capitals), ligatures, abbreviation hooks (`-que`, `-orum`, `per`), ascender/descender loop geometry, pen-nib stroke modulation, and calligraphic ductus across 72 historical Latin manuscript folios—and cannot be reduced to any standalone classical CV or forensic-descriptor script (`docs/TASK_DESIGN.md §2.1 #5`).

## Provenance & Anti-Shortcut Curation

- **Dataset:** ScriptNet ICDAR2017 Competition on Historical Document Writer Identification (`Historical-WI`, Basel University Library archival manuscripts, `zenodo:1324999`, `CC-BY-SA-4.0`, file `icdar17-historicalwi-training-binarized.zip`).
- **Objective + anti-shortcut curation (zero solver-based cherry-picking or reverse-filtering):**
  1. **Zero paper/color/illumination shortcut:** Clean 1-bit binarized black ink on pure white background.
  2. **Zero font-size/line-spacing/DPI shortcut:** Every page's inter-line pitch is estimated via horizontal ink-projection autocorrelation (`peak_r >= 0.20`) and rescaled to an identical `48 px` line pitch inside a uniform `512 × 512` body-text window.
  3. **Zero language-reading shortcut:** Curated to retain **100% monolingual Latin** Renaissance humanist scripts (excluding German *Kurrentschrift*, French, Italian, English, and mixed-language writers).
  4. **Zero signature/date/colophon leak:** Cropped from upper-middle body text (`y_center` at 40% of body extent) and visually audited across all 72 folios to verify absence of closing signatures, writer names, upside-down scans, or matching sequential dates.
  5. **Strict single-scribe uniqueness audit (Amerbach letterbook exclusion):** Full visual and archival scan-ID provenance audit identified and explicitly excluded the split 16th-century Basel Amerbach letterbook cluster (`W1812`–`W1841`), where distinct ICDAR2017 writer IDs originated from separate letters copied by the same chancery hand. Every included scribe is verified from an independent archival manuscript/correspondence unit (`authoring/provenance_manifest.json`).
  6. **Strict cross-folio 1-shot generalization:** Each scribe contributes two maximally separated archival pages (`index 0` as labeled reference `exemplars/scribe_XX.png`, `index 2` as independently shuffled questioned folio `questioned/doc_YY.png`).

## Classical CV & Forensic Paleography Baselines

Measured by `authoring/check.py` on the exact final 72 PNG assets (global Hungarian 1-to-1 bijection):

| Method | Correct Scribe Assignments | Reward |
|---|---:|---:|
| NOP (no file) | 0/36 | 0 |
| Blind text-only (`doc_i -> scribe_i`) | 2/36 | 0 |
| `Ink Density + Stroke Width + CC Stats + Hungarian` | 3/36 | 0 |
| `Dense-RootSIFT BoVW (K=96) + Hungarian` | 14/36 | 0 |
| `Gabor-36 Filter Bank + Hungarian` | 18/36 | 0 |
| `2D-FFT Angular Spectrum + Hungarian` | 21/36 | 0 |
| `Dense-RootSIFT VLAD (K=96) + Hungarian` | 21/36 | 0 |
| `HOG-36 Orientation Histogram + Hungarian` | 22/36 | 0 |
| `Quill + Contour-Hinge (Bulacu & Schomaker TPAMI 2007 / Brink PR 2012) + Hungarian` | 24/36 | 0 |
| **Oracle (`solution/solve.sh`)** | **36/36** | **1** |

## Reproduction

```bash
python3 authoring/build.py
python3 authoring/check.py
python3 authoring/test_verifier_regressions.py
```
