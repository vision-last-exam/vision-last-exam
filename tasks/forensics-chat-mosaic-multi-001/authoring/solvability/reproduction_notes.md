# Reproduction environment

These are author-side diagnostics, not a replacement for the submitted oracle and not a successful proof of unique inverse recovery.

- Python: NumPy and Pillow. Native text/video scripts require macOS Swift, AppKit/AVFoundation/Vision.
- Compile mosaic `render.swift` and `ocr.swift` into this directory before the associated Python calibration/OCR steps.
- Derived input/full-video frame directories are deliberately not committed. Generate them using the exact-seek Swift commands in REPORT.md.
- Generated scores and CSV timestamps are included for independent inspection.
- System fonts and native OCR implementation depend on the local OS; original numeric results are records of this run, not bitwise portability guarantees.
- For basketball, seed_tracks.json contains image-only rough ball-center measurements from the earlier blind attempt, not outcome labels. Rim centers are approximate manual pixel measurements, not physical calibration.
- Do not interpret failed recovery as proof of impossibility or author-only residual margins as proof of image-only uniqueness.
