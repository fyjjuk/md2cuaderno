"""Hardened local HTTP server for md2cuaderno Studio."""

from __future__ import annotations

import argparse
import atexit
import base64
import json
import logging
import os
import re
import shutil
import tempfile
import threading
import uuid
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional, Sequence
from urllib.parse import parse_qs, urlparse

import pymupdf

from ..calibration import (
    UNIVERSAL_BOX_MM,
    compute_mold_calibration,
    generate_universal_calibration_pdf,
)
from ..glossary import Glossary
from ..paths import (
    CALIBRATION_DIR,
    EXAMPLES_DIR,
    INPUT_DIR,
    PROFILES_DIR,
    PROJECT_ROOT,
    WEB_DIR,
    safe_resolve_under,
)
from ..pipeline import compile_markdown

logger = logging.getLogger(__name__)

MAX_REQUEST_BYTES = 5 * 1024 * 1024  # 5 MiB for JSON requests
MAX_SCAN_UPLOAD_BYTES = 80 * 1024 * 1024  # 80 MiB for scanned PDFs
MAX_CACHED_PDFS = 20
_COMPILE_SEMAPHORE = threading.Semaphore(2)
_CACHE_LOCK = threading.Lock()
_SAFE_PROFILE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")

TMP_DIR = Path(tempfile.mkdtemp(prefix="md2cuaderno_studio_"))
WEB_BUILDS_DIR = TMP_DIR / "web_builds"
WEB_BUILDS_DIR.mkdir(parents=True, exist_ok=True)
PDF_CACHE: "OrderedDict[str, Path]" = OrderedDict()

atexit.register(lambda: shutil.rmtree(TMP_DIR, ignore_errors=True))


def _store_pdf_in_cache(pid: str, pdf_path: Path) -> None:
    with _CACHE_LOCK:
        PDF_CACHE[pid] = pdf_path
        PDF_CACHE.move_to_end(pid)
        while len(PDF_CACHE) > MAX_CACHED_PDFS:
            _, old_path = PDF_CACHE.popitem(last=False)
            try:
                old_path.unlink(missing_ok=True)
            except OSError:
                pass


def _get_pdf_from_cache(pid: str) -> Optional[Path]:
    with _CACHE_LOCK:
        path = PDF_CACHE.get(pid)
        if path is not None:
            PDF_CACHE.move_to_end(pid)
        return path


def _resolve_input_markdown(requested: str) -> Path:
    """Resolve an input markdown file strictly inside input/ or examples/."""
    last_err: Optional[Exception] = None
    for base in (INPUT_DIR, EXAMPLES_DIR):
        try:
            candidate = safe_resolve_under(base, requested, allowed_suffixes=(".md",))
            if candidate.exists():
                return candidate
        except ValueError as exc:
            last_err = exc
    if last_err is not None:
        raise last_err
    raise FileNotFoundError(f"Markdown file not found: {requested}")


def _list_relative_files(directory: Path, pattern: str, exclude_names: set[str] | None = None) -> list[str]:
    if not directory.exists():
        return []
    excluded = exclude_names or set()
    results = []
    for p in sorted(directory.glob(pattern)):
        if p.is_file() and p.name not in excluded:
            try:
                results.append(str(p.relative_to(PROJECT_ROOT)))
            except ValueError:
                results.append(str(p))
    return results


class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        logger.debug("%s - %s", self.address_string(), format % args)

    def _send_json(self, data, status: int = 200) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self, max_bytes: int = MAX_REQUEST_BYTES):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise ValueError("Invalid Content-Length") from exc
        if length < 0 or length > max_bytes:
            raise ValueError("Request payload too large")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)

        if parsed.path == "/":
            index_path = WEB_DIR / "index.html"
            if not index_path.exists():
                self._send_json({"error": "Web UI not found"}, 404)
                return
            body = index_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        elif parsed.path == "/api/inputs":
            files = _list_relative_files(INPUT_DIR, "*.md") + _list_relative_files(EXAMPLES_DIR, "*.md")
            self._send_json(files)

        elif parsed.path == "/api/input_content":
            req = qs.get("file", [""])[0]
            try:
                target = _resolve_input_markdown(req)
                self._send_json({"content": target.read_text(encoding="utf-8")})
            except ValueError as exc:
                self._send_json({"error": str(exc)}, 403)
            except FileNotFoundError:
                self._send_json({"error": "File not found"}, 404)

        elif parsed.path == "/api/profiles":
            files = _list_relative_files(PROFILES_DIR, "*.json", exclude_names={"glossary.json"})
            self._send_json(files)

        elif parsed.path == "/api/profile":
            req = qs.get("file", ["profiles/justus_2caras.json"])[0]
            try:
                target = safe_resolve_under(PROFILES_DIR, req, allowed_suffixes=(".json",))
                if not target.exists():
                    self._send_json({"error": "Profile not found"}, 404)
                    return
                self._send_json(json.loads(target.read_text(encoding="utf-8")))
            except ValueError as exc:
                self._send_json({"error": str(exc)}, 403)

        elif parsed.path == "/api/calibrations":
            self._send_json(_list_relative_files(CALIBRATION_DIR, "*.pdf"))

        elif parsed.path == "/api/universal_calibration_pdf":
            try:
                faces = max(1, min(8, int(qs.get("faces", ["2"])[0])))
            except ValueError:
                faces = 2
            pdf_bytes = generate_universal_calibration_pdf(num_faces=faces)
            filename = f"md2cuaderno_ajuste_universal_{faces}caras.pdf"
            self.send_response(200)
            self.send_header("Content-Type", "application/pdf")
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(pdf_bytes)))
            self.end_headers()
            self.wfile.write(pdf_bytes)

        elif parsed.path == "/api/universal_box_spec":
            self._send_json(UNIVERSAL_BOX_MM)

        elif parsed.path == "/api/calibration_info":
            req = qs.get("file", [""])[0]
            try:
                target = safe_resolve_under(CALIBRATION_DIR, req, allowed_suffixes=(".pdf",))
                if not target.exists():
                    self._send_json({"error": "Calibration PDF not found"}, 404)
                    return
                doc = pymupdf.open(str(target))
                try:
                    pages = [
                        {
                            "page": i + 1,
                            "width_mm": round(pg.rect.width * 25.4 / 72.0, 2),
                            "height_mm": round(pg.rect.height * 25.4 / 72.0, 2),
                        }
                        for i, pg in enumerate(doc)
                    ]
                finally:
                    doc.close()
                self._send_json({"file": req, "num_pages": len(pages), "pages": pages})
            except ValueError as exc:
                self._send_json({"error": str(exc)}, 403)

        elif parsed.path == "/api/calibration_page":
            req = qs.get("file", [""])[0]
            try:
                p_num = int(qs.get("page", ["1"])[0])
                target = safe_resolve_under(CALIBRATION_DIR, req, allowed_suffixes=(".pdf",))
                if not target.exists():
                    self._send_json({"error": "PDF not found"}, 404)
                    return
                doc = pymupdf.open(str(target))
                try:
                    idx = max(0, min(len(doc) - 1, p_num - 1))
                    png_bytes = doc[idx].get_pixmap(dpi=150).tobytes("png")
                finally:
                    doc.close()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(png_bytes)))
                self.end_headers()
                self.wfile.write(png_bytes)
            except ValueError as exc:
                self._send_json({"error": str(exc)}, 403)

        elif parsed.path == "/api/glossary":
            g = Glossary(str(PROFILES_DIR / "glossary.json"))
            self._send_json(
                {
                    "defaults": g.defaults,
                    "prefixes": [
                        {
                            "prefix": r.prefix,
                            "name": r.name,
                            "color": r.color,
                            "border_left": r.border_left,
                            "bold_prefix": r.bold_prefix,
                            "strip_prefix": r.strip_prefix,
                            "italic": r.italic,
                            "underline": r.underline,
                        }
                        for r in g.rules
                    ],
                }
            )

        elif parsed.path == "/api/pdf":
            pid = qs.get("id", [""])[0]
            pdf_path = _get_pdf_from_cache(pid) if re.match(r"^[a-f0-9]{10}$", pid) else None
            if pdf_path and pdf_path.exists():
                data = pdf_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "application/pdf")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                self._send_json({"error": "PDF not found"}, 404)

        else:
            self._send_json({"error": "Not found"}, 404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path == "/api/upload_scan":
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > MAX_SCAN_UPLOAD_BYTES:
                    self._send_json({"error": "Archivo demasiado grande (máx. 80 MB) o vacío"}, 400)
                    return
                content_type = self.headers.get("Content-Type", "")
                if "application/json" in content_type:
                    payload = json.loads(self.rfile.read(length).decode("utf-8"))
                    raw_name = str(payload.get("filename", "escaneo_calibracion.pdf"))
                    pdf_bytes = base64.b64decode(payload.get("data_b64", ""))
                else:
                    raw_name = self.headers.get("X-Filename", "escaneo_calibracion.pdf")
                    pdf_bytes = self.rfile.read(length)

                if not pdf_bytes.startswith(b"%PDF-"):
                    self._send_json({"error": "El archivo subido no es un PDF válido"}, 400)
                    return

                stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(raw_name).stem).strip("_") or f"scan_{uuid.uuid4().hex[:6]}"
                CALIBRATION_DIR.mkdir(parents=True, exist_ok=True)
                target = CALIBRATION_DIR / f"{stem}.pdf"
                target.write_bytes(pdf_bytes)
                rel = str(target.relative_to(PROJECT_ROOT))
                self._send_json({"ok": True, "file": rel})
            except Exception as exc:
                self._send_json({"error": str(exc)}, 400)
            return

        try:
            data = self._read_json()
        except ValueError as exc:
            self._send_json({"error": str(exc)}, 400)
            return

        if parsed.path == "/api/compute_calibration":
            try:
                res = compute_mold_calibration(
                    box_p1=(float(data["box_p1"]["x"]), float(data["box_p1"]["y"])),
                    box_p2=(float(data["box_p2"]["x"]), float(data["box_p2"]["y"])),
                    grid_p1=(float(data["grid_p1"]["x"]), float(data["grid_p1"]["y"])),
                    grid_p2=(float(data["grid_p2"]["x"]), float(data["grid_p2"]["y"])),
                    num_cols=int(data["num_cols"]),
                    num_rows=int(data["num_rows"]),
                    img_width_px=float(data.get("img_width_px", 0)),
                    img_height_px=float(data.get("img_height_px", 0)),
                    pad_cells=int(data.get("pad_cells", 1)),
                    page_index=int(data.get("page_index", 1)),
                    nominal_cell_mm=float(data["nominal_cell_mm"]) if data.get("nominal_cell_mm") else None,
                )
                self._send_json(res)
            except Exception as exc:
                self._send_json({"error": str(exc)}, 400)
            return

        if parsed.path == "/api/save_new_profile":
            raw_id = str(data.get("profile_id", "nuevo_perfil")).strip().replace(" ", "_")
            if raw_id.endswith(".json"):
                raw_id = raw_id[:-5]
            if not _SAFE_PROFILE_ID_RE.match(raw_id):
                self._send_json({"error": "Invalid profile_id (use letters, digits, _ or -)"}, 400)
                return

            out_path = PROFILES_DIR / f"{raw_id}.json"
            model_pdf = str(data.get("model_pdf", ""))
            hw_in = data.get("hardware_calibration") or {}
            hw_offset = hw_in.get("print_offset_mm") or {}
            profile_obj = {
                "profile_name": str(data.get("profile_name", raw_id)),
                "paper_type": str(data.get("paper_type", "cuadriculado_custom")),
                "model_pdf": model_pdf,
                "hardware_calibration": {
                    "source_file": os.path.basename(model_pdf),
                    "resolution_dpi": int(hw_in.get("resolution_dpi", 300)),
                    "scale_x": float(hw_in.get("scale_x", 1.0)),
                    "scale_y": float(hw_in.get("scale_y", 1.0)),
                    "pixels_per_mm_x": float(hw_in.get("px_per_mm_x", hw_in.get("pixels_per_mm_x", 11.81))),
                    "pixels_per_mm_y": float(hw_in.get("px_per_mm_y", hw_in.get("pixels_per_mm_y", 11.81))),
                    "print_offset_mm": {
                        "x": float(hw_offset.get("x", 0.0)),
                        "y": float(hw_offset.get("y", 0.0)),
                    },
                    "printer_min_non_printable_margin_mm": 4.0,
                },
                "colorimetry": {
                    "best_match": {
                        "blue": {"ink_blue_hex": "#1e3a8a"},
                        "red": {"ink_red_hex": "#dc2626"},
                        "black": {"ink_black_hex": "#111827"},
                        "green": {"ink_green_hex": "#15803d"},
                    }
                },
                "typography": {
                    "handwriting_font": "Reenie Beanie",
                    "local_font_paths": {
                        "regular": "resources/fonts/ReenieBeanie-Regular.ttf",
                        "caveat": "resources/fonts/Caveat-VariableFont_wght.ttf",
                    },
                },
                "handwriting_noise": {"enabled": True, "intensity": "medium", "seed": 42},
                "page_molds": data.get("page_molds", {}),
            }
            PROFILES_DIR.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(profile_obj, indent=2, ensure_ascii=False), encoding="utf-8")
            self._send_json({"ok": True, "path": str(out_path.relative_to(PROJECT_ROOT))})

        elif parsed.path == "/api/glossary":
            glossary_path = PROFILES_DIR / "glossary.json"
            g = Glossary(None)
            g.glossary_path = str(glossary_path)
            tmp_payload = json.dumps(data, ensure_ascii=False)
            tmp_file = TMP_DIR / f"glossary_{uuid.uuid4().hex[:8]}.json"
            tmp_file.write_text(tmp_payload, encoding="utf-8")
            try:
                g.load(str(tmp_file))
                g.save(str(glossary_path))
            finally:
                tmp_file.unlink(missing_ok=True)
            self._send_json({"ok": True})

        elif parsed.path == "/api/compile":
            req_profile = str(data.get("profile", "profiles/justus_2caras.json"))
            try:
                profile_target = safe_resolve_under(PROFILES_DIR, req_profile, allowed_suffixes=(".json",))
            except ValueError as exc:
                self._send_json({"error": str(exc)}, 403)
                return

            if not _COMPILE_SEMAPHORE.acquire(timeout=30):
                self._send_json({"error": "Server busy compiling other documents, retry shortly"}, 503)
                return

            try:
                pid = uuid.uuid4().hex[:10]
                out_pdf = WEB_BUILDS_DIR / f"{pid}.pdf"
                res = compile_markdown(
                    markdown_text=str(data.get("markdown", "")),
                    output_pdf=str(out_pdf),
                    profile_path=str(profile_target),
                    glossary_path=str(PROFILES_DIR / "glossary.json"),
                    plot_engine_name=str(data.get("plot_engine", "notebook")),
                    preview=bool(data.get("preview", False)),
                    noise_intensity=str(data.get("noise_intensity", "medium")),
                    apply_hardware_calibration=bool(data.get("hw_calibrate", False)),
                )
                _store_pdf_in_cache(pid, out_pdf)
                self._send_json({
                    "pdf_id": pid,
                    "page_count": res.page_count,
                    "elapsed_ms": res.elapsed_ms,
                    "overflow_count": len(res.overflow_report),
                })
            except Exception as exc:
                logger.exception("Compilation failed")
                self._send_json({"error": str(exc)}, 500)
            finally:
                _COMPILE_SEMAPHORE.release()

        else:
            self._send_json({"error": "Not found"}, 404)


def create_server(host: str = "127.0.0.1", port: int = 1472) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), StudioHandler)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="md2cuaderno Studio Web App")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=1472)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="==> %(message)s")
    server = create_server(args.host, args.port)
    print(f"md2cuaderno Studio running at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
