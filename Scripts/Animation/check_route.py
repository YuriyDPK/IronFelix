"""Compare two IronFelix.ReviewAnimation traces produced at 30 simulation Hz."""
import csv
import math
import re
from pathlib import Path
import statistics
import sys


def load(path):
    with (Path(path) / 'route.csv').open() as source:
        rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(source)]
    assert len(rows) == 390
    assert all(r['frame'] == i and all(map(math.isfinite, r.values())) for i, r in enumerate(rows))
    log = Path(path) / 'game.log'
    if log.exists():
        output = log.read_text(errors='replace')
        assert 'FELIX_REVIEW_DONE 390' in output
        if '-FelixChecks' in output:
            support = re.search(r'FELIX_SUPPORT step=([-.0-9]+) tilt=([-.0-9]+) finite=1', output)
            assert support and abs(float(support[1])-15) < .1 and abs(float(support[2])-12) < .1
            slot = re.search(r'FELIX_SLOT hand=([-.0-9]+) toe=([-.0-9]+)', output)
            assert slot and float(slot[1])-rows[0]['handZ'] > 25 and abs(float(slot[2])-rows[0]['leftZ']) < 1
    return rows


def contact(rows, first, end):
    # ToeBase speed in the world plane. Each foot is tested against its own minimum
    # height in this flat steady-state segment. Exclude flight and swing frames.
    window = rows[first:end]
    speeds = []
    for side in ('left', 'right'):
        floor = min(r[side+'Z'] for r in window)
        for a, b in zip(window, window[1:]):
            if not (a['air'] or b['air']) and max(a[side+'Z'], b[side+'Z']) <= floor + 2:
                speeds.append(30 * math.hypot(*(a[side+k]-b[side+k] for k in 'XY')))
    return len(speeds), statistics.median(speeds), statistics.mean(speeds)


def report(old, new):
    distance = max(math.dist([a[k] for k in 'xyz'], [b[k] for k in 'xyz']) for a, b in zip(old, new))
    print('max path deviation, cm', distance)
    assert distance < 1
    assert all(a['air'] == b['air'] and abs(a['speed'] - b['speed']) < 1 for a, b in zip(old, new))
    for rows in (old, new):
        print('air changes', [i for i in range(1, len(rows)) if rows[i]['air'] != rows[i-1]['air']])
        timing = sorted(r['ms'] for r in rows)
        print('wall ms, p50, p95, fps', statistics.mean(timing), statistics.median(timing),
              timing[math.ceil(.95 * len(timing))-1], 1000/statistics.mean(timing))
        for start, end in [(127, 174), (189, 237), (254, 293)]:
            print(start, end, rows[start]['speed'], rows[start]['axis'], contact(rows, start, end))
    street(new)
    for first, last in [(46, 51), (65, 89), (324, 327)]:
        clearance = [min(r['leftZ'], r['rightZ']) for r in new[first:last]]
        print('contact', first, last, 'lower toe Z min / max', min(clearance), max(clearance))
        assert max(map(abs, clearance)) < 1
    for start, end in [(127, 174), (189, 237), (254, 293)]:
        assert contact(new, start, end)[2] < contact(old, start, end)[2]
    assert new[389]['speed'] < 1 and new[389]['axis'] < 1


def street(rows):
    for i, speed, axis in [(146, 195, 175), (211, 440, 312.5), (276, 675, 531.25)]:
        assert abs(rows[i]['speed'] - speed) < 1 and abs(rows[i]['axis'] - axis) < 1
    assert rows[32]['air'] and rows[309]['air'] and not rows[380]['air']
    # The camera crosses the old pivot threshold at frame 55.
    assert max(abs(r['heading']-rows[55]['heading']) for r in rows[55:101]) < 8
    assert max(abs(r['yaw']-rows[55]['yaw']) for r in rows[55:101]) < .1
    assert rows[389]['speed'] < 1 and rows[389]['axis'] < 1
    for start, end in [(127, 174), (189, 237), (254, 293)]:
        count,median,mean=contact(rows,start,end)
        print('street',start,end,count,median,mean)
        assert count >= 5 and median < 15 and mean < 60


def stairs(rows):
    for start, end in [(0, 110), (150, 260)]:
        segment = rows[start:end]
        rise = segment[-1]['z'] - segment[0]['z']
        clearances = []
        for row in segment:
            if row['air'] or min(row['leftGround'], row['rightGround']) < -500:
                continue
            clearances.append(min(row[side + 'Z'] - row[side + 'Ground'] for side in ('left', 'right')))
        print('stairs', start, end, 'rise', round(rise, 1), 'ground frames', len(clearances),
              'lower toe clearance min / median / max', min(clearances), statistics.median(clearances), max(clearances))
        assert (rise if start == 0 else -rise) > 85 and len(clearances) > 50
    # Also inspect the braking and reorientation between the two stair flights.
    grounded = [row for row in rows if not row['air']]
    for side in ('left', 'right'):
        assert all(r[side+'Ground'] > -500 for r in grounded)
        assert min(r[side+'Z'] - r[side+'Ground'] for r in grounded) > -.25
        assert max(abs(r[side+'Z'] - r[side+'Ground']) for r in rows[125:150]) < 1
    print('full stair route, grounded frames', len(grounded))
    assert abs(rows[280]['z'] - rows[0]['z']) < 5
    assert 245 < rows[291]['z'] - rows[290]['z'] < 265
    assert rows[298]['air'] and not rows[340]['air']
    assert abs(rows[389]['z'] - rows[0]['z']) < 5


if __name__ == '__main__':
    if sys.argv[1] == '--street':
        street(load(sys.argv[2]))
    elif len(sys.argv) == 2:
        stairs(load(sys.argv[1]))
    else:
        report(load(sys.argv[1]), load(sys.argv[2]))
