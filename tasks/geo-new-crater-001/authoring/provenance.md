# Provenance: geo-new-crater-001

## What the solver gets

Ten before/after pairs of calibrated LROC Narrow Angle Camera (NAC) frames of the Moon, 20 PNGs, 1 m per pixel, north up. In each pair the Sun stood on roughly opposite sides, so every crater shows its bright and dark walls swapped. Exactly one crater of 5–14 m is new in each pair.

All frames come from the LROC Data Node of the NASA Planetary Data System (public domain, see `../NOTICE`).

## Where the reference comes from

1. **Independent catalogue.** The LROC team publishes a list of 222 craters that formed while the spacecraft was in orbit (`GLOBAL_NEW_CRATERS`, after Speyerer et al., *Nature* 538, 2016). They found them by dividing two frames taken under nearly the same light. The catalogue names both frames and gives a position and a diameter.
2. **Same-light check.** We repeated that comparison for each of the ten sites with the two frames the catalogue names. A new crater with fresh ejecta appears in all ten: `evidence/same_light_confirmation.jpg`. The solver never gets a same-light pair. (For four pairs the "before" frame is one of the two catalogue frames; its same-light partner is not supplied.)
3. **Exact centre.** Catalogue positions are off by 32–264 m when projected with the rounded corner coordinates in the PDS index. So the centre was measured on the crater itself in the frames we supply. The reading error is about 2 pixels; the tolerance is 8 pixels.

`evidence/ten_new_craters_before_after.jpg` shows 80 m crops of the supplied PNGs at every reference position: crater after, no crater before.

## The ten pairs

Sun values are azimuth / height above the horizon in degrees. "Catalogue frames" are the same-light frames named by the LROC team.

| pair | latitude, longitude | diameter (m) | reference x, y | before (date, Sun) | after (date, Sun) | catalogue frames |
|---|---|---|---|---|---|---|
| 01 | −3.298, 86.901 | 5.3 | 1111.3, 901.7 | M1098280460R (2012-07-30, 271/41) | M1421642538R (2022-10-29, 86/45) | M1100638376R, M1177194356L |
| 02 | −3.313, −30.464 | 5.7 | 898.8, 1017.6 | M175475826L (2011-11-09, 88/44) | M1354337297L (2020-09-10, 274/29) | M175475826L, M1182672274L |
| 03 | 19.361, 156.797 | 10.3 | 659.5, 277.4 | M1097829843R (2012-07-25, 256/32) | M1275565972R (2018-03-13, 98/19) | M1120215760R, M1150840996R |
| 04 | 20.896, −95.441 | 10.3 | 1104.0, 565.8 | M105141808R (2009-08-17, 250/41) | M1318336946R (2019-07-21, 109/42) | M1132461326R, M1178395869R |
| 05 | −50.153, 101.984 | 13.0 | 1227.7, 898.4 | M143962466L (2010-11-09, 48/31) | M1174720403R (2015-01-01, 305/24) | M143962466L, M1151174196R |
| 06 | 17.326, −172.255 | 6.7 | 834.5, 725.8 | M164614162R (2011-07-06, 266/11) | M1334131318L (2020-01-20, 103/34) | M1104688164L, M1181252382R |
| 07 | −2.168, 82.445 | 11.0 | 269.6, 156.6 | M1098309025L (2012-07-30, 270/42) | M1508373944R (2025-07-28, 87/37) | M1098309025L, M1113630818R |
| 08 | 18.120, −157.412 | 7.6 | 1065.9, 594.2 | M191638550L (2012-05-14, 102/33) | M1265863761L (2017-11-21, 257/38) | M1102230943L, M1178800923L |
| 09 | 33.259, −155.104 | 7.3 | 860.3, 884.7 | M1099858862R (2012-08-17, 225/45) | M1290512651L (2018-09-02, 101/18) | M1099858862R, M1161108950R |
| 10 | 28.092, 76.744 | 5.8 | 1100.7, 944.9 | M119354365R (2010-01-28, 256/26) | M1452216740L (2023-10-17, 105/25) | M1116032281L, M1177273191L |

## Is there only one new crater in each pair?

We searched every supplied crop for a second one, using other NAC frames of the same ground that share the same light (`scripts/second_crater_check.py`). For each such pair the script divides the two frames and lists the nine strongest differences away from the reference. We looked at all of them.

- **Result:** none is a second new crater. Each is an older crater, boulder or slope visible in both frames, or a place at the edge of an image strip. The unclear edge cases were compared again in the supplied crops, and all have a counterpart in "before".
- **Coverage in area:** the whole crop for all ten pairs, apart from a margin of 28 pixels along the edges.
- **Coverage in time:** at least 84 % of the before-to-after interval for nine pairs, and 59 % for pair_02.
- **What is left:** a second impact of 5 m or more in the unchecked part has a chance of roughly 0.1 % or less per pair. This is our estimate, from about 180 new craters of 10 m or more per year on the whole Moon, scaled to 5 m.

pair_01 got an extra check, because the tested model picked another spot there. `evidence/pair_01_timeline.jpg` shows both spots in six frames from 2012 to 2022. The reference crater is absent up to 2014-03-08 and present from 2015-01-29. The model's spot, a dark hollow with a bright boulder, is in every frame, including the supplied "before".

## How the images were made

- `scripts/ode.py` queried the PDS index; `nac.py` downloaded the image strips and projected them to north-up at 1 m per pixel; `t2.py` made the same-light comparison; `t4.py` registered frames with opposite light; `build.py` cut the crops; `package.py` shuffled and numbered the pairs.
- The crop windows are placed at random, so the crater can lie anywhere between 8 % and 92 % of the width and height. Before and after windows are also shifted against each other by a random 0–15 pixels.
- Each crop is contrast-stretched on its own and stored with 101 grey levels to keep the set under 30 MiB. PNG compression is lossless and the files hold no text chunks.

## Shortcut checks

- **Guessing:** the target disc is less than 0.015 % of each image, and all ten must be right. Answering the image centre scores 0.
- **Dividing the two images after registration** (tested on 2.4 km windows around the sites): the new crater ranks between 49th and below 15,000th, because the swapped shading dominates.
- **A crater detector that knows both Sun directions** ("after" response minus "before" response, `scripts/base3.py`; best of its scorings, chosen knowing the answer):

  | pair | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 |
  |---|---|---|---|---|---|---|---|---|---|---|
  | rank of the new crater | 39 | 1491 | 26 | 13 | 21 | 21 | 6 | 39 | 241 | 1 |

  It is first in one pair of ten, so the detector alone cannot pass. It does give a useful candidate list for most pairs, which then has to be checked by eye.
- **Selection:** some small craters were chosen because an earlier version of this detector ranked them very low. The table shows the later, better version.
