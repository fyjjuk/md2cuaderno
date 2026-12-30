# Showcase Integral de Capacidades — md2cuaderno

Documento de demostración que ejercita **tipografía manuscrita**, *cursiva*, ruido físico de tinta, subrayado a mano alzada, prefijos cromáticos, fórmulas KaTeX, gráficos 2D/3D dinámicos, grafos con tabla de pesos, circuitos eléctricos con tabla de componentes, diagramas Mermaid y tablas alineadas a la cuadrícula.

## 1. Jerarquía de Títulos y Formato

### Subtítulo nivel 3 (H3)

#### Subtítulo nivel 4 (H4)

Texto normal en tinta azul con **énfasis atenuado**, *énfasis en cursiva* y ***combinado*** sobre las líneas de la cuadrícula.

> Cita en bloque (blockquote): en un cuaderno real no hay negritas sintéticas gruesas ni líneas perfectamente rectas.
> Segunda línea de la cita con fórmula inline heredando tinta negra: $a^2 + b^2 = c^2$.

## 2. Glosario de Prefijos Arbitrarios

Def: Una función $f : D \subset \mathbb{R}^2 \to \mathbb{R}$ es integrable si el límite de sus sumas de Riemann existe.

Teo: (Fubini) Si $f$ es continua en el rectángulo $D = [a, b] \times [c, d]$, las integrales iteradas coinciden.

Prop: Linealidad: $\iint_D (af + bg)\,dA = a\iint_D f\,dA + b\iint_D g\,dA$.

Ej: Calcular $\int_0^1 \int_0^x (x + y)\,dy\,dx$.

Sol: $\int_0^1 \left[xy + \frac{y^2}{2}\right]_0^x dx = \int_0^1 \frac{3}{2}x^2\,dx = \frac{1}{2}$.

Obs: Verificar siempre si conviene integrar primero en $x$ ($R_y$) o en $y$ ($R_x$).

Nota: El prefijo `Nota:` se renderiza en cursiva roja para comentarios al margen.

>> Línea destacada con `>>` (oculta el prefijo y escribe en tinta roja).

N: Línea directa en tinta negra con prefijo `N:`.

V: Línea directa en tinta verde con prefijo `V:`.

## 3. Listas y Tablas Acopladas a la Cuadrícula

- Elemento A
- Elemento B con subelementos:
  - Subelemento B.1
  - Subelemento B.2
- Elemento C

1. Primer paso: graficar la región $D$.
2. Segundo paso: hallar intersecciones.
3. Tercer paso: evaluar la integral iterada.

| Prefijo | Tinta | Uso Principal |
| :--- | :--- | :--- |
| `Def:` | Negra | Definiciones formales |
| `Ej:` | Verde | Enunciados de ejercicios |
| `Sol:` | Azul | Desarrollo paso a paso |
| `Obs:` | Roja | Advertencias y observaciones |

## 4. Ecuaciones KaTeX Avanzadas

Inline: $e^{i\pi} + 1 = 0$ y también \( \nabla f = (f_x, f_y) \).

Sistema por partes (`cases`):

$$ f(x, y) = \begin{cases} \dfrac{\operatorname{sen}(x^3 + y^3)}{x^2 + y^2}, & (x, y) \neq (0, 0) \\ 0, & (x, y) = (0, 0) \end{cases} $$

Matriz y Jacobiano (`aligned`):

$$ \begin{aligned} J(x, y) &= \begin{vmatrix} \frac{\partial u}{\partial x} & \frac{\partial u}{\partial y} \\ \frac{\partial v}{\partial x} & \frac{\partial v}{\partial y} \end{vmatrix} = \begin{vmatrix} -1 & 1 \\ 1 & 1 \end{vmatrix} = -2 \\ |J(u, v)| &= \frac{1}{|J(x, y)|} = \frac{1}{2} \end{aligned} $$

## 5. Gráficos 2D, Polares y 3D Dinámicos

Dos gráficos 2D colocados lado a lado (`align=inline`):

![Parábola y = -x^2 en [-2, 2]|width=46%,align=inline](plot: y = -x^2)
![Cardioide polar r = 1 - cos(theta)|width=46%,align=inline](plot: r = 1 - cos(theta))

Gráficos 3D con proyección oblicua de cuaderno (ejes X azul, Y rojo, Z verde):

![Hélice espacial|width=46%,align=inline,3d=true](plot: r(t) = (cos(t), sin(t), 0.35*t))
![Silla de montar z = x^2 - y^2|width=46%,align=inline,3d=true](plot: z = x^2 - y^2)

## 6. Grafos Discretos y Circuitos Eléctricos

```graph
title: Grafo dirigido ponderado
layout: circular
A -> B : 4
B -> C : 2
C -> D : 5
D -> A : 3
A -> C : 7
```

![Diagrama de Hasse (divisibilidad)|width=48%,align=center](plot: hasse: 1-2, 1-3, 2-6, 3-6, 2-4, 4-12, 6-12)

```circuit
title: Circuito RLC en serie
V1 = source 12V up
R1 = resistor 100Ω right
L1 = inductor 10mH right
C1 = capacitor 47µF down
wire left
wire left
```

## 7. Diagramas Mermaid (Estilo Hand-Drawn Offline)

```mermaid
flowchart LR
    A["Markdown (.md)"] --> B["MarkdownParser"]
    B --> C["KaTeX + Plots"]
    C --> D["NotebookCompiler"]
    D --> E["PDF Calibrado"]
```

```mermaid
sequenceDiagram
    participant U as Usuario
    participant P as Parser
    participant C as Compiler
    U->>P: Archivo .md
    P->>C: HTML + gráficos
    C-->>U: PDF manuscrito
```
