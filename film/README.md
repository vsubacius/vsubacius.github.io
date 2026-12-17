# Overwatch film kit

A short concept film set in a dark forest: a motion scanner on a tree detects someone, a drone launches and finds
them, and a person in XR glasses sees the result from the darkness. It is a visual only. Nothing here detects,
tracks or controls anything.

**Target look:** [`reference/scanner_shot.jpg`](reference/scanner_shot.jpg), rendered from this code.

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/vsubacius/vsubacius.github.io/blob/overwatch-film/film/render_colab.ipynb)

## Your task: the drone launch shot

Finish `shots/drone_launch.py`. It already has the clearing, the lights and a camera. The drone is only a grey block.

1. **Model the real drone** inside `drone()`, from [`reference/wigand.jpg`](reference/wigand.jpg). It is a 7-inch
   long-range quad:
   - flat black carbon plates with visible thickness, held apart by standoffs
   - four long thin arms in an X, about 0.30 m from motor to motor on the diagonal
   - bell-shaped motors, and three-blade props 0.178 m across in smoky translucent plastic
   - a flight controller and speed controller stack in the middle, with visible wiring
   - bright green 3D-printed parts, small camera at the nose, GPS puck, one tall thin antenna at the back
   - no prop guards and no smooth consumer-drone shell
2. **Light and frame it** so the X shape reads at once: a three-quarter view from slightly above, with a moonlit
   edge along the arms. The drone should fill about a third of the frame width.
3. **Sell the lift-off:** motion-blurred props, needles and fog pushed outward, the landing pad below.
4. **Send one 1280x720 still first.** Animate only after the still is approved.

Deliver the changed `shots/drone_launch.py` (and a `.blend`, using `--save`), not only a picture. The shot has to be
animated later.

## Rules that keep the shots matching

- Do not change `forest.py`. Every shot shares it. Put new things in the shot file.
- Stay at night: cool moonlight, fog, dark foreground. Only two things may glow: pale cyan for sensing and data,
  warm orange for the detected person in display views.
- Build everything in code. If you add an outside model or texture, use only CC0 files and list them here.
- No weapons, crosshairs or fake scrolling code. People are silhouettes without faces.

## The six shots

| | Shot | File |
| --- | --- | --- |
| 1 | Slow push in on the scanner | `shots/scanner.py` |
| 2 | The scanner detects a person far off between the trees | `shots/scanner.py` is the base |
| 3 | The drone lifts off from a clearing | `shots/drone_launch.py`, to finish |
| 4 | Straight down from the drone, thermal view, one warm figure | to do |
| 5 | High and wide: scanner, drone and observer linked by light | to do |
| 6 | The glasses light the edge of a face in the dark, then we see through them | to do |

## Files

| File | Purpose |
| --- | --- |
| `forest.py` | The shared set, plus `person()`, `scanner()`, `light()`, `shaft()` and `camera()` |
| `render.py` | Renders a still, a clip or a timing test. Picks the GPU by itself |
| `render_colab.ipynb` | Runs it all on Google Colab and saves to Google Drive |

## Run it without Colab

Needs Python 3.13.

```bash
pip install bpy==5.3.1 numpy
python render.py drone_launch --still drone.png --save drone.blend
python render.py scanner --time            # how long will the film take on this machine?
python render.py scanner --frames frames   # whole clip, continues where it stopped
```

At 1280x720 with 32 samples, a frame takes about 7 s on a Colab T4 and about 3.5 min on a two-core CPU.
