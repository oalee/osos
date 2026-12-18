"""Reserve space for MyST and paper figures in the build, including lazy ones."""
from functools import lru_cache
from pathlib import Path
import re
import sys

from PIL import Image

# Only the flat asset directories used by mdast.mjs, never arbitrary markup URLs.
FIGURE = re.compile(r'<img src="/((?:(?:en|fa)/_public|en/_app/img|en/projects/[\w-]+/figures)/[\w.-]+\.(?:png|jpe?g|webp))"[^>]*>', re.I)


def reserve(root):
    root = root.resolve()

    @lru_cache(None)
    def size(name):
        path = (root / name).resolve()
        if path.is_relative_to(root) and path.is_file():
            try:
                with Image.open(path) as image:
                    return image.size
            except OSError:
                return None

    def replace(match):
        tag = match[0]
        if re.search(r'\s(?:width|height)\s*=', tag):
            return tag
        dims = size(match[1])
        if not dims:
            return tag
        return f'<img width="{dims[0]}" height="{dims[1]}"' + tag[4:]

    for lang in ('en', 'fa'):
        for path in (root / lang).rglob('*.html'):
            if not path.resolve().is_relative_to(root):
                continue
            before = path.read_text()
            after = FIGURE.sub(replace, before)
            if before != after:
                path.write_text(after)


if __name__ == '__main__':
    reserve(Path(sys.argv[1]))
