import base64
import os
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

OUTPUT_PDF = "calibracion_regla_color.pdf"
_FONT_PATH = Path(__file__).resolve().parent.parent / "fonts" / "Caveat-VariableFont_wght.ttf"
_FONT_B64 = base64.b64encode(_FONT_PATH.read_bytes()).decode("utf-8") if _FONT_PATH.exists() else ""

# Definición de los 10 tonos azul bolígrafo requeridos
BLUE_COLORS = [
    ("#0f172a", "B1"),
    ("#1e3a8a", "B2"),
    ("#1d4ed8", "B3"),
    ("#1e40af", "B4"),
    ("#172554", "B5"),
    ("#2563eb", "B6"),
    ("#1b365d", "B7"),
    ("#003366", "B8"),
    ("#191970", "B9"),
    ("#2b4c7e", "B10"),
]

# Definición de los 10 tonos rojo bolígrafo requeridos
RED_COLORS = [
    ("#7f1d1d", "R1"),
    ("#991b1b", "R2"),
    ("#b91c1c", "R3"),
    ("#dc2626", "R4"),
    ("#881337", "R5"),
    ("#a61c1c", "R6"),
    ("#c0392b", "R7"),
    ("#8b0000", "R8"),
    ("#b22222", "R9"),
    ("#9b111e", "R10"),
]

def generate_svg_rulers(page_type):
    # page_type: 1 -> "PÁGINA 1 — MOLDE A (Equivalente a Págs. 1 y 4)"
    #            2 -> "PÁGINA 2 — MOLDE B (Equivalente a Págs. 2 y 3 - Desplazada arriba)"
    svg_elements = []

    # 1. Rejilla tenue de fondo cada 10mm
    for x in range(10, 210, 10):
        svg_elements.append(f'<line x1="{x}" y1="0" x2="{x}" y2="297" stroke="#e2e8f0" stroke-width="0.15" stroke-dasharray="1,2" />')
    for y in range(10, 297, 10):
        svg_elements.append(f'<line x1="0" y1="{y}" x2="210" y2="{y}" stroke="#e2e8f0" stroke-width="0.15" stroke-dasharray="1,2" />')

    # 2. Regla Superior (Top): marcas hacia abajo
    for x in range(0, 211):
        if x % 10 == 0:
            h = 5.0
            svg_elements.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{h}" stroke="#0f172a" stroke-width="0.25" />')
            # Evitar colisionar con esquinas
            if 0 < x < 210:
                svg_elements.append(f'<text x="{x}" y="{h + 2.2}" font-size="1.9" font-family="Arial, sans-serif" text-anchor="middle" fill="#0f172a">{x}</text>')
        elif x % 5 == 0:
            h = 3.5
            svg_elements.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{h}" stroke="#475569" stroke-width="0.18" />')
        else:
            h = 2.0
            svg_elements.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{h}" stroke="#94a3b8" stroke-width="0.1" />')

    # 3. Regla Inferior (Bottom): marcas hacia arriba
    for x in range(0, 211):
        if x % 10 == 0:
            h = 5.0
            svg_elements.append(f'<line x1="{x}" y1="297" x2="{x}" y2="{297 - h}" stroke="#0f172a" stroke-width="0.25" />')
            if 0 < x < 210:
                svg_elements.append(f'<text x="{x}" y="{297 - h - 1.0}" font-size="1.9" font-family="Arial, sans-serif" text-anchor="middle" fill="#0f172a">{x}</text>')
        elif x % 5 == 0:
            h = 3.5
            svg_elements.append(f'<line x1="{x}" y1="297" x2="{x}" y2="{297 - h}" stroke="#475569" stroke-width="0.18" />')
        else:
            h = 2.0
            svg_elements.append(f'<line x1="{x}" y1="297" x2="{x}" y2="{297 - h}" stroke="#94a3b8" stroke-width="0.1" />')

    # 4. Regla Izquierda (Left): marcas hacia derecha
    for y in range(0, 298):
        if y % 10 == 0:
            w = 5.0
            svg_elements.append(f'<line x1="0" y1="{y}" x2="{w}" y2="{y}" stroke="#0f172a" stroke-width="0.25" />')
            # Omitir 10 y 290 para no solapar con marcas rojas de esquina (0,0) y (0,297)
            if 10 < y < 290:
                svg_elements.append(f'<text x="{w + 1.0}" y="{y + 0.7}" font-size="1.9" font-family="Arial, sans-serif" text-anchor="start" fill="#0f172a">{y}</text>')
        elif y % 5 == 0:
            w = 3.5
            svg_elements.append(f'<line x1="0" y1="{y}" x2="{w}" y2="{y}" stroke="#475569" stroke-width="0.18" />')
        else:
            w = 2.0
            svg_elements.append(f'<line x1="0" y1="{y}" x2="{w}" y2="{y}" stroke="#94a3b8" stroke-width="0.1" />')

    # 5. Regla Derecha (Right): marcas hacia izquierda
    for y in range(0, 298):
        if y % 10 == 0:
            w = 5.0
            svg_elements.append(f'<line x1="210" y1="{y}" x2="{210 - w}" y2="{y}" stroke="#0f172a" stroke-width="0.25" />')
            if 10 < y < 290:
                svg_elements.append(f'<text x="{210 - w - 1.0}" y="{y + 0.7}" font-size="1.9" font-family="Arial, sans-serif" text-anchor="end" fill="#0f172a">{y}</text>')
        elif y % 5 == 0:
            w = 3.5
            svg_elements.append(f'<line x1="210" y1="{y}" x2="{210 - w}" y2="{y}" stroke="#475569" stroke-width="0.18" />')
        else:
            w = 2.0
            svg_elements.append(f'<line x1="210" y1="{y}" x2="{210 - w}" y2="{y}" stroke="#94a3b8" stroke-width="0.1" />')

    # Coordenadas exactas de origen y esquinas limpias
    svg_elements.append(f'<text x="6.5" y="4.5" font-size="2.0" font-weight="bold" font-family="monospace" fill="#dc2626">(0, 0)</text>')
    svg_elements.append(f'<text x="203.5" y="4.5" font-size="2.0" font-weight="bold" font-family="monospace" text-anchor="end" fill="#dc2626">(210, 0)</text>')
    svg_elements.append(f'<text x="6.5" y="294.5" font-size="2.0" font-weight="bold" font-family="monospace" fill="#dc2626">(0, 297)</text>')
    svg_elements.append(f'<text x="203.5" y="294.5" font-size="2.0" font-weight="bold" font-family="monospace" text-anchor="end" fill="#dc2626">(210, 297)</text>')

    # 6. Cuadro verde central de control de exactamente 100.0mm x 100.0mm
    # A4 centro: x=105, y=148.5 -> x = 55.0 a 155.0, y = 98.5 a 198.5
    box_x = 55.0
    box_y = 98.5
    box_w = 100.0
    box_h = 100.0

    svg_elements.append(f'<rect x="{box_x}" y="{box_y}" width="{box_w}" height="{box_h}" fill="none" stroke="#16a34a" stroke-width="0.7" />')
    
    # Marcas de esquina reforzadas
    k_len = 4.0
    svg_elements.append(f'<line x1="{box_x}" y1="{box_y}" x2="{box_x + k_len}" y2="{box_y}" stroke="#16a34a" stroke-width="1.2" />')
    svg_elements.append(f'<line x1="{box_x}" y1="{box_y}" x2="{box_x}" y2="{box_y + k_len}" stroke="#16a34a" stroke-width="1.2" />')
    svg_elements.append(f'<line x1="{box_x + box_w}" y1="{box_y}" x2="{box_x + box_w - k_len}" y2="{box_y}" stroke="#16a34a" stroke-width="1.2" />')
    svg_elements.append(f'<line x1="{box_x + box_w}" y1="{box_y}" x2="{box_x + box_w}" y2="{box_y + k_len}" stroke="#16a34a" stroke-width="1.2" />')
    svg_elements.append(f'<line x1="{box_x}" y1="{box_y + box_h}" x2="{box_x + k_len}" y2="{box_y + box_h}" stroke="#16a34a" stroke-width="1.2" />')
    svg_elements.append(f'<line x1="{box_x}" y1="{box_y + box_h}" x2="{box_x}" y2="{box_y + box_h - k_len}" stroke="#16a34a" stroke-width="1.2" />')
    svg_elements.append(f'<line x1="{box_x + box_w}" y1="{box_y + box_h}" x2="{box_x + box_w - k_len}" y2="{box_y + box_h}" stroke="#16a34a" stroke-width="1.2" />')
    svg_elements.append(f'<line x1="{box_x + box_w}" y1="{box_y + box_h}" x2="{box_x + box_w}" y2="{box_y + box_h - k_len}" stroke="#16a34a" stroke-width="1.2" />')

    # Texto superior dentro del cuadro verde
    svg_elements.append(f'<text x="105" y="{box_y + 4.5}" font-size="2.6" font-weight="bold" font-family="Arial, sans-serif" text-anchor="middle" fill="#15803d">CONTROL DE ESCALA: EXACTAMENTE 100.0 mm × 100.0 mm</text>')
    svg_elements.append(f'<text x="105" y="{box_y + 8.2}" font-size="2.3" font-weight="bold" font-family="Arial, sans-serif" text-anchor="middle" fill="#dc2626">IMPRIMIR A ESCALA 100%</text>')
    svg_elements.append(f'<text x="105" y="{box_y + 11.2}" font-size="1.7" font-family="Arial, sans-serif" text-anchor="middle" fill="#64748b">(Verificar con regla física: este cuadro debe medir 10.0 cm × 10.0 cm exactos)</text>')

    # 7. Cabecera con título del molde
    if page_type == 1:
        title_text = "PÁGINA 1 — MOLDE A (Equivalente a Págs. 1 y 4)"
        desc_text = "Hoja de Calibración Física de Dimensiones y Colorimetría — Molde Estándar"
    else:
        title_text = "PÁGINA 2 — MOLDE B (Equivalente a Págs. 2 y 3 - Desplazada arriba)"
        desc_text = "Hoja de Calibración Física de Dimensiones — Molde Reverso (Cuadrícula desplazada hacia arriba)"

    svg_elements.append(f'<rect x="25" y="16" width="160" height="15" fill="#f8fafc" stroke="#3b82f6" stroke-width="0.5" rx="2" />')
    svg_elements.append(f'<text x="105" y="22.5" font-size="3.8" font-weight="bold" font-family="Arial, sans-serif" text-anchor="middle" fill="#1e3a8a">{title_text}</text>')
    svg_elements.append(f'<text x="105" y="27.5" font-size="2.3" font-family="Arial, sans-serif" text-anchor="middle" fill="#64748b">{desc_text}</text>')

    # 8. Contenido de Colorimetría (SOLO EN PÁGINA 1)
    if page_type == 1:
        # Fila Azul: 10 muestras B1-B10 distribuidas holgadamente
        # Fila 1: B1 a B5 en y_pos = 120.0
        # Fila 2: B6 a B10 en y_pos = 138.0 (+18.0mm de separación vertical)
        svg_elements.append(f'<text x="58" y="115.5" font-size="2.3" font-weight="bold" font-family="Arial, sans-serif" fill="#1e3a8a">FILA AZUL: 10 TONOS BOLÍGRAFO (B1 a B10)</text>')
        
        for i, (col, code) in enumerate(BLUE_COLORS):
            row = 0 if i < 5 else 1
            col_idx = i if i < 5 else i - 5
            x_pos = 58.0 + col_idx * 13.0
            y_pos = 119.5 + row * 17.5
            
            # Etiqueta B1-B10 arriba del bloque
            svg_elements.append(f'<text x="{x_pos + 4}" y="{y_pos - 1.2}" font-size="2.0" font-weight="bold" font-family="Arial, sans-serif" text-anchor="middle" fill="#0f172a">{code}</text>')
            # Bloque sólido de exactamente 8mm x 8mm
            svg_elements.append(f'<rect x="{x_pos}" y="{y_pos}" width="8" height="8" fill="{col}" stroke="#0f172a" stroke-width="0.1" />')
            # Texto f(x)=x² debajo del bloque
            svg_elements.append(f'<text x="{x_pos + 4}" y="{y_pos + 11.2}" font-size="2.4" font-family="Patrick Hand, Caveat, cursive, sans-serif" text-anchor="middle" fill="{col}">f(x)=x²</text>')
            # Código hexadecimal debajo de la fórmula
            svg_elements.append(f'<text x="{x_pos + 4}" y="{y_pos + 13.5}" font-size="1.3" font-family="monospace" text-anchor="middle" fill="#64748b">{col}</text>')

        # Recuadro vacío de 25mm x 15mm con borde punteado a la derecha de la fila azul
        box_scratch_blue_x = 125.0
        box_scratch_blue_y = 123.0
        svg_elements.append(f'<rect x="{box_scratch_blue_x}" y="{box_scratch_blue_y}" width="25" height="15" fill="#fdfdfd" stroke="#1e3a8a" stroke-width="0.35" stroke-dasharray="1.5,1.5" />')
        for gx in range(5, 25, 5):
            svg_elements.append(f'<line x1="{box_scratch_blue_x + gx}" y1="{box_scratch_blue_y}" x2="{box_scratch_blue_x + gx}" y2="{box_scratch_blue_y + 15}" stroke="#bfdbfe" stroke-width="0.12" />')
        for gy in range(5, 15, 5):
            svg_elements.append(f'<line x1="{box_scratch_blue_x}" y1="{box_scratch_blue_y + gy}" x2="{box_scratch_blue_x + 25}" y2="{box_scratch_blue_y + gy}" stroke="#bfdbfe" stroke-width="0.12" />')
        
        svg_elements.append(f'<text x="{box_scratch_blue_x + 12.5}" y="{box_scratch_blue_y + 18.5}" font-size="1.4" font-weight="bold" font-family="Arial, sans-serif" text-anchor="middle" fill="#1e3a8a">AZUL: pintar cuadro 5x5mm + escribir</text>')

        # Línea divisoria tenue
        svg_elements.append(f'<line x1="58" y1="154.5" x2="152" y2="154.5" stroke="#cbd5e1" stroke-width="0.25" stroke-dasharray="2,2" />')

        # Fila Rojo: 10 muestras R1-R10 distribuidas holgadamente
        # Fila 1: R1 a R5 en y_pos = 160.5
        # Fila 2: R6 a R10 en y_pos = 178.0
        svg_elements.append(f'<text x="58" y="158.0" font-size="2.3" font-weight="bold" font-family="Arial, sans-serif" fill="#b91c1c">FILA ROJO: 10 TONOS BOLÍGRAFO (R1 a R10)</text>')

        for i, (col, code) in enumerate(RED_COLORS):
            row = 0 if i < 5 else 1
            col_idx = i if i < 5 else i - 5
            x_pos = 58.0 + col_idx * 13.0
            y_pos = 162.0 + row * 17.5
            
            # Etiqueta R1-R10 arriba del bloque
            svg_elements.append(f'<text x="{x_pos + 4}" y="{y_pos - 1.2}" font-size="2.0" font-weight="bold" font-family="Arial, sans-serif" text-anchor="middle" fill="#0f172a">{code}</text>')
            # Bloque sólido de exactamente 8mm x 8mm
            svg_elements.append(f'<rect x="{x_pos}" y="{y_pos}" width="8" height="8" fill="{col}" stroke="#0f172a" stroke-width="0.1" />')
            # Texto "Teorema" debajo del bloque
            svg_elements.append(f'<text x="{x_pos + 4}" y="{y_pos + 11.2}" font-size="2.4" font-weight="bold" font-family="Patrick Hand, Caveat, cursive, sans-serif" text-anchor="middle" fill="{col}">Teorema</text>')
            # Código hexadecimal de referencia
            svg_elements.append(f'<text x="{x_pos + 4}" y="{y_pos + 13.5}" font-size="1.3" font-family="monospace" text-anchor="middle" fill="#64748b">{col}</text>')

        # Recuadro vacío de 25mm x 15mm con borde punteado a la derecha de la fila roja
        box_scratch_red_x = 125.0
        box_scratch_red_y = 165.5
        svg_elements.append(f'<rect x="{box_scratch_red_x}" y="{box_scratch_red_y}" width="25" height="15" fill="#fdfdfd" stroke="#b91c1c" stroke-width="0.35" stroke-dasharray="1.5,1.5" />')
        for gx in range(5, 25, 5):
            svg_elements.append(f'<line x1="{box_scratch_red_x + gx}" y1="{box_scratch_red_y}" x2="{box_scratch_red_x + gx}" y2="{box_scratch_red_y + 15}" stroke="#fecaca" stroke-width="0.12" />')
        for gy in range(5, 15, 5):
            svg_elements.append(f'<line x1="{box_scratch_red_x}" y1="{box_scratch_red_y + gy}" x2="{box_scratch_red_x + 25}" y2="{box_scratch_red_y + gy}" stroke="#fecaca" stroke-width="0.12" />')

        svg_elements.append(f'<text x="{box_scratch_red_x + 12.5}" y="{box_scratch_red_y + 18.5}" font-size="1.4" font-weight="bold" font-family="Arial, sans-serif" text-anchor="middle" fill="#b91c1c">ROJO: pintar cuadro 5x5mm + escribir</text>')

        # Pie del cuadro de control
        svg_elements.append(f'<text x="105" y="196.5" font-size="1.6" font-family="Arial, sans-serif" text-anchor="middle" fill="#64748b">Instrucción: pintar los recuadros con el bolígrafo físico y comparar visualmente con B1-B10 y R1-R10</text>')

    else:
        # Página 2 (MOLDE B)
        svg_elements.append(f'<rect x="60" y="118" width="90" height="66" fill="#f8fafc" stroke="#64748b" stroke-width="0.3" rx="2" />')
        svg_elements.append(f'<text x="105" y="126" font-size="2.8" font-weight="bold" font-family="Arial, sans-serif" text-anchor="middle" fill="#1e3a8a">GUÍA DE ALINEACIÓN — MOLDE B</text>')
        svg_elements.append(f'<text x="105" y="132" font-size="2.1" font-family="Arial, sans-serif" text-anchor="middle" fill="#334155">• Este reverso corresponde a las páginas 2 y 3 del ciclo físico de 4 páginas.</text>')
        svg_elements.append(f'<text x="105" y="138" font-size="2.1" font-family="Arial, sans-serif" text-anchor="middle" fill="#334155">• La cuadrícula se encuentra desplazada verticalmente hacia arriba.</text>')
        svg_elements.append(f'<text x="105" y="144" font-size="2.1" font-family="Arial, sans-serif" text-anchor="middle" fill="#334155">• Utilice las reglas milimetradas de los 4 bordes para medir el desfase (Δx, Δy).</text>')
        
        # Cotas de referencia
        svg_elements.append(f'<line x1="75" y1="153" x2="135" y2="153" stroke="#16a34a" stroke-width="0.35" />')
        svg_elements.append(f'<polygon points="75,153 78,152 78,154" fill="#16a34a" />')
        svg_elements.append(f'<polygon points="135,153 132,152 132,154" fill="#16a34a" />')
        svg_elements.append(f'<text x="105" y="151.2" font-size="1.9" font-family="Arial, sans-serif" text-anchor="middle" fill="#16a34a">Ancho de control: 100.0 mm</text>')
        
        svg_elements.append(f'<line x1="105" y1="156" x2="105" y2="173" stroke="#16a34a" stroke-width="0.35" />')
        svg_elements.append(f'<polygon points="105,156 104,159 106,159" fill="#16a34a" />')
        svg_elements.append(f'<polygon points="105,173 104,170 106,170" fill="#16a34a" />')
        svg_elements.append(f'<text x="108" y="165.5" font-size="1.9" font-family="Arial, sans-serif" text-anchor="start" fill="#16a34a">Alto de control: 100.0 mm</text>')
        
        svg_elements.append(f'<text x="105" y="179.5" font-size="1.8" font-style="italic" font-family="Arial, sans-serif" text-anchor="middle" fill="#64748b">Anotar mediciones de bordes directamente sobre esta hoja impresa</text>')

    # 10. Leyenda explicativa en la parte inferior
    svg_elements.append(f'<rect x="25" y="268" width="160" height="17" fill="#ffffff" stroke="#94a3b8" stroke-width="0.4" rx="1.5" />')
    svg_elements.append(f'<text x="105" y="273" font-size="2.2" font-weight="bold" font-family="Arial, sans-serif" text-anchor="middle" fill="#0f172a">NOTAS PARA LA CALIBRACIÓN FÍSICA</text>')
    svg_elements.append(f'<text x="105" y="277.5" font-size="1.8" font-family="Arial, sans-serif" text-anchor="middle" fill="#475569">1. Al colocar la hoja sobre el cuaderno a contraluz o medir con regla, verificar desalineaciones en X e Y respecto a los bordes.</text>')
    svg_elements.append(f'<text x="105" y="281.5" font-size="1.8" font-family="Arial, sans-serif" text-anchor="middle" fill="#475569">2. La precisión de estas reglas es matemática (1mm = 1.0mm exacto en el espacio vectorial del PDF).</text>')

    return "".join(svg_elements)

html_content = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<style>
  {f"@font-face {{ font-family: 'Caveat'; src: url('data:font/truetype;charset=utf-8;base64,{_FONT_B64}') format('truetype'); }}" if _FONT_B64 else ""}
  @page {{
    size: 210mm 297mm;
    margin: 0;
  }}
  * {{
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }}
  html, body {{
    margin: 0;
    padding: 0;
    width: 210mm;
    height: 297mm;
    background: #ffffff;
  }}
  .page {{
    width: 210mm;
    height: 297mm;
    page-break-after: always;
    break-after: page;
    position: relative;
    overflow: hidden;
  }}
  svg {{
    display: block;
    width: 210mm;
    height: 297mm;
  }}
</style>
</head>
<body>
  <div class="page">
    <svg viewBox="0 0 210 297" xmlns="http://www.w3.org/2000/svg">
      {generate_svg_rulers(1)}
    </svg>
  </div>
  <div class="page">
    <svg viewBox="0 0 210 297" xmlns="http://www.w3.org/2000/svg">
      {generate_svg_rulers(2)}
    </svg>
  </div>
</body>
</html>"""

def main() -> None:
    with tempfile.TemporaryDirectory(prefix="md2cuaderno_cal_") as tmp_dir:
        tmp_html = Path(tmp_dir) / "calibracion_template.html"
        tmp_html.write_text(html_content, encoding="utf-8")
        print("Plantilla de calibración generada. Iniciando renderizado con Playwright...")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page()
                page.goto(tmp_html.as_uri())
                page.wait_for_timeout(500)
                page.pdf(
                    path=OUTPUT_PDF,
                    format="A4",
                    print_background=True,
                    margin={"top": "0mm", "bottom": "0mm", "left": "0mm", "right": "0mm"},
                )
            finally:
                browser.close()
    print(f"Éxito: Archivo generado: {OUTPUT_PDF}")


if __name__ == "__main__":
    main()
