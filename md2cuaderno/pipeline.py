"""Unified compilation and HTML audit pipeline shared by CLI, Studio Web, and tools."""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from playwright.sync_api import sync_playwright

from .compiler import CompileStats, NotebookCompiler
from .config import NotebookProfile
from .glossary import Glossary
from .parser import MarkdownParser
from .plot_engine import create_plot_engine

logger = logging.getLogger(__name__)


@dataclass
class CompileResult:
    output_pdf: str
    page_count: int
    overflow_report: List[Dict[str, Any]] = field(default_factory=list)
    elapsed_ms: int = 0


def compile_markdown(
    markdown_text: str,
    output_pdf: str,
    profile_path: str = "resources/profiles/justus_2caras.json",
    glossary_path: str = "resources/profiles/glossary.json",
    plot_engine_name: str = "notebook",
    preview: bool = False,
    noise_intensity: Optional[str] = None,
    plots_cache_dir: str = "generated_plots",
    use_cache: bool = True,
    apply_hardware_calibration: bool = False,
) -> CompileResult:
    """End-to-end compilation from Markdown text to calibrated PDF."""
    t0 = time.perf_counter()

    profile = NotebookProfile(profile_path)
    if noise_intensity is not None:
        profile.set_noise_intensity(noise_intensity)

    plot_engine = create_plot_engine(plot_engine_name, profile)
    glossary = Glossary(glossary_path)

    parser = MarkdownParser(
        plot_engine=plot_engine,
        plots_cache_dir=plots_cache_dir,
        glossary=glossary,
        use_cache=use_cache,
    )
    html_body = parser.parse(markdown_text)

    compiler = NotebookCompiler(profile=profile, glossary=glossary)
    stats = compiler.compile(
        html_body=html_body,
        output_pdf=output_pdf,
        preview=preview,
        model_pdf=profile.model_pdf,
        apply_hardware_calibration=apply_hardware_calibration,
    )
    elapsed_ms = int((time.perf_counter() - t0) * 1000)

    if isinstance(stats, CompileStats):
        return CompileResult(
            output_pdf=stats.output_pdf,
            page_count=stats.page_count,
            overflow_report=stats.overflow_report,
            elapsed_ms=elapsed_ms,
        )
    return CompileResult(output_pdf=output_pdf, page_count=0, elapsed_ms=elapsed_ms)


AUDIT_JS = r"""() => {
  const issues = [];
  const pages = document.querySelectorAll('.page');

  pages.forEach((pg, idx) => {
    const pNum = idx + 1;
    const pRect = pg.getBoundingClientRect();
    const cs = window.getComputedStyle(pg);
    const padB = parseFloat(cs.paddingBottom) || 0;
    const padR = parseFloat(cs.paddingRight) || 0;
    const maxBottom = pRect.bottom - padB + 2;
    const maxRight = pRect.right - padR + 2;

    if (pg.scrollHeight > pg.clientHeight + 2 || pg.scrollWidth > pg.clientWidth + 2) {
      issues.push({
        page: pNum,
        type: 'PAGE_OVERFLOW',
        detail: `scrollHeight=${pg.scrollHeight} vs clientHeight=${pg.clientHeight}, scrollWidth=${pg.scrollWidth} vs clientWidth=${pg.clientWidth}`
      });
    }

    pg.querySelectorAll('.katex-error').forEach(err => {
      issues.push({
        page: pNum,
        type: 'KATEX_ERROR',
        detail: (err.getAttribute('title') || err.textContent || '').trim().slice(0, 140)
      });
    });

    const walker = document.createTreeWalker(pg, NodeFilter.SHOW_TEXT, null);
    let node;
    while ((node = walker.nextNode())) {
      if (node.parentElement && node.parentElement.closest('.katex, script, style, pre, code')) continue;
      const txt = node.nodeValue || '';
      if (txt.includes('$$') || txt.includes('\\[') || txt.includes('\\]') || txt.includes('MATHBLOCKPLACEHOLDER') || /\\(?:frac|vec|left|right|operatorname|quad|le|ge)\b/.test(txt)) {
        issues.push({ page: pNum, type: 'UNRENDERED_MATH', detail: txt.trim().slice(0, 140) });
      }
      if (txt.includes('(plot:') || (txt.includes('![') && txt.includes('plot:'))) {
        issues.push({ page: pNum, type: 'UNPARSED_PLOT', detail: txt.trim().slice(0, 140) });
      }
      if (/\$[^$\n]{2,}\$/.test(txt)) {
        issues.push({ page: pNum, type: 'UNRENDERED_INLINE_MATH', detail: txt.trim().slice(0, 140) });
      }
    }

    pg.querySelectorAll('img').forEach(img => {
      if (!img.complete || img.naturalWidth === 0) {
        issues.push({ page: pNum, type: 'BROKEN_IMAGE', detail: img.getAttribute('alt') || 'img' });
      }
    });

    Array.from(pg.children).forEach(ch => {
      const r = ch.getBoundingClientRect();
      if (r.width === 0 && r.height === 0) return;
      if (r.bottom > maxBottom) {
        issues.push({
          page: pNum,
          type: 'BOTTOM_CLIP',
          detail: `<${ch.tagName.toLowerCase()} class="${ch.className}"> bottom=${Math.round(r.bottom - maxBottom)}px past margin`
        });
      }
      if (r.right > maxRight) {
        issues.push({
          page: pNum,
          type: 'RIGHT_CLIP',
          detail: `<${ch.tagName.toLowerCase()} class="${ch.className}"> right=${Math.round(r.right - maxRight)}px past margin`
        });
      }
    });

    const floats = pg.querySelectorAll('.plot-align-left, .plot-align-right');
    const blocks = pg.querySelectorAll('.katex-display, table, .grafico-box');
    floats.forEach(fl => {
      const fr = fl.getBoundingClientRect();
      blocks.forEach(bl => {
        if (bl === fl || fl.contains(bl) || bl.contains(fl)) return;
        const br = bl.getBoundingClientRect();
        const overlapX = Math.max(0, Math.min(fr.right, br.right) - Math.max(fr.left, br.left));
        const overlapY = Math.max(0, Math.min(fr.bottom, br.bottom) - Math.max(fr.top, br.top));
        if (overlapX > 4 && overlapY > 4) {
          issues.push({
            page: pNum,
            type: 'FLOAT_OVERLAP',
            detail: `Plot "${fl.querySelector('img')?.alt || ''}" overlaps <${bl.tagName.toLowerCase()}>`
          });
        }
      });
    });

    if ((pg.textContent || '').trim().length === 0 && pg.querySelectorAll('img').length === 0) {
      issues.push({ page: pNum, type: 'EMPTY_PAGE', detail: 'Página vacía' });
    }
  });

  return { totalPages: pages.length, issues };
}"""


def audit_markdown(
    markdown_text: str,
    profile_path: str = "resources/profiles/justus_2caras.json",
    glossary_path: str = "resources/profiles/glossary.json",
    plot_engine_name: str = "notebook",
    plots_cache_dir: str = "generated_plots",
) -> Dict[str, Any]:
    """Render Markdown to temporary HTML and audit KaTeX, images, overlaps, and overflows."""
    profile = NotebookProfile(profile_path)
    glossary = Glossary(glossary_path)
    eng = create_plot_engine(plot_engine_name, profile)
    html_body = MarkdownParser(eng, plots_cache_dir, glossary=glossary).parse(markdown_text)
    compiler = NotebookCompiler(profile, glossary=glossary)
    html_path = str(compiler.compile(html_body=html_body, output_pdf="", preview=False, html_only=True))

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                page.goto(f"file://{os.path.abspath(html_path)}")
                page.wait_for_function("window.processFinished === true", timeout=180000)
                page.wait_for_timeout(300)
                return page.evaluate(AUDIT_JS)
            finally:
                browser.close()
    finally:
        try:
            os.remove(html_path)
        except OSError:
            pass
