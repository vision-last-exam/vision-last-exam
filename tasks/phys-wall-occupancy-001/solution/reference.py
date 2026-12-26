"""Reference counts from the held-out overhead trajectory."""

import json
import sys
from pathlib import Path

u = json.loads(Path(__file__).with_name("overhead_u.json").read_text())
assert len(u) == 730
counts = [sum(x >= 0.5 for x in u[i : i + 60]) for i in range(250, len(u), 60)]
Path(sys.argv[1]).write_text(json.dumps({"counts": counts}) + "\n")
