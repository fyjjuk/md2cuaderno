import http.client
import json
import threading
import unittest

import pymupdf

from md2cuaderno.calibration import (
    A4_HEIGHT_MM,
    A4_WIDTH_MM,
    UNIVERSAL_BOX_MM,
    compute_mold_calibration,
    generate_universal_calibration_pdf,
)
from md2cuaderno.studio.server import create_server


class TestUniversalCalibration(unittest.TestCase):
    def test_generate_universal_pdf_page_count_and_a4_size(self):
        for faces in (1, 2, 4):
            with self.subTest(faces=faces):
                pdf_bytes = generate_universal_calibration_pdf(num_faces=faces)
                self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
                doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
                try:
                    self.assertEqual(len(doc), faces)
                    rect = doc[0].rect
                    self.assertAlmostEqual(rect.width * 25.4 / 72.0, A4_WIDTH_MM, delta=0.2)
                    self.assertAlmostEqual(rect.height * 25.4 / 72.0, A4_HEIGHT_MM, delta=0.2)
                finally:
                    doc.close()

    def test_relative_calibration_cancels_printer_offset_and_scale(self):
        """Simulate a printer with 2% X shrink, 1.5% Y stretch and (+3mm, -2.5mm) feed offset,
        scanned at 150 DPI, and verify that compute_mold_calibration recovers the exact PDF coords."""
        scan_px_per_mm = 150.0 / 25.4
        img_w = A4_WIDTH_MM * scan_px_per_mm
        img_h = A4_HEIGHT_MM * scan_px_per_mm

        printer_scale_x = 0.98
        printer_scale_y = 1.015
        printer_dx_mm = 3.0
        printer_dy_mm = -2.5

        def pdf_mm_to_scan_px(x_mm: float, y_mm: float):
            phys_x = x_mm * printer_scale_x + printer_dx_mm
            phys_y = y_mm * printer_scale_y + printer_dy_mm
            return phys_x * scan_px_per_mm, phys_y * scan_px_per_mm

        # Printed universal box corners in scan pixels
        box_p1 = pdf_mm_to_scan_px(UNIVERSAL_BOX_MM["x1"], UNIVERSAL_BOX_MM["y1"])
        box_p2 = pdf_mm_to_scan_px(UNIVERSAL_BOX_MM["x2"], UNIVERSAL_BOX_MM["y2"])

        # True desired grid in PDF space: left=20mm, top=30mm, 30 cols x 40 rows of 5.5mm x 6.0mm
        # (meaning if PDF draws at x=20mm, printer lands it exactly on the grid's left border)
        true_left, true_top = 20.0, 30.0
        cols, rows = 30, 40
        col_w, row_h = 5.5, 6.0
        grid_p1 = pdf_mm_to_scan_px(true_left, true_top)
        grid_p2 = pdf_mm_to_scan_px(true_left + cols * col_w, true_top + rows * row_h)

        res = compute_mold_calibration(
            box_p1=box_p1,
            box_p2=box_p2,
            grid_p1=grid_p1,
            grid_p2=grid_p2,
            num_cols=cols,
            num_rows=rows,
            img_width_px=img_w,
            img_height_px=img_h,
            pad_cells=1,
            page_index=1,
        )
        mold = res["mold"]
        self.assertAlmostEqual(mold["col_width_mm"], col_w, places=2)
        self.assertAlmostEqual(mold["row_height_mm"], row_h, places=2)
        self.assertAlmostEqual(mold["left_mm"], true_left + col_w, places=2)
        self.assertAlmostEqual(mold["top_mm"], true_top + row_h, places=2)
        self.assertEqual(mold["num_cols"], cols - 2)
        self.assertEqual(mold["num_rows"], rows - 2)

    def test_studio_universal_pdf_and_compute_endpoints(self):
        server = create_server("127.0.0.1", 0)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request("GET", "/api/universal_calibration_pdf?faces=2")
            resp = conn.getresponse()
            body = resp.read()
            self.assertEqual(resp.status, 200)
            self.assertTrue(body.startswith(b"%PDF-"))

            payload = json.dumps({
                "box_p1": {"x": 550, "y": 985},
                "box_p2": {"x": 1550, "y": 1985},
                "grid_p1": {"x": 200, "y": 250},
                "grid_p2": {"x": 1900, "y": 2700},
                "num_cols": 28,
                "num_rows": 40,
                "pad_cells": 1,
                "img_width_px": 2100,
                "img_height_px": 2970,
                "page_index": 1,
            })
            conn.request("POST", "/api/compute_calibration", body=payload, headers={"Content-Type": "application/json"})
            resp2 = conn.getresponse()
            data2 = json.loads(resp2.read().decode("utf-8"))
            self.assertEqual(resp2.status, 200)
            self.assertIn("mold", data2)
            self.assertIn("hardware", data2)
            conn.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
