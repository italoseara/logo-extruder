"""The idle loop, baked into keyframes rather than driven by molang."""
import math
import uuid


def bake_idle(length, spins, bob, period, step):
    """A vertical sine plus a slow spin, on the root bone.

    The bob is phased as a *cosine* so the loop seam lands on a crest.
    Catmull-Rom has no tangent to work with at the first keyframe and clamps
    it; on a crest the true slope is zero, so the clamp costs almost nothing,
    while on a zero crossing it visibly flattens the start of the wave.
    """
    keyframes = []
    steps = max(4, int(round(period / step)))
    for i in range(int(round(length / period)) * steps + 1):
        t = round(i * period / steps, 5)
        if t > length:
            break
        y = bob * math.cos(2 * math.pi * t / period)
        keyframes.append({
            'channel': 'position',
            'data_points': [{'x': '0', 'y': str(round(y, 4)), 'z': '0'}],
            'uuid': str(uuid.uuid4()), 'time': t, 'color': -1,
            'interpolation': 'catmullrom',
        })
    # A full turn split into quarters, linear: constant speed, and the last
    # keyframe lands on 360 so the loop point is seamless.
    for i in range(5):
        keyframes.append({
            'channel': 'rotation',
            'data_points': [{'x': '0', 'y': str(round(i * 90 * spins, 4)), 'z': '0'}],
            'uuid': str(uuid.uuid4()), 'time': round(i * length / 4, 5), 'color': -1,
            'interpolation': 'linear',
        })
    return keyframes
