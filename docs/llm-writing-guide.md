# Guía de Formato Markdown para `md2cuaderno`

Esta guía describe la sintaxis soportada por `md2cuaderno` para redactar apuntes técnicos y matemáticos que se compilan en PDF manuscrito calibrado sobre cuaderno físico.

> **Nota de alcance**: `md2cuaderno` está orientado a apuntes manuscritos, matemáticas, tablas, gráficos, grafos, circuitos y diagramas Mermaid. Evita incluir bloques de código fuente extensos en los cuadernos.

## 1. Texto, Encabezados y Matemáticas

- `#`, `##`, `###`, `####`: encabezados en tinta roja alineados a la cuadrícula (`#` incluye subrayado a mano alzada).
- Párrafos normales, listas y tablas en tinta azul por defecto.
- Fórmulas KaTeX inline (`$...$` o `\(...\)`) y en bloque (`$$...$$` o `\[...\]`).

## 2. Sistema de Prefijos (Glosario)

Cualquier línea que inicie con un prefijo definido en `resources/profiles/glossary.json` adopta automáticamente su estilo:

| Prefijo | Uso recomendado | Estilo por defecto |
| :--- | :--- | :--- |
| `Def:` | Definiciones formales | Tinta negra |
| `Teo:` | Teoremas | Tinta negra |
| `Prop:` | Proposiciones / Propiedades | Tinta negra |
| `Ej:` | Ejemplos y ejercicios | Tinta verde |
| `Obs:` | Observaciones | Tinta roja |
| `Nota:` | Notas al margen | Tinta roja en cursiva |
| `Sol:` | Solución paso a paso | Tinta azul |
| `>>` | Texto destacado | Tinta roja (oculta `>>`) |
| `N:` / `V:` | Tinta negra / verde manual | Oculta el prefijo |

## 3. Gráficos 2D y 3D

### Sintaxis de imagen (`plot:`)
```markdown
![Parábola|width=55%,align=right](plot: y = x^2)
![Paraboloide|width=60%,align=center,3d=true](plot: z = 4 - x^2 - y^2)
```

### Sintaxis de bloque (` ```plot `)
````markdown
```plot
title: Hélice circular
expr: r(t) = (cos(t), sin(t), t)
3d: true
width: 60%
align: center
```
````

Opciones de disposición: `width` (`45%`, `80mm`, `220px`) y `align` (`center`, `left`, `right`, `inline`). Dos gráficos consecutivos con `align=inline` se agrupan automáticamente lado a lado.

## 4. Grafos, Circuitos y Mermaid

### Grafos (` ```graph ` / ` ```grafo `)
Los pesos definidos tras `:` se renderizan automáticamente en una **tabla legible al lado del grafo**:
````markdown
```graph
title: Grafo de ejemplo
layout: circular
directed: true
A -> B : 3
B -> C : 5
```
````

También se soportan diagramas de Hasse y bipartitos:
```markdown
![Diagrama de Hasse|width=48%,align=center](plot: hasse: 1-2, 1-3, 2-6, 3-6)
```

### Circuitos eléctricos (` ```circuit ` / ` ```circuito `)
Los nombres (`V1`, `R1`, `C1`) se dibujan en grande sobre el esquema y sus valores aparecen en una **tabla de componentes al lado**:
````markdown
```circuit
title: Circuito RC
V1 = source 5V up
R1 = resistor 10kΩ right
C1 = capacitor 100µF down
wire left
```
````

### Diagramas Mermaid (` ```mermaid `)
````markdown
```mermaid
flowchart LR
  A[Entrada MD] --> B[Parser] --> C[PDF Calibrado]
```
````

## 5. Compilación y Auditoría

```bash
md2cuaderno examples/showcase_capacidades.md -o showcase.pdf --preview
md2cuaderno audit examples/showcase_capacidades.md
md2cuaderno studio --port 1472
```
