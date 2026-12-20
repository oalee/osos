"""Import only the public portion of the appendices, before translation and indexing."""
from pathlib import Path
import os
import sys

import yaml


def public_chapter(lines):
    public = []
    for line in lines:
        if line.startswith("## Appendix D:"):
            break
        public.append(line)
    else:
        raise ValueError("Missing public appendix boundary")
    return "".join(public)


def import_chapter(source, destination):
    with source.open(encoding="utf-8") as lines:
        chapter = public_chapter(lines)
    # The source footer follows the withheld section. Use the chapter's own
    # attribution up front without reading past the public boundary.
    credit = yaml.safe_load(chapter.split("---", 2)[1])["options"]["provenance"]
    forge = os.environ["FORGE_BASE"].rstrip("/")
    review = "" if credit["human_reviewed"] else "not yet reviewed by a person · "
    footer = (f'<!-- provenance-footer -->\n---\n\n*{credit["made_by"]} · '
              f'[prompt 04](/{credit["prompt"]}) · '
              f'{review}[history]({forge}/osos/wlf-propaganda/commits/branch/main/paper/{source.name}) · '
              '[AI provenance](provenance.md)*\n')
    (destination / source.name).write_text(chapter + footer, encoding="utf-8")


if __name__ == "__main__":
    import_chapter(*map(Path, sys.argv[1:]))
