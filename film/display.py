"""Editable Pillow overlays. This module runs without Blender."""
import argparse
import json
import math
from pathlib import Path
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops, ImageOps

from timeline import CUT, SHOTS

CYAN = (155, 231, 239)
AMBER = (255, 167, 76)
HERE = Path(__file__).resolve().parent
# Three complete 30-frame strides separate the two views of the same gait.
FEED_START = CUT + 90


def ease(x, low, high):
    t = min(1., max(0., (x-low)/(high-low)))
    return t*t*(3-2*t)


@lru_cache(maxsize=64)
def font(size, bold=False):
    weight = '-Bold' if bold else ''
    return ImageFont.truetype(f'DejaVuSans{weight}.ttf', max(1, int(size)))


def wash(img, color, mask, strength):
    if strength > 0:
        m = mask.point(lambda x: min(255, x*strength))
        img.paste(color, mask=m)


def halo(img, pos, color, radius, amount):
    alpha = Image.new('L', img.size)
    x, y = pos
    ImageDraw.Draw(alpha).ellipse((x-radius, y-radius, x+radius, y+radius), fill=255)
    wash(img, color, alpha.filter(ImageFilter.GaussianBlur(radius*.82)), amount)


def contour(img, mask, amount, width=1.4, fill=.06):
    scale = img.width/1280
    edge = max(.55, width*scale)
    outer = mask.filter(ImageFilter.MaxFilter(2*max(1, round(edge))+1))
    stroke = ImageChops.subtract(outer, mask)
    wash(img, (247, 125, 36), mask, fill*amount)
    wash(img, (255, 119, 29), stroke.filter(ImageFilter.GaussianBlur(5*scale)), 1.9*amount)
    wash(img, AMBER, stroke.filter(ImageFilter.GaussianBlur(.38*scale)), amount)


def scanner(img, info, mask):
    w, h = img.size
    s = w/1280
    def screen(p):
        return p[0]*w, p[1]*h
    f, hit = info['frame'], info['hit']
    # The wave falls off in shadow. Do not project a graphic across the black hardware.
    if info['arc']:
        fog = Image.new('L', (2560, 1440))
        ImageDraw.Draw(fog).line([(x*2560, y*1440) for x, y in info['arc']], fill=255, width=3)
        fog = fog.resize(img.size, Image.Resampling.LANCZOS)
        haze = img.convert('L').point(lambda x: min(255, max(0, (x-29)*3.7)))
        ring = ImageChops.multiply(fog, haze)
        r = info['radius']
        alpha = min(.55, .28/max(s, .35)**.55)*(1-ease(r, 9, 14))
        wash(img, CYAN, ring.filter(ImageFilter.GaussianBlur(.65*s)), alpha)
        wash(img, CYAN, ring.filter(ImageFilter.GaussianBlur(5*s)), alpha*.85)
    if mask is not None:
        strength = ease(f, hit-2, hit+4)*(1-ease(f, hit+8, hit+23))
        contour(img, mask, .76*strength, 1.2, .046)
    warm = ease(f, hit, hit+3)
    led = screen(info['led'])
    halo(img, led, AMBER if warm else CYAN, 7*s, .11+.38*warm)
    if warm:
        x, y = led
        d = max(1, 2.1*s)
        ImageDraw.Draw(img).ellipse((x-d, y-d, x+d, y+d), (255, 192, 91))
    if hit+31 <= f <= hit+47:
        p = screen(info['pulse'])
        fade = ease(f, hit+31, hit+34)*(1-ease(f, hit+43, hit+47))
        halo(img, p, CYAN, 7*s, .68*fade)
        halo(img, p, CYAN, max(1, 2*s), 2.4*fade)
    return img


def compose_frame(prefix, feed=None, size=None):
    """Draw after scaling the plates so the animatic also has full-size type."""
    info = json.loads(prefix.with_suffix('.json').read_text())
    img = Image.open(prefix.with_suffix('.rgb.png')).convert('RGB')
    mask = Image.open(prefix.with_suffix('.mask.png')).convert('L') if info.get('mask') else None
    if size and img.size != size:
        scale = size[0]/img.width
        img = img.resize(size, Image.Resampling.LANCZOS)
        if mask is not None:
            mask = mask.resize(size, Image.Resampling.BICUBIC)
            if scale > 2:
                # Smooth stair steps on the low-resolution silhouette before tracing it.
                mask = mask.filter(ImageFilter.GaussianBlur(.54*scale))
                mask = mask.point(lambda v: (v-128)*2.6+128)
    if info['shot'] == 'scanner':
        img = scanner(img, info, mask)
    elif info['shot'] == 'drone_spot' and info['frame'] >= CUT:
        img = thermal(img, info, mask)
    elif info['shot'] == 'soldier_pov':
        img = glasses(img, info, mask, feed)
    return img


def composite(prefix, output, feed=None):
    compose_frame(prefix, feed).save(output, compress_level=3)


class HUD:
    """Draw in 1280-wide units and downsample the last layer for crisp edges."""
    def __init__(self, img):
        self.img = img
        self.layer = Image.new('RGBA', (2560, 1440))
        self.draw = ImageDraw.Draw(self.layer)

    def line(self, points, color=CYAN, width=1.65, alpha=1):
        coords = [(round(x*2), round(y*2)) for x, y in points]
        self.draw.line(coords, (*color, round(alpha*255)), width=round(width*2), joint='curve')

    def label(self, pos, text, size=16, anchor='mm', alpha=1):
        s = font(size*2)
        self.draw.text((pos[0]*2, pos[1]*2), text, font=s, anchor=anchor,
                       fill=(*CYAN, round(255*alpha)), stroke_width=1,
                       stroke_fill=(10, 29, 35, round(140*alpha)))

    def finish(self):
        hud = self.layer.resize(self.img.size, Image.Resampling.LANCZOS)
        edge = hud.getchannel('A').filter(ImageFilter.GaussianBlur(self.img.width/780))
        wash(self.img, (1, 12, 19), edge, .67)
        self.img.paste(hud, mask=hud.getchannel('A'))
        return self.img


def thermal(img, info, mask):
    # One fixed transfer curve for the whole shot avoids auto-contrast flicker.
    mono = img.convert('L')
    cold = ImageOps.colorize(mono, (8, 17, 25), (185, 210, 218), mid=(72, 95, 110),
                             blackpoint=4, midpoint=77, whitepoint=185)
    t = info['frame']-CUT
    box = mask.getbbox()
    if not box:
        return cold
    x, y = info['anchor']
    # Soften the heat at clothing edges and retain the lighting on the walker.
    core = mask.filter(ImageFilter.GaussianBlur(img.width*.009))
    energy = ImageChops.add(core.point(lambda v: v*.60), mono.point(lambda v: v*2.4))
    tint = ImageOps.colorize(energy, (190, 78, 23), (255, 234, 170), mid=(255, 156, 54))
    mask = mask.filter(ImageFilter.GaussianBlur(.55*img.width/1280))
    cold.paste(tint, mask=mask)
    contour(cold, mask, .88, 1, 0)
    hud = HUD(cold)
    x, y = 1280*x, 720*y
    settle = ease(t, 14, 48)
    alpha = ease(t, 9, 22)
    dx, dy = 96+60*(1-settle), 145+45*(1-settle)
    # The projected torso is the stable anchor. Leave room for the foreshortened legs.
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = x+sx*dx, y+sy*dy
            hud.line([(a-17*sx, b), (a, b), (a, b-17*sy)], alpha=alpha)
    hud.label((x-dx, y-dy-19), f"PERSON  ·  {info['distance']:.1f} m", 17, 'lm', ease(t, 36, 52))
    return hud.finish()


def inset(img, f, feed, strength):
    # Reuse the downward clip, never sample the outside camera or a future file.
    if feed is None:
        file = HERE/'reference'/'drone_spot.png'
    else:
        frame = min(SHOTS['drone_spot'], CUT+f-FEED_START)
        file = feed/f'{frame:04d}.png'
        # A held animatic has only the first frame of each six-frame block.
        if not file.exists():
            file = feed/f'{1+6*((frame-1)//6):04d}.png'
    if not file.exists():
        raise FileNotFoundError(f'Drone feed frame missing: {file}')
    w = round(img.width*.158)
    h = round(w*9/16)
    x = img.width-w-round(.043*img.width)
    y = img.height-h-round(.075*img.height)
    with Image.open(file) as view:
        thumb = view.convert('RGB').resize((w, h), Image.Resampling.LANCZOS)
    border = max(1, round(img.width/1280))
    thumb = ImageOps.expand(thumb, border, (105, 161, 174))
    img.paste(thumb, (x, y), Image.new('L', thumb.size, round(246*strength)))


def glasses(img, info, mask, feed):
    f = info['frame']
    x, y = info['anchor'][0]*1280, info['anchor'][1]*720
    lock = ease(f, 126, 147)
    if mask is not None:
        contour(img, mask, ease(f, 140, 156), 1.85, .085)
    if f >= FEED_START:
        inset(img, f, feed, ease(f, FEED_START, FEED_START+12))
    hud = HUD(img)
    # Turn the same open chevron from pointing right to pointing down.
    transition = ease(f, 90, 142)
    cx = min(1210, max(70, x))
    cy = (1-transition)*340+transition*(y-37)
    theta = transition*math.pi/2
    u, v = math.cos(theta), math.sin(theta)
    length = 19-8*lock
    def pt(a, b):
        return cx+u*a-v*b, cy+v*a+u*b
    fade = ease(f, 1, 13)
    hud.line([pt(-.5*length, -length), pt(.55*length, 0), pt(-.5*length, length)],
             width=3.1-1.1*lock, alpha=fade)
    if f < 129:
        hud.label((cx, cy+41), f"{info['distance']:.1f} m", 17,
                  alpha=fade*(1-ease(f, 98, 129)))
    return hud.finish()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description='Rebuild displays from cached Blender passes')
    cli.add_argument('frames', type=Path)
    cli.add_argument('--feed', type=Path)
    args = cli.parse_args()
    files = sorted((args.frames/'_layers').glob('*.json'))
    if not files:
        cli.error('no cached layers found')
    for meta in files:
        out = args.frames/(meta.stem+'.png')
        tmp = out.with_suffix('.part.png')
        composite(meta.with_suffix(''), tmp, args.feed)
        tmp.replace(out)
