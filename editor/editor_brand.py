"""Use the same settings for editor scripts launched directly or through server.py."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import brand

shell = brand.markup
