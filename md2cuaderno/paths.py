"""Centralized path resolution and sandboxed path validation helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Optional

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parent

RESOURCES_DIR = PROJECT_ROOT / "resources"
ASSETS_DIR = RESOURCES_DIR / "assets"
FONTS_DIR = RESOURCES_DIR / "fonts"
PROFILES_DIR = RESOURCES_DIR / "profiles"
WEB_DIR = RESOURCES_DIR / "web"
CALIBRATION_DIR = PROJECT_ROOT / "calibracion"
INPUT_DIR = PROJECT_ROOT / "input"
EXAMPLES_DIR = PROJECT_ROOT / "examples"


def resolve_resource_path(
    raw_path: str,
    fallback_dirs: Iterable[Path] = (),
) -> Path:
    """Resolve a path checking CWD first, then PROJECT_ROOT, RESOURCES_DIR and fallback dirs."""
    candidate = Path(raw_path)
    if candidate.exists():
        return candidate.resolve()

    if not candidate.is_absolute():
        for base in (PROJECT_ROOT, RESOURCES_DIR):
            cand = base / candidate
            if cand.exists():
                return cand.resolve()

        name = candidate.name
        for directory in fallback_dirs:
            d_cand = directory / candidate
            if d_cand.exists():
                return d_cand.resolve()
            n_cand = directory / name
            if n_cand.exists():
                return n_cand.resolve()

    return (PROJECT_ROOT / candidate).resolve() if not candidate.is_absolute() else candidate


def safe_resolve_under(
    base_dir: Path,
    requested: str,
    allowed_suffixes: Optional[Iterable[str]] = None,
) -> Path:
    """Resolve *requested* strictly inside *base_dir*, preventing path traversal.

    Accepts a path relative to *base_dir* (e.g. ``foo.json``), relative to
    ``PROJECT_ROOT`` (e.g. ``resources/profiles/foo.json``), or prefixed with
    ``base_dir.name`` (e.g. ``profiles/foo.json``).
    """
    if not requested or "\x00" in requested:
        raise ValueError("Invalid path")

    base_resolved = base_dir.resolve()
    req_path = Path(requested)
    if req_path.is_absolute():
        target = req_path.resolve()
    else:
        parts = req_path.parts
        try:
            rel_base = base_resolved.relative_to(PROJECT_ROOT.resolve())
            rel_parts = rel_base.parts
        except ValueError:
            rel_parts = ()

        if rel_parts and parts[: len(rel_parts)] == rel_parts:
            target = (PROJECT_ROOT / req_path).resolve()
        elif parts and parts[0] == base_resolved.name:
            target = (base_resolved.parent / req_path).resolve()
        else:
            target = (base_resolved / req_path).resolve()

    if not target.is_relative_to(base_resolved):
        raise ValueError(f"Path '{requested}' is outside allowed directory '{base_resolved.name}'")

    if allowed_suffixes is not None:
        normalized = {s.lower() for s in allowed_suffixes}
        if target.suffix.lower() not in normalized:
            raise ValueError(f"File extension '{target.suffix}' is not allowed")

    return target
