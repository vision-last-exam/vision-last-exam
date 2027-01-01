from solve import *

d = json.load(open("public/survey.json"))
features = np.load("features.npz")
for part in [0, 1]:
    answers = {
        k: float(fit(features[k][features[k][:, 5] % 2 == part], s["size"])[0])
        for k, s in d.items()
    }
    Path("sub" + str(part) + ".json").write_text(json.dumps(answers) + "\n")


def groups():
    d = json.load(open("public/survey.json"))
    ft = np.load("features.npz")
    return [
        {
            k: float(fit(ft[k][ft[k][:, 5] // 6 != j], s["size"])[0])
            for k, s in d.items()
        }
        for j in range(8)
    ]


Path("stability.json").write_text(json.dumps(groups()) + chr(10))
