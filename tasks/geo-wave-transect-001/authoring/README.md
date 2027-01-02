# Paired tidal-channel observations

## Data and independence

[Dolcetti, Winsemius and Peña-Haro](https://zenodo.org/records/21309008) provide orthorectified field videos and acoustic Doppler records at Breskens. The gold values are the seventeen published Vsurf estimates in each ADCP table. They are estimates of surface speed derived from profiling, not a direct measurement at the air-water interface. No flow estimate from the authors' imaging algorithms or our visual reference solver was used to generate the target.

Download _RobustSurfaceVelocimetry_zenodo.tar (MD5 75cb983f7a5bb5e5b7a15c4741835c1c). From its top folder retain videos/B1.mp4, videos/B2.mp4, the two corresponding _ortho_coord.csv grids and results/ADCP_data/ADCP_B1.csv and ADCP_B2.csv. Check authoring/sources.sha256. No notebook or binary from the archive needs to be executed. From the task directory, with Python 3.12, NumPy, SciPy, Pillow and OpenCV, run

```sh
python authoring/build.py SOURCE /tmp/rebuilt-channel
python authoring/controls.py
python authoring/holdout.py SOURCE
```

Each video's coordinate grid gives an affine map from columns and rows to the same metric coordinates used by the profiler. Project every station onto that grid, round to the nearest pixel and take columns and rows from centre−28 inclusive to centre+28 exclusive. A separate grid fit using the published georeferencing of analysis locations gives the same integer centres. Use the first 288 consecutive frames in each recording without temporal resampling, OpenCV BGR-to-gray conversion, then row-major tiling into a PNG. The input contains 9,792 original frame regions, including banks, an instrument line, difficult light and occlusions. The two ADCP transect lengths are 30.05 and 31.77 metres. The arithmetic means of the two Vsurf profiles are 0.672 and 0.312 m/s, which fix the assignment of fast and slow without a tie. No station was removed.

## Recovery

1. Form time traces of brightness, contrast, temporal change and directional gradients for each station and remove slow drift at several scales. Compute coherence within putative surveys relative to cross-survey coherence, with more weight on nearby stations. The largest coherence score is unique up to exchanging surveys, separated by 0.818 in the reference objective. A visible line crossing one survey can also help identify that set. Correct grouping alone is insufficient.
2. Form three overlapping, windowed, three-dimensional spectra per clip. Spatial frequencies use 0.030 m per pixel and temporal frequencies use 30 Hz. For moving texture the dominant ridge satisfies angular frequency approximately equal to streamwise wavenumber times current speed. For surface waves there are also ridges offset by either sign of the intrinsic gravity-wave frequency, approximately sqrt(9.81 times the horizontal wavenumber magnitude). The lowest retained wavenumber times minimum depth is about four, where the deep-water approximation to the dispersion factor is close to unity.
3. Score both motion types with temporal aliasing, normalize the contrast of each peak and find a speed profile with a penalty on differences between adjacent stations. The solver recovers both memberships exactly. Mean absolute errors are 0.061 and 0.067 m/s. RMS errors are 0.075 and 0.101 m/s.

## Tolerance, diagnostics and limitations

The score measures agreement with the supplied study's published point estimates averaged over a profile. It is not a claim that all physical speeds are identifiable to 0.08 m/s. The 0.02 m/s search interval is four times finer than the MAE threshold. A 144-frame window gives about 0.21 Hz spectral spacing, corresponding to about 0.033 m/s at a streamwise angular wavenumber of 40 rad/m. Both error bounds exceed this scale, but the authors' field uncertainty is appreciable. The archived Vsurf_min to Vsurf_max half-widths have medians of about 0.17 and 0.049 m/s. In particular, the fast-survey measurement spread can exceed the benchmark thresholds. Treat a narrow miss cautiously.

The score thresholds and published clips were set before the blind trials. Development used this same site, so the sensitivity runs are diagnostics rather than validation on a new river. All 12 optical-flow, eight phase-correlation and four single-ridge controls fail with the correct membership granted. Five of seven smoothness penalties in the combined method pass. The reference medians as constant profiles fail. File sizes are identical and the chance of uniformly guessing all fast-survey letters is 1/131072 before speed fitting.

No retuning followed the external trials. In two subsequent nonoverlapping 288-frame windows, the solver still groups all stations correctly but the fast MAE rises to 0.100 and 0.090 m/s. Of three supplementary two-burst checks only one passes both speed tests. The original fixed first window is retained. These limitations, including the possible cable cue, should be weighed explicitly in review.
