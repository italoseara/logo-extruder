"""Render the idle loop to a GIF, interpolating the baked keyframes the way
Blockbench does (catmull-rom for the bob, linear for the spin)."""
import math

from PIL import Image

from . import render as render_mod


def _points(kfs):
    return [(k['time'], float(k['data_points'][0]['y'])) for k in kfs]


def catmullrom(kfs, t):
    pts = _points(kfs)
    if t <= pts[0][0]:
        return pts[0][1]
    if t >= pts[-1][0]:
        return pts[-1][1]
    i = max(j for j in range(len(pts) - 1) if pts[j][0] <= t)
    p0 = pts[max(0, i - 1)][1]
    p1 = pts[i][1]
    p2 = pts[i + 1][1]
    p3 = pts[min(len(pts) - 1, i + 2)][1]
    s = (t - pts[i][0]) / (pts[i + 1][0] - pts[i][0])
    return 0.5 * ((2 * p1) + (-p0 + p2) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * s ** 3)


def linear(kfs, t):
    pts = _points(kfs)
    for i in range(len(pts) - 1):
        if pts[i][0] <= t <= pts[i + 1][0]:
            s = (t - pts[i][0]) / (pts[i + 1][0] - pts[i][0])
            return pts[i][1] + s * (pts[i + 1][1] - pts[i][1])
    return pts[-1][1]


def sine_error(pos, length):
    """How far the baked bob strays from a true sine. That number says whether
    the loop seam is clean. Returns (max error, amplitude)."""
    val = lambda k: float(k['data_points'][0]['y'])
    amp = max(abs(val(k)) for k in pos)
    peak = min((k for k in pos if val(k) == max(map(val, pos))),
               key=lambda k: k['time'])['time']
    trough = min((k for k in pos if val(k) == min(map(val, pos))),
                 key=lambda k: k['time'])['time']
    period = 2 * abs(trough - peak)          # crest to trough is half a cycle
    err = 0.0
    for i in range(400):
        t = i * length / 400
        err = max(err, abs(catmullrom(pos, t)
                           - amp * math.cos(2 * math.pi * (t - peak) / period)))
    return err, amp


def frames(elements, tex, keyframes, length, count=48, size=300,
           bg=(126, 178, 231, 255)):
    pos = [k for k in keyframes if k['channel'] == 'position']
    rot = [k for k in keyframes if k['channel'] == 'rotation']
    _, amp = sine_error(pos, length)

    # Frame the whole travel: half the model's extent plus the bob amplitude,
    # so the logo never clips the edge at the top of its arc.
    ys = [v for e in elements for v in (e['from'][1], e['to'][1])]
    xs = [v for e in elements for v in (e['from'][0], e['to'][0])]
    zoom = 1.12 * max(max(abs(y - 8) for y in ys) + amp, max(abs(x - 8) for x in xs))

    out = []
    for f in range(count):
        t = f * length / count
        dy = catmullrom(pos, t)
        shifted = [{**e,
                    'from': [e['from'][0], e['from'][1] + dy, e['from'][2]],
                    'to': [e['to'][0], e['to'][1] + dy, e['to'][2]]}
                   for e in elements]
        out.append(render_mod.render(shifted, tex, size=size, yaw=linear(rot, t),
                                     pitch=8, zoom=zoom, bg=bg)
                   .convert('P', palette=Image.ADAPTIVE))
    return out


def write(path, elements, tex, keyframes, length, count=48, size=300):
    imgs = frames(elements, tex, keyframes, length, count, size)
    imgs[0].save(path, save_all=True, append_images=imgs[1:],
                 duration=int(length * 1000 / count), loop=0, disposal=2)
    return len(imgs)
