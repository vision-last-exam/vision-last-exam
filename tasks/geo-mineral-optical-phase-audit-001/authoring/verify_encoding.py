#!/usr/bin/env python3
"""Verify the source JPEGs and their entropy-only repack against the retained record.

Usage: python authoring/verify_encoding.py ORIGINAL_ASSETS OPTIMIZED_ASSETS JPEGTRAN
Original assets are obtainable from the initial PR input archives; not shipped twice.
"""
from pathlib import Path
from PIL import Image
import argparse, binascii, hashlib, json, subprocess

def sha(b):
    return hashlib.sha256(b).hexdigest()

def check_pair(original, optimized, executable):
    a, b = original.read_bytes(), optimized.read_bytes()
    with Image.open(original) as oi, Image.open(optimized) as ni:
        rgb_a, rgb_b = oi.convert("RGB").tobytes(), ni.convert("RGB").tobytes()
        assert oi.size == ni.size == (1280, 1024)
        assert oi.mode == ni.mode
        assert oi.getexif().get(274) == ni.getexif().get(274)
        assert oi.quantization == ni.quantization
        assert oi.layer == ni.layer
        assert rgb_a == rgb_b
        dimensions, mode = list(oi.size), oi.mode
        orientation = oi.getexif().get(274)
    # The same jpegtran coefficient-only canonical encoding must byte-match.
    cmd=[str(executable),"-copy","none","-optimize"]
    ca=subprocess.check_output([*cmd,str(original)])
    cb=subprocess.check_output([*cmd,str(optimized)])
    assert ca == cb
    return {
        "original_bytes":len(a), "optimized_bytes":len(b),
        "original_sha256":sha(a), "optimized_sha256":sha(b),
        "original_zip_crc32":f"{binascii.crc32(a):08x}",
        "decoded_rgb_sha256":sha(rgb_a),
        "canonical_coefficient_encoding_sha256":sha(ca),
        "dimensions":dimensions, "mode":mode, "exif_orientation":orientation,
    }

def check_tree(original, optimized, executable):
    af=sorted(original.rglob("*.jpg")); bf=sorted(optimized.rglob("*.jpg"))
    rels=[f.relative_to(original) for f in af]
    assert len(rels)==48 and rels == [f.relative_to(optimized) for f in bf]
    items={str(r):check_pair(original/r, optimized/r, executable) for r in rels}
    aj=(original/"field_points.json").read_bytes()
    bj=(optimized/"field_points.json").read_bytes()
    assert aj == bj
    return {
         "jpegtran_command":"jpegtran -copy all -optimize -progressive",
         "canonical_comparison":"jpegtran -copy none -optimize",
         "images":items, "point_spec_sha256":sha(aj), "point_spec_bytes":len(aj),
         "original_asset_bytes":sum(x["original_bytes"] for x in items.values())+len(aj),
         "optimized_asset_bytes":sum(x["optimized_bytes"] for x in items.values())+len(aj),
    }

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("original_assets",type=Path)
    p.add_argument("optimized_assets",type=Path)
    p.add_argument("jpegtran",type=Path)
    args=p.parse_args()
    actual=check_tree(args.original_assets,args.optimized_assets,args.jpegtran)
    expected=json.loads(Path(__file__).with_name("encoding_manifest.json").read_text())
    assert actual==expected
    print("48/48 source and optimized file hashes, quantization/sampling, canonical coefficient encodings, and decoded RGB pixel hashes verified")
    print("asset bytes:",actual["original_asset_bytes"],"->",actual["optimized_asset_bytes"])
