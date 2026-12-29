# geo-aerial-reservoir-001

The target is the reservoir on the right side of an oblique aircraft-window photograph and the city that contains it.

## Solvability Reason

The wing marking `B-7877` identifies an Air China Boeing 787-9, a model used on the Beijing–Shenzhen and Beijing–Guangzhou routes. The apparent size of the apartment towers at lower right suggests a climb after takeoff or a descent toward an airport, and the wooded ridges against a dense skyline make the Pearl River Delta a plausible starting point. Correcting for the oblique view reveals two long adjacent inlets on the forested bank, a shorter inlet opposite them and another fork beyond the bend. The arc of towers around red-roofed homes on the shorter inlet’s side completes the match to the northeastern arm of Changjiang Reservoir in Zhongshan.

## Ground Truth Provenance

The photographer supplied the city, reservoir and original 1280 × 1706 photograph. The solver received only the EXIF-free image and instructions. The sources and comparison below are for reviewers.

### Why test the Pearl River Delta?

[Air China’s route announcement, page 4](https://static.airchina.com.cn/download/pdf/mothly_PDF/zhiyinyuekan-44-2017-05.pdf#page=4) lists both routes among several served by the 787-9. The [aircraft history](https://www.flightradar24.com/data/aircraft/b-7877/) shows why the registration alone cannot identify the flight.

The [tower near the right end of the curved row](images/26-1-measure.png) spans roughly 50–70 vertical pixels, ending near image row 1310. Using the trial’s approximate camera model (1,300-pixel focal length and horizon at row 345), that span puts the camera roughly 11–15 building heights above the tower base. For illustration, a 100 m tower would imply about 1.1–1.5 km above ground. The building height and camera calibration are unknown. This scale supports checking airport arrival and departure areas, while leaving the airport and direction of travel open.

### Regional shoreline check

With the photographer’s answer already known, we compared 169 reservoir features from [OpenStreetMap via Geofabrik](https://download.geofabrik.de/asia/china/guangdong.html). We included features tagged or named as reservoirs with mapped areas of 0.3–75 km² and centroids within 112.75°–115° E and 21.9°–23.4° N. For each candidate we fitted the mapped outline to the visible water, varying position, scale, rotation and perspective. We scored water overlap in the visible area around the reservoir using the Dice coefficient, twice the intersection area divided by the sum of the two water areas. The housing layout was checked separately.

[Changjiang](https://www.openstreetmap.org/relation/2226106) ranked first at 0.795, followed by Modaokeng at 0.678. [Henggang](https://www.openstreetmap.org/way/49119524) ranked twentieth at 0.637. Changjiang remained first in two repeats with different initial samples and green-channel thresholds shifted by ±5 on a 0–255 scale.

### Independent check against the buildings

The shoreline fit places the housing on the correct side of [the paired inlets](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=113.423%2C22.458%2C113.474%2C22.505&bboxSR=4326&imageSR=3857&size=1200%2C1200&format=jpg&f=image). [Closer aerial imagery](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=113.445%2C22.483%2C113.465%2C22.5015&bboxSR=4326&imageSR=3857&size=1200%2C1200&format=jpg&f=image) shows the same arc of apartment towers around rows of red roofs, separated from the water by woodland. [Henggang Reservoir in Dongguan](https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox=113.684%2C22.88%2C113.757%2C22.947&bboxSR=4326&imageSR=3857&size=1200%2C1200&format=jpg&f=image) has housing around a much broader basin. [Zhongshan’s East District](https://www.zs.gov.cn/dq/zjdq/dqgk/content/mpost_1250668.html) confirms the reservoir’s name and municipality. The map comparison supports the identification within this regional sample. Recovering both names offline still depends on prior geographic knowledge.

## Frontier Model Self-Evaluation

GPT-6.3 Astra xhigh · 2026-12-29 UTC · `web_search = 0` · `reward = 0` · 858.28 s · valid JSON · completed.

A fresh Codex CLI session received the submitted asset and instructions. Search and external connectors were disabled. Linux Landlock restricted file access and seccomp denied sockets for both local tools. The inference client stayed connected. The solver ran 19 commands and received 20 images. The 7200-second limit was inherited from the task.

The solver [straightened the registration](images/12-1-reg.png), [projected the water into an overhead view](images/16-1-ortho.jpg), estimated scale from the towers and [compared rotations](images/37-1-orients.jpg). It proposed the Pearl River Delta and submitted 东莞市 / 横岗水库. That choice fits the general region but fails to reproduce the two long inlets and the far bend together alongside the estate. Both fields failed the name check.

[Original tool calls, visible messages and answer](trajectory.md)

## Grading

Both `city` and `reservoir` must match the same site. The verifier accepts Chinese or standard unaccented pinyin with the listed suffix variants. The task gives no partial credit for getting just one name right. The verifier normalizes Unicode compatibility forms, case and whitespace. Scoring is categorical.

## AI usage disclosure

Codex assisted with metadata removal, wording, validation, independent map comparison, scoring code and this draft. A separate model session performed the recorded self-evaluation. I took the photograph and supplied the site and city labels.
