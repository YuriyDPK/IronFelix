"""Summarise the 60 Hz component-space audit. Values in cm, seconds and cm/s."""
from pathlib import Path
import math
import statistics
import json

root = Path(__file__).resolve().parents[2] / 'Saved/Animation'
data = json.loads((root / 'poses.json').read_text())
bones = [name.lower() for name in data['bones']]


def track(clip, name):
    index = bones.index(name.lower())
    return [pose[index] for pose in clip['samples']]


def measure(name, clip):
    hips = track(clip, 'Hips')
    duration = clip['duration']
    hz = (len(hips) - 1) / duration
    drift = [b-a for a, b in zip(hips[0], hips[-1])]
    seam = max(math.dist([x+d for x, d in zip(a, drift)], b)
               for a, b in zip(clip['samples'][0], clip['samples'][-1]))
    speeds = []
    feet = []
    for side in ('Left', 'Right'):
        toe = track(clip, side+'ToeBase')
        foot = track(clip, side+'Foot')
        floor = min(p[2] for p in toe)
        feet.extend(p[2] for p in foot)
        for a, b in zip(toe, toe[1:]):
            if max(a[2], b[2]) < floor + 2:
                speeds.append((a[1]-b[1])*hz)
    return [name[:16], round(duration, 3), *map(round, drift), round(min(p[2] for p in hips)),
            round(max(p[2] for p in hips)), round(min(feet), 1), round(max(feet), 1),
            round(seam, 1), round(statistics.median(speeds), 1) if speeds else None, len(speeds)]


if __name__ == '__main__':
    print('clip,seconds,dx,dy,dz,hip_min,hip_max,ankle_min,ankle_max,seam,plant_speed,n')
    for key, value in data['clips'].items():
        print(*measure(key, value), sep=',')
