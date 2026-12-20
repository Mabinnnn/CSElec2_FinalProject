"""Locate bundled resources, both from source and from a PyInstaller executable."""
import sys
from pathlib import Path


def project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def assets_dir() -> Path:
    return project_root() / "assets"


def sample_dir() -> Path:
    return project_root() / "sample_data"
