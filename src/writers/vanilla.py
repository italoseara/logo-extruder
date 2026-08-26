"""The vanilla item/block model, and the element form the renderers consume."""
import json

DISPLAY = {
    'fixed': {'rotation': [0, 0, 0], 'translation': [0, 0, 0], 'scale': [1, 1, 1]},
    'ground': {'rotation': [0, 0, 0], 'translation': [0, 3, 0], 'scale': [0.5] * 3},
    'head': {'rotation': [0, 0, 0], 'translation': [0, 12, 0], 'scale': [1, 1, 1]},
    'thirdperson_righthand': {'rotation': [0, 0, 0], 'translation': [0, 3, 1],
                              'scale': [0.45] * 3},
    'firstperson_righthand': {'rotation': [0, 45, 0], 'translation': [0, 3, 0],
                              'scale': [0.4] * 3},
}


def elements(ex):
    """Cubes with UV normalised to Minecraft's 0-16 space and buried faces
    dropped. That is the opposite of the .bbmodel rule, where a buried face has
    to be spelled out instead.
    """
    w, _ = ex.atlas.size
    k = 16.0 / w
    return [{'from': cube['frm'], 'to': cube['to'],
             'faces': {d: {'uv': [round(v * k, 4) for v in uv], 'texture': '#0'}
                       for d, uv in cube['faces'].items() if uv}}
            for cube in ex.elements]


def write(path, ex, texture_ref, gui_scale, credit):
    w, _ = ex.atlas.size
    json.dump({
        'credit': credit,
        'texture_size': [w, w],
        'textures': {'0': texture_ref, 'particle': texture_ref},
        'elements': elements(ex),
        'display': dict(DISPLAY, gui={'rotation': [0, 0, 0], 'translation': [0, 0, 0],
                                      'scale': [gui_scale] * 3}),
    }, open(path, 'w'), indent=2)
