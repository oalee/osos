"""Small public staging assets. No network, package resolution or source rewrites."""
from io import BytesIO
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ESBUILD = ROOT / 'reader/node_modules/.bin/esbuild'
ASSETS = ('assets/osos-topbar.js', 'assets/osos-topbar.css', 'en/_app/shell.css',
          'en/_app/items.js', 'en/_app/items.css', 'en/_app/timeview.js', 'en/_app/timeview.css')


def minify(binary, name, raw):
    result = subprocess.run([binary, '--loader=' + name.split('.')[-1], '--minify',
                             '--charset=utf8', '--legal-comments=inline'],
                            input=raw, stdout=subprocess.PIPE, check=True)
    return min((raw, result.stdout), key=len)


def poster(raw, width=960):
    """The player reserves 16:9. Keep full-size frames for other video pages."""
    from PIL import Image
    with Image.open(BytesIO(raw)) as frame:
        if frame.width <= width or frame.width * 9 != frame.height * 16:
            return raw
        frame.thumbnail((width, width * 9 // 16), Image.Resampling.LANCZOS)
        out = BytesIO()
        frame.convert('RGB').save(out, 'JPEG', quality=82, optimize=True)
        return min((raw, out.getvalue()), key=len)


def poster_url(folder, stem, output, width):
    source = Path(folder) / (stem + '.jpg')
    original = '/variants/video/' + source.name
    if not output:
        return original
    try:
        raw = source.read_bytes()
        small = poster(raw, width)
    except (ImportError, OSError):
        return original
    if len(small) >= len(raw):
        return original
    target = Path(output) / 'en/_app' / f'poster-{width}-{source.name}'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(small)
    return '/en/_app/' + target.name


if __name__ == '__main__':
    if not ESBUILD.is_file():
        print('perf: reader esbuild absent, retaining original assets')
    else:
        for name in ASSETS:
            path = Path(sys.argv[1]) / name
            if path.is_file():
                path.write_bytes(minify(ESBUILD, name, path.read_bytes()))
