## Task

**Trace a yarn through a restricted X-ray arc**

A scanner could only travel through part of a rotation. Recover how 46 fibers thread through one physical yarn using the single continuous sweep in /workspace/assets/input.mp4. Only the two end-face marker lists are known. No transverse slices or intermediate identity labels are supplied. Work offline.

## Inputs

`/workspace/assets/input.mp4`

### Acquisition

The 121 frames are parallel-beam transmission views from -60 through +60 degrees inclusive in one-degree steps. Every frame observes the same stationary object. The beam rotates around the long axis. Time indexes viewing angle, not depth. Use zero-based pixels.

* A transverse plane uses x right and y down, 919 by 732 pixels. Its rotation center (459,365.5) projects to detector column 600. At zero degrees detector columns increase along x. At positive angles the positive detector axis turns clockwise towards positive y. Detector pitch is one transverse pixel. All rays stay within their transverse plane.
* Rows 0 through 212 index equally spaced depths from first to last face. The depth pitch is 16 source slices. Row 213 is padding. There is no unknown motion or magnification.
* The grayscale clip is simulated from a physical micro-CT scan. Air transmits at gray level 250. Transmission obeys Beer-Lambert attenuation. The material density has been softly smoothed and background corrected. An effective line integral of 100 density-pixels gives one optical depth. Allow for 8-bit quantization.

### Marker coordinates

First face, row 0

1=(288,374) 2=(344,401) 3=(289,465) 4=(303,357) 5=(308,457) 6=(271,369) 7=(344,337) 8=(348,313) 9=(283,436) 10=(318,347) 11=(366,445) 12=(418,439) 13=(422,401) 14=(267,451) 15=(381,321) 16=(295,502) 17=(321,390) 18=(401,455) 19=(243,487) 20=(326,324) 21=(412,342) 22=(317,439) 23=(374,352) 24=(116,580) 25=(341,467) 26=(302,400) 27=(305,418) 28=(387,392) 29=(284,411) 30=(362,366) 31=(387,470) 32=(350,432) 33=(327,372) 34=(277,395) 35=(362,340) 36=(241,366.5) 37=(367,426) 38=(322,409) 39=(394,342) 40=(339,444) 41=(267,419) 42=(207,576) 43=(403,361) 44=(373,376) 45=(444,388) 46=(334,353)

Last face, row 212

1=(343,412) 2=(352,431) 3=(273,324) 4=(300,390) 5=(366,372) 6=(322,433) 7=(224,407) 8=(346,271) 9=(252,320) 10=(402,319) 11=(354,291) 12=(310,353) 13=(292,375) 14=(339,318) 15=(280,364) 16=(367,350) 17=(288,409) 18=(254,391) 19=(332,365) 20=(326,413) 21=(361,316) 22=(236,361) 23=(406,355) 24=(296,318) 25=(339,391) 26=(315,296) 27=(360,337) 28=(248,408) 29=(309,372) 30=(473,131) 31=(310,408) 32=(296,425) 33=(385,371) 34=(270,417) 35=(357,389) 36=(243,375) 37=(364,413) 38=(231,388) 39=(331,246) 40=(345,333) 41=(262,373) 42=(276,384) 43=(270,349) 44=(215,377) 45=(251,352) 46=(354,360)

## Requirements

### Reconstruction target

Other fibers can enter and leave the field. The listed fibers span the entire scan. IDs are independent across the two faces. Locations denote points inside fibers, not necessarily intensity maxima.

Between adjacent acquired depths the true relative rotation of each pair stays below half a turn.

## Output Format

Write /workspace/answer.json as a UTF-8 JSON object with exactly the following two distinct keys. Use JSON integers for IDs and finite numbers for angles. Duplicate or extra keys are invalid.

* "end" gives the last-face ID reached by each first-face ID in order. Each number 1 through 46 must appear once.
* "angles" gives the total continuous angular change in degrees of the directed segment joining each pair of fiber centers along increasing depth. Use first-face pairs in lexicographic order (1,2), (1,3), ..., (1,46), (2,3), ..., (45,46). Clockwise in the x-right y-down system is positive. Preserve whole revolutions. A full counterclockwise turn followed by a counterclockwise quarter turn is -450 degrees. Use the given marker coordinates on both faces.

## Scoring

Grading requires the correct endpoint permutation and all 1,035 pair winding classes. With the endpoints fixed, adjacent angular lifts differ by 360 degrees. A finite value strictly within 180 degrees of the correct lift is accepted. Winding classes and endpoint connectivity do not specify every detail of a three-dimensional curve.
