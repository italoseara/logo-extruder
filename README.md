# logo-extruder

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Turns a flat PNG logo into a 3D Minecraft model: a pixel-art extrusion wrapped
in a hollow outline. It writes out a Blockbench project, a vanilla item/block
model, or a ModelEngine blueprint with a looping idle animation.

![preview](examples/preview.png)

![idle](examples/idle.gif)

## Install

```sh
pip install -r requirements.txt      # Pillow is the only dependency
```

## Usage

The geometry is built once, in memory, and every output is a flag. Nothing is
written unless you ask for it:

```sh
python3 main.py --logo examples/logo-short-512.png --dir out --all
```

| flag | writes | what it is |
| --- | --- | --- |
| `-t`, `--texture` | `<out>.png` | the texture atlas |
| `-m`, `--model` | `<out>.json` | vanilla item/block model |
| `-b`, `--bbmodel` | `<out>.bbmodel` | Blockbench project (`java_block`) |
| `-a`, `--animated` | `<out>_anim.bbmodel` | Generic Model + idle, for ModelEngine |
| `-p`, `--preview` | `<out>_preview.png` | six angles rendered offline |
| `-g`, `--gif` | `<out>_anim.gif` | the idle loop rendered offline |
| `--all` | | every output above |
| `--splice BLUEPRINT...` | | updates existing blueprints in place |

`--out` defaults to the logo's filename, and `-m` implies `-t` because the
vanilla model references the atlas by path. The texture is embedded in both
`.bbmodel` flavours as base64, so those open on their own.

Pass no output flag and the run stops with an error rather than doing work you
did not ask for. `--help` lists everything, grouped.

## How the outline works

The outline is a **hull**, not a stroke drawn around the artwork. The
silhouette is duplicated, grown one voxel on every axis, and its faces are
inverted (`from > to` on x flips the winding, so Minecraft culls the outer
surface and draws the inner one). The logo sits inside that box and hides it
everywhere except the one-voxel band around its edge.

Inflating each cube separately does *not* work: every inflated cube ends up
sharing the same front and back plane and they z-fight. The hull is built as
the union of the dilated silhouette, with buried faces left out.

Two consequences worth knowing:

- The **side faces sample a 1px sliver of the artwork's own edge colour**, the
  same thing Blockbench's texture extruder does. If your logo already has a
  white border baked into it, the sides come out white. That is the source art,
  not a bug. Strip the border from the PNG if you don't want it.
- Backface culling has to be on, or the hull's outer surface draws and the model
  reads as a solid blob. Both `.bbmodel` flavours set `render_sides: "front"` on
  the texture for this reason.

## Resolution: `size`, `pixel` and `outline` move together

`--size` is the grid resolution in texture pixels, `--pixel` is how many model
units one grid cell is worth, and `--outline` is the frame width **counted in
grid cells, not units**.

`size * pixel` is the model's width in units. Raising the resolution without
dropping `pixel` by the same factor makes the model bigger, and leaving
`outline` alone makes the frame thinner. The defaults are `--size 128
--pixel 0.1875 --outline 3`, which is 24 units wide with a 0.56-unit frame.

**Don't upscale pixel art.** If the source is already small, say 25x45, run it
at its native size (`--size 45 --pixel 0.5 --outline 1`). The resize is then an
identity and the mask comes out bit-identical to the source alpha. Pushing it to
128 only interpolates: blurrier silhouette, far more cubes, no extra detail.

The cube count is driven by how complex the silhouette is, not by resolution
alone. Fine detail and small text generate a lot of cubes.

## The idle animation

The idle is baked into keyframes rather than driven by molang, and the bob is
phased as a *cosine* so the loop seam lands on a crest. Catmull-Rom has no
tangent to work with at the first keyframe and clamps it; on a crest the true
slope is zero, so the clamp costs almost nothing, while on a zero crossing it
visibly flattens the start of the wave, worth 0.48 units of error against 0.02.

`-g` prints how far the baked curve strays from a true sine, so you can check
that after changing `--bob-step` or `--bob-period`.

## ModelEngine

`-a` writes a Generic Model with bones `main` -> `logo` + `outline` and an `idle`
animation. Drop it in `plugins/ModelEngine/blueprints/`.

Anything ModelEngine needs beyond the geometry (placing the model, a root
`hitbox` bone, extra animations) is done once by hand in Blockbench. After
that, **don't regenerate over the blueprint**, splice into it:

```sh
python3 main.py --logo mylogo.png \
  --splice path/to/blueprints/mylogo.bbmodel --offset -8 9 -8 --origin 0 17 0
```

Splicing replaces the elements, the outliner and the texture, and keeps the
groups, their origins, the animations and the hitbox cube. Element uuids are
regenerated every time, so the same geometry can go into several blueprints
without them colliding. `--offset` and `--origin` take three values rather than
`x,y,z` because argparse reads a comma string starting with a minus as an
option name.

If you use ModelEngine together with a pack manager like Nexo: **reload
ModelEngine before the pack manager**. ModelEngine only rewrites its generated
models on its own reload, and their UVs are normalised to 0-16 against the atlas
resolution at that moment. Ship a new atlas with stale models and the UVs land
in the wrong place. Typically the outline turns invisible because its plates
sample what is now empty texture.

## Layout

```
main.py              entry point
src/
  cli.py             arguments, and the run that consumes them
  shape/             PNG in, extrusion out
    silhouette.py    crop, resize, alpha cut, dilation, rectangle decomposition
    atlas.py         the texture atlas and its flat outline swatch
    geometry.py      the logo slab and the inverted hull
    animation.py     the baked idle keyframes
  writers/           an extrusion, turned into files
    bbmodel.py       both Blockbench flavours
    vanilla.py       the vanilla model, and the element form the renderers use
    splice.py        updating an existing blueprint in place
  preview/           rendered offline, no Minecraft involved
    render.py        software rasteriser with Minecraft's culling and shading
    gif.py           keyframe interpolation and the animated preview
```

## Author

Built by [Ítalo Seara](https://github.com/italoseara).

The DropMC logo under `examples/` is used here only as sample input and is not
covered by the licence below.

## Licence

MIT. See [LICENSE](LICENSE).
