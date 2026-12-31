A post-earthquake slope survey has a partly clouded multispectral observation and an archive of changes measured by imaging radar. Find the single radar record covering exactly the same ground as the multispectral observation. Nearby records can overlap it. The observations bracket the same earthquake but the two instruments passed on different days.

All files in /workspace are grayscale PNGs made of 128 × 128 panels stacked vertically. Each panel is north up, east right, on the same approximately 10 m sampling grid. There is no rotation or scale search.

- reflectance.png contains red and near-infrared surface reflectance before the event, then red and near-infrared after it, in that order. One gray level is 0.0032 reflectance. Clouds and their shadows have not been removed.
- radar_NNN.png contains the change in backscatter from the earlier to the later pass, the two polarization channels in source order (lower typical return first, higher typical return second). The changes are in decibels, with zero at gray level 128 and 0.125 dB per level. The instrument used the same orbit direction for each pass. These are differences only. Static radar brightness is unavailable.

Each panel is rounded to the nearest level and clipped to 0 through 255. Write /workspace/answer.json as one UTF-8 JSON object of at most 65536 bytes. The only key must be "radar" and the value must be the file's numeric suffix as a JSON integer from 1 to 160, without leading zeros. Exact agreement with the single recorded footprint scores 1. Otherwise the score is 0.
