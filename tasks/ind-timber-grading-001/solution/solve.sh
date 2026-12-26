#!/usr/bin/env bash
set -euo pipefail
mkdir -p "${VLE_WORKSPACE_DIR:-/workspace}"
cat <<'EOF' > "${VLE_WORKSPACE_DIR:-/workspace}/answer.json"
{
  "01": [{"defect_type": "resin", "point": [420, 80]}, {"defect_type": "intact_knot", "point": [586, 595]}, {"defect_type": "intact_knot", "point": [1274, 259]}, {"defect_type": "intact_knot", "point": [1714, 669]}],
  "02": [{"defect_type": "resin", "point": [268, 880]}, {"defect_type": "cracked_knot", "point": [1106, 266]}],
  "03": [{"defect_type": "intact_knot", "point": [675, 608]}, {"defect_type": "intact_knot", "point": [1165, 268]}, {"defect_type": "intact_knot", "point": [1797, 132]}],
  "04": [{"defect_type": "intact_knot", "point": [979, 900]}, {"defect_type": "intact_knot", "point": [1336, 566]}, {"defect_type": "intact_knot", "point": [1706, 193]}, {"defect_type": "intact_knot", "point": [1964, 311]}, {"defect_type": "intact_knot", "point": [2096, 948]}],
  "05": [{"defect_type": "cracked_knot", "point": [866, 551]}, {"defect_type": "intact_knot", "point": [873, 93]}, {"defect_type": "crack", "point": [1144, 346]}],
  "06": [{"defect_type": "crack", "point": [962, 545]}, {"defect_type": "cracked_knot", "point": [1828, 792]}],
  "07": [{"defect_type": "resin", "point": [181, 289]}, {"defect_type": "intact_knot", "point": [1142, 798]}],
  "08": [{"defect_type": "intact_knot", "point": [644, 317]}, {"defect_type": "intact_knot", "point": [959, 889]}, {"defect_type": "intact_knot", "point": [1187, 108]}, {"defect_type": "intact_knot", "point": [1669, 826]}],
  "09": [{"defect_type": "missing_knot", "point": [136, 203]}, {"defect_type": "resin", "point": [902, 621]}, {"defect_type": "intact_knot", "point": [1171, 948]}, {"defect_type": "intact_knot", "point": [2156, 525]}],
  "10": [{"defect_type": "intact_knot", "point": [879, 463]}, {"defect_type": "intact_knot", "point": [944, 590]}, {"defect_type": "intact_knot", "point": [1075, 594]}, {"defect_type": "intact_knot", "point": [1220, 435]}],
  "11": [{"defect_type": "intact_knot", "point": [340, 114]}, {"defect_type": "intact_knot", "point": [715, 684]}, {"defect_type": "intact_knot", "point": [835, 833]}, {"defect_type": "intact_knot", "point": [968, 146]}, {"defect_type": "intact_knot", "point": [1082, 467]}, {"defect_type": "intact_knot", "point": [1131, 600]}],
  "12": [{"defect_type": "cracked_knot", "point": [597, 511]}, {"defect_type": "resin", "point": [550, 842]}, {"defect_type": "cracked_knot", "point": [1802, 319]}],
  "13": [{"defect_type": "intact_knot", "point": [434, 478]}, {"defect_type": "intact_knot", "point": [425, 170]}, {"defect_type": "intact_knot", "point": [1078, 369]}, {"defect_type": "intact_knot", "point": [1179, 926]}, {"defect_type": "intact_knot", "point": [1823, 400]}],
  "14": [{"defect_type": "intact_knot", "point": [951, 326]}, {"defect_type": "intact_knot", "point": [1435, 114]}, {"defect_type": "intact_knot", "point": [1913, 362]}, {"defect_type": "intact_knot", "point": [1988, 681]}],
  "15": [{"defect_type": "crack", "point": [796, 230]}],
  "16": [{"defect_type": "missing_knot", "point": [160, 399]}, {"defect_type": "intact_knot", "point": [1031, 549]}, {"defect_type": "intact_knot", "point": [1254, 527]}, {"defect_type": "intact_knot", "point": [1385, 901]}, {"defect_type": "intact_knot", "point": [1420, 573]}, {"defect_type": "intact_knot", "point": [2068, 779]}],
  "17": [{"defect_type": "intact_knot", "point": [1119, 547]}, {"defect_type": "intact_knot", "point": [1489, 417]}, {"defect_type": "cracked_knot", "point": [1844, 566]}],
  "18": [{"defect_type": "cracked_knot", "point": [1034, 301]}, {"defect_type": "intact_knot", "point": [1692, 448]}],
  "19": [{"defect_type": "intact_knot", "point": [585, 313]}, {"defect_type": "intact_knot", "point": [1956, 316]}],
  "20": [],
  "21": [{"defect_type": "intact_knot", "point": [232, 711]}, {"defect_type": "intact_knot", "point": [598, 241]}, {"defect_type": "intact_knot", "point": [1195, 525]}, {"defect_type": "intact_knot", "point": [1283, 75]}, {"defect_type": "intact_knot", "point": [1460, 954]}, {"defect_type": "intact_knot", "point": [1823, 424]}],
  "22": [{"defect_type": "intact_knot", "point": [611, 761]}, {"defect_type": "intact_knot", "point": [623, 191]}, {"defect_type": "intact_knot", "point": [929, 749]}, {"defect_type": "intact_knot", "point": [1142, 622]}],
  "23": [{"defect_type": "intact_knot", "point": [482, 524]}, {"defect_type": "intact_knot", "point": [648, 282]}, {"defect_type": "intact_knot", "point": [1098, 488]}, {"defect_type": "missing_knot", "point": [2023, 467]}],
  "24": []
}
EOF
