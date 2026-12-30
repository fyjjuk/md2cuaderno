# Apuntes de Demostración — md2cuaderno

Def: Una **función vectorial** $\vec{r}: I \subseteq \mathbb{R} \to \mathbb{R}^3$ asigna a cada parámetro $t \in I$ un vector posición $\vec{r}(t) = (x(t), y(t), z(t))$.

Teo: Si $\vec{r}(t)$ es derivable en $t_0$ y $\vec{r}'(t_0) \neq \vec{0}$, el vector tangente unitario está dado por:

$$ \vec{T}(t_0) = \frac{\vec{r}'(t_0)}{\|\vec{r}'(t_0)\|} $$

## 1. Gráficos 2D y 3D Dinámicos

Ej: Analicemos la parábola $y = x^2 - 1$ y la hélice circular en el espacio.

![Parábola|width=46%,align=inline](plot: y = x^2 - 1)
![Hélice 3D|width=48%,align=inline,3d=true](plot: r(t) = (cos(t), sin(t), 0.3*t))

Sol: En el plano, la parábola corta al eje $x$ en $x = \pm 1$. En $\mathbb{R}^3$, la hélice asciende de forma uniforme con rapidez constante $\|\vec{r}'(t)\| = \sqrt{1 + 0.09}$.

## 2. Grafos y Circuitos

Obs: También es posible renderizar grafos discretos, diagramas Mermaid y circuitos eléctricos en estilo manuscrito.

```graph
title: Grafo Dirigido de Ejemplo
layout: circular
directed: true
width: 45%
align: left
A -> B : 3
B -> C : 5
C -> A : 2
A -> C : 7
```

```circuit
title: Circuito RC Serie
width: 45%
align: right
V = source 5V up
R = resistor 10kΩ right
C = capacitor 100µF down
wire left
```

## 3. Tabla Resumen

| Elemento | Sintaxis Markdown | Color por Defecto |
| :--- | :--- | :--- |
| Títulos | `#`, `##`, `###` | Rojo bolígrafo |
| Definiciones | `Def:` | Negro bolígrafo |
| Ejemplos | `Ej:` | Verde bolígrafo |
| Desarrollo | Párrafo normal | Azul bolígrafo |

>> Nota importante: Todas las fórmulas, tablas y líneas de texto se acoplan automáticamente a la altura de fila del cuaderno físico.
