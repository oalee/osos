from pathlib import Path
import re
stem='osos-pilot-layman-v4-en'
work=Path('../out/work/vision')
work.mkdir(parents=True,exist_ok=True)
script=Path('../../site/projects/video-explanations/scripts/osos-pilot-layman-en.md')
def lines():
    paragraphs = re.findall(r'^- \*\*Narration:\*\* (.*)$',script.read_text(),re.M)
    return [line for p in paragraphs for line in p.split('  ')]
