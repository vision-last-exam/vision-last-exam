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
        469.5,
        132.9
      ],
      "wingspan_ratio": 2.698
    },
    "tile_02": {
      "aircraft_count": 4,
      "swept_wing_count": 0,
      "has_four_engine": true,
      "smallest_aircraft_point": [
        494.3,
        427.8
      ],
      "wingspan_ratio": 3.48
    },
    "tile_03": {
      "aircraft_count": 7,
      "swept_wing_count": 5,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        189.5,
        196.3
      ],
      "wingspan_ratio": 1.892
    },
    "tile_04": {
      "aircraft_count": 4,
      "swept_wing_count": 0,
      "has_four_engine": true,
      "smallest_aircraft_point": [
        325.1,
        279.8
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
      "aircraft_count": 5,
      "swept_wing_count": 2,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        79.1,
        157.8
      ],
      "wingspan_ratio": 1.25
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
      "aircraft_count": 11,
      "swept_wing_count": 4,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        166.4,
        134.2
      ],
      "wingspan_ratio": 3.243
    },
    "tile_09": {
      "aircraft_count": 6,
      "swept_wing_count": 3,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        102.1,
        276.2
      ],
      "wingspan_ratio": 2.013
    },
    "tile_10": {
      "aircraft_count": 3,
      "swept_wing_count": 2,
      "has_four_engine": true,
      "smallest_aircraft_point": [
        293.2,
        337.9
      ],
      "wingspan_ratio": 3.886
    },
    "tile_11": {
      "aircraft_count": 8,
      "swept_wing_count": 1,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        287.4,
        140.6
      ],
      "wingspan_ratio": 1.548
    },
    "tile_12": {
      "aircraft_count": 6,
      "swept_wing_count": 1,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        253.4,
        118.7
      ],
      "wingspan_ratio": 1.862
    },
    "tile_13": {
      "aircraft_count": 12,
      "swept_wing_count": 9,
      "has_four_engine": false,
      "smallest_aircraft_point": [
        217.4,
        193.1
      ],
      "wingspan_ratio": 1.391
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
        356.7,
        238.5
      ],
      "wingspan_ratio": 1.82
    }
  }
}
JSON_EOF
