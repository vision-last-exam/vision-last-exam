#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$WORKSPACE_DIR"
cat <<'JSON_EOF' > "$WORKSPACE_DIR/answer.json"
{
  "tiles": {
    "tile_01": {
      "aircraft_count": 6,
      "swept_wing_count": 0,
      "has_four_engine": true,
      "smallest_aircraft_point": [
        438.7,
        101.4
      ],
      "wingspan_ratio": 2.698
    },
    "tile_02": {
      "aircraft_count": 4,
      "swept_wing_count": 0,
      "has_four_engine": true,
      "smallest_aircraft_point": [
        494.2,
        427.9
      ],
      "wingspan_ratio": 3.48
    },
    "tile_03": {
      "aircraft_count": 7,
      "swept_wing_count": 5,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        137.6,
        182.0
      ],
      "wingspan_ratio": 1.892
    },
    "tile_04": {
      "aircraft_count": 4,
      "swept_wing_count": 0,
      "has_four_engine": true,
      "smallest_aircraft_point": [
        191.8,
        61.9
      ],
      "wingspan_ratio": 1.235
    },
    "tile_05": {
      "aircraft_count": 6,
      "swept_wing_count": 1,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        256.7,
        452.3
      ],
      "wingspan_ratio": 3.079
    },
    "tile_06": {
      "aircraft_count": 6,
      "swept_wing_count": 2,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        49.1,
        296.4
      ],
      "wingspan_ratio": 1.683
    },
    "tile_07": {
      "aircraft_count": 8,
      "swept_wing_count": 4,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        250.4,
        281.3
      ],
      "wingspan_ratio": 2.238
    },
    "tile_08": {
      "aircraft_count": 7,
      "swept_wing_count": 3,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        101.4,
        431.8
      ],
      "wingspan_ratio": 2.209
    },
    "tile_09": {
      "aircraft_count": 6,
      "swept_wing_count": 2,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        233.4,
        421.0
      ],
      "wingspan_ratio": 1.802
    },
    "tile_10": {
      "aircraft_count": 3,
      "swept_wing_count": 2,
      "has_four_engine": true,
      "smallest_aircraft_point": [
        293.2,
        337.9
      ],
      "wingspan_ratio": 3.885
    },
    "tile_11": {
      "aircraft_count": 7,
      "swept_wing_count": 4,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        343.0,
        267.4
      ],
      "wingspan_ratio": 2.107
    },
    "tile_12": {
      "aircraft_count": 6,
      "swept_wing_count": 1,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        270.8,
        127.2
      ],
      "wingspan_ratio": 2.134
    },
    "tile_13": {
      "aircraft_count": 7,
      "swept_wing_count": 5,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        191.6,
        149.5
      ],
      "wingspan_ratio": 2.07
    },
    "tile_14": {
      "aircraft_count": 4,
      "swept_wing_count": 0,
      "has_four_engine": true,
      "smallest_aircraft_point": [
        326.9,
        217.5
      ],
      "wingspan_ratio": 3.652
    },
    "tile_15": {
      "aircraft_count": 15,
      "swept_wing_count": 1,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        248.6,
        221.1
      ],
      "wingspan_ratio": 1.82
    }
  }
}
JSON_EOF
