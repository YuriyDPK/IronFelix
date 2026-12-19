"""Summarize UE CSV Profiler frames after a specified warm-up period."""
import argparse
import csv
import math
import statistics

FIELDS = ('FrameTime', 'GameThreadTime', 'RenderThreadTime', 'GPUTime', 'PhysicalUsedMB')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv_file')
    parser.add_argument('--skip-frames', type=int, default=300)
    args = parser.parse_args()
    if args.skip_frames < 0:
        parser.error('--skip-frames must be non-negative')
    csv.field_size_limit(10_000_000)
    with open(args.csv_file, newline='', encoding='utf-8-sig') as source:
        rows = list(csv.DictReader(source))[args.skip_frames:]
    for key in FIELDS:
        values = []
        for row in rows:
            try:
                value = float(row[key])
                if math.isfinite(value) and value > 0:
                    values.append(value)
            except (KeyError, ValueError, TypeError):
                continue
        if not values:
            print(f'{key}: unavailable')
            continue
        mean = statistics.mean(values)
        print(f'{key}: {mean:.2f} ({len(values)} samples)')
        if key == 'FrameTime':
            slowest = sorted(values, reverse=True)[:max(1, math.ceil(len(values) * 0.01))]
            print(f'Average FPS: {1000 / mean:.2f}')
            print(f'1% low FPS: {1000 / statistics.mean(slowest):.2f}')

if __name__ == '__main__':
    main()
