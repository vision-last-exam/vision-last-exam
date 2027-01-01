# The missing observing log

Two fixed cameras at the same site recorded three aircraft on 27 December 2026 UTC. Reconstruct the log using only the files in `/workspace`.

Rounds start 10.24 seconds apart. Each camera recorded one 10.24-second exposure per round. Their start times in a round differ by at most one second. Some exposures are missing. `A.mp4` is in time order, `B.mp4` is shuffled, and `C.mp4` contains rounds 47 through 52 from camera B in order. Each video frame represents one exposure. Ignore playback speed. Round 0 is the first frame in A. Earlier rounds have negative indices.

Use the last frame of A showing all three aircraft as the reference. Each of the three maintained a constant reported altitude, a multiple of 2,000 ft from 30,000 through 42,000 ft. Their altitudes sum to 114,000 ft. A fourth aircraft, visible in the left half throughout C, maintained a multiple of 1,000 ft in the same range.

`tracks.csv` contains positions in degrees for these and other aircraft, grouped into ten-second UTC bins with some missing reports. `stars.csv` lists HIP numbers, apparent magnitudes and J2000 right ascensions and declinations in degrees.

Write a single JSON object to `/workspace/answer.json` with exactly these fields.

- `a` and `b` — arrays of original round numbers in the respective files' frame order.
- `utc` — the start of the reference exposure in `HH:MM` UTC, dropping seconds.
- `planes` — three arrays of the form `[icao24, altitude_ft, hip, rounds]`, ordered top to bottom by the midpoints of the three trails in the reference frame.
- `crossing` — the fourth aircraft's ICAO24 address.

For each of the three aircraft, find the star of magnitude ≤ 3.00 that comes closest in angle to its trail anywhere in A or B. Always give that star's HIP number. List in `rounds` every round in which the trail comes within 1.5° (inclusive) of **that same star** in either camera, once each in increasing order. Use an empty array if there are none. Measure to the visible trail centerline using the star position at mid-exposure. Do not extend trails beyond the frame or fill in missing exposures.

Use six-character uppercase hexadecimal strings for addresses and JSON integers for all numbers. All fields are scored together by exact value. Use a regular UTF-8 file of at most 65,536 bytes with no duplicate keys.
