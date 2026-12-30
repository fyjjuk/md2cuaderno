import base64
import dataclasses
import json
import logging
import os
import tempfile
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pymupdf
from playwright.sync_api import sync_playwright

from .config import NotebookProfile
from .glossary import Glossary
from .paths import ASSETS_DIR, CALIBRATION_DIR, resolve_resource_path
from .rendering import STATIC_DIR, TEMPLATES_DIR

logger = logging.getLogger(__name__)


@dataclass
class CompileStats:
    output_pdf: str
    page_count: int = 0
    overflow_report: List[Dict[str, Any]] = field(default_factory=list)


class NotebookCompiler:
    """
    Compiles parsed HTML into a calibrated handwritten notebook PDF,
    cycling through the physical page molds, compacting typography,
    auto-fitting wide equations and optionally applying a preview overlay.
    """

    def __init__(self, profile: NotebookProfile, glossary: Optional[Glossary] = None):
        self.profile = profile
        self.glossary = glossary or Glossary()

    def _build_html(
        self,
        html_body: str,
        preview: bool = False,
        model_pdf: Optional[str] = None,
        apply_hardware_calibration: bool = False,
    ) -> str:
        if model_pdf is None:
            model_pdf = getattr(self.profile, "model_pdf", "calibracion/Modelo de 4 paginas.pdf")

        font_path = resolve_resource_path(self.profile.font_path)
        if not font_path.exists():
            raise FileNotFoundError(f"Handwriting font not found: {self.profile.font_path}")

        font_b64 = base64.b64encode(font_path.read_bytes()).decode("utf-8")

        fallback_path = resolve_resource_path(
            getattr(self.profile, "fallback_font_path", "fonts/Caveat-VariableFont_wght.ttf")
        )
        caveat_face = ""
        if fallback_path.exists():
            caveat_b64 = base64.b64encode(fallback_path.read_bytes()).decode("utf-8")
            caveat_face = (
                "@font-face {\n"
                "    font-family: 'Caveat';\n"
                f"    src: url('data:font/truetype;charset=utf-8;base64,{caveat_b64}') format('truetype');\n"
                "    font-weight: normal;\n"
                "    font-style: normal;\n"
                "  }"
            )

        model_b64_pages: List[str] = []
        if preview and model_pdf:
            resolved_model = resolve_resource_path(model_pdf, fallback_dirs=(CALIBRATION_DIR,))
            if resolved_model.exists():
                doc = pymupdf.open(str(resolved_model))
                num_molds = max(1, len(self.profile.molds))
                for p_idx in range(min(num_molds, len(doc))):
                    pix = doc[p_idx].get_pixmap(dpi=300)
                    model_b64_pages.append(base64.b64encode(pix.tobytes("png")).decode("utf-8"))
                doc.close()

        molds_dict = {
            mold_id: {
                "top_mm": m.top_mm,
                "bottom_mm": m.bottom_mm,
                "left_mm": m.left_mm,
                "right_mm": m.right_mm,
                "row_height_mm": m.row_height_mm,
                "page_index": m.page_index,
            }
            for mold_id, m in self.profile.molds.items()
        }

        template = (TEMPLATES_DIR / "notebook.html").read_text(encoding="utf-8")
        noise = self.profile.noise

        replacements = {
            "__KATEX_CSS_URI__": (ASSETS_DIR / "katex" / "katex.min.css").as_uri(),
            "__KATEX_JS_URI__": (ASSETS_DIR / "katex" / "katex.min.js").as_uri(),
            "__AUTO_RENDER_JS_URI__": (ASSETS_DIR / "katex" / "auto-render.min.js").as_uri(),
            "__MERMAID_JS_URI__": (ASSETS_DIR / "mermaid" / "mermaid.min.js").as_uri(),
            "__NOTEBOOK_CSS_URI__": (STATIC_DIR / "notebook.css").as_uri(),
            "__INK_NOISE_JS_URI__": (STATIC_DIR / "ink_noise.js").as_uri(),
            "__PAGINATOR_JS_URI__": (STATIC_DIR / "paginator.js").as_uri(),
            "__FONT_B64__": font_b64,
            "__CAVEAT_FONT_FACE__": caveat_face,
            "__ROW_HEIGHT_MM__": f"{self.profile.row_height_mm:.2f}",
            "__INK_BLUE__": self.profile.ink_blue_hex,
            "__INK_RED__": self.profile.ink_red_hex,
            "__INK_BLACK__": self.profile.ink_black_hex,
            "__INK_GREEN__": self.profile.ink_green_hex,
            "__BODY_COLOR__": self.glossary.defaults.get("body_color", self.profile.ink_blue_hex),
            "__HEADING_COLOR__": self.glossary.defaults.get("heading_color", self.profile.ink_red_hex),
            "__HW_SCALE_X__": f"{self.profile.scale_x:.5f}",
            "__HW_SCALE_Y__": f"{self.profile.scale_y:.5f}",
            "__HW_OFFSET_X__": f"{self.profile.offset_x_mm:.2f}",
            "__HW_OFFSET_Y__": f"{self.profile.offset_y_mm:.2f}",
            "__GLOSSARY_CSS__": self.glossary.generate_css(),
            "__TURB_FREQ__": f"{noise.turbulence_freq:.3f}",
            "__TURB_OCTAVES__": str(noise.turbulence_octaves),
            "__DISP_SCALE__": f"{noise.displacement_scale:.2f}",
            "__NOISE_SEED__": str(noise.seed),
            "__NOISE_SEED_1__": str(noise.seed + 1),
            "__NOISE_SEED_2__": str(noise.seed + 2),
            "__NOISE_SEED_7__": str(noise.seed + 7),
            "__HTML_BODY__": html_body,
            "__MOLDS_JSON__": json.dumps(molds_dict),
            "__PREVIEW_FLAG__": "true" if preview else "false",
            "__PREVIEW_PAGES_JSON__": json.dumps(model_b64_pages),
            "__NOISE_JSON__": json.dumps(dataclasses.asdict(noise)),
            "__APPLY_HW_CAL__": "true" if apply_hardware_calibration else "false",
        }

        html_out = template
        for token, value in replacements.items():
            html_out = html_out.replace(token, value)
        return html_out

    def compile(
        self,
        html_body: str,
        output_pdf: str,
        preview: bool = False,
        model_pdf: Optional[str] = None,
        html_only: bool = False,
        apply_hardware_calibration: bool = False,
    ) -> Union[str, CompileStats]:
        html_content = self._build_html(
            html_body=html_body,
            preview=preview,
            model_pdf=model_pdf,
            apply_hardware_calibration=apply_hardware_calibration,
        )

        tmp_dir = Path(tempfile.gettempdir()) / "md2cuaderno_render"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        temp_html = tmp_dir / f"cuaderno_render_{uuid.uuid4().hex[:8]}.html"
        temp_html.write_text(html_content, encoding="utf-8")

        if html_only:
            return str(temp_html)

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                try:
                    page = browser.new_page()
                    page.goto(temp_html.as_uri())
                    if self.profile.noise.enabled:
                        logger.info(
                            "InkNoiseEngine activo: intensidad=%s, seed=%s",
                            self.profile.noise.intensity,
                            self.profile.noise.seed,
                        )
                    page.wait_for_function("window.processFinished === true", timeout=180000)
                    # Brief settle for SVG filter paint
                    page.wait_for_timeout(350 if self.profile.noise.enabled else 150)

                    audit_report = page.evaluate("window.overflowAuditReport") or []
                    page_count = int(page.evaluate("document.querySelectorAll('.page').length"))

                    logger.info("Total de páginas generadas: %d", page_count)
                    if audit_report:
                        logger.warning("Se detectaron %d páginas con desbordes", len(audit_report))
                        for rep in audit_report:
                            logger.warning(
                                "  Página %s: V-Overflow=%spx, H-Overflow=%spx",
                                rep["page"],
                                rep["verticalOverflowPx"],
                                rep["horizontalOverflowPx"],
                            )
                    else:
                        logger.info("Auditoría CERO desbordes en las %d páginas.", page_count)

                    output_dir = os.path.dirname(output_pdf)
                    if output_dir:
                        os.makedirs(output_dir, exist_ok=True)

                    page.pdf(
                        path=output_pdf,
                        format="A4",
                        print_background=True,
                        margin={"top": 0, "bottom": 0, "left": 0, "right": 0},
                    )
                finally:
                    browser.close()
        finally:
            try:
                temp_html.unlink(missing_ok=True)
            except OSError:
                pass

        logger.info("PDF generado: %s", output_pdf)
        return CompileStats(output_pdf=output_pdf, page_count=page_count, overflow_report=audit_report)
