"""Join five Blender frame sequences or five silent MP4 clips at 24 fps.

    python edit.py --root frames
    python edit.py --root previews --animatic

Only the first two joins dissolve. Ten overlapping frames at each join
give 856 frames including the two-second card.
"""
import argparse
from collections import deque
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops, ImageDraw
from display import compose_frame, font
from timeline import CARD, DISSOLVE, FPS, SHOTS

HERE = Path(__file__).resolve().parent


def source(root, name, step):
    directory = root/name
    if directory.is_dir():
        files = [directory/f'{f:04d}.png' for f in range(1, SHOTS[name]+1, step)]
        missing = [p for p in files if not p.is_file()]
        if missing:
            raise FileNotFoundError(f'{len(missing)} missing frames, first is {missing[0]}')
        with Image.open(files[0]) as first:
            return files, first.size
    movie = root/(name+'.mp4')
    if not movie.is_file():
        raise FileNotFoundError(f'Expected {directory}/0001.png or {movie}')
    cmd = ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
           'stream=width,height', '-of', 'json', str(movie)]
    stream = json.loads(subprocess.check_output(cmd))['streams'][0]
    return movie, (stream['width'], stream['height'])


def frames(src, size, step, length):
    if isinstance(src, list):
        for i, p in enumerate(src):
            prefix = p.parent / '_layers' / p.stem
            if step > 1 and prefix.with_suffix('.json').is_file():
                frame = compose_frame(prefix, p.parent.parent/'drone_spot', size)
            else:
                with Image.open(p) as im:
                    frame = im.convert('RGB')
            if frame.size != size:
                frame = frame.resize(size, Image.Resampling.LANCZOS)
            for _ in range(min(step, length-i*step)):
                yield frame
        return

    # Movie inputs already run in real time. Normalize frame rate and cut to length.
    cmd = ['ffmpeg', '-loglevel', 'error', '-i', str(src), '-an', '-vf',
           f'fps={FPS},scale={size[0]}:{size[1]}:flags=lanczos', '-frames:v', str(length),
           '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1']
    count = size[0]*size[1]*3
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        for _ in range(length):
            pixels = proc.stdout.read(count)
            if len(pixels) != count:
                raise ValueError(f'{src} is shorter than {length} frames')
            yield Image.frombytes('RGB', size, pixels)
        if proc.wait():
            raise RuntimeError(f'Failed to decode {src}')


def end_card(size):
    w, h = size
    s = w/1280
    title = Image.new('RGB', size)
    draw = ImageDraw.Draw(title)
    face = font(round(55*s))
    text = 'OVERWATCH'
    spacing = 12*s
    x = (w-sum(face.getlength(c) for c in text)-spacing*(len(text)-1))*.5
    for letter in text:
        draw.text((x, .463*h), letter, font=face, anchor='lm', fill=(216, 234, 239))
        x += face.getlength(letter)+spacing
    credit = Image.new('RGB', size)
    ImageDraw.Draw(credit).text((w/2, .566*h), 'Concept visual · Vytas Subacius',
                               font=font(round(19*s)), anchor='mm', fill=(149, 171, 180))
    black = Image.new('RGB', size)
    for i in range(CARD):
        ft, fc = min(1, i/5), min(1, max(0, (i-6)/6))
        frame = ImageChops.add(Image.blend(black, title, ft), Image.blend(black, credit, fc))
        yield Image.blend(black, frame, min(1, (CARD-1-i)/7))


def cut(sources, size, step):
    black = Image.new('RGB', size)
    pending = deque()
    for index, (name, length) in enumerate(SHOTS.items()):
        for i, frame in enumerate(frames(sources[name][0], size, step, length)):
            if index == 0 and i < 16:
                frame = Image.blend(black, frame, i/16)
            if index in (1, 2) and i < DISSOLVE:
                frame = Image.blend(pending.popleft(), frame, (i+1)/(DISSOLVE+1))
            if index in (0, 1) and i >= length-DISSOLVE:
                pending.append(frame)
                continue
            if index == 4 and i >= length-18:
                frame = Image.blend(black, frame, (length-1-i)/18)
            yield frame
    yield from end_card(size)


def edit(root, output, animatic):
    step = 6 if animatic else 1
    sources = {name: source(root, name, step) for name in SHOTS}
    full = all(dim == (1920, 1080) for _, dim in sources.values())
    size = (1920, 1080) if full else (1280, 720)
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_suffix('.part.mp4')
    cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{size[0]}x{size[1]}', '-framerate', str(FPS), '-i', 'pipe:0', '-an',
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '19' if animatic else '16',
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(tmp)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for count, frame in enumerate(cut(sources, size, step), 1):
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('H.264 encode failed')
    assert count == sum(SHOTS.values())-2*DISSOLVE+CARD
    tmp.replace(output)
    print(f'Saved {output}, {count} frames at {FPS} fps, {count/FPS:.2f} s')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--root', type=Path, default=HERE/'frames')
    cli.add_argument('--animatic', action='store_true')
    cli.add_argument('--output', type=Path)
    args = cli.parse_args()
    dest = args.output or HERE/'out'/('animatic.mp4' if args.animatic else 'overwatch.mp4')
    edit(args.root, dest, args.animatic)
