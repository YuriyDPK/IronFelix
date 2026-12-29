"""Reproducible, offline startup film build. All outputs live under Saved."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess as sp
import sys
import time

src = Path(__file__).resolve().parent
os.chdir(src.parents[2])
out = Path("Saved/StartupIntro")
out.mkdir(parents=True, exist_ok=True)
os.environ["XDG_CACHE_HOME"] = str(out.resolve())
raw = Path("RawAssets/Characters/Dzerzhinsky")
graphics = src.parent / "Assets/Graphics"
logo = src.parent / "Assets/Typography/IronFelix.svg"
ff = ["ffmpeg", "-loglevel", "error", "-y", "-nostdin"]


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def build(path, files, options, job):
    log = out / (path.name + ".json")
    params = {
        "inputs": {os.path.relpath(f): digest(f) for f in files},
        "options": options,
    }
    if log.exists() and path.exists():
        prev = json.loads(log.read_text())
        if prev["key"] == params and prev["hash"] == digest(path):
            print("cached", path, flush=True)
            return
    print("building", path, flush=True)
    t = time.monotonic()
    job()
    info = {
        "key": params,
        "hash": digest(path),
        "seconds": round(time.monotonic() - t, 2),
    }
    log.write_text(json.dumps(info, indent=2))
    print(path, info["seconds"], "s", flush=True)


def call(*args):
    sp.run(args, check=True)


def footage(width):
    model = next(raw.glob("*_animate.fbx"))
    bust = out / "bust.bin"
    build(
        bust,
        [src / "bust.py", model],
        [],
        lambda: call(
            "blender",
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            src / "bust.py",
        ),
    )
    mark = out / "logo.png"
    build(
        mark,
        [logo],
        ["3750"],
        lambda: call("rsvg-convert", "-w", "3750", logo, "-o", mark),
    )
    exe = out / "film"
    flags = ["-O3", "-std=c++17", "-Wall", "-Wextra", "-Wpedantic"] + shlex.split(
        sp.check_output(["pkg-config", "--cflags", "--libs", "cairo"], text=True)
    )
    build(
        exe,
        [src / "film.cpp", *sorted(src.glob("*.hpp"))],
        flags,
        lambda: call("clang++", src / "film.cpp", *flags, "-o", exe),
    )
    movie = out / f"picture-{width}.mp4"
    deps = [
        exe,
        bust,
        mark,
        next(raw.glob("*_animate.fbm/texture_0.png")),
        *sorted(graphics.glob("*.png")),
    ]
    encode = [
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgra",
        "-s",
        f"{width}x{width*9//16}",
        "-r",
        "30",
        "-i",
        "pipe:0",
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "fast",
        "-crf",
        "17" if width == 1920 else "15",
        "-profile:v",
        "high",
        "-g",
        "60",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-an",
    ]
    if width == 1920:
        encode.extend(["-level:v", "4.1", "-maxrate", "32M", "-bufsize", "48M"])

    def film():
        tmp = movie.with_suffix(".partial.mp4")
        with sp.Popen([exe, str(width), "0", "750"], stdout=sp.PIPE) as stream:
            try:
                sp.run([*ff, *encode, tmp], stdin=stream.stdout, check=True)
            finally:
                stream.stdout.close()
            if stream.wait():
                raise RuntimeError("Picture renderer failed")
        tmp.replace(movie)

    build(movie, deps, encode, film)
    return movie


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--game", action="store_true", help="Render 1080p for Startup Movies"
    )
    parser.add_argument(
        "--audio", type=Path, help="Use a complete replacement soundtrack"
    )
    parser.add_argument("--picture-only", action="store_true")
    args = parser.parse_args()
    width = 1920 if args.game else 1280
    movie = footage(width)
    if args.picture_only:
        return
    track = args.audio or out / "score.wav"
    if not args.audio:
        build(
            track,
            [src / "score.py"],
            [],
            lambda: call(sys.executable, src / "score.py", track),
        )
    target = out / ("IronFelix_Intro.mp4" if args.game else "IronFelix_Preview.mp4")
    if args.audio:
        target = target.with_stem(target.stem + "_Alt")
    mux = [
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-af",
        "apad,atrim=duration=25",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-c:a",
        "aac",
        "-b:a",
        "320k",
        "-movflags",
        "+faststart",
    ]

    def publish_local():
        tmp = target.with_suffix(".partial.mp4")
        call(*ff, "-i", movie, "-i", track, *mux, tmp)
        tmp.replace(target)

    build(target, [movie, track], mux, publish_local)


if __name__ == "__main__":
    main()
