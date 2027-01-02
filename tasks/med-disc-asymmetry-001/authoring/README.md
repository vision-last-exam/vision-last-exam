# Paired optic discs

PAPILA v2 expert cup and disc polylines. Subtract one from source y to map coordinates to a zero-based frame, then subtract the top crop offset. Take min and max per reader, then round the mean of the two readings to nearest even. The reference JSON is a regression fixture. Photographs use independently jittered image-coordinate crops, without drawing any landmarks. The larger side is robust to reader choice. Both experts' ratios must differ by at most 0.05 within each eye, and the smaller inter-eye separation across reader choices must be at least 0.10. Exclude files with duplicate alternate annotations.

On 454 other eyes without alternate annotation files, the 95th percentiles of absolute reader disagreement were [28.2753, 42.0209, 28.4953, 37.3516, 0.0967] in row order and vCDR. The thresholds allow measurement noise. The signed asymmetry bound is a proposed engineering tolerance. Differences describe image geometry only. The task makes no clinical diagnosis.

## Source checks

Use Python 3.12, Pillow, NumPy and SciPy. Place the original JPEGs and expert contour text files in one directory. The checks reproduce the crops and both independent readers. Use the same JPEG library to reproduce the encoded pixel values.

```sh
python authoring/replay.py /path/to/PAPILA
```
