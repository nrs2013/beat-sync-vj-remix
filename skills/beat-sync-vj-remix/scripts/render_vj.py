#!/usr/bin/env python3
"""Render a deterministic BPM-synced VJ remix from a folder of source clips."""

import argparse
import json
import math
import random
import shlex
import shutil
import subprocess
from pathlib import Path


VIDEO_EXTENSIONS = {".avi", ".m4v", ".mkv", ".mov", ".mp4", ".webm"}

RECIPE_INPUTS = {
    "cut-pulse": 1,
    "screen": 2,
    "difference": 2,
    "multiply": 2,
    "hardlight": 2,
    "quadrants": 4,
    "kaleidoscope": 1,
    "temporal-echo": 1,
    "glitch": 1,
    "nested": 1,
    "stripes": 4,
    "edge": 1,
    "luma-key": 2,
    "displace": 3,
    "exclusion": 2,
    "peak": 3,
}

STYLE_RECIPES = {
    "high-energy": list(RECIPE_INPUTS),
    "geometric": [
        "cut-pulse", "quadrants", "kaleidoscope", "stripes", "nested",
        "screen", "difference", "edge", "hardlight", "peak",
    ],
    "glitch": [
        "cut-pulse", "difference", "glitch", "temporal-echo", "displace",
        "luma-key", "exclusion", "hardlight", "peak",
    ],
    "minimal": [
        "cut-pulse", "screen", "multiply", "edge", "nested", "kaleidoscope",
    ],
}


def fail(message):
    raise SystemExit(message)


def run(command):
    print("+ " + shlex.join(str(part) for part in command), flush=True)
    subprocess.run([str(part) for part in command], check=True)


def capture(command):
    return subprocess.run(
        [str(part) for part in command],
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout


def discover_sources(input_dir):
    sources = sorted(
        path.resolve()
        for path in input_dir.iterdir()
        if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS
    )
    if not sources:
        fail("No supported video files found in: {}".format(input_dir))
    return sources


def probe_source(path):
    data = json.loads(capture([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,width,height,r_frame_rate,duration",
        "-show_entries", "format=duration", "-of", "json", path,
    ]))
    streams = data.get("streams", [])
    if not streams:
        fail("No video stream found in: {}".format(path))
    stream = streams[0]
    duration = stream.get("duration") or data.get("format", {}).get("duration")
    return {
        "name": path.name,
        "path": str(path),
        "codec": stream.get("codec_name"),
        "width": stream.get("width"),
        "height": stream.get("height"),
        "frame_rate": stream.get("r_frame_rate"),
        "duration": float(duration) if duration else None,
    }


def nearest_even(value):
    value = int(value)
    return value if value % 2 == 0 else value - 1


def source_stride(count):
    for candidate in (7, 5, 3, 11, 13, 1):
        if math.gcd(candidate, count) == 1:
            return candidate
    return 1


def build_plan(args, sources, probes):
    beat = 60.0 / args.bpm
    bar = beat * args.beats_per_bar
    scene_count = int(math.ceil(args.duration / bar))
    recipes = STYLE_RECIPES[args.style]
    stride = source_stride(len(sources))
    rng = random.Random(args.seed)
    recipe_offset = rng.randrange(len(recipes)) if len(recipes) > 1 else 0
    scenes = []

    speed_ranges = {
        "low": (0.85, 1.6),
        "medium": (1.2, 2.8),
        "high": (1.7, 4.8),
    }
    min_speed, max_speed = speed_ranges[args.energy]

    for scene_index in range(scene_count):
        start = scene_index * bar
        scene_duration = min(bar, args.duration - start)
        recipe = recipes[(scene_index + recipe_offset) % len(recipes)]
        if scene_index == 0:
            recipe = "cut-pulse"
        elif scene_index == scene_count - 2 and "peak" in recipes:
            recipe = "peak"

        input_count = RECIPE_INPUTS[recipe]
        inputs = []
        for slot in range(input_count):
            source_index = (scene_index * stride + slot * 3 + args.seed) % len(sources)
            phase = (scene_index * 0.173 + slot * 0.311 + (args.seed % 17) * 0.019) % 1.6
            position = ((scene_index * 5 + slot * 7 + args.seed) % 101) / 100.0
            speed = min_speed + (max_speed - min_speed) * position
            inputs.append({
                "slot": slot,
                "source_index": source_index,
                "source_name": sources[source_index].name,
                "source_path": str(sources[source_index]),
                "offset_seconds": round(phase, 6),
                "speed": round(speed, 4),
                "transform": ("none", "hflip", "vflip")[(scene_index + slot) % 3],
            })

        scenes.append({
            "index": scene_index,
            "start_seconds": round(start, 6),
            "duration_seconds": round(scene_duration, 6),
            "recipe": recipe,
            "inputs": inputs,
        })

    return {
        "schema": "beat-sync-vj-remix-plan-v1",
        "input_dir": str(args.input_dir.resolve()),
        "output": str(args.output.resolve()),
        "work_dir": str(args.work_dir.resolve()),
        "bpm": args.bpm,
        "beats_per_bar": args.beats_per_bar,
        "beat_duration_seconds": round(beat, 9),
        "bar_duration_seconds": round(bar, 9),
        "duration_seconds": args.duration,
        "width": args.width,
        "height": args.height,
        "fps": args.fps,
        "style": args.style,
        "palette": args.palette,
        "energy": args.energy,
        "strobe": args.strobe,
        "seed": args.seed,
        "source_stride": stride,
        "sources": probes,
        "unique_recipes": sorted({scene["recipe"] for scene in scenes}),
        "scenes": scenes,
        "strobe_warning": args.strobe in {"medium", "high"},
    }


def normalized_input(index, label, spec, width, height, fps):
    transform = ""
    if spec["transform"] != "none":
        transform = spec["transform"] + ","
    return (
        "[{index}:v]trim=start={offset},setpts=(PTS-STARTPTS)/{speed},"
        "{transform}scale={width}:{height}:force_original_aspect_ratio=increase:"
        "flags=lanczos,crop={width}:{height},fps={fps},format=yuv420p[{label}]"
    ).format(
        index=index,
        offset=spec["offset_seconds"],
        speed=spec["speed"],
        transform=transform,
        width=width,
        height=height,
        fps=fps,
        label=label,
    )


def recipe_graph(recipe, width, height, beat):
    half_w = nearest_even(width // 2)
    half_h = nearest_even(height // 2)
    quarter_w = max(2, width // 4)
    mid_w = nearest_even(width * 0.72)
    mid_h = nearest_even(height * 0.72)
    small_w = nearest_even(width * 0.42)
    small_h = nearest_even(height * 0.42)
    beat_text = "{:.6f}".format(beat)

    if recipe == "cut-pulse":
        return "[s0]eq=contrast=1.35:brightness='0.08*lt(mod(t,{b}),0.060)'[mix]".format(b=beat_text)
    if recipe == "screen":
        return "[s0][s1]blend=all_mode=screen:all_opacity=0.62[mix]"
    if recipe == "difference":
        return "[s0][s1]blend=all_mode=difference:all_opacity=0.82[mix]"
    if recipe == "multiply":
        return "[s0][s1]blend=all_mode=multiply:all_opacity=0.56,eq=contrast=1.42:brightness=0.08[mix]"
    if recipe == "hardlight":
        return "[s0][s1]blend=all_mode=hardlight:all_opacity=0.68[mix]"
    if recipe == "quadrants":
        return (
            "[s0]scale={hw}:{hh}[q0];[s1]scale={hw}:{hh},hflip[q1];"
            "[s2]scale={hw}:{hh},vflip[q2];[s3]scale={hw}:{hh},hflip,vflip[q3];"
            "[q0][q1][q2][q3]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0[mix]"
        ).format(hw=half_w, hh=half_h)
    if recipe == "kaleidoscope":
        return (
            "[s0]crop={hw}:{hh}:(iw-ow)/2:(ih-oh)/2,split=4[k0][k1][k2][k3];"
            "[k0]null[q0];[k1]hflip[q1];[k2]vflip[q2];[k3]hflip,vflip[q3];"
            "[q0][q1][q2][q3]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0[mix]"
        ).format(hw=half_w, hh=half_h)
    if recipe == "temporal-echo":
        return "[s0]tmix=frames=8:weights='1 1 1 1 1 1 1 1',eq=contrast=1.55[mix]"
    if recipe == "glitch":
        return (
            "[s0]pixelize=w=28:h=9:mode=max:enable='lt(mod(t,{b}),{p})',"
            "rgbashift=rh=18:bh=-18:enable='between(mod(t,{b}),{p},{q})',"
            "noise=alls=10:allf=t+u:enable='lt(mod(t,{b}),{n})'[mix]"
        ).format(b=beat_text, p=round(beat * 0.22, 6), q=round(beat * 0.42, 6), n=round(beat * 0.08, 6))
    if recipe == "nested":
        return (
            "[s0]split=3[bg][m][sm];[m]scale={mw}:{mh},hflip[mid];"
            "[sm]scale={sw}:{sh},vflip[small];"
            "[bg][mid]overlay='(W-w)/2+{dx}*sin(2*PI*t/{period})':(H-h)/2[e];"
            "[e][small]overlay=(W-w)/2:'(H-h)/2+{dy}*cos(2*PI*t/{beat})'[mix]"
        ).format(
            mw=mid_w, mh=mid_h, sw=small_w, sh=small_h,
            dx=max(8, width // 28), dy=max(6, height // 28),
            period=round(beat * 2, 6), beat=beat_text,
        )
    if recipe == "stripes":
        return (
            "[s0]crop={qw}:{h}:0:0[a];[s1]crop={qw}:{h}:{x1}:0[b];"
            "[s2]crop={qw}:{h}:{x2}:0[c];[s3]crop={qw}:{h}:{x3}:0[d];"
            "[a][b][c][d]hstack=inputs=4,pad={w}:{h}:(ow-iw)/2:0[mix]"
        ).format(qw=quarter_w, h=height, x1=quarter_w, x2=quarter_w * 2, x3=quarter_w * 3, w=width)
    if recipe == "edge":
        return "[s0]split[clean][edgein];[edgein]sobel=scale=1.6:delta=0[edge];[clean][edge]blend=all_mode=screen:all_opacity=0.68[mix]"
    if recipe == "luma-key":
        return "[s0][s1]blend=all_expr='if(gt(A,110),A,B)'[mix]"
    if recipe == "displace":
        return (
            "[s1]format=gray,lut=y='128+(val-128)*0.22'[xm];"
            "[s2]format=gray,lut=y='128+(val-128)*0.22'[ym];"
            "[s0][xm][ym]displace=edge=mirror[mix]"
        )
    if recipe == "exclusion":
        return "[s0][s1]blend=all_mode=exclusion:all_opacity=0.82,eq=contrast=1.35[mix]"
    if recipe == "peak":
        return (
            "[s0][s1]blend=all_mode=screen:all_opacity=0.68[p1];"
            "[s2]sobel=scale=1.4:delta=0[edge];"
            "[p1][edge]blend=all_mode=hardlight:all_opacity=0.58[mix]"
        )
    fail("Unknown recipe: {}".format(recipe))


def finish_graph(width, height, beat, palette, strobe):
    chains = []
    if strobe == "low":
        chains.append("eq=contrast=1.12")
    elif strobe == "medium":
        period = beat / 2.0
        flash = min(0.035, beat * 0.08)
        chains.append("negate=enable='lt(mod(t,{:.6f}),{:.6f})'".format(period, flash))
        chains.append("eq=contrast=1.18")
    else:
        period = beat / 4.0
        flash = min(0.028, beat * 0.07)
        chains.append("negate=enable='lt(mod(t,{:.6f}),{:.6f})'".format(period, flash))
        chains.append("eq=contrast=1.26")

    if palette == "mono":
        chains.extend(["format=gray", "eq=contrast=1.22", "format=yuv420p"])
    elif palette == "red-white":
        red_period = beat * 2.0
        red_length = beat * 0.55
        chains.extend([
            "format=gray",
            "lut=y='if(gt(val,42),255,0)'",
            "format=rgb24",
            "lutrgb=r=val:g=0:b=0:enable='lt(mod(t,{:.6f}),{:.6f})'".format(red_period, red_length),
            "format=yuv420p",
        ])
    else:
        chains.append("format=yuv420p")

    chains.extend([
        "scale={}:{}:flags=lanczos".format(width, height),
        "setsar=1",
        "format=yuv420p",
    ])
    return "[mix]{}[v]".format(",".join(chains))


def render_scene(scene, plan, segment_path, preview):
    command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    for spec in scene["inputs"]:
        command.extend(["-stream_loop", "-1", "-i", spec["source_path"]])

    parts = []
    for index, spec in enumerate(scene["inputs"]):
        parts.append(normalized_input(
            index, "s{}".format(index), spec,
            plan["width"], plan["height"], plan["fps"],
        ))
    parts.append(recipe_graph(
        scene["recipe"], plan["width"], plan["height"],
        plan["beat_duration_seconds"],
    ))
    parts.append(finish_graph(
        plan["width"], plan["height"], plan["beat_duration_seconds"],
        plan["palette"], plan["strobe"],
    ))

    command.extend([
        "-t", str(scene["duration_seconds"]),
        "-filter_complex", ";".join(parts),
        "-map", "[v]", "-an", "-c:v", "libx264",
        "-preset", "veryfast" if preview else "fast",
        "-crf", "23" if preview else "17",
        "-pix_fmt", "yuv420p", "-map_metadata", "-1",
        "-movflags", "+faststart", segment_path,
    ])
    run(command)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--work-dir", required=True, type=Path)
    parser.add_argument("--bpm", required=True, type=float)
    parser.add_argument("--duration", required=True, type=float)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=int, default=25)
    parser.add_argument("--beats-per-bar", type=int, default=4)
    parser.add_argument("--style", choices=sorted(STYLE_RECIPES), default="high-energy")
    parser.add_argument("--palette", choices=("full", "mono", "red-white"), default="full")
    parser.add_argument("--energy", choices=("low", "medium", "high"), default="high")
    parser.add_argument("--strobe", choices=("low", "medium", "high"), default="medium")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--resume", action="store_true")
    return parser.parse_args()


def main():
    args = parse_args()
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            fail("Required executable not found: {}".format(tool))
    if not args.input_dir.is_dir():
        fail("Input directory does not exist: {}".format(args.input_dir))
    if args.bpm <= 0 or args.duration <= 0 or args.fps <= 0:
        fail("BPM, duration, and FPS must be positive")
    args.width = nearest_even(args.width)
    args.height = nearest_even(args.height)
    if args.width < 64 or args.height < 64:
        fail("Frame size must be at least 64x64")

    args.output = args.output.resolve()
    args.work_dir = args.work_dir.resolve()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.work_dir.mkdir(parents=True, exist_ok=True)
    segment_dir = args.work_dir / "segments"
    segment_dir.mkdir(parents=True, exist_ok=True)

    sources = discover_sources(args.input_dir)
    probes = [probe_source(path) for path in sources]
    plan = build_plan(args, sources, probes)
    plan_path = args.work_dir / "render_plan.json"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
    print("Plan: {}".format(plan_path))
    print("Sources: {} | Scenes: {} | Recipes: {}".format(
        len(sources), len(plan["scenes"]), ", ".join(plan["unique_recipes"])
    ))
    if args.dry_run:
        return

    segment_paths = []
    for scene in plan["scenes"]:
        segment_path = segment_dir / "{:03d}.mp4".format(scene["index"])
        segment_paths.append(segment_path)
        if args.resume and segment_path.exists() and segment_path.stat().st_size > 0:
            print("Resume: keeping {}".format(segment_path))
            continue
        print("Scene {}/{}: {}".format(
            scene["index"] + 1, len(plan["scenes"]), scene["recipe"]
        ))
        render_scene(scene, plan, segment_path, args.preview)

    concat_path = args.work_dir / "concat.txt"
    concat_path.write_text("".join(
        "file '{}'".format(path) + chr(10) for path in segment_paths
    ))
    assembled = args.work_dir / "assembled.mp4"
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", concat_path,
        "-c", "copy", assembled,
    ])
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", assembled, "-map", "0:v:0",
        "-vf", "tpad=stop_mode=clone:stop_duration=1,trim=duration={duration},setpts=PTS-STARTPTS".format(duration=args.duration),
        "-t", str(args.duration), "-r", str(args.fps), "-an",
        "-c:v", "libx264", "-preset", "veryfast" if args.preview else "fast",
        "-crf", "22" if args.preview else "17", "-pix_fmt", "yuv420p",
        "-map_metadata", "-1", "-movflags", "+faststart", args.output,
    ])
    print("Output: {}".format(args.output))


if __name__ == "__main__":
    main()
