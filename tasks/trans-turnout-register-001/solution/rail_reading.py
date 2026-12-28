"""Manual rail readings for the public far views.

I first followed the two routes in each full F image. I enlarged bands around
the rows in rows.json by 3x, placing a horizontal line on each row and ticks
at five-pixel intervals in the original coordinate system. I read the middle
of the rail head, following its direction through shadows or snow. I then
overlaid the points on contrast-stretched strips, checked the two apparent
track widths, and returned to ambiguous bends at 6x. Where sparse linear
interpolation could cut across a tight bend, I allowed a few pixels towards
the chord. These are estimates for these images only.

Run this file with the assets directory and an output directory to inspect
the readings. Red dots mark the left route, green dots the right route.
"""

import json
from pathlib import Path


# Image -> y -> (left route L/R, right route L/R), in original F coordinates.
_READINGS = {
    "F01.png": {176: (29, 53, 115, 140), 215: (99, 145, 121, 165)},
    "F02.png": {170: (27, 52, 131, 156), 216: (101, 160, 128, 182)},
    "F03.png": {105: (155, 202, 236, 282), 162: (153, 229, 177, 253)},
    "F04.png": {109: (35, 60, 153, 181), 175: (126, 189, 150, 215)},
    "F05.png": {166: (26, 53, 131, 157), 207: (102, 157, 128, 178)},
    "F06.png": {96: (134, 173, 245, 282), 149: (134, 198, 174, 242)},
    "F07.png": {164: (89, 131, 181, 223), 203: (134, 193, 165, 223)},
    "F08.png": {184: (69, 146, 96, 172)},
    "F09.png": {184: (82, 121, 150, 189), 207: (106, 162, 135, 188)},
    "F10.png": {62: (106, 165, 213, 272), 137: (102, 201, 151, 250)},
    "F11.png": {123: (101, 143, 187, 229), 168: (99, 166, 127, 194)},
    "F12.png": {36: (158, 182, 228, 256), 94: (157, 213, 192, 247)},
    "F13.png": {50: (172, 194, 238, 264), 105: (172, 224, 202, 251)},
    "F14.png": {191: (103, 157, 132, 182)},
    "F15.png": {212: (75, 126, 101, 152)},
    "F16.png": {147: (46, 89, 112, 152), 191: (87, 150, 111, 174)},
    "F17.png": {179: (142, 182, 209, 249), 215: (144, 204, 163, 224)},
    "F18.png": {167: (92, 128, 175, 212), 215: (94, 161, 114, 179)},
    "F19.png": {144: (77, 102, 194, 220), 199: (163, 224, 191, 248)},
    "F20.png": {86: (69, 108, 146, 187), 134: (118, 184, 142, 209)},
    "F21.png": {126: (152, 186, 245, 278), 191: (156, 220, 185, 247)},
    "F22.png": {193: (73, 136, 98, 160)},
    "F23.png": {145: (77, 153, 122, 196)},
    "F24.png": {66: (125, 191, 223, 291), 205: (118, 257, 138, 278)},
    "F25.png": {208: (98, 162, 120, 186)},
    "F26.png": {163: (34, 65, 134, 167), 202: (106, 165, 132, 187)},
    "F27.png": {150: (176, 221, 251, 295), 189: (175, 244, 201, 269)},
    "F28.png": {149: (135, 172, 202, 239), 197: (179, 241, 201, 263)},
    "F29.png": {126: (111, 155, 205, 249), 187: (109, 186, 135, 212)},
    "F30.png": {207: (124, 174, 151, 201)},
    "F31.png": {68: (153, 178, 226, 251), 149: (152, 221, 178, 246)},
    "F32.png": {175: (58, 125, 97, 164)},
    "F33.png": {70: (135, 181, 236, 283), 172: (131, 230, 154, 254)},
    "F34.png": {35: (158, 181, 227, 255), 93: (157, 212, 187, 242)},
    "F35.png": {188: (154, 216, 181, 242)},
    "F36.png": {193: (93, 151, 116, 173)},
    "F37.png": {184: (64, 99, 138, 168), 214: (120, 164, 140, 185)},
    "F38.png": {129: (33, 72, 136, 171), 171: (103, 164, 135, 193)},
    "F39.png": {116: (106, 137, 201, 233), 172: (104, 167, 134, 196)},
    "F40.png": {202: (89, 145, 118, 170)},
    "F41.png": {163: (33, 63, 115, 141), 200: (95, 143, 117, 166)},
    "F42.png": {90: (146, 178, 255, 287), 159: (142, 211, 168, 236)},
    "F43.png": {126: (30, 75, 98, 144), 170: (71, 139, 95, 166)},
    "F44.png": {77: (93, 133, 159, 198), 122: (132, 195, 158, 222)},
    "F45.png": {88: (174, 213, 266, 305), 147: (172, 243, 198, 271)},
    "F46.png": {215: (174, 237, 195, 257)},
    "F47.png": {210: (59, 121, 85, 145)},
    "F48.png": {174: (94, 132, 163, 200), 198: (134, 188, 161, 214)},
    "F49.png": {153: (51, 93, 113, 156), 182: (85, 144, 112, 170)},
}


def solve(folder):
    """Return fresh lists in the order specified for each photo in rows.json."""
    rows = json.loads((Path(folder) / "rows.json").read_text(encoding="utf-8"))
    if rows.keys() != _READINGS.keys():
        raise ValueError("The image names differ from the measurement sheet.")
    result = {}
    for name, ys in rows.items():
        sheet = _READINGS[name]
        if len(ys) != len(sheet) or set(ys) != sheet.keys():
            raise ValueError(f"Unexpected row selection for {name}")
        result[name] = [list(sheet[y]) for y in ys]
    return result


def inspect_images(folder, output):
    """Draw the measurement grid and observed centers for visual checking."""
    from PIL import Image, ImageDraw, ImageOps

    folder, output = Path(folder), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    rows = json.loads((folder / "rows.json").read_text(encoding="utf-8"))
    for name, points in solve(folder).items():
        with Image.open(folder / name) as photo:
            gray = photo.convert("L")
        if gray.size != (430, 225):
            raise ValueError(f"Unexpected pixel dimensions for {name}")
        panel = Image.new("RGB", (1290, 210 * len(points)))
        for k, (y, coords) in enumerate(zip(rows[name], points)):
            top, bottom = max(y - 34, 0), min(y + 35, gray.height)
            strip = ImageOps.autocontrast(gray.crop((0, top, gray.width, bottom)))
            strip = strip.resize((1290, strip.height * 3)).convert("RGB")
            draw = ImageDraw.Draw(strip, "RGBA")
            v = 3 * (y - top) + 1
            draw.line((0, v, 1289, v), fill=(245, 110, 40, 100))
            for x in range(0, gray.width, 5):
                u = x * 3 + 1
                length = 15 if x % 20 == 0 else 5
                draw.line((u, v - length, u, v + length), fill=(45, 210, 255, 155))
                if x % 20 == 0:
                    draw.text((u, v - 30), str(x), fill="cyan", stroke_width=1,
                              stroke_fill="black")
            for x, color in zip(coords, ("red", "red", "lime", "lime")):
                u = x * 3 + 1
                draw.ellipse((u - 7, v - 7, u + 7, v + 7), outline=color, width=2)
            panel.paste(strip, (0, k * 210))
        panel.save(output / f"{Path(name).stem}_rail_readings.png")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    inspect_images(args.folder, args.output)
