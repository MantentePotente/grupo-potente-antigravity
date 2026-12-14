---
name: fichas-tecnicas-fueltools
description: >-
  Genera, edita y estandariza fichas técnicas visuales, representaciones topológicas
  con planos 2D acotados y despieces interactivos, e imágenes de producto 1200x1200 300 DPI
  para todos los productos de Fueltools C.A. (inyectores MPI/GDI, kits Full/Half y componentes
  MF, S, PP, MP, CLP) bajo el Modelo Oficial Aprobado y la norma FT-NOR-TEC-001. Úsala cuando
  el usuario pida crear o actualizar una ficha técnica visual, montar una representación topológica
  de un inyector, limpiar/mejorar fotos de producto o exportar tarjetas de catálogo Fueltools.
---

# Fichas Técnicas y Representación Topológica — Fueltools

Esta skill fija el **Modelo Visual Oficial Aprobado** para fichas técnicas de producto y diagramas topológicos de **Fueltools C.A.** (compatible con toda la línea: `INJXXXXX`, `INJGXXXX`, `KIT`, `MF`, `S`, `PP`, `MP`, `CLP` y línea comercial).

Trabaja en conjunto con la skill `base-datos-componentes` (norma `FT-NOR-TEC-001` y bitácora `FT-OBS-TEC`), de donde se consultan los códigos oficiales, medidas y validaciones de laboratorio.

---

## 1. Reglas Innegociables del Modelo Oficial Aprobado

1. **Identidad y Logotipo:**
   - Usar siempre el **logotipo oficial `FT FUELTOOLS`** guardado en [`resources/logo_fueltools.png`](./resources/logo_fueltools.png) (nunca recrear el texto dividido como `FUEL / TOOLS` ni `Fuel-Tools`).
   - La marca se escribe siempre como una sola palabra completa: **Fueltools** / **FUELTOOLS**.
   - **Eslogan oficial de marca (en inglés):** **`The Real Boost !`** *(obligatorio en empaques/cajas de kits y piezas promocionales de marca)*.
   - Rojo corporativo oficial para acentos, pines y destacados: **`#DF0A15`**.
2. **Encabezado Universal (aplica a todos los productos):**
   - **Izquierda:** Logotipo oficial `FT FUELTOOLS` + separador vertical sutil + `FICHA TÉCNICA · FT-NOR-TEC-001` + Categoría y Subcategoría en MAYÚSCULAS (ej. `INYECTOR DE COMBUSTIBLE` / `MPI · MULTIPUNTO`).
   - **Derecha:** Etiqueta `N.º DE PARTE / MORFOLOGÍA` + barra vertical roja `#DF0A15` + **código oficial grande en MAYÚSCULAS** (ej. `INJ03304`).
   - El mismo código oficial se repite en el **bloque de identificación inferior derecho**.
3. **Mayúsculas Estrictas en Códigos:**
   - Todos los prefijos y códigos oficiales (`INJ`, `INJG`, `KIT`, `MF`, `S`, `PP`, `MP`, `CLP`) van **SIEMPRE en MAYÚSCULAS** en encabezados, despieces, bloques de identificación, pies de página, descripciones PSK y nombres de archivo.
   - **Nunca inventar códigos Fueltools** (regla de `base-datos-componentes`): cualquier pieza sin código oficial asignado por José Gregorio lleva estatus explícito `PENDIENTE ASIGNACIÓN CÓDIGO FUELTOOLS`.
4. **Cero Referencias Externas en Fichas Comerciales / Clientes:**
   - **PROHIBIDO** incluir `Tenso`, códigos de proveedor `TS-XXXXX`, marcas de agua de fábrica, nombres de proveedores chinos o costos FOB dentro de la ficha visual, la vista de impresión/PDF o el PNG exportado.
   - Los cruces `TS-` y costos se conservan únicamente en las hojas internas y SQLite.
5. **Estándar Visual de Imagen Central:**
   - Lienzo `1200 × 1200 px` (1:1), `300 DPI`, fondo blanco técnico puro (`RGB 255,255,255`) + sombra suave de contacto, margen perimetral ~10% (~80% ocupación de pieza).
   - **Tolerancia cero geométrica:** al limpiar marcas de agua o mejorar iluminación/acabados de una foto real o de catálogo, preservar exactamente proporciones, ranuras, conector eléctrico, pines y geometría de tobera.
   - **Sin badges ni etiquetas superpuestas sobre la foto** (nada de píldoras de resolución encima de la imagen).
   - Pie único debajo del recuadro de imagen: **`Estándar Visual Fueltools`**.
6. **Pie de Página Corporativo:**
   - Franja inferior negra `#171717`: izquierda `FUELTOOLS C.A. · BANCO DE DATOS TÉCNICO` | derecha `FT-NOR-TEC-001 · [CÓDIGO EN MAYÚSCULAS]`.

---

## 2. Dos Variantes del Modelo

- **Variante A — Morfologías de Inyectores (`INJXXXXX` / `INJGXXXX`) y Kits (`KIT`):**
  **Formato horizontal obligatorio (`2000 × 1080 px · 300 DPI` — aprobado por José Gregorio el 10/12/2026 como estándar permanente).** Layout en **3 columnas** dentro de recuadro técnico:
  1. **Izquierda:** Despiece oficial Fueltools numerado de arriba hacia abajo (`1` → `N`) en orden de montaje, unido por línea vertical guía, con miniatura limpia de cada componente, código en MAYÚSCULAS, alcance (`Full` / `Half`), descripción en español, cotas en mm y equivalencia **ASNU** cuando aplique.
  2. **Centro:** Fotografía de estudio limpia del producto armado + pie **`Estándar Visual Fueltools`**.
  3. **Derecha:** Plano topológico 2D acotado (líneas negras sobre blanco, con pines rojos numerados `#DF0A15` arrastrables/editables en el punto exacto de montaje) + Bloque de Identificación inferior derecho (código repetido, fabricante base, tipo/tobera, kits oficiales y cotas clave).
- **Imágenes de Kits de Servicio (`KIT...` / `KITG...` `-8F`, `-8H`, `-6F`, `-6H`, `-4F`, `-4H`, `-1F`, `-1H` y `_05_kit`):**
  Composición determinística a `1200×1200 px · 300 DPI` (estudio `#FFFFFF` + transparente RGBA) ensamblada a partir de los recortes transparentes verificados de cada componente individual (`MF`, `S`, `PP`, `MP`, `CLP`), garantizando **conteo exacto de piezas** y consistencia visual 100 % idéntica al despiece. **Regla obligatoria (instrucción JG 11/12/2026):** para **todas** las cilindradas aplicables de cada morfología (ej. `8F`, `8H`, `6F`, `6H`, `4F`, `4H`, `1F`, `1H`) se deben generar, mostrar y archivar **SIEMPRE ambas representaciones**:
  1. **Con caja oficial Fueltools** ([`resources/caja_fueltools_master_transparent.png`](./resources/caja_fueltools_master_transparent.png) — **Modelo 1 Carbon & Racing Red con eslogan `The Real Boost !`** en vista 3D ¾ superior izquierda con sombra de piso en perspectiva): archivada como `_01_main_1200x1200_300DPI.png` y `_01_transparent_1200x1200_300DPI.png`.
  2. **Sin caja (piezas solas en formación limpia):** archivada como `_02_sin_caja_1200x1200_300DPI.png` y `_02_sin_caja_transparent_1200x1200_300DPI.png`.
- **Variante B — Componentes Sueltos (`MF`, `S`, `PP`, `MP`, `CLP`) y Otros Productos:**
  Mismo encabezado oficial (logo `FT FUELTOOLS` izquierda + código en MAYÚSCULAS arriba a la derecha) y mismo pie de página; cuerpo con foto de estudio `1200×1200`, cotas dimensionales (`ID × OD × H`), material/color (Pantone si aplica), morfologías `@INJXXXXX` compatibles y kits donde aplica.

---

## 3. Flujo Operativo Paso a Paso

### Paso 1 — Recolectar Datos Oficiales (Solo Lectura)
1. Consultar `base-datos-componentes` (SQLite `fueltools-consultas-web/data/catalog.db`, hojas oficiales en Google Sheets y `FT-OBS-TEC`) para obtener código oficial, despiece validado (`MF`, `S`, `PP`, `MP`, `CLP`), medidas exactas en mm, variantes de elastómero (ej. `S031` NBR vs `S032` Vitón® verde Pantone 3500C) y descripción PSK (`@INJXXXXX`).
2. Buscar activos previos en Google Drive (`03_Banco_Imagenes_Estandarizadas` y `01_Productos/[CÓDIGO]/`) con `gdrive readonly search`.

### Paso 2 — Obtener y Limpiar Activos Visuales
- **Si proviene de catálogo PDF en Drive (MPI `1lAcA-SB6eYu0XEARvUWXRllwfnmfAEik`, GDI `1yncCXqjv0c_lEAywrFnsbtIk2gvLSB7Z`, Partes `1MJyxWU_wy56UJxMpFFjtGRMlTQnDMdKu`):**
  1. Descargar el PDF a `/tmp/` con `gdrive readonly download`.
  2. Renderizar la página objetivo a alta resolución (`scale=4.0`) usando [`scripts/render_pdf_pages.js`](./scripts/render_pdf_pages.js):
     ```bash
     osascript -l JavaScript .agents/skills/fichas-tecnicas-fueltools/scripts/render_pdf_pages.js /tmp/catalogo.pdf /tmp/pages 23 4.0
     ```
  3. Recortar foto principal, miniaturas y plano 2D CAD.
  4. Limpiar los pines rojos fijos del plano 2D CAD manteniendo intacta la geometría y cotas con [`scripts/clean_cad_pins.py`](./scripts/clean_cad_pins.py):
     ```bash
     python3 .agents/skills/fichas-tecnicas-fueltools/scripts/clean_cad_pins.py /tmp/cad_raw.png /tmp/cad_clean.png
     ```
  5. Limpiar marcas de agua de la foto principal y componentes con el subagente `image-generator` (indicando **tolerancia cero geométrica**, fondo blanco `#FFFFFF`, sombra suave de contacto) y normalizar la foto principal a `1200×1200 px` / `300 DPI` con `sips`:
     ```bash
     sips -s format png -z 1200 1200 -s dpiHeight 300 -s dpiWidth 300 /tmp/foto_limpia.jpg --out [CÓDIGO]_01_main_1200x1200_300DPI.png
     ```
- **Si proviene de fotos reales entregadas por José Gregorio:**
  1. Inspeccionar la foto original con `read_file` para verificar geometría, conectores, ranuras y orificios.
  2. Mejorar iluminación, aislar sobre fondo blanco `#FFFFFF` con sombra de contacto suave (sin deformar proporciones) y exportar el par técnico (`_01_main_1200x1200_300DPI.png` + `_01_transparent_1200x1200_300DPI.png`).
  3. Para el plano 2D topológico: trazar/generar el esquema lineal técnico a partir de la vista perpendicular a 90° validando las cotas reales (`L total`, `C-C`, `Ø` asientos) con José Gregorio.

### Paso 3 — Generar la Ficha Interactiva + Exportable PNG/PDF
1. Preparar un JSON de configuración del producto (código en MAYÚSCULAS, categoría, fabricante, tipo, kits, cotas, lista de partes con coordenadas `(x%, y%)` de cada pin, variantes opcionales, notas `FT-OBS-TEC` y texto PSK).
2. Ejecutar [`scripts/build_ficha.py`](./scripts/build_ficha.py) usando la plantilla bloqueada [`resources/template_ficha_topologica.html`](./resources/template_ficha_topologica.html) y el logo oficial [`resources/logo_fueltools.png`](./resources/logo_fueltools.png), y opcionalmente exportar el PNG maestro `2000×1080 · 300 DPI` directo desde CLI con [`scripts/render_ficha_png.js`](./scripts/render_ficha_png.js):
   ```bash
   python3 .agents/skills/fichas-tecnicas-fueltools/scripts/build_ficha.py /tmp/config_producto.json /ruta/salida/[CÓDIGO]_Ficha_Tecnica_Fueltools.html
   osascript -l JavaScript .agents/skills/fichas-tecnicas-fueltools/scripts/render_ficha_png.js /tmp/config_producto.json /tmp/ficha_raw.png
   sips -s format png -z 1080 2000 -s dpiWidth 300 -s dpiHeight 300 /tmp/ficha_raw.png --out /ruta/salida/[CÓDIGO]_Ficha_Tecnica_Fueltools.png
   ```
3. Verificar visualmente todas las imágenes generadas (foto limpia, plano 2D sin residuos rojos, miniaturas sin marcas de agua) antes de entregar la ficha.
4. Presentar la ficha interactiva (que incluye **Modo Editor** para arrastrar pines en vivo, cargar foto propia, **Exportar PNG** a `2000×1080 px` e **Imprimir / PDF**).

### Paso 4 — Archivado Oficial (cuando el usuario apruebe la ficha)
Guardar los entregables aprobados en la estructura oficial de Drive (`01_Productos/[CÓDIGO]/` y `03_Banco_Imagenes_Estandarizadas/`):
- `[CÓDIGO]_01_main_1200x1200_300DPI.png`
- `[CÓDIGO]_01_transparent_1200x1200_300DPI.png`
- `[CÓDIGO]_Ficha_Tecnica_Fueltools.png` / `.html`
- `[CÓDIGO]_CAD_2D_clean.png` (cuando aplique)
- **Regla de archivado individual de piezas (instrucción JG 2026-12-10):** toda imagen individual de componente (`MF`, `S`, `PP`, `MP`, `CLP`) que se limpie o edite durante el montaje de un inyector o kit debe archivarse **también en la carpeta individual de esa pieza** (`01_Productos/[CÓDIGO_PIEZA]/` y `03_Banco_Imagenes_Estandarizadas/03_Componentes_Sueltos/[CÓDIGO_PIEZA]/`) para reutilización inmediata en futuras morfologías.
- **Equivalencias ASNU (REGLA ESTRICTA JG 2026-12-13):** registrar los códigos ASNU **ÚNICAMENTE** en la base de datos interna (Google Sheets / Excel `01_Maestro_Morfologia_y_Kits_Fueltools`). **PROHIBIDO mostrar códigos ASNU (ni códigos de proveedores) en las fichas técnicas visuales al cliente (`FT-NOR-TEC-001`).**
- **Bolsa Estándar a Granel (REGLA JG 2026-12-13):** para toda simulación o render de componentes sueltos vendidos a granel (ej. `× 100 und.`), usar por defecto la bolsa plástica zip-lock vertical de **11 cm de altura × 7 cm de ancho** respetando la escala física real del componente. Calcular siempre el volumen físico antes de renderizar: si las piezas no caben físicamente en `11 × 7 cm`, avisar a José Gregorio para seleccionar otro tamaño de bolsa del inventario.
- **Protocolo Híbrido de 2 Fases — Borrador Local → Render Fotorrealista IA (REGLA JG 2026-12-14):**
  1. **Fase 1 (Diseño base sin cuota IA):** generar primero el modelo base (3D determinista local + plano CAD 2D vectorial + cotas) con el motor local para validar geometría, proporciones y morfología con José Gregorio **sin consumir tokens/cuota de IA de nube**.
  2. **Fase 2 (Aprobado por JG → Render Fotorrealista IA):** **únicamente después** de que José Gregorio apruebe el diseño base, pasar esa referencia aprobada al generador de imágenes IA (`image-generator`) para obtener el render fotorrealista final de estudio, montar la ficha técnica horizontal definitiva `2000×1080 · 300 DPI` y archivar en Drive/Sheets. Los planos CAD 2D vectoriales y el maquetado de fichas siguen siendo 100% deterministas locales.
- **Unificación de Categorías y Subcategorías (`PSK ↔ Web ↔ Catálogo`):** toda definición de categorías y subcategorías de productos debe quedar unificada con nomenclatura idéntica entre PSK Administrativo, la futura página web y las fichas técnicas (pendiente de armonización maestra con José Gregorio).
- **Herramientas Calibradoras GDI en Bocinas PTFE (`PP12XXX` — REGLA JG 2026-12-13):** toda ficha técnica de bocinas/sellos PTFE GDI (`PP12XXX`) debe destacar las herramientas oficiales distribuidas por **Fueltools**: **`T600`** (exclusiva para instalación y calibración de bocinas PTFE) y **`T601`** (kit combinado con extractor de inyectores GDI + instalador/calibrador de bocinas PTFE).
