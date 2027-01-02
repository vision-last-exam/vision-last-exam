# Across a gap in a tidal channel

An overhead camera recorded wind ripples and drifting material on open water. Two sections of the same rectified movie survived with their clocks intact, but the map was lost. **Recover the displacement in metres from the centre of the left section to the centre of the right section.**

## Recording

- `/workspace/channel.mp4` is a single silent movie sampled at 30 frames per second. Each of its 960 frames holds two synchronized square views side by side. Columns 0 through 223 are the left view. Columns 224 through 447 are the right view. The join is only for display.
- The views preserve the orientation and square pixels of the original metric grid. They are fixed throughout the recording. Originally their column ranges were disjoint, with an unseen strip of water between them narrower than one view. The vertical offset is less than half a view in magnitude. The image scale is unknown.
- The water is several wavelengths deep for much of the visible ripple pattern. Gravity and surface tension both act. Wind-driven waves need not travel with the surface current. Some bright objects drift and disperse. Expect turbulent motion, changes of lighting, small stabilization errors and compression artefacts. You may use gravitational acceleration 9.81 m/s² and surface tension divided by density of about 0.000073 m³/s².

## Answer

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `offset`. Its value is an array of two finite JSON numbers [dx, dy] in metres, each between −1000 and 1000 inclusive. The x-axis points right and the y-axis points down, in the original image. Include the full centre-to-centre separation.

Euclidean error at most 0.45 metres inclusive earns 1. The reference uses the recorded grid coordinates rounded to 0.0001 metres. All other answers earn 0, including malformed JSON, duplicate keys, nonstandard constants and trailing content beyond whitespace. Use a regular file no larger than 4096 bytes, without a byte order mark.
