#!/usr/bin/env python3
"""Compute VLE task distribution tables from task.toml manifests.

Usage:
  # Print v0.1 frozen baseline vs current total corpus breakdown (capabilities & 12 domains)
  python3 scripts/check_stats.py

  # Verify root README.md & README_zh.md counts match the frozen v0.1 registry
  python3 scripts/check_stats.py --verify-frozen
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = REPO_ROOT / "registry.json"

CAP_ORDER = [
    "I. Micro-Perception",
    "II. Hyper-Capacity",
    "III. Super-Decoding",
]

DOMAIN_ORDER = [
    ("D01 Physical Sciences", "phys-*", "物质科学"),
    ("D02 Clinical Medicine", "med-*", "临床医学"),
    ("D03 Life Sciences & Agri-Food", "bio-*", "生命科学与农食"),
    ("D04 Industrial Engineering", "ind-*", "工业与制造工程"),
    ("D05 Civil & Earth Sciences", "geo-*", "土木与地球科学"),
    ("D06 Transportation & Aerospace", "trans-*", "交通与航空航天"),
    ("D07 Competitive Sports", "sport-*", "竞技体育"),
    ("D08 Games & Magic", "game-*", "棋牌与魔术游艺"),
    ("D09 Music & Acoustics", "music-*", "音乐与声学"),
    ("D10 Arts & Media", "art-*", "艺术与传媒"),
    ("D11 Human Communication", "comm-*", "语言与人机交互"),
    ("D12 Forensics & Authentication", "forensics-*", "安全取证与鉴真"),
]

MOD_ORDER = ["silent_video", "audio_visual", "multi_image"]


def load_tasks() -> dict[str, dict]:
    tasks: dict[str, dict] = {}
    for p in sorted((REPO_ROOT / "tasks").glob("*/task.toml")):
        cfg = tomllib.loads(p.read_text(encoding="utf-8"))
        tasks[p.parent.name] = cfg["metadata"]
    return tasks


def load_frozen_v01_registry() -> tuple[dict[str, dict], dict[str, dict]]:
    if not REGISTRY_PATH.is_file():
        return {}, {}
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    releases = data.get("releases", {})
    v01_tasks = releases.get("v0.1", {}).get("tasks", {})
    retired = releases.get("v0.2", {}).get("retired_from_v0.1", {})
    return (
        v01_tasks if isinstance(v01_tasks, dict) else {},
        retired if isinstance(retired, dict) else {},
    )


def load_frozen_v01_ids() -> set[str]:
    v01_tasks, _ = load_frozen_v01_registry()
    return set(v01_tasks.keys())


def build_frozen_v01_corpus(all_tasks: dict[str, dict]) -> tuple[dict[str, dict], list[str]]:
    """Return frozen v0.1 metadata for README verification.

    Uses live task.toml metadata for tasks present on disk and falls back to
    registry.json metadata ONLY for tasks explicitly retired in v0.2, so an
    accidental deletion still fails verification.
    """
    v01_tasks, retired = load_frozen_v01_registry()
    subset: dict[str, dict] = {}
    retired_ids: list[str] = []
    for tid, reg_meta in v01_tasks.items():
        if tid in all_tasks:
            subset[tid] = all_tasks[tid]
        elif tid in retired:
            subset[tid] = reg_meta
            retired_ids.append(tid)
    return subset, sorted(retired_ids)


def summarize(subset: dict[str, dict], title: str) -> str:
    total = len(subset)
    cap_mod: dict[str, collections.Counter] = {c: collections.Counter() for c in CAP_ORDER}
    dom_mod: dict[str, collections.Counter] = {d: collections.Counter() for d, _, _ in DOMAIN_ORDER}
    mod_tot: collections.Counter = collections.Counter()

    for meta in subset.values():
        c = meta["capability"]
        d = meta["domain"]
        m = meta["modality"]
        cap_mod[c][m] += 1
        dom_mod[d][m] += 1
        mod_tot[m] += 1

    lines = [
        f"## {title} ({total} tasks)",
        "",
        "### Visual Capabilities x Modality",
        "",
        "| Capability | Total | Silent Video | Audio-Visual | Multi-Image |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for c in CAP_ORDER:
        ct = sum(cap_mod[c].values())
        lines.append(
            f"| **{c}** | **{ct}** | {cap_mod[c]['silent_video']} | {cap_mod[c]['audio_visual']} | {cap_mod[c]['multi_image']} |"
        )
    lines.append(
        f"| **Total** | **{total}** | **{mod_tot['silent_video']}** | **{mod_tot['audio_visual']}** | **{mod_tot['multi_image']}** |"
    )

    lines.extend(
        [
            "",
            "### 12 Application Domains",
            "",
            "| Domain | Prefix | Tasks | Share | Silent Video | Audio-Visual | Multi-Image |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for d_key, prefix, zh_name in DOMAIN_ORDER:
        dt = sum(dom_mod[d_key].values())
        pct = (100.0 * dt / total) if total else 0.0
        lines.append(
            f"| {d_key} ({zh_name}) | `{prefix}` | **{dt}** | {pct:.1f}% | "
            f"{dom_mod[d_key]['silent_video']} | {dom_mod[d_key]['audio_visual']} | {dom_mod[d_key]['multi_image']} |"
        )

    return "\n".join(lines)


def readme_table_errors(text: str, subset: dict[str, dict]) -> list[str]:
    """Compare the capability and domain tables in a README with counts from task.toml."""

    def counts(field: str | None = None, value: str | None = None) -> list[str]:
        mods = collections.Counter(m["modality"] for m in subset.values() if field is None or m[field] == value)
        return [str(n) for n in (sum(mods.values()), *(mods[mod] for mod in MOD_ORDER))]

    expected = {f"**{cap}**": counts("capability", cap) for cap in CAP_ORDER}
    for domain, prefix, _ in DOMAIN_ORDER:
        total, *by_modality = counts("domain", domain)
        share = f"{100.0 * int(total) / len(subset):.1f}%" if subset else "0.0%"
        expected[f"`{prefix}`"] = [total, share, *by_modality]

    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in text.splitlines() if line.startswith("|")]
    errors: list[str] = []
    for key, want in expected.items():
        # Capability names lead a row (the Chinese README adds a gloss); domain prefixes fill the second cell.
        found = [r for r in rows if r[0].startswith(key) or (len(r) > 1 and r[1] == key)]
        got = [cell.replace("*", "") for cell in found[0][-len(want) :]] if len(found) == 1 else None
        if got != want:
            errors.append(f"{key}: expected {' | '.join(want)}, found {' | '.join(got) if got else f'{len(found)} rows'}")

    want = counts()
    totals = [[cell.replace("*", "") for cell in r] for r in rows if [cell.replace("*", "") for cell in r[-3:]] == want[1:]]
    if sum(want[0] in r for r in totals) != 2:
        errors.append(f"total rows: expected {' | '.join(want)} in both tables")
    return errors


def main() -> int:
    ap = argparse.ArgumentParser(description="Compute VLE task distribution statistics.")
    ap.add_argument("--verify-frozen", action="store_true", help="Assert frozen v0.1 counts match the README tables")
    args = ap.parse_args()

    all_tasks = load_tasks()
    frozen_ids = load_frozen_v01_ids()
    frozen_subset, retired_ids = build_frozen_v01_corpus(all_tasks)
    staged_ids = sorted(set(all_tasks) - frozen_ids)

    print(summarize(frozen_subset, "Frozen v0.1 Baseline"))
    print()
    if retired_ids:
        print(f"Retired from v0.1 in v0.2 ({len(retired_ids)} task(s)): {', '.join(retired_ids)}")
        print()
    if staged_ids or retired_ids:
        print(f"Staged for v0.2+ ({len(staged_ids)} new task(s)): {', '.join(staged_ids) if staged_ids else 'none'}")
        print()
        print(summarize(all_tasks, "Full Repository (Active v0.2 Corpus)"))
    else:
        print("Staged for v0.2+: 0 new tasks currently on branch.")

    if args.verify_frozen:
        if len(frozen_subset) != 122:
            print(f"[FAIL] Expected 122 frozen v0.1 tasks, got {len(frozen_subset)}", file=sys.stderr)
            return 1
        for readme in ("README.md", "README_zh.md"):
            errors = readme_table_errors((REPO_ROOT / readme).read_text(encoding="utf-8"), frozen_subset)
            for error in errors:
                print(f"[FAIL] {readme} {error}", file=sys.stderr)
            if errors:
                return 1
        print("\nFrozen v0.1 README counts verified (122 = 34/18/70 capabilities = 77/30/15 modalities).")

    return 0


if __name__ == "__main__":
    sys.exit(main())
