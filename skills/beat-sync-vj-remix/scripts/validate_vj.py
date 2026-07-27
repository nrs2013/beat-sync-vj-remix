#!/usr/bin/env python3
"""Validate stream properties, decode integrity, and VJ-plan variation."""

import argparse
import json
import math
import shutil
import subprocess
from pathlib import Path


def capture(command):
    return subprocess.run(
        [str(part) for part in command],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def fraction(value):
    if not value or value == "0/0":
        return 0.0
    if "/" in value:
        numerator, denominator = value.split("/", 1)
        return float(numerator) / float(denominator)
    return float(value)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--contact-sheet", type=Path)
    return parser.parse_args()


def main():
    args = parse_args()
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise SystemExit("Required executable not found: {}".format(tool))
    if not args.video.is_file() or not args.plan.is_file():
        raise SystemExit("Video or render plan does not exist")

    plan = json.loads(args.plan.read_text())
    probe = json.loads(capture([
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-of", "json", args.video,
    ]).stdout)
    video_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "video"]
    audio_streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "audio"]
    if not video_streams:
        raise SystemExit("No video stream found")
    stream = video_streams[0]
    duration = float(stream.get("duration") or probe["format"]["duration"])
    fps = fraction(stream.get("r_frame_rate"))
    expected_duration = float(plan["duration_seconds"])
    expected_fps = float(plan["fps"])

    decode = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(args.video), "-f", "null", "-"],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    adjacent_same = []
    scenes = plan["scenes"]
    for scene_index in range(1, len(scenes)):
        previous = {item["slot"]: item["source_name"] for item in scenes[scene_index - 1]["inputs"]}
        current = {item["slot"]: item["source_name"] for item in scenes[scene_index]["inputs"]}
        for slot in set(previous).intersection(current):
            if previous[slot] == current[slot]:
                adjacent_same.append({
                    "from_scene": scene_index - 1,
                    "to_scene": scene_index,
                    "slot": slot,
                    "source_name": current[slot],
                })

    report = {
        "schema": "beat-sync-vj-remix-validation-v1",
        "video": str(args.video.resolve()),
        "plan": str(args.plan.resolve()),
        "codec": stream.get("codec_name"),
        "width": stream.get("width"),
        "height": stream.get("height"),
        "fps": fps,
        "duration_seconds": duration,
        "frame_count": stream.get("nb_frames"),
        "audio_stream_count": len(audio_streams),
        "decode_ok": decode.returncode == 0,
        "decode_errors": decode.stderr.strip(),
        "duration_within_one_frame": abs(duration - expected_duration) <= (1.0 / expected_fps + 0.001),
        "size_matches_plan": stream.get("width") == plan["width"] and stream.get("height") == plan["height"],
        "fps_matches_plan": math.isclose(fps, expected_fps, abs_tol=0.001),
        "scene_count": len(scenes),
        "unique_recipe_count": len({scene["recipe"] for scene in scenes}),
        "unique_recipes": sorted({scene["recipe"] for scene in scenes}),
        "adjacent_same_slot_source_count": len(adjacent_same),
        "adjacent_same_slot_sources": adjacent_same,
        "strobe_warning": bool(plan.get("strobe_warning")),
    }
    report["mechanical_pass"] = all([
        report["decode_ok"], report["duration_within_one_frame"],
        report["size_matches_plan"], report["fps_matches_plan"],
        report["unique_recipe_count"] >= min(4, len(scenes)),
        report["adjacent_same_slot_source_count"] == 0,
    ])

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")

    if args.contact_sheet:
        args.contact_sheet.parent.mkdir(parents=True, exist_ok=True)
        interval = max(duration / 12.0, 0.1)
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(args.video),
            "-vf", "fps=1/{:.6f},scale=640:-2:flags=lanczos,tile=4x3:nb_frames=12:padding=4:margin=4:color=black".format(interval),
            "-frames:v", "1", str(args.contact_sheet),
        ], check=True)

    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["mechanical_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
