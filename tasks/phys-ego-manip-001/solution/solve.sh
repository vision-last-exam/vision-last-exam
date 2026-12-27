#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
cat > "$workspace/answer.json" <<'EOF'
{
  "clips": {
    "clip_01": {
      "moved_objects": [
        "whiteboard_eraser"
      ],
      "path_tortuosity_ratio": 8.8737,
      "net_rotation_deg": 99.5315
    },
    "clip_02": {
      "moved_objects": [
        "flask",
        "holder_gray"
      ],
      "path_tortuosity_ratio": 9.8533,
      "net_rotation_deg": 5.2364
    },
    "clip_03": {
      "moved_objects": [
        "dvd_remote"
      ],
      "path_tortuosity_ratio": 1.3092,
      "net_rotation_deg": 93.8353
    },
    "clip_04": {
      "moved_objects": [
        "mug_white",
        "puzzle_toy"
      ],
      "path_tortuosity_ratio": 1.9222,
      "net_rotation_deg": 43.7538
    },
    "clip_05": {
      "moved_objects": [
        "holder_black",
        "keyboard"
      ],
      "path_tortuosity_ratio": 1.0211,
      "net_rotation_deg": 6.065
    },
    "clip_06": {
      "moved_objects": [
        "mug_white"
      ],
      "path_tortuosity_ratio": 3.2632,
      "net_rotation_deg": 20.2992
    },
    "clip_07": {
      "moved_objects": [
        "cellphone"
      ],
      "path_tortuosity_ratio": 1.7065,
      "net_rotation_deg": 165.4358
    },
    "clip_08": {
      "moved_objects": [
        "keyboard"
      ],
      "path_tortuosity_ratio": 2.2535,
      "net_rotation_deg": 22.0593
    }
  },
  "tortuosity_ranking": [
    "clip_05",
    "clip_03",
    "clip_07",
    "clip_04",
    "clip_08",
    "clip_06",
    "clip_01",
    "clip_02"
  ]
}
EOF
