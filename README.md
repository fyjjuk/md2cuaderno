# md2cuaderno

Convierte documentos **Markdown** técnicos y matemáticos (KaTeX, gráficos 2D/3D, grafos, circuitos eléctricos y diagramas Mermaid) en **PDFs manuscritos calibrados milimétricamente** para imprimirse sobre hojas físicas de cuadernos cuadriculados o rayados.

## Características Principales

- **Alineación física a la cuadrícula**: perfiles JSON autocontenidos (`resources/profiles/*.json`) con múltiples moldes por ciclo (2 caras anverso/reverso o 4 caras), acoplamiento de altura de renglón y calibración de hardware opcional (`--hw-calibrate`).
- **Estética manuscrita realista**: tipografía `Reenie Beanie` + fallback `Caveat` tanto en texto como en fórmulas KaTeX, subrayado a mano alzada en títulos `H1`, atenuación sutil de negritas/encabezados de tabla y motor determinista de ruido físico de tinta (`InkNoiseEngine`).
- **Gráficos y diagramas 100% offline**:
  - **Gráficos 2D/3D dinámicos**: funciones explícitas, paramétricas, polares y superficies evaluadas de forma segura vía AST (`safe_eval.py`, sin `eval()`), con motores `notebook`, `xkcd` y `clean`.
  - **Grafos discretos** (` ```graph ` / ` ```grafo `) y diagramas de Hasse/bipartitos: los pesos de las aristas se muestran automáticamente en una **tabla legible al lado del grafo**.
  - **Circuitos eléctricos** (` ```circuit ` / ` ```circuito `) con SchemDraw: los identificadores (`V1`, `R1`, `L1`, `C1`) se dibujan en grande y sus valores se presentan en una **tabla de componentes al lado del circuito**.
  - **Diagramas Mermaid** (` ```mermaid `) renderizados offline con estilo `handDrawn`.
- **Glosario configurable de prefijos** (`resources/profiles/glossary.json`): asigna tintas y estilos automáticamente a prefijos como `Def:`, `Teo:`, `Prop:`, `Ej:`, `Obs:`, `Sol:`, `>>`.
- **Studio Web + Calibrador Interactivo**: interfaz web local para calibrar escaneos de hojas haciendo clic en esquinas, editar Markdown con vista previa PDF y gestionar prefijos.
- **Auditoría visual automatizada**: comando `md2cuaderno audit` para detectar errores de KaTeX, imágenes rotas, solapamientos y desbordes antes de imprimir.

> **Alcance**: `md2cuaderno` está diseñado para apuntes manuscritos, matemáticas, tablas, gráficos y diagramas. No ofrece formato especial para bloques de código fuente.

---

## Instalación

Requiere **Python 3.11+**.

```bash
# 1. Clonar el repositorio
git clone https://github.com/fyjjuk/md2cuaderno.git
cd md2cuaderno

# 2. Crear entorno virtual e instalar en modo editable
uv venv
uv pip install -e ".[dev]"

# 3. Instalar navegador Chromium para Playwright
.venv/bin/playwright install chromium
```

---

## Ejemplos de Uso

### 1. Compilar un apunte a PDF (CLI)

```bash
# Impresión pura (fondo blanco/transparente listo para imprimir sobre tu cuaderno)
.venv/bin/md2cuaderno examples/showcase_capacidades.md -o showcase.pdf

# Vista previa superponiendo el escaneo calibrado del cuaderno al fondo
.venv/bin/md2cuaderno examples/showcase_capacidades.md \
  -o showcase_preview.pdf \
  --profile resources/profiles/justus_2caras.json \
  --plot-engine notebook \
  --noise-intensity medium \
  --preview

# Aplicar compensación de escala/desfase físico de tu impresora al imprimir
.venv/bin/md2cuaderno examples/demo_cuaderno.md -o demo_impresion.pdf --hw-calibrate
```

También puede ejecutarse como módulo (`python -m md2cuaderno ...`).

### 2. Auditar un documento antes de imprimir

Detecta errores de sintaxis KaTeX, desbordes de página, imágenes rotas o solapamientos sin generar PDF:

```bash
.venv/bin/md2cuaderno audit examples/showcase_capacidades.md
```

### 3. Abrir el Calibrador y Studio Web

```bash
.venv/bin/md2cuaderno studio --port 1472
# o bien:
.venv/bin/md2cuaderno-studio --port 1472
```

Abre `http://127.0.0.1:1472` en tu navegador para:
1. **Crear Perfil (Esquinas)**: calibra cualquier hoja escaneada colocando tu PDF en `calibracion/` y marcando dos esquinas de la cuadrícula.
2. **Compilador**: edita Markdown y visualiza el PDF compilado en tiempo real.
3. **Glosario de Prefijos**: personaliza prefijos y colores de tinta.

### 4. Generar el PDF Universal de Ajuste y Calibrar un Perfil

Puedes crear un perfil calibrado para cualquier cuaderno e impresora siguiendo el asistente visual en Studio (`md2cuaderno studio`) o generando primero el PDF Universal desde la terminal:

```bash
.venv/bin/md2cuaderno calibrate-sheet --faces 2 -o ajuste_universal.pdf
```

Consulta el tutorial completo paso a paso en [docs/calibracion-perfil.md](docs/calibracion-perfil.md).

---

## Ejemplos de Sintaxis Markdown

### Prefijos de tinta y matemáticas KaTeX
```markdown
# Integrales Dobles

Def: Sea $f : D \subset \mathbb{R}^2 \to \mathbb{R}$ continua en $D$.

Ej: Calcular $\int_0^1 \int_0^x (x + y)\,dy\,dx$.

Sol:
$$ \int_0^1 \left[xy + \frac{y^2}{2}\right]_0^x dx = \frac{1}{2} $$
```

### Gráficos 2D y 3D lado a lado
```markdown
![Parábola|width=46%,align=inline](plot: y = -x^2)
![Silla de montar|width=46%,align=inline,3d=true](plot: z = x^2 - y^2)
```

### Grafo ponderado (genera tabla de pesos al lado)
````markdown
```graph
title: Grafo dirigido ponderado
layout: circular
A -> B : 4
B -> C : 2
C -> A : 7
```
````

### Circuito eléctrico (genera tabla de componentes al lado)
````markdown
```circuit
title: Circuito RLC en serie
V1 = source 12V up
R1 = resistor 100Ω right
L1 = inductor 10mH right
C1 = capacitor 47µF down
wire left
wire left
```
````

Consulta la guía completa de redacción en [docs/llm-writing-guide.md](docs/llm-writing-guide.md) y los documentos de ejemplo en [examples/](examples/).

---

## Opciones de la CLI

| Opción | Por defecto | Descripción |
| :--- | :--- | :--- |
| `-o`, `--output` | `Cuaderno - Impresion.pdf` | Ruta del PDF de salida. |
| `--profile` | `resources/profiles/justus_2caras.json` | Perfil JSON de geometría y colorimetría del cuaderno. |
| `--glossary` | `resources/profiles/glossary.json` | Archivo JSON con reglas de prefijos. |
| `--plot-engine` | `notebook` | Motor gráfico: `notebook`, `xkcd` o `clean`. |
| `--noise-intensity` | *(del perfil)* | Sobrescribe el ruido de tinta: `off`, `low`, `medium`, `high`. |
| `--preview` | `False` | Superpone el escaneo del cuaderno (`model_pdf`) al fondo. |
| `--hw-calibrate` | `False` | Aplica `scale_x`/`scale_y` y `print_offset_mm` en modo impresión. |
| `--no-cache` | `False` | Regenera gráficos ignorando la caché local (`generated_plots/`). |

---

## Estructura del Proyecto

```text
md2cuaderno/
├── md2cuaderno/          # Paquete Python (CLI, pipeline, parser, compiler, plot_engine, studio)
├── resources/            # Recursos agrupados
│   ├── assets/           # KaTeX y Mermaid offline
│   ├── fonts/            # Tipografías manuscritas (.ttf)
│   ├── profiles/         # Perfiles físicos JSON y glossary.json
│   ├── web/              # Frontend del Studio & Calibrador
│   └── calibration/      # Generador de hoja de calibración física
├── examples/             # Documentos Markdown de demostración
├── docs/                 # Guía de redacción Markdown
└── tests/                # Suite de pruebas unitarias y de seguridad
```

## Desarrollo y Pruebas

```bash
.venv/bin/python -m unittest discover -s tests -v
```

## Licencia

Distribuido bajo licencia [MIT](LICENSE).
