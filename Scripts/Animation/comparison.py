"""Assemble the paired 30 Hz Metal captures. Requires rsvg-convert and ffmpeg on PATH."""
from pathlib import Path
import subprocess
import sys
import tempfile

before, after, output = map(Path, sys.argv[1:4])
for path in (before, after):
    assert all((path / f'{i:04d}.png').is_file() for i in range(390)), path

titles = [(0, 'Стойка'), (15, 'Прыжок с места'), (55, 'Разворот на месте'),
          (110, 'Ходьба  ·  140 см/с'), (174, 'Бег  ·  250 см/с'),
          (237, 'Спринт  ·  425 см/с'), (293, 'Прыжок на ходу'),
          (330, 'Смена направления'), (355, 'Остановка')]

with tempfile.TemporaryDirectory() as tmp:
    command = ['ffmpeg', '-v', 'error', '-y']
    for path in (before, after):
        command.extend(['-framerate', '30', '-i', str(path / '%04d.png')])
    filters = ['[0:v]crop=800:720[a]', '[1:v]crop=800:720[b]',
               '[a][b]hstack,drawbox=x=798:y=0:w=4:h=720:color=0x141b21:t=fill,pad=1600:808:0:88:color=0x141b21[base0]']
    for i, (start, name) in enumerate(titles):
        label = f'''<svg width="1600" height="88" xmlns="http://www.w3.org/2000/svg">
        <rect width="1600" height="88" fill="#141b21"/>
        <g font-family="Arial" font-size="26" fill="#f3eedf" font-weight="bold">
        <text x="34" y="54" letter-spacing="3">ДО</text>
        <text x="834" y="54" letter-spacing="3" fill="#81dfc7">ПОСЛЕ</text>
        <text x="764" y="53" font-weight="normal" text-anchor="end">{name}</text>
        <text x="1566" y="53" font-weight="normal" text-anchor="end">{name}</text>
        </g><rect x="798" width="4" height="88" fill="#37434b"/>
        <rect y="85" width="798" height="3" fill="#e1ca99"/>
        <rect x="802" y="85" width="798" height="3" fill="#81dfc7"/></svg>'''
        file = Path(tmp) / f'{i}.png'
        subprocess.run(['rsvg-convert', '-o', file], input=label.encode(), check=True)
        command.extend(['-i', str(file)])
        filters.append(f"[base{i}][{i+2}:v]overlay=0:0:enable='gte(n,{start})'[base{i+1}]")
    chapters = Path(tmp) / 'chapters.ffmeta'
    with chapters.open('w', encoding='utf-8') as stream:
        stream.write(';FFMETADATA1\ntitle=IronFelix · Сравнение анимации\n')
        for (start, name), end in zip(titles, [t[0] for t in titles[1:]] + [390]):
            stream.write(f'[CHAPTER]\nTIMEBASE=1/30\nSTART={start}\nEND={end}\ntitle={name}\n')
    metadata = str(2 + len(titles))
    command.extend(['-f', 'ffmetadata', '-i', str(chapters), '-map_metadata', metadata, '-map_chapters', metadata])
    subprocess.run(command + ['-filter_complex_threads', '2', '-filter_complex', ';'.join(filters),
                              '-map', f'[base{len(titles)}]', '-an', '-c:v', 'libx264', '-threads', '3',
                              '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', output], check=True)
