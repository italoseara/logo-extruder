"""Argument parsing and the run itself.

The geometry is built once, in memory; every output is a flag that consumes it.
Nothing is written unless it was asked for.
"""
import argparse
import os

from .preview import gif, render
from .shape import geometry
from .shape.animation import bake_idle
from .writers import bbmodel, splice, vanilla


class _Help(argparse.ArgumentDefaultsHelpFormatter):
    """Show defaults, but not for the switches. "(default: False)" on every
    output flag buries the one line that actually explains it."""

    def _get_help_string(self, action):
        if action.default in (None, False) or action.default == '':
            return action.help
        return super()._get_help_string(action)


def build_parser():
    p = argparse.ArgumentParser(
        prog='logo-extruder',
        description='Extrude a flat PNG logo into a 3D Minecraft model with a '
                    'hollow outline.',
        formatter_class=_Help)

    p.add_argument('--logo', required=True, metavar='PNG',
                   help='source image; needs a real alpha channel')
    p.add_argument('--out', metavar='NAME',
                   help='base name for every output (default: the logo filename)')
    p.add_argument('--dir', default='.', metavar='DIR', help='output directory')

    o = p.add_argument_group(
        'outputs', 'at least one is required; each writes a single file')
    o.add_argument('-t', '--texture', action='store_true',
                   help='<out>.png, the texture atlas')
    o.add_argument('-m', '--model', action='store_true',
                   help='<out>.json, vanilla item/block model (implies --texture, '
                        'since the model references the atlas by path)')
    o.add_argument('-b', '--bbmodel', action='store_true',
                   help='<out>.bbmodel, Blockbench project (java_block)')
    o.add_argument('-a', '--animated', action='store_true',
                   help='<out>_anim.bbmodel, Generic Model + idle, for ModelEngine')
    o.add_argument('-p', '--preview', action='store_true',
                   help='<out>_preview.png, six angles rendered offline')
    o.add_argument('-g', '--gif', action='store_true',
                   help='<out>_anim.gif, the idle loop rendered offline')
    o.add_argument('--all', action='store_true', help='every output above')
    o.add_argument('--splice', nargs='+', metavar='BLUEPRINT',
                   help='update existing ModelEngine blueprint(s) in place, '
                        'keeping their groups, animations and hitbox bone')

    s = p.add_argument_group('shape')
    s.add_argument('--size', type=int, default=128, metavar='N',
                   help='grid resolution, longest side, in texture pixels')
    s.add_argument('--pixel', type=float, default=0.1875, metavar='U',
                   help='model units per grid cell (size * pixel is the width)')
    s.add_argument('--depth', type=float, default=4.5, metavar='U',
                   help='logo thickness in model units')
    s.add_argument('--outline', type=int, default=3, metavar='N',
                   help='frame width in grid cells, not units')
    s.add_argument('--color', default='#0a1240', metavar='HEX', help='outline colour')
    s.add_argument('--alpha', type=int, default=128, metavar='N',
                   help='alpha cutoff, 0-255')
    s.add_argument('--tex', type=int, default=0, metavar='N',
                   help='atlas size (0 = next power of two)')
    s.add_argument('--back', type=float, default=0.0, metavar='U',
                   help='extra hull depth behind the logo')
    s.add_argument('--front', type=float, default=0.0, metavar='U',
                   help='extra hull depth in front of it')

    r = p.add_argument_group('resource pack')
    r.add_argument('--namespace', default='minecraft',
                   help='namespace the texture is written under in Blockbench')
    r.add_argument('--folder', default='block', help='texture folder')
    r.add_argument('--texture-ref', default='', metavar='REF',
                   help='texture path in the vanilla model '
                        '(default: <namespace>:<folder>/<out>)')
    r.add_argument('--gui-scale', type=float, default=0.58, metavar='F',
                   help='gui display scale in the vanilla model')

    i = p.add_argument_group('idle animation')
    i.add_argument('--length', type=float, default=8.0, metavar='S',
                   help='loop length in seconds')
    i.add_argument('--spins', type=float, default=1.0, metavar='N',
                   help='full turns per loop')
    i.add_argument('--bob', type=float, default=4.0, metavar='U',
                   help='vertical sine amplitude in model units')
    i.add_argument('--bob-period', type=float, default=4.0, metavar='S',
                   help='seconds per bob cycle')
    i.add_argument('--bob-step', type=float, default=0.25, metavar='S',
                   help='seconds between baked keyframes')

    v = p.add_argument_group('preview rendering')
    v.add_argument('--preview-size', type=int, default=420, metavar='PX',
                   help='side of one preview tile')
    v.add_argument('--gif-size', type=int, default=300, metavar='PX',
                   help='side of one gif frame')
    v.add_argument('--gif-frames', type=int, default=48, metavar='N',
                   help='frames in the gif')

    b = p.add_argument_group('splicing')
    # Three values rather than "x,y,z": argparse reads a comma string starting
    # with a minus as an option name, so --offset -8,9,-8 would never parse.
    b.add_argument('--offset', nargs=3, type=float, default=[0.0, 0.0, 0.0],
                   metavar=('X', 'Y', 'Z'),
                   help='translation applied to the geometry when splicing')
    b.add_argument('--origin', nargs=3, type=float, default=[8.0, 8.0, 8.0],
                   metavar=('X', 'Y', 'Z'), help='element origin when splicing')
    b.add_argument('--hitbox-name', default='cube', metavar='NAME',
                   help='element name of the hitbox cube to preserve')
    return p


def parse(argv=None):
    p = build_parser()
    a = p.parse_args(argv)

    if a.all:
        a.texture = a.model = a.bbmodel = a.animated = a.preview = a.gif = True
    if a.model:
        a.texture = True                 # the vanilla model points at it by path
    if not any((a.texture, a.model, a.bbmodel, a.animated, a.preview, a.gif,
                a.splice)):
        p.error('nothing to do: pick at least one output '
                '(-t/-m/-b/-a/-p/-g, --all or --splice)')

    a.out = a.out or os.path.splitext(os.path.basename(a.logo))[0]
    a.texture_ref = a.texture_ref or f'{a.namespace}:{a.folder}/{a.out}'
    return a


def run(a):
    ex = geometry.build(a.logo, a.size, a.pixel, a.depth, a.outline, a.color,
                        a.alpha, a.tex, a.back, a.front)
    W, H = ex.grid
    print(f'{W}x{H} px  |  {len(ex.logo)} logo + {len(ex.shell)} outline = '
          f'{len(ex.elements)} elements, {ex.faces} faces  |  '
          f'atlas {ex.atlas.size[0]}px')

    os.makedirs(a.dir, exist_ok=True)
    path = lambda suffix: os.path.join(a.dir, a.out + suffix)
    wrote = []

    if a.texture:
        ex.atlas.save(path('.png'))
        wrote.append(path('.png'))
    if a.model:
        vanilla.write(path('.json'), ex, a.texture_ref, a.gui_scale,
                      f'Generated from {os.path.basename(a.logo)}')
        wrote.append(path('.json'))
    if a.bbmodel:
        bbmodel.write_project(path('.bbmodel'), ex, a.out, a.namespace, a.folder)
        wrote.append(path('.bbmodel'))

    keyframes = None
    if a.animated or a.gif:
        keyframes = bake_idle(a.length, a.spins, a.bob, a.bob_period, a.bob_step)
    if a.animated:
        bbmodel.write_blueprint(path('_anim.bbmodel'), ex, a.out, a.namespace,
                                a.folder, keyframes, a.length)
        wrote.append(path('_anim.bbmodel'))

    if a.preview or a.gif:
        elements, tex = vanilla.elements(ex), ex.atlas.convert('RGBA')
    if a.preview:
        render.sheet(elements, tex, size=a.preview_size).save(path('_preview.png'))
        wrote.append(path('_preview.png'))
    if a.gif:
        pos = [k for k in keyframes if k['channel'] == 'position']
        err, amp = gif.sine_error(pos, a.length)
        print(f'bob deviates from a true sine by at most {err:.4f} units '
              f'({err / amp * 100:.2f}% of amplitude)')
        gif.write(path('_anim.gif'), elements, tex, keyframes, a.length,
                  a.gif_frames, a.gif_size)
        wrote.append(path('_anim.gif'))

    for blueprint in a.splice or []:
        n, hitbox = splice.into(blueprint, ex, a.offset, a.origin,
                                a.hitbox_name)
        print(f'spliced {n} cubes into {blueprint}'
              f'{" (hitbox kept)" if hitbox else ""}')

    for f in wrote:
        print('wrote', f)


def main(argv=None):
    run(parse(argv))
