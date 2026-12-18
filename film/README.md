# OVERWATCH

A silent concept film by Vytas Subacius. A tree-mounted sensor notices a walker in a moonlit forest. Project Wigand lifts off, spots the walker from the air and relays the sighting to a soldier’s XR glasses.

[Watch the animatic](out/animatic.mp4) · [Open the render notebook in Colab](https://colab.research.google.com/github/vsubacius/vsubacius.github.io/blob/overwatch-film/film/render_colab.ipynb)

This is a scripted Blender visualization. All positions and effects are authored within the film. The kit contains no detection, tracking or flight-control software.

## The cut

| Shot | File | Frames at 24 fps | Action | Still |
| --- | --- | ---: | --- | --- |
| 1 | [Scanner](shots/scanner.py) | 192 · 8 s | A slow push-in. A faint wave reaches the walker, focus shifts, the diode turns amber and the antenna sends a pulse. | [Detection](reference/scanner.png) |
| 2 | [Launch](shots/drone_launch.py) | 156 · 6.5 s | Wigand spins up, kicks debris off the pad and climbs away. Cut before the empty tail. | [Lift-off](reference/liftoff.png) |
| 3 | [Aerial](shots/drone_spot.py) | 168 · 7 s | Hover above the gap. At frame 61 cut to the lower, downward-looking camera. A thermal view reveals the walker. | [Thermal view](reference/drone_spot.png) |
| 4 | [Observer](shots/soldier.py) | 72 · 3 s | A helmet, field pack and glasses in deep shadow. The display wakes. | [Glasses](reference/soldier.png) |
| 5 | [Glasses POV](shots/soldier_pov.py) | 240 · 10 s | Follow the right-edge arrow. The walker’s outline appears through granite, with the aerial feed in the corner. | [Reveal](reference/soldier_pov.png) |

The five shots contain 828 source frames. Two ten-frame dissolves overlap shots 1–3. Hard cuts introduce the soldier and their view. Fades at the beginning and end sit inside the shots. The 48-frame end card brings the total to **856 frames, or 35.67 seconds**.

The animatic uses 138 Blender renders at 384×216 and eight samples. Each picture holds for six frames. The editor scales the preview to 1280×720, draws the display at that size from the cached passes and renders the fades and card at 24 fps.

## Render the film on Colab

Select an L4 runtime. Run cells 1 and 2 in [render_colab.ipynb](render_colab.ipynb), then cell 5. The still and timing checks are optional. Confirm that the renderer reports CUDA or OPTIX. The default is 1280×720 at 48 samples.

The notebook clones only the `overwatch-film` branch. It saves each completed frame and its reusable passes under `MyDrive/overwatch/film_v1_1280x720_48spp/<shot>/`. After a disconnect, rerun setup and cell 5 with the same settings. Existing numbered PNGs are skipped. Choose a new version folder if the underlying Blender scene changes. The editor writes `film/out/overwatch.mp4`, then the notebook copies it to `MyDrive/overwatch/overwatch.mp4`.

## Local workflow

Use Python 3.13, FFmpeg with libx264, ffprobe and the DejaVu Sans system font. Run from `film/`.

```bash
python -m pip install bpy==5.3.1 numpy pillow
python render.py scanner --still detection.png --frame 149 --samples 48
python render.py drone_spot --still aerial.png --frame 121
python render.py soldier --time
```

To build the full movie from scratch, render in story order so the last shot can use frames from the aerial shot.

```bash
set -e
for shot in scanner drone_launch drone_spot soldier soldier_pov; do
    python render.py "$shot" --size 1280x720 --samples 48 \
        --frames "frames/$shot" --feed frames/drone_spot
done
python edit.py --root frames
```

The editor also accepts five 24 fps MP4s named after the shots, such as `clips/scanner.mp4`. Use `python edit.py --root clips`. It keeps 1920×1080 if all five clips are that size, otherwise it outputs 1280×720. Both use silent H.264, yuv420p and fast start.

To rebuild the rough cut separately, use a different frame root.

```bash
set -e
for shot in scanner drone_launch drone_spot soldier soldier_pov; do
    python render.py "$shot" --size 384x216 --samples 8 --step 6 \
        --frames "frames/preview/$shot" --feed frames/preview/drone_spot
done
python edit.py --root frames/preview --animatic
```

## Changing the display

[shots/staging.py](shots/staging.py) provides the jointed walk cycle, ground contact, isolated walker view layer and camera projection. [display.py](display.py) uses Pillow to composite clean plates, projected coordinates and alpha masks. The range is the distance from each camera to the walker’s torso in Blender metres. The POV mask is rendered independently of the rock. The last layer adds the glasses graphics and inset. A standalone POV still uses the saved thermal reference when no feed directory is supplied.

The numbered PNGs are finished frames. The corresponding `_layers` folder holds clean plates, projection data and any required mattes. A still keeps these passes only when requested with `--layers PATH`. After changing a label, color or outline, run the relevant commands below to update the sequence without Blender. Recompose the POV after changing the aerial feed.

```bash
python display.py frames/drone_spot
python display.py frames/soldier_pov --feed frames/drone_spot
python edit.py --root frames
```

## Shared look and assets

- Keep [forest.py](forest.py) unchanged. Trees, terrain, fog, sun and the scanner are shared. New staging belongs in the shots or in separate helpers.
- Preserve cool moonlight and dark foregrounds. Cyan represents sensing and display data. Amber represents the walker and the detection state.
- People remain faceless. The walker only walks. No weapons, crosshairs, reticles or scrolling code.
- [Scanner reference](reference/scanner_shot.jpg) · [Wigand photo](reference/wigand.jpg) · [Original launch reference](reference/drone_launch.png). The aerial shot calls the same `drone()` as the launch.
- All geometry and materials are procedural. No external models, textures or audio were added. Use only CC0 assets for future additions and list them here.
- Keep frame sequences, Blender saves and large exports out of commits. Only small reference stills and the animatic belong in the review set.

## Portfolio hero

[Open the hero notebook](https://colab.research.google.com/github/vsubacius/vsubacius.github.io/blob/hero-scroll/film/render_colab.ipynb) · [Watch the timing cut](out/hero-rough.mp4)

On an L4, run **1, 2 and 6**. The two Cycles passes use 48 samples, adaptive sampling at 0.03 and OpenImageDenoise. The camera has a separate portrait framing so the prop tips and ground units survive the phone crop. Each pass has 390 frames at 24 fps (16.25 s). The measurements for the forest film suggest roughly 80–180 minutes for both passes together, plus encoding and Drive I/O. Time a few frames on the current GPU for a better estimate.

The notebook uses a folder under `MyDrive/overwatch/hero_<revision>`. A new scene revision gets a new folder. After a disconnect run the same three cells. Valid completed PNGs are reused and incomplete frames are rendered again. If editing settings locally, use a fresh output folder when you change the scene or quality.

Extract **hero-assets.zip** at the repository root, or copy just the following files from the Drive folder's `assets/hero/` into the same path on the site. Replace them together to keep projection and timing in sync.

| Files | Role |
| --- | --- |
| `wide.mp4`, `phone.mp4` | H.264, 1280×720 and 720×1280, all keyframes, under 12 MB each |
| `wide.webp`, `phone.webp` | Posters while the decoder loads |
| `exploded.webp`, `swarm.webp` | Static pair for reduced motion, missing video or disabled JavaScript |
| `labels.json` | Normalized top-left coordinates by aspect, frame and component, plus timing |

Do not copy the work folders, PNGs or ZIP into Git. The page needs only a static HTTP server with byte-range support. The checked-in review movies include every frame, rendered at 480×270 or 270×480 with two samples and denoising, then scaled for the video encodes. The desktop poster and reduced-motion stills use 48 samples at 1280×720. The notebook replaces the movies and posters with native-resolution 48-sample output. The timing cut uses every sixth frame, played at 4 fps.

### Local rendering

From `film/`, use Python 3.13 with `bpy==5.3.1`, NumPy and Pillow, plus FFmpeg with libx264 and ffprobe on PATH.

```sh
python render_hero.py frames/hero/wide
python render_hero.py frames/hero/phone --phone
python encode_hero.py frames/hero ../assets/hero
```

To check the composition first, append `--only 0 108 183 336` to a render command. For a quick test use a separate directory and append `--width 480 --samples 2 --step 6` to both render commands and `--step 6` to the encoder. Use `--labels-only` to refresh projections without rendering. The six HTML labels in `index.html` follow the order of `ANCHORS` in `shots/hero.py`. Change their text without re-rendering. The receiver has no distinct visible model.

### Shot and data

Frames are zero-based. Wigand rests through 29, separates during 30–99, holds through 119, reassembles and lifts through 189. The pullback introduces the map through 279. The camera circles from roughly 40° off vertical, then settles overhead during 365–389. Only the propellers use the original kit's shutter sweeps.

The map uses one Blender unit per kilometre, with a constant illustrative UAV height of 0.38 units and enlarged aircraft symbols. The recorded data contains no altitude. The hero interpolates the first nine intervals of `assets/sortie.json` at two intervals per second. Radio states change on recorded boundaries. Magenta marks a sender using a jammed channel. The relay parents stay fixed in the recording, while squad and shelter attachments switch. The separate live chart below the hero plays the full recording. The 60% and 51% figures are the project evaluation results.

All geometry comes from the existing Wigand kit or the procedural scene. No external models, textures or fonts were added. The page reuses the site's B612 (SIL Open Font License 1.1).
