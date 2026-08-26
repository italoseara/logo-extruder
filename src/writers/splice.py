"""Update an existing ModelEngine blueprint in place, keeping the hand work.

The first version of a blueprint is positioned in Blockbench once: placement,
group origins, a root `hitbox` bone, extra animations. None of that can be
regenerated, so every later build is spliced in rather than written over.
"""
import json
import uuid

from ..shape import atlas as atlas_mod
from .bbmodel import blockbench_faces


def into(path, ex, offset, origin, hitbox_name='cube'):
    d = json.load(open(path))
    gid = {g['name']: g['uuid'] for g in d['groups']}
    hitbox = next((e for e in d['elements'] if e['name'] == hitbox_name), None)

    els = [hitbox] if hitbox else []
    kids = {'logo': [], 'outline': []}
    for group, cubes in (('logo', ex.logo), ('outline', ex.shell)):
        for cube in cubes:
            uid = str(uuid.uuid4())      # never share uuids between blueprints
            kids[group].append(uid)
            els.append({
                'name': cube['name'], 'box_uv': False, 'render_order': 'default',
                'locked': False, 'export': True, 'scope': 0,
                'allow_mirror_modeling': True,
                'from': [round(v + offset[i], 4) for i, v in enumerate(cube['frm'])],
                'to': [round(v + offset[i], 4) for i, v in enumerate(cube['to'])],
                'autouv': 0, 'color': 0 if group == 'logo' else 4,
                'rotation': [0, 0, 0], 'origin': list(origin),
                'faces': blockbench_faces(cube), 'type': 'cube', 'uuid': uid,
            })

    d['elements'] = els
    d['outliner'] = [{'uuid': gid['main'], 'isOpen': False, 'children': [
        {'uuid': gid['logo'], 'isOpen': False, 'children': kids['logo']},
        {'uuid': gid['outline'], 'isOpen': False, 'children': kids['outline']}]}]
    if hitbox:
        d['outliner'].append({'uuid': gid['hitbox'], 'isOpen': False,
                              'children': [hitbox['uuid']]})

    w, h = ex.atlas.size
    d['resolution'] = {'width': w, 'height': h}
    t = d['textures'][0]
    t['source'] = atlas_mod.encode(ex.atlas)
    t['width'] = t['uv_width'] = w
    t['height'] = t['uv_height'] = h
    json.dump(d, open(path, 'w'))
    return len(els), bool(hitbox)
