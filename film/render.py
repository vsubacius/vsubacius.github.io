"""Render one shot, a resumable PNG sequence or a three-frame timing test.

    python render.py scanner --still out.png --frame 145
    python render.py drone_spot --frames frames/drone_spot
    python render.py soldier_pov --frames frames/soldier_pov --feed frames/drone_spot
    python render.py soldier --time
"""
import argparse
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

import bpy
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from display import composite
from timeline import FPS, SHOTS

p = argparse.ArgumentParser()
p.add_argument('shot', choices=SHOTS)
p.add_argument('--still')
p.add_argument('--frames')
p.add_argument('--time', action='store_true')
p.add_argument('--frame', type=int, help='still frame, defaults to the last one')
p.add_argument('--step', type=int, default=1, help='use 6 for the animatic')
p.add_argument('--size', default='1280x720')
p.add_argument('--samples', type=int, default=32)
p.add_argument('--save', help='also save the scene as a .blend')
p.add_argument('--feed', type=Path, help='drone_spot frame directory for the glasses')
p.add_argument('--layers', type=Path, help='override folder for reusable plates and mattes')
a = p.parse_args()
if a.step < 1 or a.samples < 1:
    p.error('step and samples must be positive')
shot = importlib.import_module('shots.' + a.shot)
if a.frame is not None and not 1 <= a.frame <= shot.FRAMES:
    p.error(f'frame must be between 1 and {shot.FRAMES}')
assert shot.FRAMES == SHOTS[a.shot]
shot.build()

sc = bpy.context.scene
cy = sc.cycles
sc.render.engine = 'CYCLES'
cy.device = 'CPU'
used = 'CPU only'
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'METAL', 'HIP', 'ONEAPI'):
    try:
        prefs.compute_device_type = kind
        prefs.refresh_devices()
    except (RuntimeError, ValueError, TypeError):
        continue
    gpus = [d for d in prefs.devices if d.type == kind]
    if gpus:
        for d in prefs.devices:
            d.use = d.type == kind
        cy.device = 'GPU'
        used = kind + ': ' + ', '.join(d.name for d in gpus)
        break
print('Rendering on', used, flush=True)

w, h = map(int, a.size.split('x'))
for scene in bpy.data.scenes:
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.fps = FPS
    r.use_persistent_data = True
    r.image_settings.file_format = 'PNG'
    scene.frame_start, scene.frame_end = 1, shot.FRAMES
    scene.cycles.device = cy.device
cy.samples = a.samples
cy.use_adaptive_sampling = True
cy.adaptive_threshold = .03
cy.use_denoising = True
cy.denoiser = 'OPENIMAGEDENOISE'
cy.denoising_use_gpu = cy.device == 'GPU'
cy.max_bounces = 5
cy.diffuse_bounces = cy.glossy_bounces = 2
cy.volume_bounces = 0
cy.sample_clamp_indirect = 3
if a.step > 1 and w <= 384:
    # Retain eight camera samples but shorten indirect paths in the timing pass.
    cy.max_bounces = 2
    cy.diffuse_bounces = cy.glossy_bounces = 1
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = shot.EXPOSURE


def render_scene(scene, n, file):
    scene.frame_set(n)
    scene.render.filepath = str(file.resolve())
    bpy.ops.render.render(scene=scene.name, write_still=True)


def draw(n, path, cache=None):
    t = time.time()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.part.png')
    if not hasattr(shot, 'layers'):
        render_scene(sc, n, tmp)
    else:
        with tempfile.TemporaryDirectory() as scratch:
            dest = a.layers or cache or Path(scratch)
            dest.mkdir(parents=True, exist_ok=True)
            prefix = dest / path.stem
            beauty = prefix.with_suffix('.rgb.png')
            render_scene(sc, n, beauty)
            sc.frame_set(n)
            info = shot.layers(n)
            if info.get('mask'):
                raw = Path(scratch) / 'isolate.png'
                render_scene(bpy.data.scenes['Walker alpha'], n, raw)
                with Image.open(raw) as rgba:
                    rgba.getchannel('A').save(prefix.with_suffix('.mask.png'))
            prefix.with_suffix('.json').write_text(json.dumps(info))
            composite(prefix, tmp, a.feed)
    os.replace(tmp, path)
    return time.time()-t


if a.save:
    sc.frame_set(a.frame or 1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))
if a.still:
    print(f'{a.still}: {draw(a.frame or shot.FRAMES, Path(a.still)):.1f} s')
if a.time:
    with tempfile.TemporaryDirectory() as folder:
        ts = [draw(n, Path(folder)/'test.png') for n in (1, 2, 3)]
    s = sum(ts[1:])/2
    print(f'First frame {ts[0]:.1f} s, then {s:.1f} s each. '
          f'This clip ({shot.FRAMES} frames) about {s*shot.FRAMES/60:.1f} min.')
if a.frames:
    folder = Path(a.frames)
    for n in range(1, shot.FRAMES+1, a.step):
        f = folder / f'{n:04d}.png'
        if not f.exists():
            print(f'frame {n}/{shot.FRAMES}: {draw(n, f, folder/"_layers"):.1f} s', flush=True)
