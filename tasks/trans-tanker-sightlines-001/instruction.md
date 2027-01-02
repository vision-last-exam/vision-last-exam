# Which tanker lines up with the low blue light 15 seconds after the squeal peaks?

The camera turns to follow one long freight train. Use the synchronized files `/workspace/pass.mp4` (50 fps, first frame 0) and `/workspace/platform.wav`.

Exactly **15 seconds after the peak**, find the tank car whose **central side ladder** lines up best with the little blue signal between the tracks. The light can look nearly white. Compare horizontal pixel distance from the center of the light to the center of the ladder at half tank height. The smallest distance wins.

Number the tank cars from 1 behind the entire locomotive, in running order. Keep their numbers through the turn. Count every tanker, including those without a central ladder. Only central side ladders can win.

Use the strongest 750–900 Hz band energy in the recording for the peak. Check every frame time with a full window available. At each time use 100 ms of stereo samples centered there (start inclusive, end exclusive), multiply each channel by a symmetric Hann window, take its unpadded FFT and sum squared magnitudes over both channels and the positive bins in that band including both limits. Use the earliest maximum.

Write `/workspace/answer.json` as a JSON object with exactly one key, `car`, containing the positive JSON integer tanker number. The exact answer earns 1. A wrong number, missing or extra fields, duplicate keys, invalid types or malformed input earn 0.
