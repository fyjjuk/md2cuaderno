import json
import os
import re
from dataclasses import dataclass
from typing import Dict, List, Optional

from .paths import PROFILES_DIR, resolve_resource_path

_SAFE_COLOR_RE = re.compile(r"^(#[0-9a-fA-F]{3,8}|[a-zA-Z]{3,20}|rgb\(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*\))$")
_SAFE_BORDER_RE = re.compile(r"^[0-9a-zA-Z.#(),\s-]+$")


def _sanitize_css_color(value: str, fallback: str = "#111827") -> str:
    val = (value or "").strip()
    return val if _SAFE_COLOR_RE.match(val) else fallback


def _sanitize_css_border(value: str) -> str:
    val = (value or "").strip()
    if not val or "url(" in val.lower():
        return ""
    return val if _SAFE_BORDER_RE.match(val) else ""


@dataclass
class PrefixRule:
    """Defines how an arbitrary Markdown prefix is styled in the notebook."""
    prefix: str
    name: str
    color: str = "#111827"
    border_left: str = ""
    bold_prefix: bool = True
    strip_prefix: bool = False
    italic: bool = False
    underline: bool = False

    def to_css_class(self) -> str:
        safe = re.sub(r"[^a-zA-Z0-9_-]", "-", self.name.lower()).strip("-")
        return f"prefix-{safe or 'custom'}"


class Glossary:
    """Loads and manages arbitrary prefix-to-style rules."""

    DEFAULT_RULES = [
        PrefixRule(prefix="Def:", name="definicion", color="#111827", border_left="2px solid #111827"),
        PrefixRule(prefix="Teo:", name="teorema", color="#111827", border_left="2px solid #dc2626"),
        PrefixRule(prefix="Prop:", name="proposicion", color="#111827", border_left="2px solid #1e3a8a"),
        PrefixRule(prefix="Ej:", name="ejemplo", color="#15803d"),
        PrefixRule(prefix="Obs:", name="observacion", color="#dc2626"),
        PrefixRule(prefix="Nota:", name="nota", color="#dc2626", italic=True),
        PrefixRule(prefix="Sol:", name="solucion", color="#1e3a8a"),
        PrefixRule(prefix=">>", name="destacado", color="#dc2626", strip_prefix=True, bold_prefix=False),
    ]

    def __init__(self, glossary_path: Optional[str] = "resources/profiles/glossary.json"):
        self.rules: List[PrefixRule] = []
        self.defaults: Dict[str, str] = {
            "body_color": "#1e3a8a",
            "heading_color": "#dc2626",
            "accent_color": "#15803d",
        }
        if glossary_path:
            resolved = resolve_resource_path(glossary_path, fallback_dirs=(PROFILES_DIR,))
            self.glossary_path: Optional[str] = str(resolved)
            if resolved.exists():
                self.load(str(resolved))
            else:
                self.rules = list(self.DEFAULT_RULES)
        else:
            self.glossary_path = None
            self.rules = list(self.DEFAULT_RULES)

    def load(self, path: str) -> None:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for key, val in data.get("defaults", {}).items():
            if key in self.defaults:
                self.defaults[key] = _sanitize_css_color(str(val), self.defaults[key])
        self.rules = []
        for item in data.get("prefixes", []):
            if not item.get("prefix"):
                continue
            self.rules.append(
                PrefixRule(
                    prefix=str(item["prefix"]),
                    name=str(item.get("name", item["prefix"])),
                    color=_sanitize_css_color(str(item.get("color", "#111827"))),
                    border_left=_sanitize_css_border(str(item.get("border_left", ""))),
                    bold_prefix=bool(item.get("bold_prefix", True)),
                    strip_prefix=bool(item.get("strip_prefix", False)),
                    italic=bool(item.get("italic", False)),
                    underline=bool(item.get("underline", False)),
                )
            )

    def save(self, path: Optional[str] = None) -> None:
        target = path or self.glossary_path or str(PROFILES_DIR / "glossary.json")
        os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
        data = {
            "defaults": self.defaults,
            "prefixes": [
                {
                    "prefix": r.prefix,
                    "name": r.name,
                    "color": _sanitize_css_color(r.color),
                    "border_left": _sanitize_css_border(r.border_left),
                    "bold_prefix": r.bold_prefix,
                    "strip_prefix": r.strip_prefix,
                    "italic": r.italic,
                    "underline": r.underline,
                }
                for r in self.rules
            ],
        }
        with open(target, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def generate_css(self) -> str:
        lines = []
        for r in self.rules:
            cls = r.to_css_class()
            safe_color = _sanitize_css_color(r.color)
            safe_border = _sanitize_css_border(r.border_left)
            props = [f"color: {safe_color} !important;"]
            if safe_border:
                props.append(f"border-left: {safe_border}; padding-left: 8px;")
            if r.italic:
                props.append("font-style: italic;")
            if r.underline:
                props.append("text-decoration: underline;")
            lines.append(f"  .{cls} {{ {' '.join(props)} }}")
            if r.bold_prefix:
                lines.append(
                    f"  .{cls} .prefix-label {{ font-weight: normal; text-shadow: 0.25px 0 0 currentColor; letter-spacing: 0.02em; }}"
                )
            else:
                lines.append(f"  .{cls} .prefix-label {{ font-weight: normal; }}")
        return "\n".join(lines)

    def match_line(self, line: str) -> Optional[PrefixRule]:
        stripped = line.lstrip()
        for rule in sorted(self.rules, key=lambda r: len(r.prefix), reverse=True):
            if stripped.startswith(rule.prefix):
                return rule
        return None
