#!/usr/bin/env python3
"""Backwards-compatible launcher for md2cuaderno Studio Web App."""

from md2cuaderno.studio.server import main

if __name__ == "__main__":
    raise SystemExit(main())
