### Array formation and calibration

The 28 channels are generated digitally from twelve independent
mono recordings. They model direct plane waves at a common array.
The original room acoustics remain part of each source. Each mark
is an integer number of one-millisecond propagation distances from
the first mark. The ratio d / 48 gives a direction cosine. The
parameter b sets the offset at the nominal midpoint. The parameter
r describes the rate error in units of one sample per 0.72 seconds.
The largest rate error is approximately 260 ppm. The signs account
for possible channel polarity reversals.

Each source includes 2,304 guard samples at either end. Apply a sixth
order Butterworth bandpass design forward and backward in each of two
bands, 160-1,900 and 2,400-12,500 Hz. Normalize each band, then their
sum, by their respective RMS over the guarded excerpt. The lower band
contains the principal cavity mode. The upper band retains broadband
texture for localization. Translate the extended waveforms by their
propagation delay plus recorder offset, sum and keep the central 69,120
samples. Apply clock skew to this window by fifth-order spline sampling
with half-sample reflection. Equalize channel RMS, apply polarity and
scale the whole observation to 0.96 peak before 16-bit PCM quantization.

Three conventions fix otherwise unobservable degrees of freedom.
The positive gain at mark 0 fixes common polarity. Its zero clock
offset and rate define the reference time. A common shift of the
directions could otherwise be traded against a linear ramp of clock
offsets and a common translation of the latent waveforms. The mean d
fixes that ramp. The set of marks differs from its mirror image.

1. Test each of the seven clock-rate corrections by inverse resampling.
   Compute phase-only correlations over 2.6-11 kHz for every ordered
   pair of channels, leaving the putative origin channel uncorrected.
   For a true end-to-end pair, all interchannel arrival lags have the
   same residue modulo 42. The unknown clock difference sets that
   residue and the two polarities set a common sign. For each residue
   and sign sum the ten largest compatible correlation peaks. Retain
   the best hypothesis and twelve associated lag candidates. This
   infers the reference channels without knowing their indices.
2. Each retained lag has the form c + 42 k, where c is the fitted
   residue. At an interior mark m the two predicted lags are u + m k
   and u + m k - (c + 42 k). The free integer u absorbs a direction
   offset as well as the individual clock. Compare against both
   reference channels for every mark and clock correction, maximizing
   the absolute sum over u and the rate. Its sign gives polarity.
   Resolve the bijection from channels to marks by maximum-weight
   assignment. Individual initial direction hypotheses can be wrong.
3. Refit directions using all corrected channels at 640 frequencies.
   For each possible direction project onto the corresponding complex
   propagation vector, then greedily select the direction explaining
   the most normalized energy across frequencies. Remove its span
   from the residual and remaining vectors before selecting the next.
   The initial search extends to 80 samples in either direction to
   accommodate the unknown integer part of the clock difference.
   If the recovered directions exceed the specified mean by h, subtract
   h from every direction and add m h to each fitted u at mark m.
4. Estimate the spectra by regularized complex least squares. Add
   2,400 unknown receiver samples to either side, alternating between
   fitting the propagation model and restoring the measured center
   up to a scale per channel. Estimate inverse gains by projection
   onto the rate- and polarity-corrected recordings, fixing the mean
   magnitude to one. Use a momentum step between successive estimates.
   Remove the estimated guards and estimate cavity frequency on each
   recovered source. Absolute acoustic pressure is never needed.

The singular-value bound on the array response applies after clock
and gain correction. It addresses frequency separation for known
geometry. The correspondence of channels, clocks, polarity, direction
and time alignment is evaluated separately against the simulator log.
