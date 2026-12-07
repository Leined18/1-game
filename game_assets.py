import sys
from pathlib import Path


def asset_path(filename):
    bundle_dir = getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    return str(Path(bundle_dir) / "assets" / filename)
