# Tutorial: Cómo Crear un Perfil Físico de Cuaderno

Esta guía explica paso a paso cómo calibrar **cualquier cuaderno cuadriculado o rayado** para tu impresora específica usando el **PDF Universal de Ajuste** en `md2cuaderno Studio`.

---

## ¿Por qué usar el PDF Universal de Ajuste?

Cada impresora y escáner introduce pequeñas variaciones físicas:
- Un ligero **desfase de alimentación** ($\Delta x, \Delta y$ de 0.5 a 3 mm) al jalar la hoja.
- Un pequeño **factor de escala** (ej. 99.4% o 100.3%).
- Diferencias de corte entre el **anverso (frente)** y el **reverso (vuelta)** de tus hojas de cuaderno.

Al imprimir un **Cuadro de Ajuste Universal de exactamente `100.0 mm × 100.0 mm`** (ubicado en `(55.0, 98.5) → (155.0, 198.5) mm` del A4) sobre tus hojas reales y luego marcar tanto ese cuadro impreso como los bordes reales de tu cuadrícula **dentro del mismo escaneo**, `md2cuaderno` calcula el mapeo exacto entre el espacio digital del PDF y la cuadrícula física de tu papel, cancelando automáticamente el desfase y el escalado de tu impresora y escáner.

---

## Paso 1 — Iniciar Studio y Generar el PDF Universal

Arranca la aplicación web:

```bash
.venv/bin/md2cuaderno studio --port 1472
```

Abre `http://127.0.0.1:1472` en tu navegador y, en la pestaña **1. Crear Perfil**:

1. Selecciona el **número de caras** de tu ciclo:
   - **1 cara**: si solo imprimes de un lado y todas tus hojas tienen la cuadrícula en la misma posición.
   - **2 caras (Frente / Reverso)**: el caso más habitual para imprimir a doble cara en hojas de cuaderno.
   - **4 caras**: útil si las hojas de tu cuaderno alternan 4 cortes distintos.
2. Haz clic en **Descargar PDF Universal**.

*(También puedes generarlo desde la terminal con `md2cuaderno calibrate-sheet --faces 2 -o ajuste_universal.pdf`.)*

---

## Paso 2 — Imprimir sobre tus Hojas y Escanear

1. Coloca las hojas reales de tu cuaderno en la bandeja de tu impresora (respetando la orientación frente/reverso que usarás normalmente).
2. Imprime el PDF Universal asegurándote de configurar **Escala: 100% / Tamaño real** (*desactiva "Ajustar a página"*).
3. Escanea las hojas ya impresas **en orden (Cara 1, Cara 2, ...)** en un único archivo PDF (recomendado: 300 DPI).
4. En el **Paso 2** del Studio, haz clic en **+ Subir PDF escaneado** para cargar ese archivo directamente desde tu computadora.

---

## Paso 3 — Marcar los 4 Puntos por Cada Cara

Para cada cara (`Cara 1`, `Cara 2`, ...), el visor te guiará automáticamente con 4 clics (puedes ayudarte con la **lupa de precisión 3x** que aparece al mover el cursor sobre la hoja):

1. **Clic 1/4 (Rojo — Cuadro Universal)**: haz clic en el centro de la mira roja **`A`** (esquina superior izquierda del cuadro verde impreso `100 × 100 mm`).
2. **Clic 2/4 (Rojo — Cuadro Universal)**: haz clic en el centro de la mira roja **`B`** (esquina inferior derecha del cuadro verde impreso).
3. **Clic 3/4 (Verde — Parrilla Real)**: haz clic en la **esquina superior izquierda** de la cuadrícula real de tu cuaderno.
4. **Clic 4/4 (Verde — Parrilla Real)**: haz clic en la **esquina inferior derecha** de la cuadrícula real de tu cuaderno.

A continuación indica las dimensiones de la cuadrícula que marcaste:
- **Columnas (X)** y **Filas (Y)**: número exacto de cuadritos horizontales y verticales entre los dos puntos verdes que seleccionaste.
- **Margen interno (celdas)**: cuántas celdas dejar libres alrededor del borde de la cuadrícula (por defecto `1` celda para evitar escribir pegado al margen).
- **Celda nominal (mm, opcional)**: si conoces el tamaño físico del cuadrito de tu papel (ej. `5` mm o `6` mm), ingrésalo para medir también el factor de escala exacto de tu impresora.

Verás dibujarse una **malla verde superpuesta** sobre tu escaneo y un recuadro azul punteado indicando la zona útil de escritura. Confirma visualmente que las líneas verdes caen exactamente sobre las líneas reales de tu hoja.

---

## Paso 4 — Guardar y Probar tu Perfil

1. Repite el Paso 3 para cada cara (`Cara 2`, etc.) haciendo clic en su píldora correspondiente.
2. Escribe un nombre/ID para tu perfil (ej. `mi_cuaderno_2caras`) y pulsa **Guardar Perfil**. Se guardará en `resources/profiles/mi_cuaderno_2caras.json`.
3. Haz clic en **Probar perfil en el Compilador →**, selecciona `examples/demo_cuaderno.md` con **Modo Preview** activo y pulsa **Compilar PDF** para verificar que todo el texto, fórmulas y tablas se posan exactamente sobre tu cuadrícula.
