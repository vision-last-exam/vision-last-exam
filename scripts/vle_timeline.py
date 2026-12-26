"""Read one Harbor ATIF trajectory or VLE website replay. Never execute recorded actions."""

from __future__ import annotations

import argparse
import base64
import json
import math
import re
from collections import Counter
from io import BytesIO
from pathlib import Path

MAX_BYTES = 64 << 20
MAX_TEXT = 4096
IMAGE_BUDGET = 32 << 20


def _plain(text):
    if not isinstance(text, str):
        raise ValueError("Expected text in trajectory")
    prefix = text[:MAX_TEXT].replace("\r\n", "\n").replace("\r", "\n")
    clean = "".join(c for c in prefix if c in "\n\t" or c.isprintable())
    return clean[:MAX_TEXT - 1] + "…" if len(text) > MAX_TEXT else clean


def _label(value):
    label = _plain(value).strip()
    if not label:
        raise ValueError("Empty trajectory label or action")
    return label


def _content(value):
    """ATIF messages and observation contents can contain multimodal parts."""
    if value is None:
        return ""
    if isinstance(value, list):
        return "\n".join(
            _plain(part["text"]) if part["type"] == "text" else "[non-text]"
            for part in value
        )
    return _plain(value)


def _atif(records):
    previous = 0
    for step in records:
        number = step["step_id"]
        if type(number) is not int or number <= previous:
            raise ValueError("ATIF step IDs must be positive and increasing")
        previous = number
        text = [_content(step.get("message"))]
        calls = step.get("tool_calls")
        if calls is not None and not isinstance(calls, list):
            raise ValueError("Invalid ATIF tool calls")
        calls = calls or []
        parallel = len(calls) > 1
        labels = {}
        for index, call in enumerate(calls, 1):
            label = f"Tool {index}" if parallel else "Tool"
            text.append(label + " · " + _label(call["function_name"]))
            call_id = call.get("tool_call_id")
            if call_id is not None:
                _label(call_id)
                if call_id in labels:
                    raise ValueError("Duplicate ATIF tool call ID")
                labels[call_id] = label
        observation = step.get("observation")
        items = [] if observation is None else observation["results"]
        if not isinstance(items, list):
            raise ValueError("Invalid ATIF observation")
        results = []
        for item in items:
            content = _content(item.get("content"))
            if parallel:
                label = labels.get(item.get("source_call_id"), "unmatched")
                content = f"[{label}] {content}"
            results.append(content)
        action = "\n".join(text).strip() or "[no visible content]"
        yield {
            "action": _plain(_label(step["source"]) + " · " + action),
            "observation": _plain("\n".join(results)),
        }


def _screenshot(root, name, budget):
    """Only allow static local screenshots. Decode and discard the original metadata."""
    if not re.fullmatch(r"[\w-]+(?:/[\w-]+)*\.(png|webp|jpe?g)", name, re.I | re.ASCII):
        raise ValueError("Invalid screenshot path")
    path = root / name
    if not path.is_file() or path.resolve() != path or path.stat().st_nlink != 1:
        raise ValueError("Screenshot must be a regular file without links")
    try:
        from PIL import Image, ImageOps
    except ImportError as error:
        raise ValueError("--images requires Pillow") from error
    with path.open("rb") as stream:
        raw = stream.read(min(budget, 8 << 20) + 1)
    if len(raw) > min(budget, 8 << 20):
        raise ValueError("Screenshot byte limit exceeded")
    fmt = path.suffix[1:].upper()
    formats = ["JPEG" if fmt == "JPG" else fmt]
    out = BytesIO()
    try:
        with Image.open(BytesIO(raw), formats=formats) as image:
            if (max(image.size) > 8192 or image.width * image.height > 16_000_000
                    or getattr(image, "is_animated", False)):
                raise ValueError("Expected a single screenshot of at most 16 MP")
            image.verify()
        with Image.open(BytesIO(raw), formats=formats) as image:
            clean = ImageOps.exif_transpose(image).convert("RGBA")
            clean.info.clear()
            clean.save(out, "PNG")
    except (Image.DecompressionBombError, OSError, SyntaxError, EOFError) as error:
        raise ValueError("Invalid screenshot") from error
    encoded = "data:image/png;base64," + base64.b64encode(out.getvalue()).decode("ascii")
    if len(encoded) > budget:
        raise ValueError("Screenshot byte limit exceeded")
    return encoded


def _website(records, images=None):
    budget = IMAGE_BUDGET
    if images is not None:
        if not images.is_dir() or images.is_symlink():
            raise ValueError("Expected a local screenshot directory")
        images = images.resolve()
    for step in records:
        observation = step.get("observation")
        row = {
            "action": _label(step["action"]),
            "observation": "" if observation is None else _plain(observation),
        }
        duration = step.get("durationMs")
        if duration is not None:
            if type(duration) not in (int, float) or not (0 < duration < math.inf):
                raise ValueError("Invalid step duration")
            row["durationMs"] = duration
        if images is not None:
            if step.get("image") is not None:
                row["image"] = _screenshot(images, step["image"], budget)
                budget -= len(row["image"])
            cursor = step.get("cursor")
            if cursor is not None:
                if ("image" not in row or not isinstance(cursor, list) or len(cursor) != 2 or
                        any(type(n) not in (int, float) or not 0 <= n <= 1 for n in cursor)):
                    raise ValueError("Expected normalized cursor coordinates with a screenshot")
                row["cursor"] = cursor
        yield row


def _nonfinite(token):
    raise ValueError("Invalid numeric constant in trajectory")


def _unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate JSON key in trajectory")
    return data


def steps(path: Path, task: str | None = None, run: str | None = None,
          model: str | None = None, *, images: Path | None = None) -> list[dict]:
    """Select one run, retaining visible text and tool names in recorded order.

    ATIF may not identify a task. In that case the caller supplies the association.
    Unnamed website runs use their one-based position within each task and model.
    """
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Trajectory exceeds 64 MiB")
        data = json.loads(raw, object_pairs_hook=_unique, parse_constant=_nonfinite)
        if task is not None:
            task = task.removeprefix("vle/")
            _label(task)
        if run is not None:
            _label(run)
        if model is not None:
            _label(model)
        atif = isinstance(data, dict) and ("schema_version" in data or "session_id" in data)
        if atif:
            if images is not None:
                raise ValueError("--images is only available for VLE website replays")
            if run is not None and data.get("session_id") != run:
                raise ValueError("ATIF session does not match run")
            if model is not None and (data.get("agent") or {}).get("model_name") != model:
                raise ValueError("ATIF agent model does not match")
            name = data.get("task") or data.get("task_name")
            if task is not None and name and name.removeprefix("vle/") != task:
                raise ValueError("ATIF task does not match")
        else:
            matches = []
            positions = Counter()
            for item in data if isinstance(data, list) else [data]:
                name = item["task"].removeprefix("vle/")
                _label(name)
                _label(item["model"])
                if item.get("run") is not None:
                    _label(item["run"])
                group = (name, item["model"])
                positions[group] += 1
                run_id = item.get("run") or str(positions[group])
                if ((task is None or name == task) and (model is None or item["model"] == model)
                        and (run is None or run_id == run)):
                    matches.append(item)
            if len(matches) != 1:
                raise ValueError("Expected exactly one matching VLE run")
            data = matches[0]
        if not isinstance(data["steps"], list) or not data["steps"]:
            raise ValueError("No trajectory steps")
        return list(_atif(data["steps"]) if atif else _website(data["steps"], images))
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError,
            KeyError, AttributeError, TypeError) as error:
        raise ValueError("Missing or malformed trajectory") from error


_PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>VLE replay</title>
<style>
body{font:16px/1.55 system-ui;margin:4vh auto;padding:0 4vw;max-width:880px;background:#f6f8fa;color:#192b38}
header,nav{display:flex;align-items:center;gap:.6rem;flex-wrap:wrap}
h1{font-size:1.25rem;margin-right:auto;overflow-wrap:anywhere}
h2,small{font-size:.84rem;color:#465d6c}
pre{font:14px/1.55 monospace;white-space:pre-wrap;overflow-wrap:anywhere;min-height:3rem;
padding:1rem;border:1px solid #dce4eb;border-radius:8px;background:white}
button{font:inherit;padding:.25rem .85rem;border-radius:6px;border:1px solid #b3c3ce;background:white}
#play{background:#065956;color:white}input{flex:1;accent-color:#065956}
figure{position:relative;margin:1rem 0}figure img{display:block;width:100%}
#cursor{position:absolute;transform:translate(-50%,-50%);height:12px;width:12px;border-radius:50%;
border:2px solid white;background:#eb401e;box-shadow:0 0 0 1px #222}
</style>
<header><h1 id="task"></h1><output id="count" aria-live="polite"></output></header>
<nav><button id="prev">Previous</button><button id="play">Play</button><button id="next">Next</button>
<input id="seek" type="range" min="0" value="0" aria-label="Step"></nav>
<figure id="frame" hidden><span id="cursor" hidden></span></figure>
<h2>Action</h2><pre id="action"></pre>
<h2>Observation</h2><pre id="observation"></pre>
<small>Offline replay. Actions are never executed. Long fields are truncated.</small>
<script>
const [task, rows] = PAYLOAD;
const el = id => document.getElementById(id);
const shot = new Image();
shot.alt = "Recorded screenshot";
el("frame").append(shot);
const last = rows.length - 1;
let i = 0, timer;
el("task").textContent = task;
el("seek").max = last;
el("play").disabled = !last;
function show(n, playing = false) {
  clearTimeout(timer);
  i = n;
  el("seek").value = i;
  el("count").textContent = "Step " + (i + 1) + " of " + rows.length;
  el("action").textContent = rows[i].action;
  el("observation").textContent = rows[i].observation || "—";
  const {image, cursor} = rows[i];
  el("frame").hidden = !image;
  if (image) shot.src = image;
  el("cursor").hidden = !cursor;
  if (cursor) {
    el("cursor").style.left = 100 * cursor[0] + "%";
    el("cursor").style.top = 100 * cursor[1] + "%";
  }
  el("prev").disabled = i === 0;
  el("next").disabled = i === last;
  timer = playing && i < last && setTimeout(() => show(i + 1, true),
    Math.max(250, Math.min(30000, rows[i].durationMs || 3000)));
  el("play").textContent = timer ? "Pause" : i === last && last ? "Replay" : "Play";
}
el("prev").onclick = () => show(i - 1);
el("next").onclick = () => show(i + 1);
el("seek").oninput = e => show(e.target.valueAsNumber);
el("play").onclick = () => show(i === last ? 0 : i, !timer);
show(0);
</script></html>
"""


def _html(task, rows):
    # No trace field can terminate the script tag. Only generated PNG data is displayed.
    payload = json.dumps([_label(task), rows], allow_nan=False).replace("<", r"\u003c")
    return _PAGE.replace("PAYLOAD", payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--task", required=True)
    parser.add_argument("--run", help="VLE run (one-based position if unnamed) or ATIF session ID")
    parser.add_argument("--model", help="VLE model or ATIF agent.model_name")
    parser.add_argument("--html", type=Path, help="Write a new offline HTML file instead of JSON")
    parser.add_argument("--images", type=Path, metavar="DIR",
                        help="Embed local VLE screenshots from DIR in --html (requires Pillow)")
    args = parser.parse_args()
    if args.images is not None and not args.html:
        parser.error("--images requires --html")
    try:
        rows = steps(args.file, args.task, args.run, args.model, images=args.images)
        if args.html:
            with args.html.open("x", encoding="utf-8") as out:
                out.write(_html(args.task, rows))
        else:
            print(json.dumps(rows, indent=2))
    except (OSError, ValueError) as error:
        parser.error(_plain(str(error)))


if __name__ == "__main__":
    main()
