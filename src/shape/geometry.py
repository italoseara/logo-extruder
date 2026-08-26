"""The extrusion itself: a pixel-art slab wrapped in an inverted hull.

The outline is not a stroke around the artwork, it is a *box the logo sits
inside*. The silhouette is dilated by the outline width and turned into cubes
whose x axis runs `from > to`; the flipped winding makes Minecraft cull the
outer surface and draw the inner one, so you see the box from the inside. The
logo then hides the hull everywhere except the band around its edge.
"""
from dataclasses import dataclass

from . import atlas as atlas_mod
from .silhouette import dilate_disc, load_mask, rects

SIDES = ('north', 'south', 'east', 'west', 'up', 'down')


@dataclass
class Extrusion:
    """Everything downstream needs: the atlas and the two groups of cubes.

    A cube is `{'name', 'frm', 'to', 'faces'}`, where `faces` maps a direction
    to UV in texture-pixel space, or to None when that face is buried.
    """
    atlas: object
    logo: list
    shell: list
    grid: tuple

    @property
    def elements(self):
        return self.logo + self.shell

    @property
    def faces(self):
        return sum(1 for e in self.elements for uv in e['faces'].values() if uv)


def build(logo_path, size, pixel, depth, outline, color, alpha, tex,
          back=0.0, front=0.0):
    small, mask, W, H = load_mask(logo_path, size, alpha, outline)
    D = dilate_disc(mask, W, H, outline)
    sheet, flat = atlas_mod.build(small, W, H, tex, color)

    u = pixel
    ox, oy = 8 - W * u / 2.0, 8 - H * u / 2.0
    z0, z1 = 8 - depth / 2.0, 8 + depth / 2.0          # logo slab
    grow = outline * u                                 # the hull grows on z too
    sz0, sz1 = z0 - grow - back, z1 + grow + front

    def X(p):
        return round(ox + p * u, 4)

    def Y(p):
        return round(oy + (H - p) * u, 4)              # texture rows run top-down

    def inside(grid, x, y):
        return 0 <= x < W and 0 <= y < H and grid[y][x]

    logo, shell = [], []

    # --- the logo slab -----------------------------------------------------
    for (x0, y0, x1, y1) in rects(mask, W, H):
        faces = {
            # Both faces read left-to-right in world space, so the back is a
            # clean mirror of the front instead of scrambled tiles.
            'south': [x0, y0, x1, y1],
            'north': [x1, y0, x0, y1],
            'east': [x1 - 1, y0, x1, y1]
                    if not all(inside(mask, x1, yy) for yy in range(y0, y1)) else None,
            'west': [x0, y0, x0 + 1, y1]
                    if not all(inside(mask, x0 - 1, yy) for yy in range(y0, y1)) else None,
            'up': [x0, y0, x1, y0 + 1]
                  if not all(inside(mask, xx, y0 - 1) for xx in range(x0, x1)) else None,
            'down': [x0, y1 - 1, x1, y1]
                    if not all(inside(mask, xx, y1) for xx in range(x0, x1)) else None,
        }
        logo.append(dict(name='logo', frm=[X(x0), Y(y1), z0],
                         to=[X(x1), Y(y0), z1], faces=faces))

    # --- the hull ----------------------------------------------------------
    def box(x0, y0, x1, y1, faces, name):
        # to->from on x: the winding flips, so the hull renders inside out.
        # That also swaps which face key sits on which x plane.
        return dict(name=name, frm=[X(x1), Y(y1), sz0], to=[X(x0), Y(y0), sz1],
                    faces=faces)

    # Front and back of the hull are exposed over their whole area, so there is
    # nothing to subdivide there and they stay whole.
    for (x0, y0, x1, y1) in rects(D, W, H):
        faces = dict.fromkeys(SIDES)
        faces['north'] = faces['south'] = list(flat)
        shell.append(box(x0, y0, x1, y1, faces, 'outline_plate'))

    # A side wall, though, is exposed only in stretches. Merging a stretch with
    # its neighbours would either bury part of the wall or drop an exposed part
    # of it, so each stretch is meshed on its own and carried by its own cube.
    for face, (dx, dy) in (('up', (0, -1)), ('down', (0, 1)),
                           ('east', (-1, 0)), ('west', (1, 0))):
        edge = [[D[y][x] and not inside(D, x + dx, y + dy) for x in range(W)]
                for y in range(H)]
        for (x0, y0, x1, y1) in rects(edge, W, H):
            faces = dict.fromkeys(SIDES)
            faces[face] = list(flat)
            shell.append(box(x0, y0, x1, y1, faces, 'outline_wall'))

    # Nothing textured left on a cube means it renders nothing: drop it.
    logo = [e for e in logo if any(e['faces'].values())]
    shell = [e for e in shell if any(e['faces'].values())]

    return Extrusion(sheet, logo, shell, (W, H))
