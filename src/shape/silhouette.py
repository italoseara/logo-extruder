"""PNG in, pixel grid out: the mask the whole model is derived from."""


def load_mask(path, size, alpha_cut, pad):
    """Crop to the artwork, resize the longest side to `size`, hard-cut alpha.

    `pad` frames the grid with empty cells. The crop is tight against the
    artwork, so the logo touches the grid edge; without the margin the dilation
    is clipped there and those stretches come out with no outline at all.
    """
    from PIL import Image

    src = Image.open(path).convert('RGBA')
    crop = src.crop(src.split()[3].getbbox())
    w, h = crop.size
    if w >= h:
        nw, nh = size, max(1, round(h * size / w))
    else:
        nw, nh = max(1, round(w * size / h)), size
    small = crop.resize((nw, nh), Image.LANCZOS)
    px = small.load()
    for y in range(nh):
        for x in range(nw):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255) if a >= alpha_cut else (0, 0, 0, 0)
    if pad:
        framed = Image.new('RGBA', (nw + 2 * pad, nh + 2 * pad), (0, 0, 0, 0))
        framed.alpha_composite(small, (pad, pad))
        small, nw, nh = framed, nw + 2 * pad, nh + 2 * pad
        px = small.load()
    return small, [[px[x, y][3] > 0 for x in range(nw)] for y in range(nh)], nw, nh


def dilate_disc(mask, w, h, r):
    """Disc kernel: rounds the corners and swallows notches narrower than 2r,
    so the shell is a smooth halo instead of a ring tracing every stair step."""
    if r <= 0:
        return [row[:] for row in mask]
    offs = [(dx, dy) for dy in range(-r, r + 1) for dx in range(-r, r + 1)
            if dx * dx + dy * dy <= r * r + r]
    out = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            if not mask[y][x]:
                continue
            for dx, dy in offs:
                X, Y = x + dx, y + dy
                if 0 <= X < w and 0 <= Y < h:
                    out[Y][X] = True
    return out


def rects(mask, w, h):
    """Greedy maximal-rectangle decomposition, so one cube covers many pixels."""
    left = [row[:] for row in mask]
    out = []
    for y in range(h):
        for x in range(w):
            if not left[y][x]:
                continue
            x2 = x
            while x2 + 1 < w and left[y][x2 + 1]:
                x2 += 1
            y2 = y
            while y2 + 1 < h and all(left[y2 + 1][xx] for xx in range(x, x2 + 1)):
                y2 += 1
            for yy in range(y, y2 + 1):
                for xx in range(x, x2 + 1):
                    left[yy][xx] = False
            out.append((x, y, x2 + 1, y2 + 1))
    return out
