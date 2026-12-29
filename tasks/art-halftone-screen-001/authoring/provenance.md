# Provenance — art-halftone-screen-001

- **Source:** Cleveland Museum of Art Open Access collection, object 2019.43, Auguste Bert, *Vaslav Nijinsky in Scheherazade* (1913), halftone photogravure, https://clevelandart.org/art/2019.43, CC0.
- **Asset:** `environment/assets/halftone_scan.png` is a 1700 x 1700 lossless PNG crop from the museum's public print JPEG (`2019.43_print.jpg`, 2362 x 3400) at original pixel coordinates x=350..2050, y=1400..3100; no resampling, sharpening, denoising, or colour edits. The crop excludes the sitter's face (`face_policy = strict_zero_face`) while retaining only the printed halftone area.
- **Ground truth:** screen spatial frequency `423.1770108224498` cycles per 1000 pixels and lattice orientation `33.863949530979674` degrees (modulo 90). Measured directly from the real scan pixels by `authoring/solvability_check.py` using a Hann-windowed 2D FFT of the full grayscale image, finding the dominant reciprocal-lattice peak in the first quadrant (0.30-0.55 cycles/px) and refining its sub-pixel centroid. Independent 850 x 850 quadrant patches give frequency 422.36-424.21 cycles/1000px and angle 33.76-33.97 degrees, all inside the stated tolerances (±2.5 cycles/1000px, ±0.5°); no metadata or public source states these screen parameters.
- **Modifications:** lossless crop and PNG re-encoding only. This replaces the earlier explicitly synthetic draft; no synthetic media remain.

## Review fix (2026-12-29): global dominant peak

- Reviewer feedback noted a peak-selection ambiguity: restricting FFT search to the first quadrant selected `(ky,kx)=(401,597)` (423.177 cycles/1000px, 33.864°), whereas the global strongest peak in the specified 0.30-0.55 cycles/px band is the conjugate pair `(±604,∓390)` at 423.069 cycles/1000px and 32.844° (mod 90°).
- The prompt now explicitly specifies the global strongest peak of the Hann-windowed 2D Fourier magnitude across the full frequency plane, without quadrant restriction; GT, solve, and `solvability_check.py` were updated accordingly.
