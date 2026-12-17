#!/usr/bin/env python3
"""Build and verify the r8 Pages media without modifying the world or raw source files.

Requires ImageMagick (convert and identify with WebP), FFmpeg (x264), ffprobe,
and Winter8/tools/compare8.py's Chromium dependencies when views are missing.
Supply --world for the r8 source directory and --delivery for the r8 map,
raw shots (if available) and walk movie. See README.md.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ORDER = "Gate Hobby North Arcade East Towers Approach Food".split()


def capture(*args):
    return subprocess.check_output(args, text=True).strip()


def load_views(directory):
    manifest = directory / "comparison.json"
    if not manifest.exists():
        return {}
    report = json.loads(manifest.read_text())
    assert report["status"] == "PASS" and not report["errors"] and not report["external"]
    assert report["eye_height_m"] == 1.6 and report["vfov_deg"] == 60
    return {k: (directory, v) for k, v in report["views"].items()
            if all((directory / v[version]["file"]).is_file() for version in ["r7", "r8"])}


def encode(source, path, width, quality, lossless=False):
    args = ["convert", source]
    if width:
        args.extend(["-resize", f"{width}x>"])
    args += ["-strip", "-quality", str(quality), "-define", "webp:method=5"]
    if lossless:
        args += ["-define", "webp:lossless=true"]
    subprocess.run([*args, path], check=True)


def encode_video(source, path):
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                    "-i", source, "-map", "0:v:0", "-map_metadata", "-1", "-an",
                    "-c:v", "libx264", "-preset", "slow", "-threads", "3",
                    "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", path],
                   check=True)


def verify(out, delivery):
    images = {f"{i}{ext}.webp": "1600x900" for i in range(1, 9) for ext in ("", "-old")}
    images.update({f"{i}-sm.webp": "512x288" for i in range(1, 9)})
    images.update({"hero.webp": "1920x1080", "hero-sm.webp": "960x540",
                   "map.webp": "4800x3390", "map-sm.webp": "1260x890"})
    assert {p.name for p in out.iterdir()} == {*images, "walk.mp4"}
    total = 0
    for p in sorted(out.iterdir()):
        if p.name in images:
            size = capture("identify", "-ping", "-format", "%wx%h", p)
            assert size == images[p.name], (p.name, size)
        else:
            video = json.loads(capture("ffprobe", "-loglevel", "error", "-count_frames",
                                       "-show_streams", "-of", "json", p))["streams"]
            assert len(video) == 1
            v = video[0]
            assert (v["codec_name"], v["pix_fmt"], v["width"], v["height"]) == (
                    "h264", "yuv420p", 960, 540)
            assert v["nb_read_frames"] == "252" and v["avg_frame_rate"] == "24/1"
            assert float(v["duration"]) == 10.5
            binary = p.read_bytes()
            assert binary.index(b"moov") < binary.index(b"mdat")
            size = "960x540"
        total += p.stat().st_size
        print(f"{p.name:16s} {size:10s} {p.stat().st_size:9,d}")
    assert total < 18_000_000
    def rgba_digest(path):
        return capture("ffmpeg", "-loglevel", "error", "-i", path, "-pix_fmt", "rgba",
                       "-f", "hash", "-hash", "sha256", "-")
    assert rgba_digest(out / "map.webp") == rgba_digest(delivery / "Akihabara-r8-Map.png")
    print("Total", total, "bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--world", type=Path, required=True)
    parser.add_argument("--delivery", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--scratch", type=Path, default=HERE / "missing")
    parser.add_argument("--only", nargs="+", choices=["shots", "map", "video", "verify"],
                        default=["shots", "map", "video", "verify"])
    opt = parser.parse_args()
    out = opt.out
    out.mkdir(parents=True, exist_ok=True)
    if "shots" in opt.only:
        js = (opt.world / "preview/walk.js").read_text()
        corners = ast.literal_eval(re.search(r"const corners\s*=\s*(\[.*?\]);", js, re.S)[1])
        views = load_views(opt.delivery / "photos/full")
        extra = load_views(opt.scratch)
        absent = [k for k in ORDER if k not in views]
        if any(k not in extra for k in absent):
            subprocess.run([sys.executable, "-B", opt.world / "tools/compare8.py",
                            "--out", opt.scratch, "--mesa", "--width", "1600",
                            "--views", *absent], check=True)
            extra = load_views(opt.scratch)
        for i, k in enumerate(ORDER, 1):
            directory, row = views[k] if k in views else extra[k]
            expected = [row["pose"]["x"], row["pose"]["y"], *row["target"]]
            assert corners[i-1][1:] == expected, (k, expected, corners[i-1])
            assert abs(row["eye"] - row["pose"]["z"] - 1.6) < 1e-6
            assert row["scene_sha256"] and row["changed_over_10"] > 100
            for v, ext in (("r8", ""), ("r7", "-old")):
                src = directory / row[v]["file"]
                assert hashlib.sha256(src.read_bytes()).hexdigest() == row[v]["sha256"]
                if v == "r8":
                    if k == "North":
                        encode(src, out / "hero.webp", None, 90)
                        encode(src, out / "hero-sm.webp", 960, 87)
                    encode(src, out / f"{i}-sm.webp", 512, 80)
                encode(src, out / f"{i}{ext}.webp", 1600, 88)
            print(i, k, "ok", flush=True)
    if "map" in opt.only:
        src = opt.delivery / "Akihabara-r8-Map.png"
        encode(src, out / "map-sm.webp", 1260, 90)
        encode(src, out / "map.webp", None, 100, lossless=True)
    if "video" in opt.only:
        encode_video(opt.delivery / "Akihabara-r8-Walk.mp4", out / "walk.mp4")
    if "verify" in opt.only:
        verify(out, opt.delivery)


if __name__ == "__main__":
    main()
