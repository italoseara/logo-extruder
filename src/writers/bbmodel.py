"""Blockbench project writers.

Two flavours share almost everything: `java_block` for opening and exporting by
hand, and `free` (Generic Model) for ModelEngine, which adds a bone skeleton and
the idle animation.
"""
import json
import uuid

from ..shape import atlas as atlas_mod
from ..shape.geometry import SIDES


def blockbench_faces(cube):
    """Blockbench indexes `template.faces[key]` for all six keys while parsing;
    a missing key throws and aborts the import, so a buried face has to be
    spelled out with a null texture rather than omitted."""
    return {d: ({'uv': cube['faces'][d], 'texture': 0} if cube['faces'][d]
                else {'uv': [0, 0, 0, 0], 'texture': None}) for d in SIDES}


def _texture(atlas, name, namespace, folder):
    w, h = atlas.size
    return {
        'path': './' + name + '.png', 'name': name + '.png', 'folder': folder,
        'namespace': namespace, 'id': '0', 'width': w, 'height': h,
        'uv_width': w, 'uv_height': h, 'particle': True, 'use_as_default': False,
        'layers_enabled': False, 'sync_to_project': '', 'render_mode': 'default',
        # Blockbench's Generic Model format has no render_sides of its own and
        # falls back to double-sided, which draws the hull's outer surface and
        # hides the logo inside it. The per-texture setting is checked first and
        # wins over both the format default and the global preference.
        'render_sides': 'front', 'pbr_channel': 'color', 'frame_time': 1,
        'frame_order_type': 'loop', 'frame_order': '', 'frame_interpolate': False,
        'visible': True, 'internal': True, 'saved': True, 'uuid': str(uuid.uuid4()),
        'relative_path': './' + name + '.png', 'source': atlas_mod.encode(atlas),
    }


def write_project(path, ex, name, namespace, folder):
    """`java_block` project: two groups, no skeleton, no animation."""
    els, outliner = [], []
    for group, cubes in (('logo', ex.logo), ('outline', ex.shell)):
        ids = []
        for cube in cubes:
            uid = str(uuid.uuid4())
            ids.append(uid)
            els.append({
                'name': cube['name'], 'box_uv': False, 'rescale': False,
                'locked': False, 'light_emission': 0, 'render_order': 'default',
                'allow_mirror_modeling': True, 'from': cube['frm'], 'to': cube['to'],
                'autouv': 0, 'color': 0 if group == 'logo' else 4,
                'origin': [8, 8, 8], 'faces': blockbench_faces(cube), 'type': 'cube',
                'uuid': uid,
            })
        outliner.append({'name': group, 'origin': [8, 8, 8], 'color': 0,
                         'uuid': str(uuid.uuid4()), 'export': True,
                         'mirror_uv': False, 'isOpen': True, 'locked': False,
                         'visibility': True, 'autouv': False, 'children': ids})
    w, h = ex.atlas.size
    json.dump({
        'meta': {'format_version': '4.10', 'model_format': 'java_block', 'box_uv': False},
        'name': name, 'model_identifier': name,
        'visible_box': [4, 4, 0], 'variable_placeholders': '',
        'variable_placeholder_buttons': [], 'timeline_setups': [],
        'unhandled_root_fields': {}, 'resolution': {'width': w, 'height': h},
        'elements': els, 'outliner': outliner,
        'textures': [_texture(ex.atlas, name, namespace, folder)],
    }, open(path, 'w'), indent=2)


def _group(uid, name):
    return {'name': name, 'uuid': uid, 'export': True, 'locked': False,
            'scope': 0, 'selected': False, 'origin': [8, 8, 8],
            'rotation': [0, 0, 0], 'color': 0, 'children': [], 'reset': False,
            'shade': True, 'mirror_uv': False, 'visibility': True,
            'autouv': 0, 'isOpen': True, 'primary_selected': False}


def write_blueprint(path, ex, name, namespace, folder, keyframes, length):
    """`free` (Generic Model) project with bones `main` -> `logo` + `outline`
    and a looping idle, shaped like the blueprints ModelEngine already loads:
    a flat `groups` list with the tree in `outliner`, keyframe values as strings.
    """
    main, gl, go = (str(uuid.uuid4()) for _ in range(3))
    els, tree = [], []
    for guid, group, cubes in ((gl, 'logo', ex.logo), (go, 'outline', ex.shell)):
        ids = []
        for cube in cubes:
            uid = str(uuid.uuid4())
            ids.append(uid)
            els.append({
                'name': cube['name'], 'box_uv': False, 'render_order': 'default',
                'locked': False, 'export': True, 'scope': 0,
                'allow_mirror_modeling': True, 'from': cube['frm'], 'to': cube['to'],
                'autouv': 0, 'color': 0 if group == 'logo' else 4,
                'rotation': [0, 0, 0], 'origin': [8, 8, 8], 'faces': blockbench_faces(cube),
                'type': 'cube', 'uuid': uid,
            })
        tree.append({'uuid': guid, 'isOpen': True, 'children': ids})

    w, h = ex.atlas.size
    json.dump({
        'meta': {'format_version': '5.0', 'model_format': 'free', 'box_uv': False},
        'name': name, 'model_identifier': name, 'visible_box': [4, 4, 0],
        'variable_placeholders': '', 'multi_file_ruleset': None,
        'variable_placeholder_buttons': [], 'timeline_setups': [],
        'unhandled_root_fields': {}, 'resolution': {'width': w, 'height': h},
        'elements': els,
        'groups': [_group(main, 'main'), _group(gl, 'logo'), _group(go, 'outline')],
        'outliner': [{'uuid': main, 'isOpen': True, 'children': tree}],
        'textures': [_texture(ex.atlas, name, namespace, folder)],
        'animations': [{
            'uuid': str(uuid.uuid4()), 'name': 'idle', 'loop': 'loop',
            'override': False, 'length': length, 'snapping': 24, 'selected': False,
            'group_name': '', 'scope': 0, 'anim_time_update': '', 'blend_weight': '',
            'start_delay': '', 'loop_delay': '',
            'animators': {main: {'name': 'main', 'type': 'bone',
                                 'rotation_global': False,
                                 'quaternion_interpolation': False,
                                 'keyframes': keyframes}},
        }],
    }, open(path, 'w'), indent=2)
