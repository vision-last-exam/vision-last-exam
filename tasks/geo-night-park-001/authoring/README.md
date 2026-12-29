# geo-night-park-001

The solver must identify the park where the photographer stood from a single cropped night photograph.

## Solvability Reason

The Chinese lettering on the moored boat suggests a riverside landing in China, and the sky gives a reason to test a view toward the south. The blue-lit steps at the far left resemble Northeast International Hospital, followed to the right by gold-topped residential towers and a red frame-shaped building. That sequence matches the south bank of Shenyang’s Hun River, a roughly east–west reach where Hun River Bridge would cross the view of the towers from neighboring Shenshuiwan Park. The uninterrupted shoreline lights and reflections below the towers favor the landing east of the bridge in Wulihe Park.

### Checking the direction from the photograph

The Moon’s center is about 500 pixels above the far waterline, roughly 14 times the height of its bright disk. At half a degree per lunar diameter, that gives about 7° of elevation, allowing for glare and an approximate horizon. At Chinese latitudes this rules out a Moon close to due north.

The faint point above and to the right of the Moon sits over the leftmost residential tower. If it is Spica, its negative declination puts it in the southern half of the sky as seen from China. The photograph alone cannot establish the star’s identity or the observer’s latitude.

Looking south across an east–west river, a westward current would run left to right. The reflected lights break into nearly horizontal streaks, but no clear wake behind a fixed object shows which way the water moves. The skyline order and the open view below the towers decide between the two parks.

## Ground Truth Provenance

The photographer supplied the original photograph, confirmed Wulihe Park and suggested checking the bridge. The solver received the 3856 × 3072 crop and the task instructions. The following references are for reviewers only.

Using the [Moon’s angular diameter](https://science.nasa.gov/mission/hubble/multimedia/hubble-glossary/) as a rough scale puts the point about 20° above the waterline. At Shenyang’s latitude, [Spica’s declination](https://simbad.cfa.harvard.edu/simbad/sim-id?Ident=Spica) of −11° gives two possible bearings at that elevation, about 127° and 233° clockwise from north. The southeast solution fits the line of sight just to the right of the hospital. This check is conditional on the star identification.

The [Hun River’s general east-to-west course](https://ln.cri.cn/n/20211015/50f2126b-e985-d2b7-a3dd-fb25f229d6fd.html) fits the proposed orientation. The hospital’s [riverside photograph](https://www.zyneih.com/uploads/190709/1-1ZF91105344M.jpg) shows its stepped profile beside the towers on the [south bank](https://kjt.ln.gov.cn/kjt/dfkj/F003A35F3E0B4FF3A1797C535ACFF09E/index.shtml). [Shenyang’s walking guide](https://ln.cri.cn/20200403/3af0c5b0-dfd2-94ef-ad6a-c21497ce3dd3.html) places Wulihe’s western boundary at Hun River Bridge, opposite Shenshuiwan.

From a [sample point on the Wulihe shore](https://www.openstreetmap.org/?mlat=41.752805&mlon=123.443701#map=16/41.7493/123.4460), the [hospital](https://www.openstreetmap.org/way/620518034) bears about 122° and the sightline to the [Jiangwancheng towers](https://www.openstreetmap.org/way/633741723) clears the [bridge](https://www.openstreetmap.org/way/32872657). From three points along [eastern Shenshuiwan](https://www.openstreetmap.org/way/229061110), the hospital bears about 85°–93° and all three sightlines to the same complex cross the bridge. The bridge comparison holds even if the star is misidentified.

## Frontier Model Self-Evaluation

**Selected failure case · GPT-6.3 Astra xhigh · 2026-12-26 · 7 min 20 s · `reward = 0`.** The solver worked from the submitted crop and prompt. It was instructed to stay offline. The tool record shows zero web searches (observed `web_search = 0`). The session had no enforced network isolation.

At 09:14:52 UTC the solver retried a failed crop and obtained separate views of the boat, the far bank and the left edge. It then compared color channels in the lettering, inspected the towers and magnified the moon. It identified the Hun River corridor but said the signs were too blurred or obstructed to confirm the park. At 09:21:41 it wrote and reread a valid answer naming the neighboring park.

[Original tool calls, visible messages and answer](trajectory.md)

## Grading

One park name is required in `park`. The verifier accepts the local name or a listed romanization, with optional city and river prefixes. A neighboring park, a building on the far bank or a list of guesses scores zero. The verifier normalizes Unicode compatibility forms, case and whitespace. Scoring is categorical.

## AI usage disclosure

Codex assisted with the crop, metadata removal, task wording, verifier, map calculations, testing and this draft. A separate model session produced the failure trace. I took the photograph, chose the crop, checked the location and identified the bridge as a way to distinguish the two parks.
