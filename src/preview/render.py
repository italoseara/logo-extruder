"""Software preview matching Minecraft's rules: raw from/to vertex order (so
inverted cubes flip winding), backface culling and per-direction face shading."""
import math

from PIL import Image

SHADE = {'up': 1.0, 'down': 0.5, 'north': 0.8, 'south': 0.8, 'east': 0.6, 'west': 0.6}

VIEWS = [(0, 0), (-25, 12), (-55, 22), (-80, 8), (180, 0), (-15, -35)]


def corners(A, B, d):
    ax, ay, az = A
    bx, by, bz = B
    return {
        'north': [(bx, by, az), (ax, by, az), (ax, ay, az), (bx, ay, az)],
        'south': [(ax, by, bz), (bx, by, bz), (bx, ay, bz), (ax, ay, bz)],
        'east': [(bx, by, bz), (bx, by, az), (bx, ay, az), (bx, ay, bz)],
        'west': [(ax, by, az), (ax, by, bz), (ax, ay, bz), (ax, ay, az)],
        'up': [(ax, by, az), (bx, by, az), (bx, by, bz), (ax, by, bz)],
        'down': [(ax, ay, bz), (bx, ay, bz), (bx, ay, az), (ax, ay, az)],
    }[d]


def render(elements, tex, size=420, yaw=-28, pitch=18, zoom=13.0, bg=(24, 26, 32, 255)):
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))

    def cam(p):
        x, y, z = p[0] - 8, p[1] - 8, p[2] - 8
        x, z = x * cy + z * sy, -x * sy + z * cy
        y, z = y * cp - z * sp, y * sp + z * cp
        return x, y, z

    scale = size / (2 * zoom)
    img = Image.new('RGBA', (size, size), bg)
    out = img.load()
    zbuf = [[-1e9] * size for _ in range(size)]   # cam() puts the viewer at +z: nearer is larger
    T = tex.load()
    tw, th = tex.size
    for el in elements:
        A, B = el['from'], el['to']
        for d, f in el['faces'].items():
            P = [cam(p) for p in corners(A, B, d)]
            S = [(size / 2 + p[0] * scale, size / 2 - p[1] * scale) for p in P]
            area = sum(S[i][0] * S[(i + 1) % 4][1] - S[(i + 1) % 4][0] * S[i][1]
                       for i in range(4)) / 2
            if area <= 0:            # screen y is flipped: front faces come out positive
                continue
            u1, v1, u2, v2 = [c / 16 * tw for c in f['uv']]
            ex = (S[1][0] - S[0][0], S[1][1] - S[0][1])
            ey = (S[3][0] - S[0][0], S[3][1] - S[0][1])
            det = ex[0] * ey[1] - ex[1] * ey[0]
            if abs(det) < 1e-9:
                continue
            zs = (P[0][2], P[1][2], P[3][2])
            xs = [p[0] for p in S]
            ys = [p[1] for p in S]
            sh = SHADE[d]
            for py in range(max(0, int(min(ys))), min(size, int(max(ys)) + 2)):
                for px in range(max(0, int(min(xs))), min(size, int(max(xs)) + 2)):
                    rx, ry = px + 0.5 - S[0][0], py + 0.5 - S[0][1]
                    s = (rx * ey[1] - ry * ey[0]) / det
                    t = (ex[0] * ry - ex[1] * rx) / det
                    if not (0 <= s <= 1 and 0 <= t <= 1):
                        continue
                    z = zs[0] + s * (zs[1] - zs[0]) + t * (zs[2] - zs[0])
                    if z <= zbuf[py][px]:
                        continue
                    tu = u1 + s * (u2 - u1)
                    tv = v1 + t * (v2 - v1)
                    r, g, b, a = T[min(tw - 1, max(0, int(tu))),
                                   min(th - 1, max(0, int(tv)))]
                    if a < 128:
                        continue
                    zbuf[py][px] = z
                    out[px, py] = (int(r * sh), int(g * sh), int(b * sh), 255)
    return img


def sheet(elements, tex, size=420, views=VIEWS, gap=8):
    """The six standard angles side by side."""
    tiles = [render(elements, tex, size=size, yaw=y, pitch=p) for y, p in views]
    width = sum(t.width for t in tiles) + gap * (len(tiles) + 1)
    out = Image.new('RGBA', (width, tiles[0].height + 2 * gap), (14, 15, 18, 255))
    x = gap
    for t in tiles:
        out.paste(t, (x, gap))
        x += t.width + gap
    return out
