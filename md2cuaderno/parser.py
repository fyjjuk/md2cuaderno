import base64
import hashlib
import html
import os
import re
from typing import Dict, Optional

import markdown

from .glossary import Glossary
from .paths import resolve_resource_path
from .plot_engine.base import BasePlotEngine
from .plot_engine.diagram_engine import render_circuit_block, render_graph_block
from .plot_engine.expression_parser import ExpressionParser

_SAFE_WIDTH_RE = re.compile(r"^\d+(?:\.\d+)?(?:%|px|mm|cm|em|rem)$")
_VALID_ALIGNS = {"center", "left", "right", "inline"}


def _sanitize_width(width: str) -> str:
    w = (width or "").strip()
    return w if _SAFE_WIDTH_RE.match(w) else ""


def _sanitize_align(align: str) -> str:
    a = (align or "center").strip().lower()
    return a if a in _VALID_ALIGNS else "center"


class MarkdownParser:
    """
    Parses standard Markdown text, extracts plot blocks/images, dispatches them
    to the selected plot engine with layout options (width, align), applies
    arbitrary prefix rules from a Glossary, preserves KaTeX equations, and
    embeds local images as Base64.
    """

    def __init__(
        self,
        plot_engine: BasePlotEngine,
        plots_cache_dir: str = "generated_plots",
        glossary: Optional[Glossary] = None,
        use_cache: bool = True,
    ):
        self.plot_engine = plot_engine
        self.plots_cache_dir = plots_cache_dir
        self.glossary = glossary or Glossary()
        self.use_cache = use_cache
        os.makedirs(self.plots_cache_dir, exist_ok=True)

    def _engine_cache_key(self) -> str:
        cls_name = type(self.plot_engine).__name__
        ink = getattr(self.plot_engine, "ink_color", "")
        red = getattr(self.plot_engine, "red_color", "")
        green = getattr(self.plot_engine, "green_color", "")
        return f"{cls_name}:{ink}:{red}:{green}"

    def _render_plot_html(
        self,
        title: str,
        raw_marker: str,
        adjacent_math: str = "",
        layout: Optional[Dict[str, str]] = None,
    ) -> str:
        layout = layout or {}
        spec = ExpressionParser.parse_marker(raw_marker, adjacent_math=adjacent_math)
        spec["raw_expr"] = adjacent_math.strip()
        if layout.get("is_3d") in ("true", "1", "yes"):
            spec["is_3d"] = True

        base_slug = spec.get("slug") or re.sub(r"[^a-zA-Z0-9]+", "_", title).strip("_") or "plot"
        math_sig = adjacent_math.strip()
        cache_input = f"{self._engine_cache_key()}::{raw_marker}::{math_sig}"
        hash_sig = hashlib.md5(cache_input.encode("utf-8")).hexdigest()[:10]
        safe_name = f"{base_slug}_{hash_sig}"
        spec["safe_name"] = safe_name

        img_path = os.path.join(self.plots_cache_dir, f"{safe_name}.png")
        if not (self.use_cache and os.path.exists(img_path)):
            self.plot_engine.render(title, spec, img_path)

        with open(img_path, "rb") as f:
            b64_data = base64.b64encode(f.read()).decode("utf-8")

        align = _sanitize_align(layout.get("align", "center"))
        width = _sanitize_width(layout.get("width", ""))
        safe_title = html.escape(title, quote=True)
        classes = ["grafico-box", f"plot-align-{align}"]
        style_attr = f' style="width: {width};"' if width else ""
        return f'\n\n<div class="{" ".join(classes)}"{style_attr}><img src="data:image/png;base64,{b64_data}" alt="{safe_title}"></div>\n\n'

    def _parse_plot_options(self, opt_str: str) -> Dict[str, str]:
        opts: Dict[str, str] = {}
        for part in opt_str.split(","):
            if "=" in part:
                k, v = part.split("=", 1)
                opts[k.strip().lower()] = v.strip()
        return opts

    def parse(self, markdown_text: str) -> str:
        # 1a. Standard fenced ```plot ... ``` blocks
        def fenced_plot_replacer(match):
            body = match.group(1).strip()
            meta: Dict[str, str] = {}
            for line in body.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip().lower()] = v.strip()
            title = meta.get("title", "Gráfico")
            expr = meta.get("expr", "")
            is_3d = meta.get("3d", meta.get("is_3d", "false")).lower() in ("true", "1", "yes")
            tag_type = "Gráfico 3D" if is_3d else "Gráfico 2D"
            raw_marker = f"**[{tag_type}: {title}]**"
            return self._render_plot_html(
                title=title,
                raw_marker=raw_marker,
                adjacent_math=expr,
                layout={
                    "width": meta.get("width", ""),
                    "align": meta.get("align", "center"),
                    "is_3d": "true" if is_3d else "false",
                },
            )

        text = re.sub(r"```plot\s*\n([\s\S]*?)\n```", fenced_plot_replacer, markdown_text)

        # 1b. Standard Markdown image with plot: scheme -> ![Title|width=50%,align=right](plot: expr)
        def md_plot_img_replacer(match):
            alt_raw = match.group(1).strip()
            expr = match.group(2).strip()
            if "|" in alt_raw and "=" in alt_raw.rsplit("|", 1)[1]:
                title, opt_str = alt_raw.rsplit("|", 1)
                layout = self._parse_plot_options(opt_str)
            else:
                title = alt_raw
                layout = {}
            title = title.strip() or "Gráfico"
            is_3d = layout.get("3d", layout.get("is_3d", "false")).lower() in ("true", "1", "yes") or (
                "z" in expr and ("x" in expr or "y" in expr)
            )
            tag_type = "Gráfico 3D" if is_3d else "Gráfico 2D"
            raw_marker = f"**[{tag_type}: {title}]**"
            return self._render_plot_html(title=title, raw_marker=raw_marker, adjacent_math=expr, layout=layout)

        text = re.sub(
            r"!\[((?:[^\[\]]|\[[^\]]*\])*)\]\(plot:([^\n]+)\)(?=\s*$)",
            md_plot_img_replacer,
            text,
            flags=re.MULTILINE,
        )

        # 1c. Discrete-math graph blocks (```graph / ```grafo)
        def _render_diagram_with_table(b64_data: str, meta: dict, default_title: str) -> str:
            align = _sanitize_align(str(meta.get("align", "center")))
            width = _sanitize_width(str(meta.get("width", "")))
            raw_title = str(meta.get("title", "")).strip()
            safe_alt = html.escape(raw_title or default_title, quote=True)
            title_html = f'<div class="diagram-title">{html.escape(raw_title)}</div>' if raw_title else ""
            rows = meta.get("_table_rows") or []
            headers = meta.get("_table_headers") or ("Elemento", "Valor")

            if rows:
                h1, h2 = html.escape(str(headers[0])), html.escape(str(headers[1]))
                body_rows = "".join(
                    f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
                    for k, v in rows
                )
                table_html = (
                    f'<div class="diagram-side-table">'
                    f"<table><thead><tr><th>{h1}</th><th>{h2}</th></tr></thead>"
                    f"<tbody>{body_rows}</tbody></table></div>"
                )
                return (
                    f'\n\n<div class="diagram-with-table">'
                    f'<div class="diagram-figure">{title_html}'
                    f'<img src="data:image/png;base64,{b64_data}" alt="{safe_alt}"></div>'
                    f"{table_html}</div>\n\n"
                )

            style_attr = f' style="width: {width};"' if width else ""
            return (
                f'\n\n<div class="grafico-box plot-align-{align}"{style_attr}>'
                f'{title_html}<img src="data:image/png;base64,{b64_data}" alt="{safe_alt}"></div>\n\n'
            )

        def graph_block_replacer(match):
            body = match.group(1)
            cache_input = f"graph_v2::{self._engine_cache_key()}::{body}"
            hash_sig = hashlib.md5(cache_input.encode("utf-8")).hexdigest()[:10]
            img_path = os.path.join(self.plots_cache_dir, f"graph_{hash_sig}.png")
            meta, _ = render_graph_block(
                body=body,
                output_path=img_path,
                font_path=getattr(self.plot_engine, "font_path", "resources/fonts/ReenieBeanie-Regular.ttf"),
                ink_color=getattr(self.plot_engine, "ink_color", "#1e3a8a"),
                red_color=getattr(self.plot_engine, "red_color", "#dc2626"),
                green_color=getattr(self.plot_engine, "green_color", "#15803d"),
                use_cache=self.use_cache,
            )
            with open(img_path, "rb") as f:
                b64_data = base64.b64encode(f.read()).decode("utf-8")
            return _render_diagram_with_table(b64_data, meta, "Grafo")

        text = re.sub(r"```(?:graph|grafo)\s*\n([\s\S]*?)\n```", graph_block_replacer, text)

        # 1d. Physics circuit blocks (```circuit / ```circuito)
        def circuit_block_replacer(match):
            body = match.group(1)
            cache_input = f"circuit_v2::{self._engine_cache_key()}::{body}"
            hash_sig = hashlib.md5(cache_input.encode("utf-8")).hexdigest()[:10]
            img_path = os.path.join(self.plots_cache_dir, f"circuit_{hash_sig}.png")
            meta, _ = render_circuit_block(
                body=body,
                output_path=img_path,
                font_path=getattr(self.plot_engine, "font_path", "resources/fonts/ReenieBeanie-Regular.ttf"),
                ink_color=getattr(self.plot_engine, "ink_color", "#1e3a8a"),
                red_color=getattr(self.plot_engine, "red_color", "#dc2626"),
                use_cache=self.use_cache,
            )
            with open(img_path, "rb") as f:
                b64_data = base64.b64encode(f.read()).decode("utf-8")
            return _render_diagram_with_table(b64_data, meta, "Circuito")

        text = re.sub(r"```(?:circuit|circuito)\s*\n([\s\S]*?)\n```", circuit_block_replacer, text)

        # 1e. Mermaid diagram blocks (```mermaid)
        mermaid_blocks = []

        def mermaid_block_replacer(match):
            src = match.group(1).strip()
            escaped = html.escape(src, quote=False)
            mermaid_blocks.append(f'<div class="mermaid-box"><div class="mermaid">{escaped}</div></div>')
            return f"\n\nMERMAIDBLOCKPLACEHOLDER{len(mermaid_blocks)-1}XYZ\n\n"

        text = re.sub(r"```mermaid\s*\n([\s\S]*?)\n```", mermaid_block_replacer, text)

        # 1f. Protect fenced code blocks from KaTeX & glossary prefix rules
        code_blocks = []

        def save_code_block(match):
            code_blocks.append(match.group(0))
            return f"\n\nCODEBLOCKPLACEHOLDER{len(code_blocks)-1}XYZ\n\n"

        text_no_code = re.sub(r"```[\s\S]*?```", save_code_block, text)

        # 1g. Ignore standalone Markdown horizontal rules
        text_no_code = re.sub(r"^[ \t]*(?:-{3,}|\*{3,}|_{3,})[ \t]*$", "", text_no_code, flags=re.MULTILINE)

        # 2. Protect KaTeX mathematical expressions before Markdown parsing
        math_blocks = []

        def save_math(match):
            math_blocks.append(match.group(0))
            return f"MATHBLOCKPLACEHOLDER{len(math_blocks)-1}XYZ"

        text_protected = re.sub(r"\$\$[\s\S]*?\$\$", save_math, text_no_code)
        text_protected = re.sub(r"\\\[[\s\S]*?\\\]", save_math, text_protected)
        text_protected = re.sub(r"\$[^\$\n]+?\$", save_math, text_protected)
        text_protected = re.sub(r"\\\([^\n]+?\\\)", save_math, text_protected)

        # 4. Apply arbitrary prefix rules from Glossary
        processed_lines = []
        for line in text_protected.splitlines():
            rule = self.glossary.match_line(line)
            if rule:
                stripped = line.lstrip()
                rest = stripped[len(rule.prefix) :].lstrip()
                rest_safe = re.sub(r"^(\d+)\.(\s+)", r"\1\\.\2", rest)
                rest_html = markdown.markdown(rest_safe)
                rest_html = re.sub(r"^<p>([\s\S]*)</p>$", r"\1", rest_html.strip())
                cls = rule.to_css_class()
                if rule.strip_prefix:
                    processed_lines.append(f'<div class="{cls}">{rest_html}</div>')
                else:
                    safe_prefix = html.escape(rule.prefix, quote=False)
                    processed_lines.append(
                        f'<div class="{cls}"><span class="prefix-label">{safe_prefix}</span> {rest_html}</div>'
                    )
            else:
                processed_lines.append(line)
        text_prefixed = "\n".join(processed_lines)

        # Restore fenced code blocks before Markdown conversion
        for i, cb in enumerate(code_blocks):
            text_prefixed = text_prefixed.replace(f"CODEBLOCKPLACEHOLDER{i}XYZ", cb)

        # 5. Convert Markdown to HTML
        html_body = markdown.markdown(
            text_prefixed, extensions=["tables", "fenced_code", "sane_lists", "md_in_html"]
        )

        # 6. Restore mathematical expressions and Mermaid blocks
        for i, mb in enumerate(math_blocks):
            html_body = html_body.replace(f"MATHBLOCKPLACEHOLDER{i}XYZ", mb)
        for i, mmb in enumerate(mermaid_blocks):
            html_body = html_body.replace(f"<p>MERMAIDBLOCKPLACEHOLDER{i}XYZ</p>", mmb)
            html_body = html_body.replace(f"MERMAIDBLOCKPLACEHOLDER{i}XYZ", mmb)

        html_body = re.sub(r"<hr\s*/?>", "", html_body)

        # 7. Embed local Markdown images as Base64 inside .grafico-box
        def embed_local_img(match):
            img_tag = match.group(1)
            src_match = re.search(r'src="([^"]+)"', img_tag)
            if not src_match:
                return match.group(0)
            src = src_match.group(1)
            if src.startswith(("data:", "http://", "https://")):
                return f'<div class="grafico-box">{img_tag}</div>'

            img_file = resolve_resource_path(src)
            if img_file.exists():
                ext = img_file.suffix.lower().lstrip(".") or "png"
                if ext == "jpg":
                    ext = "jpeg"
                with open(img_file, "rb") as f:
                    b64_img = base64.b64encode(f.read()).decode("utf-8")
                new_tag = re.sub(r'src="[^"]+"', f'src="data:image/{ext};base64,{b64_img}"', img_tag)
                return f'<div class="grafico-box">{new_tag}</div>'
            return match.group(0)

        html_body = re.sub(r"<p>\s*(<img[^>]+>)\s*</p>", embed_local_img, html_body)

        # 8. Group consecutive inline plots into a flex .plot-row
        html_body = re.sub(
            r'((?:<div class="grafico-box plot-align-inline"[^>]*>[\s\S]*?</div>\s*){2,})',
            r'<div class="plot-row">\1</div>\n',
            html_body,
        )

        return html_body
