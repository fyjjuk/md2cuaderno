"""Rendering templates and static assets for md2cuaderno."""

from pathlib import Path

RENDERING_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = RENDERING_DIR / "templates"
STATIC_DIR = RENDERING_DIR / "static"

__all__ = ["RENDERING_DIR", "TEMPLATES_DIR", "STATIC_DIR"]
