"""Universal calibration PDF generator and relative box-to-grid calibration math."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

import pymupdf

# A4 physical dimensions in millimeters
A4_WIDTH_MM = 210.0
A4_HEIGHT_MM = 297.0
MM_TO_PT = 72.0 / 25.4

# Exact position & size of the Universal Calibration Box in the generated A4 PDF (mm).
# Centered horizontally (55..155 mm = 100 mm) and vertically (98.5..198.5 mm = 100 mm).
UNIVERSAL_BOX_MM = {
    "x1": 55.0,
    "y1": 98.5,
    "x2": 155.0,
    "y2": 198.5,
    "width": 100.0,
    "height": 100.0,
}


def _pt(mm: float) -> float:
    return mm * MM_TO_PT


def generate_universal_calibration_pdf(num_faces: int = 2, output_path: Optional[str] = None) -> bytes:
    """Generate a vector-accurate A4 universal calibration PDF with *num_faces* pages.

    Each page contains:
    - Exact 100.0 mm x 100.0 mm green calibration square at (55, 98.5) -> (155, 198.5) mm
    - High-contrast red crosshair targets at Top-Left (A) and Bottom-Right (B)
    - Millimeter rulers on all four margins
    - Clear page/face label ("CARA k DE N") and 100% scale print instructions
    """
    faces = max(1, min(8, int(num_faces)))
    doc = pymupdf.open()

    w_pt = _pt(A4_WIDTH_MM)
    h_pt = _pt(A4_HEIGHT_MM)

    bx1, by1 = UNIVERSAL_BOX_MM["x1"], UNIVERSAL_BOX_MM["y1"]
    bx2, by2 = UNIVERSAL_BOX_MM["x2"], UNIVERSAL_BOX_MM["y2"]

    green = (0.08, 0.55, 0.24)
    red = (0.86, 0.15, 0.15)
    navy = (0.12, 0.23, 0.54)
    slate = (0.35, 0.42, 0.52)
    light = (0.78, 0.83, 0.90)

    for face in range(1, faces + 1):
        page = doc.new_page(width=w_pt, height=h_pt)
        shape = page.new_shape()

        # Subtle millimeter border ticks (top/bottom/left/right)
        for x in range(10, 205, 5):
            tick = 4.5 if x % 10 == 0 else 2.5
            col = slate if x % 10 == 0 else light
            shape.draw_line(pymupdf.Point(_pt(x), 0), pymupdf.Point(_pt(x), _pt(tick)))
            shape.finish(color=col, width=0.5 if x % 10 == 0 else 0.3)
            shape.draw_line(pymupdf.Point(_pt(x), h_pt), pymupdf.Point(_pt(x), h_pt - _pt(tick)))
            shape.finish(color=col, width=0.5 if x % 10 == 0 else 0.3)

        for y in range(10, 290, 5):
            tick = 4.5 if y % 10 == 0 else 2.5
            col = slate if y % 10 == 0 else light
            shape.draw_line(pymupdf.Point(0, _pt(y)), pymupdf.Point(_pt(tick), _pt(y)))
            shape.finish(color=col, width=0.5 if y % 10 == 0 else 0.3)
            shape.draw_line(pymupdf.Point(w_pt, _pt(y)), pymupdf.Point(w_pt - _pt(tick), _pt(y)))
            shape.finish(color=col, width=0.5 if y % 10 == 0 else 0.3)

        # Header banner
        header_rect = pymupdf.Rect(_pt(30), _pt(18), _pt(180), _pt(38))
        shape.draw_rect(header_rect)
        shape.finish(color=navy, fill=(0.96, 0.98, 1.0), width=0.9)

        # Universal 100mm x 100mm calibration square
        box_rect = pymupdf.Rect(_pt(bx1), _pt(by1), _pt(bx2), _pt(by2))
        shape.draw_rect(box_rect)
        shape.finish(color=green, width=1.6)

        # Inner dashed center crosshair of the 100x100 box
        cx, cy = (bx1 + bx2) / 2.0, (by1 + by2) / 2.0
        shape.draw_line(pymupdf.Point(_pt(cx - 8), _pt(cy)), pymupdf.Point(_pt(cx + 8), _pt(cy)))
        shape.finish(color=green, width=0.6)
        shape.draw_line(pymupdf.Point(_pt(cx), _pt(cy - 8)), pymupdf.Point(_pt(cx), _pt(cy + 8)))
        shape.finish(color=green, width=0.6)

        # High-precision corner targets at A (top-left) and B (bottom-right)
        for tx, ty in ((bx1, by1), (bx2, by2)):
            arm = 6.0
            shape.draw_line(pymupdf.Point(_pt(tx - arm), _pt(ty)), pymupdf.Point(_pt(tx + arm), _pt(ty)))
            shape.finish(color=red, width=1.2)
            shape.draw_line(pymupdf.Point(_pt(tx), _pt(ty - arm)), pymupdf.Point(_pt(tx), _pt(ty + arm)))
            shape.finish(color=red, width=1.2)
            shape.draw_circle(pymupdf.Point(_pt(tx), _pt(ty)), _pt(2.2))
            shape.finish(color=red, width=0.9)

        # Footer instructions box
        footer_rect = pymupdf.Rect(_pt(25), _pt(252), _pt(185), _pt(276))
        shape.draw_rect(footer_rect)
        shape.finish(color=slate, fill=(0.98, 0.98, 0.99), width=0.7)

        shape.commit()

        # Text labels
        face_hint = ""
        if faces == 2:
            face_hint = " (ANVERSO / FRENTE)" if face == 1 else " (REVERSO / VUELTA)"
        page.insert_textbox(
            pymupdf.Rect(_pt(32), _pt(20), _pt(178), _pt(29)),
            f"HOJA DE AJUSTE UNIVERSAL - CARA {face} DE {faces}{face_hint}",
            fontsize=11,
            fontname="helv",
            color=navy,
            align=1,
        )
        page.insert_textbox(
            pymupdf.Rect(_pt(32), _pt(29), _pt(178), _pt(37)),
            "IMPRIMIR A ESCALA 100% (SIN AJUSTAR A PÁGINA) SOBRE TUS HOJAS DE CUADERNO",
            fontsize=8.2,
            fontname="helv",
            color=red,
            align=1,
        )

        # Corner target labels A and B (clear of the 6mm crosshair arms)
        page.insert_text(
            pymupdf.Point(_pt(bx1 - 12), _pt(by1 - 7.8)),
            "A (55, 98.5)",
            fontsize=8.5,
            fontname="helv",
            color=red,
        )
        page.insert_text(
            pymupdf.Point(_pt(bx2 - 14), _pt(by2 + 10.0)),
            "B (155, 198.5)",
            fontsize=8.5,
            fontname="helv",
            color=red,
        )

        # Box interior text
        page.insert_textbox(
            pymupdf.Rect(_pt(bx1 + 4), _pt(by1 + 10), _pt(bx2 - 4), _pt(by1 + 26)),
            "CUADRO DE AJUSTE UNIVERSAL\nEXACTAMENTE 100.0 mm × 100.0 mm",
            fontsize=9.5,
            fontname="helv",
            color=green,
            align=1,
        )
        page.insert_textbox(
            pymupdf.Rect(_pt(bx1 + 4), _pt(by2 - 22), _pt(bx2 - 4), _pt(by2 - 6)),
            "En el Studio Web haz clic en las miras rojas A y B\ny luego en las esquinas de la cuadrícula de tu hoja.",
            fontsize=7.8,
            fontname="helv",
            color=slate,
            align=1,
        )

        # Footer steps
        page.insert_textbox(
            pymupdf.Rect(_pt(28), _pt(254), _pt(182), _pt(275)),
            "PASOS: 1) Imprime estas páginas a escala 100% en tus hojas reales del cuaderno.  "
            "2) Escanea las hojas impresas en un PDF (en orden Cara 1..N).  "
            "3) Sube el escaneo en md2cuaderno Studio y marca A, B y los bordes de tu cuadrícula.",
            fontsize=8.0,
            fontname="helv",
            color=slate,
            align=1,
        )

    pdf_bytes = doc.tobytes(deflate=True)
    doc.close()

    if output_path:
        with open(output_path, "wb") as fp:
            fp.write(pdf_bytes)

    return pdf_bytes


@dataclass
class CalibrationPoint:
    x: float
    y: float


def compute_mold_calibration(
    box_p1: Tuple[float, float],
    box_p2: Tuple[float, float],
    grid_p1: Tuple[float, float],
    grid_p2: Tuple[float, float],
    num_cols: int,
    num_rows: int,
    img_width_px: float,
    img_height_px: float,
    pad_cells: int = 1,
    page_index: int = 1,
    nominal_cell_mm: Optional[float] = None,
) -> Dict[str, Any]:
    """Calibrate a single notebook face using the relative mapping between
    the printed Universal Box (A->B = 100x100 mm) and the real paper grid.

    Because both the printed box and the physical notebook grid are measured in
    the exact same scanned image, mapping grid pixels into the digital PDF
    coordinate frame defined by the printed box automatically cancels printer
    feed offsets and print/scan scaling distortions.
    """
    bx1_px, by1_px = min(box_p1[0], box_p2[0]), min(box_p1[1], box_p2[1])
    bx2_px, by2_px = max(box_p1[0], box_p2[0]), max(box_p1[1], box_p2[1])
    gx1_px, gy1_px = min(grid_p1[0], grid_p2[0]), min(grid_p1[1], grid_p2[1])
    gy2_px = max(grid_p1[1], grid_p2[1])
    gx2_px = max(grid_p1[0], grid_p2[0])

    box_w_px = bx2_px - bx1_px
    box_h_px = by2_px - by1_px
    if box_w_px <= 10 or box_h_px <= 10:
        raise ValueError("El cuadro de ajuste universal seleccionado es demasiado pequeño.")

    grid_w_px = gx2_px - gx1_px
    grid_h_px = gy2_px - gy1_px
    if grid_w_px <= 10 or grid_h_px <= 10:
        raise ValueError("La parrilla seleccionada es demasiado pequeña.")

    cols = max(1, int(num_cols))
    rows = max(1, int(num_rows))
    pad = max(0, int(pad_cells))
    if cols <= 2 * pad or rows <= 2 * pad:
        raise ValueError("El margen interno en celdas es demasiado grande para las filas/columnas seleccionadas.")

    # Scale of the printed coordinate system inside the scanned image (px per PDF-mm)
    px_per_mm_x = box_w_px / UNIVERSAL_BOX_MM["width"]
    px_per_mm_y = box_h_px / UNIVERSAL_BOX_MM["height"]

    # Map any scan pixel (x, y) to the exact PDF coordinate (mm) that lands on that physical spot
    def to_pdf_x_mm(px: float) -> float:
        return UNIVERSAL_BOX_MM["x1"] + (px - bx1_px) / px_per_mm_x

    def to_pdf_y_mm(py: float) -> float:
        return UNIVERSAL_BOX_MM["y1"] + (py - by1_px) / px_per_mm_y

    grid_left_pdf = to_pdf_x_mm(gx1_px)
    grid_right_pdf = to_pdf_x_mm(gx2_px)
    grid_top_pdf = to_pdf_y_mm(gy1_px)
    grid_bottom_pdf = to_pdf_y_mm(gy2_px)

    col_w_mm = (grid_right_pdf - grid_left_pdf) / cols
    row_h_mm = (grid_bottom_pdf - grid_top_pdf) / rows

    # Apply inner safety padding in cells
    usable_cols = cols - 2 * pad
    usable_rows = rows - 2 * pad
    left_mm = grid_left_pdf + pad * col_w_mm
    right_mm = A4_WIDTH_MM - (grid_right_pdf - pad * col_w_mm)
    top_mm = grid_top_pdf + pad * row_h_mm
    bottom_mm = A4_HEIGHT_MM - (grid_bottom_pdf - pad * row_h_mm)

    # Diagnostic hardware metrics: compare printed box against scan image geometry (assuming A4 scan)
    scan_px_per_mm_x = img_width_px / A4_WIDTH_MM if img_width_px > 0 else px_per_mm_x
    scan_px_per_mm_y = img_height_px / A4_HEIGHT_MM if img_height_px > 0 else px_per_mm_y

    if nominal_cell_mm and nominal_cell_mm > 0:
        # If user knows physical cell size (e.g. 5mm or 6mm), exact printer scale is cell_pdf / cell_real
        scale_x = col_w_mm / nominal_cell_mm
        scale_y = row_h_mm / nominal_cell_mm
    else:
        scale_x = px_per_mm_x / scan_px_per_mm_x if scan_px_per_mm_x > 0 else 1.0
        scale_y = px_per_mm_y / scan_px_per_mm_y if scan_px_per_mm_y > 0 else 1.0

    # Offset of printed box top-left relative to ideal A4 position in the scan
    measured_box_x1_mm = bx1_px / scan_px_per_mm_x if scan_px_per_mm_x > 0 else UNIVERSAL_BOX_MM["x1"]
    measured_box_y1_mm = by1_px / scan_px_per_mm_y if scan_px_per_mm_y > 0 else UNIVERSAL_BOX_MM["y1"]
    offset_x_mm = measured_box_x1_mm - UNIVERSAL_BOX_MM["x1"]
    offset_y_mm = measured_box_y1_mm - UNIVERSAL_BOX_MM["y1"]

    return {
        "mold": {
            "page_index": int(page_index),
            "top_mm": round(top_mm, 2),
            "bottom_mm": round(bottom_mm, 2),
            "left_mm": round(left_mm, 2),
            "right_mm": round(right_mm, 2),
            "row_height_mm": round(row_h_mm, 3),
            "col_width_mm": round(col_w_mm, 3),
            "grid_width_mm": round(usable_cols * col_w_mm, 2),
            "grid_height_mm": round(usable_rows * row_h_mm, 2),
            "num_rows": usable_rows,
            "num_cols": usable_cols,
        },
        "hardware": {
            "px_per_mm_x": round(px_per_mm_x, 3),
            "px_per_mm_y": round(px_per_mm_y, 3),
            "scale_x": round(scale_x, 5),
            "scale_y": round(scale_y, 5),
            "print_offset_mm": {
                "x": round(offset_x_mm, 2),
                "y": round(offset_y_mm, 2),
            },
        },
    }
