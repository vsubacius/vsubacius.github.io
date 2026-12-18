"""Encode a pair of seekable, silent hero movies and their static alternatives."""

import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image


def encode(frames, dest, phone, step):
    size = (720, 1280) if phone else (1280, 720)
    paths = [frames / f"{i:04}.png" for i in range(0, 390, step)]
    # Image pipe preserves frame order even on Drive. Bound retries by changing CRF.
    tmp = dest.with_suffix(".part.mp4")
    for crf in (20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40):
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-framerate",
            f"24/{step}",
            "-f",
            "image2pipe",
            "-c:v",
            "png",
            "-i",
            "-",
            "-vf",
            f"scale={size[0]}:{size[1]}:flags=lanczos,setsar=1",
            "-frames:v",
            str(len(paths)),
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-pix_fmt",
            "yuv420p",
            "-g",
            "1",
            "-crf",
            str(crf),
            "-movflags",
            "+faststart",
            str(tmp),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as writer:
            for path in paths:
                writer.stdin.write(path.read_bytes())
            writer.stdin.close()
            if writer.wait():
                raise RuntimeError("ffmpeg failed")
        if tmp.stat().st_size < 12_000_000:
            break
    else:
        raise ValueError("Video exceeds the hero budget")
    flags = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v",
            "-show_entries",
            "packet=flags",
            "-of",
            "csv=p=0",
            str(tmp),
        ],
        text=True,
    ).splitlines()
    if len(flags) != len(paths) or not all("K" in s for s in flags):
        raise ValueError("Missing frame or non-keyframe")
    tmp.replace(dest)
    print(dest, dest.stat().st_size, "bytes, CRF", crf)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--step", type=int, default=1, choices=[1, 2, 3, 6])
    args = p.parse_args()
    args.dest.mkdir(parents=True, exist_ok=True)
    labels = {"step": args.step, "count": 390, "fps": 24}
    for view in ("wide", "phone"):
        frames = args.source / view
        encode(frames, args.dest / (view + ".mp4"), view == "phone", args.step)
        labels[view] = json.loads((frames / "labels.json").read_text())
        with Image.open(frames / "0000.png") as im:
            im.save(args.dest / (view + ".webp"), quality=94)
    for f, name in [(108, "exploded"), (336, "swarm")]:
        with Image.open(args.source / "wide" / f"{f:04}.png") as im:
            im.save(args.dest / (name + ".webp"), quality=94)
    (args.dest / "labels.json").write_text(json.dumps(labels, separators=(",", ":")))


if __name__ == "__main__":
    main()
