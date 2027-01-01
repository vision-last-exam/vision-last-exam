"""Quick standalone aperture attack."""

from cv_baselines_fail import TASK, read, detect, sed, report, json

if __name__ == "__main__":
    cube = read(TASK / "environment/assets")
    p = detect(cube)
    color = sed(cube, p)[0]
    report("aperture", p, color, json.loads((TASK / "tests/expected.json").read_text()))
