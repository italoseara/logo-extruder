"""The texture atlas: the artwork itself, plus a flat swatch for the outline."""


def build(small, w, h, size, color):
    """Place the mask image at the origin and paint the outline colour into the
    bottom-right 4x4 corner. The hull's faces all point at that swatch, so the
    outline is one solid colour without needing a second texture."""
    from PIL import Image

    tex = size or 1 << max(6, (max(w, h) - 1).bit_length())
    atlas = Image.new('RGBA', (tex, tex), (0, 0, 0, 0))
    atlas.alpha_composite(small, (0, 0))
    col = tuple(int(color.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
    for y in range(tex - 4, tex):
        for x in range(tex - 4, tex):
            atlas.putpixel((x, y), col)
    # Inset by one pixel on each side so bilinear filtering can't bleed the
    # transparent neighbour into the swatch.
    return atlas, [tex - 3, tex - 3, tex - 1, tex - 1]


def encode(atlas):
    """The atlas as a base64 data URI, for embedding in a .bbmodel."""
    import base64, io

    buf = io.BytesIO()
    atlas.save(buf, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
