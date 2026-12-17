"""Render one shot.

  python render.py scanner --still out.png                 one frame
  python render.py scanner --frames out_dir                the whole clip, skipping frames that already exist
  python render.py scanner --time                          time three frames and estimate the clip
"""
import argparse, importlib, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy

p = argparse.ArgumentParser()
p.add_argument('shot'); p.add_argument('--still'); p.add_argument('--frames'); p.add_argument('--time', action='store_true')
p.add_argument('--frame', type=int, help='frame for --still (default: the last one)')
p.add_argument('--size', default='1280x720'); p.add_argument('--samples', type=int, default=32); p.add_argument('--save', help='also save the scene as a .blend file')
a = p.parse_args()
shot = importlib.import_module('shots.' + a.shot); shot.build()

sc = bpy.context.scene; cy = sc.cycles; sc.render.engine = 'CYCLES'; cy.device = 'CPU'; used = 'CPU only'
prefs = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'METAL', 'HIP', 'ONEAPI'):
    try: prefs.compute_device_type = kind; prefs.refresh_devices()
    except Exception: continue
    gpus = [d for d in prefs.devices if d.type == kind]
    if gpus:
        for d in prefs.devices: d.use = d.type == kind
        cy.device = 'GPU'; used = kind + ': ' + ', '.join(d.name for d in gpus); break
print('Rendering on', used, flush=True)

w, h = map(int, a.size.split('x')); r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; r.fps = 24
r.use_persistent_data = True; r.image_settings.file_format = 'PNG'; sc.frame_start, sc.frame_end = 1, shot.FRAMES
cy.samples = a.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.denoising_use_gpu = cy.device == 'GPU'   # denoising on Colab's CPU was 70% of each frame
cy.max_bounces = 5; cy.diffuse_bounces = cy.glossy_bounces = 2; cy.volume_bounces = 0; cy.sample_clamp_indirect = 3
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = shot.EXPOSURE

def draw(n, path):
    t = time.time(); tmp = path[:-4] + '.part.png'; sc.frame_set(n); r.filepath = os.path.abspath(tmp); bpy.ops.render.render(write_still=True)
    os.replace(tmp, path); return time.time() - t

if a.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))
if a.still: print(f'{a.still}: {draw(a.frame or shot.FRAMES, a.still):.0f} s')
if a.time:
    ts = [draw(n, '/tmp/time_test.png') for n in (1, 2, 3)]; s = sum(ts[1:]) / 2
    print(f'First frame {ts[0]:.0f} s, then {s:.0f} s each. This clip ({shot.FRAMES} frames): about {s * shot.FRAMES / 3600:.1f} h. All 45 s (1080 frames): about {s * 1080 / 3600:.1f} h.')
if a.frames:
    os.makedirs(a.frames, exist_ok=True)
    for n in range(1, shot.FRAMES + 1):
        f = os.path.join(a.frames, f'{n:04d}.png')
        if not os.path.exists(f): print(f'frame {n}/{shot.FRAMES}: {draw(n, f):.0f} s', flush=True)
