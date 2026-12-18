"""Render hero frames and projected component centres with Blender's Python package."""

import argparse
import json
import shutil
from pathlib import Path

import bpy
from PIL import Image
from shots import hero


def device(cy):
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
            prefs.refresh_devices()
        except (RuntimeError, ValueError, TypeError):
            continue
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            cy.device = "GPU"
            return kind
    cy.device = "CPU"
    return "CPU"


def valid(path, size):
    try:
        with Image.open(path) as im:
            im.verify()
            return im.size == size
    except (OSError, SyntaxError, ValueError):
        return False


def run(args):
    sc = hero.sc
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    print("Device", device(cy), flush=True)
    cy.samples = args.samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.03
    cy.max_bounces = 4
    cy.use_denoising = True
    cy.denoiser = "OPENIMAGEDENOISE"
    cy.denoising_use_gpu = cy.device == "GPU"
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.fps = 24
    sc.frame_end = hero.FRAMES
    size = (args.width, args.width * 9 // 16)
    if args.phone:
        size = size[::-1]
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.resolution_percentage = 100
    frame = hero.build(args.phone)
    args.out.mkdir(parents=True, exist_ok=True)
    labels = []
    for f in range(hero.FRAMES):
        path = args.out / f"{f:04}.png"
        needed = f in args.only if args.only else f % args.step == 0
        labels.append(frame(f))
        if args.labels_only or not needed or valid(path, size):
            continue
        # The first pose and the exploded hold are exactly static.
        hold = 0 if f <= 22 else 108 if 104 <= f <= 120 else None
        if hold is not None and valid(args.out / f"{hold:04}.png", size):
            shutil.copyfile(args.out / f"{hold:04}.png", path)
            continue
        tmp = path.with_suffix(".part.png")
        sc.render.filepath = str(tmp.resolve())
        if bpy.ops.render.render(write_still=True) != {"FINISHED"}:
            raise RuntimeError(f"Render interrupted on frame {f}")
        tmp.replace(path)
        print("Frame", f, flush=True)
    (args.out / "labels.json").write_text(
        json.dumps({"start": 0, "frames": labels}, separators=(",", ":"))
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--step", type=int, default=1)
    parser.add_argument("--only", type=int, nargs="+")
    parser.add_argument("--labels-only", action="store_true")
    parser.add_argument("--phone", action="store_true")
    run(parser.parse_args())
