# Authoring Notes: `med-surgical-tissue-001`

## Source Provenance

- **Dataset:** *Surgical Tattoos in Infrared 2025 Challenge Dataset (STIR Challenge 2025)*, [Zenodo 20191078](https://doi.org/10.5281/zenodo.20191078), CC BY 4.0.
- **Included sequences (7):** `06/seq02`, `02/seq21`, `09/seq32`, `05/seq42`, `09/seq38`, `06/seq28`, `02/seq16` (left stereo camera only, shuffled into `clip_01.mp4 .. clip_07.mp4`, total `12.64 MiB`, `0` audio streams, metadata stripped).

## Ground Truth & Anti-Shortcut Design

- Ground truth comes from independent near-infrared indocyanine green (ICG) fluorescence sensor masks (`icgstartseg.png`, `icgendseg.png`) that are completely invisible in the RGB endoscopic recordings (`37` landmarks undergoing up to `287.9 px` non-rigid displacement; static baseline error `287.9 px`).
- Distinct from all existing `med-*` tasks (static MRI/X-ray/CTPA/fundus/dermoscopy + rPPG/respiration/ECG): tests continuous non-rigid endoscopic soft-tissue tracking under robotic tool interaction and wet specular highlights.
- Blind forward-backward-consistent pyramidal Lucas-Kanade grid oracle scores `37/37` (`reward = 1`) with `max_err = 14.5 px` inside the `20.0 px` inclusive tolerance.
