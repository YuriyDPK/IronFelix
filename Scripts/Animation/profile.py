"""Summarise matched UE CSV snapshots, excluding startup and shutdown."""
import csv
import math
from pathlib import Path
import statistics
import sys

csv.field_size_limit(8 * 1024 * 1024)
keys = ['FrameTime', 'GameThreadTime', 'RenderThreadTime', 'GPUTime',
        'Animation/GameThread/NativeUpdate', 'AnimationParallelEvaluation/AverageTaskTime',
        'AnimationParallelEvaluation/NumberOfTasks', 'PhysicalUsedMB']


def summary(path):
    with Path(path).open(encoding='utf-8-sig') as source:
        reader = csv.DictReader(source)
        rows = [r for i, r in enumerate(reader) if 140 <= i < 490]
    assert len(rows) == 350
    print(path)
    for name in keys:
        values = sorted(float(r[name] or 0) for r in rows)
        mean = statistics.mean(values)
        print(name, 'avg / median / p95 / max',
              *(round(v, 5) for v in [mean, statistics.median(values), values[math.ceil(.95*len(rows))-1], values[-1]]))
        if name == 'FrameTime':
            print('FPS', round(1000/mean, 2), 'frames > 50 ms', sum(v > 50 for v in values))


if __name__ == '__main__':
    for argument in sys.argv[1:]:
        summary(argument)
