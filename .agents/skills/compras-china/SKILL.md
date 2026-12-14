---
name: compras-china
description: >-
  Gestiona el control maestro de órdenes de compra e importaciones desde China para todas las empresas
  del Grupo Potente CAI (Fueltools FT, YAKO YK, Puente Real PR, Alianza, JFC) en Google Sheets y
  Google Drive: registra proformas (PI), pagos (fecha, método, cuenta y referencia), estatus de despacho,
  agentes de envío (FedEx, Yilvio marítimo, Borralo Group, Mundo Cargo) y trackings.
---

# Control Maestro de Órdenes y Compras China — Grupo Potente CAI

Esta habilidad centraliza todas las reglas, proveedores verificados, cuentas de pago, agentes logísticos y archivos oficiales para gestionar las compras desde China en Antigravity usando **Google Sheets + Google Drive** como única fuente de verdad (y con posibilidad de cruce solo lectura contra **PSK** mediante `psk-mysql-analytics`).

---

## 1. Empresas del Grupo y Prefijos

- **FT:** Fueltools C.A. (inyectores, microfiltros, sellos, herramientas, diagnóstico)
- **YK:** Distribuidora YAKO Autopartes, C.A.
- **PR:** Distribuidora Puente Real, C.A.
- **Otras empresas del grupo:** Soluciones Industriales Alianza, C.A. / JFC Autopartes Aragua, C.A.
- *(Nota: si se abre una compra para otra empresa distinta a Fueltools, identificar claramente la empresa/prefijo en la orden o en una pestaña/hoja según indique el usuario).*

---

## 2. Archivos y Carpetas Oficiales en Google Drive

- **Hoja Maestra Oficial (`Control Maestro de Órdenes y Compras China - Fueltools`):**
  - **Spreadsheet ID:** `1yXJlVbqruxD0qtx0s4N-YwTcslHFRtdZpIPzWs4DSAM`
  - **URL:** https://docs.google.com/spreadsheets/d/1yXJlVbqruxD0qtx0s4N-YwTcslHFRtdZpIPzWs4DSAM/edit
  - **Pestañas activas:**
    - `Control Maestro de Órdenes` (`sheetId: 0`): encabezados en fila 7, datos desde fila 8, `TOTAL GENERAL` al final.
    - `Requerimientos por Pedir` (`sheetId: 1`): lista de repuestos/ítems por cotizar.
- **Carpeta Raíz en Drive (`01_Importaciones China`):** `1BdTKD_zawMLQOUHHWTIPV6JFEscbB14a`
  - `00_Control Maestro y Seguimiento`: `1rk8azxUUyiUuAlf4OIgtxdPlvBZnEC5Z`
  - `01_Operaciones Activas`: `1x5wfHx6ffPGjxnqj37lZmBFnJ48hKmXG`
  - `02_Operaciones Recibidas y Conciliadas`: `106p8UOPKd4h8kbh4o4_AvKrfTevz-BVv`
  - `03_Proveedores y Catalogos China`: `1orS4vHdRBi3oRuYp98i4gzxoRHo8n-Sh`
  - `04_Plantillas y Formatos`: `1QT_jpDxw7-YGxqDBR3y6ZjqkkS58m70V`
  - `En producción`: `1fQlV2rdZwjSmLxf2mGARCtdLdylNe5V0`
  - `En tránsito`: `1tyVRQ6-zFW3fWSldF0iFWBNfbq7zReSn`
  - `Por pagar`: `1HFMqqeBq2dz26Ckc4avMOiizWU9SmmMh`
  - `Recibidos por chequear`: `1ai4lxDVGkygETWBQXkQUYozKHjc66LBK`
- **Archivo documental:** Crear carpetas correlativas `FT-IMP-2026-XXX` (o con el prefijo de la empresa correspondiente) y archivar cotizaciones, proformas, packing lists, facturas aduanales y comprobantes de pago.
- **Manuales y Maestros de Referencia en Drive:**
  - `FT-MAN-CMP-001 Manual de Procesos`: `1pwf3Q4CIAXMQ9lxe0fv8OENMubE41nce0GH-12qF8qs`
  - `FT-Bitacora y Procedimiento de Compras Internacionales China`: `1mgEsIn1qkcARZwoLmwVMDU59uN3NeH8bEmXilqduMVM`
  - `000 LIBRO MAESTRO PROVEEDORES JEKCAR FUELTOOLS.xlsx` (homologación proveedores): `1fMVkXUn_OUDa_UxXyWW7vJlictMog9KL`
  - `MAESTRO 2024 DE COSTOS Y PRECIOS.xlsx` (códigos FT, medidas, precios ref.): `18Njk5WsiyHUPD6Vtxg9SZtHhg0Tqd4hF`

### Homologación Rápida Verificada (Sellos Alta Rotación — FOB / Tenso)
| Código FT (Viton Verde) | Código FT (NBR Negro) | Código FOB / Tenso | Medidas (mm) | Referencia |
| :--- | :--- | :--- | :---: | :--- |
| `S001` | `S002` | `21018` (`TS-21018`) | `7,52 × 3,53` | Sello inyector universal |
| `S003` | `S004` | `21033` (`TS-21033`) | `9,19 × 2,62` | Sello inyector Delphi |
| `S005` | `S006` | `21012` (`TS-21012`) | `7,00 × 2,10` | Sello inyector asiático |
| `S009` | `S009NBR` | `22004` (`TS-22004`) | `14,00 × 9,20 × 5,60` | Separador acanalado Denso/Toyota (`@INJ01301`) |
| `S020` | `S020NBR` | `22002` (`TS-22002`) | `16,00 × 8,80 × 5,50` | Asiento biselado inyector asiático |
| `S064` | — | `22022` (`TS-22022`) | `16,40 × 8,60 × 6,90` | Asiento Toyota Burbuja / Corolla / Previa / Autana |

---

## 3. Reglas Operativas Obligatorias (Protocolo Activo)

### Compras, Cotizaciones y Homologación
1. **MOQ Sellos / O-rings en Verde Pantone 3500C:** Todo sello u o-ring (línea **`S`**) en color corporativo **Verde Pantone 3500C** tiene un mínimo de fabricación de **5.000 unidades**. Si el requerimiento es menor o no está definido, preguntar siempre si se sube a ≥ 5.000 pz en Verde Pantone 3500C o se pide en color **Negro** estándar.
2. **Conectores (línea `CNC`):** Con FOB Auto Parts **no aplica MOQ ni múltiplos de empaque**; pedir siempre en **números redondos**.
3. **Código interno / Fueltools al lado del código del proveedor:** En toda tabla, lista o resumen de ítems, colocar el **Código Fueltools (o código interno)** inmediatamente al lado del **Código del Proveedor** (o marcar explícitamente `Pendiente / Por homologar`).
4. **Triple validación obligatoria** al revisar cotizaciones, proformas o notas de recepción:
   - (1) Descripción y especificaciones técnicas (medidas, material Vitón/NBR, color Pantone).
   - (2) Costos y precios unitarios contra tarifas base/históricas + verificación aritmética (`Cantidad × Precio Unitario = Subtotal` y Total).
   - (3) Correspondencia exacta de cantidades y cumplimiento de MOQ.
5. **Reclamos de precios y notas de crédito:** Registrar sobrecostos frente a tarifas acordadas/históricas para reclamo con el proveedor (ej. `+$120,00 USD` en `26667016-026BJ` por renglones `S014` y `S035`; saldo a favor de `+$15,00 USD` con Yiwu Great Seal / Amay por `PI-JVC20261023`).
6. **Nomenclatura de SKUs Fueltools (SIEMPRE en MAYÚSCULAS y SIN GUION):**
   - `INJ` / `INJG`: Inyectores por morfología — cuando en catálogo Tenso/FOB figure un código **`GXXXX`** (ej. `G3002`), en Fueltools siempre lleva el prefijo **`INJ`** sin guion (**`INJG3002`**); para GDI fuera de catálogo Tenso se usa serie propia numérica **`INJG10XXX`** (ej. `INJG10050`).
   - `MF`: Microfiltros | `S`: Sellos **Vitón (FKM)** / NBR (siempre llamar **Vitón** al material FKM; códigos sin guion como `S165`, `S166`) | `PP`: Partes plásticas (`PP` + 5 dígitos) | `MP`: Partes metálicas | `CLP`: Clips | `CNC`: Conectores eléctricos | `RAC`: Racores / Quick Connectors de combustible (esquema descriptivo sin guion: `RAC` + medida sin punto + ID manguera + `R` Recto / `C` Curvo; ej. FREGO: `RAC7898R`/`7.89-id8-straight`, `RAC7898C`/`7.89-id8-bend`, `RAC9498R`/`9.49-id8-straight`, `RAC9498C`/`9.49-id8-bend`).
   - Prioridad presupuestaria: `A` (100% prioridad, cero quiebre) → `B+` → `B` → `C` (vetado).
7. **Formato manual (`FT-FOR-CMP-001`):** Llenado a mano en 1 hoja Carta vertical con pie discreto abajo a la derecha: `Código: FT-FOR-CMP-001 | Versión 1.0 (Nov 2026)`.

### Fletes, Consolidación y Aduana
1. **Incoterm por defecto:** Cotizaciones vienen en **EXW** (sin flete internacional incluido, salvo flete express cotizado aparte o consolidado).
2. **Consolidación de órdenes pequeñas:** Ante órdenes de bajo importe/volumen (ej. ~$300 USD), preguntar siempre si se retiene para consolidar con otra carga o viaja sola por urgencia.
3. **Instrucciones estándar de envío a Miami (REGLA VIGENTE):**
   - Consignatario: **`MUNDOCARGO JOSE CERERO`**
   - Dirección: **`5065 NW 74 AVE. SUITE 7, MIAMI, FLORIDA 33166, USA`** | Tel: **`+1 (786) 338-9971`**
   - Rotulado en cajas: **`MUNDO CARGO JOSE CERERO`**
   - Correo: **`mundocargocorp@gmail.com`**
   - Firma / remitente comercial: **`FUELTOOLS`** — **NO mencionar a JEKCAR Venezuela**.
4. **Valor declarado aduanal:** Verificar siempre el valor instruido en la factura comercial/aduanal para entrada a EE. UU. (ej. USD 385,00 o USD 428,00 según instrucción).
5. **Alerta *Duty Cost* (FedEx):** Si el envío viaja en modalidad *Duty Cost*, alertar con prioridad máxima el pago de aranceles en EE. UU. antes de la fecha límite para evitar devolución.

### Seguimiento Diario de Mundo Cargo (8:00 AM), Cierre de Expediente y Control Interno
- **Correo:** `mundocargocorp@gmail.com` (Contacto: **Arturo**).
- **Tipo 1 — Recepción en Miami (*"¡Hemos recibido tu compra!"*):** Extraer número **CR**, revisar fotos de etiquetas/bultos y cruzarlo contra guías **FedEx / UPS** y órdenes en tránsito.
- **Tipo 2 — Aviso de entrega / cobro en Venezuela:** Identificar **CR** a entregar/liquidar, auditar peso en libras, metraje (CBM) y tarifa contra la base vigente de **`$5,99 USD/lb`** (alertar cualquier cobro superior).
- **Cierre obligatorio de expediente (`Registro de compra` en almacén / PSK — REQUISITO INDISPENSABLE):** Ninguna importación se considera cerrada ni conciliada hasta recibir y cruzar el **`Registro de compra`** firmado de ingreso en almacén (PSK) de la empresa receptora (`FT`, `PR`, `YK`, etc.). Al recibirlo, validar obligatoriamente: (1) empresa receptora y fechas de recepción física vs. carga, (2) 100% de coincidencia en cantidades y códigos contra proforma/packing list, (3) cruce exacto de guías (FedEx madre/hijas, Mundo Cargo `CR` y cajas, o Yilvio/Borralo), y (4) comparación del costo unitario/total cargado en PSK contra el costo real (FOB + fletes + wire).
- **Métricas obligatorias de Tránsito y Costo de Transporte (calcular SIEMPRE en cada recepción o cierre):**
  1. **Tiempo de tránsito (distinguir llegada real en Venezuela vs. carga en almacén):**
     - **Ciclo Pago → Recepción en Venezuela:** días desde la fecha de pago al proveedor hasta la fecha en que el usuario informa que la mercancía llegó a Venezuela *(no confundir con la fecha posterior de carga en almacén, pues suele haber 1–3 días de diferencia)*.
     - **Tránsito efectivo Despacho → Recepción en Venezuela:** días desde el `Ship Date` del **voucher de FedEx** (o despacho en China hacia bodega marítima) hasta la recepción real en Venezuela.
     - Si la fecha de carga en almacén difiere de la llegada, indicar también el desfase (`Llegada → Carga en almacén`).
  2. **Porcentaje del costo de transporte sobre el producto (`% Flete / FOB`):**
     - Calcular siempre `Flete Tramo 1 (FedEx o Marítimo) / FOB`, `Flete Tramo 2 (Mundo Cargo real si se tiene, o estimado a $5,99/lb como referencia) / FOB`, y el **`% Total Transporte / FOB`** (más costo unitario *Landed* resultante).
- **Control de personal (`#Sirbelis`):** Seguimiento de fechas límite de llenado de campos del equipo de Asesoras de Ventas y amonestaciones por incumplimiento.

---

## 4. Proveedores Verificados y Control Antifraude

> **Control antifraude:** Alertar siempre de inmediato si una proforma o correo reporta cambios en los datos bancarios del proveedor chino.

| Proveedor | Contacto | Datos Verificados / Cuenta Bancaria | Productos y Notas |
| :--- | :--- | :--- | :--- |
| **FOB Auto Parts Co., Ltd.** | **Shannon** | **Citibank N.A. Hong Kong** — SWIFT: `CITIHKHX`, Cta. `...0255` | Principal (`MF`, `S`, `PP`, `MP`, `CNC`). Lead time habitual: 1 a 4 semanas según ítem/MOQ. |
| **Yiwu Great Seal Rubber Products Company** | **Amay** | Xiajie road no. 118, Xiaoyue town, Shangyu city, Zhejiang, China · `Sale@gsealing.com` · **JPMorgan Chase Bank N.A., Hong Kong Branch** — Acct: `63007906233`, SWIFT: `CHASHKHH` | Relación >14 años. Sellos/o-rings (ej. `S001` Vitón Verde 7.52×3.53 mm). Saldo a favor Fueltools: `+$15,00 USD` (de `PI-JVC20261023`). |
| **Tenso** | — | — | Códigos de referencia/homologación (`TS-11047`, `TS-21055`, `TS-32028`, `TS-11042`). |
| **Reposición local** | **Fernando** | — | Entrega reposición semanal según reporte. |

---

## 5. Agentes de Envío

- **FedEx Express / Intl Economy:** Tramo 1 (China → Miami, almacén Mundo Cargo).
- **Mundo Cargo:** Tramo 2 (Miami → Venezuela). Guías `CR`. Contacto: **Arturo** (`mundocargocorp@gmail.com`). Tarifa base vigente: **`$5,99 USD/lb`**.
- **Yilvio / Borralo Group (Marítimo):** Agente marítimo del usuario (escribir siempre **Yilvio**, con **Y**).
  - **Binance / Contacto:** Apodo `Borralo88` · Correo `yilvio2806@gmail.com`
  - **Bodega de consolidación en Guangzhou:** `伟仔 (Maikol)` · Tel `19540405612` · `广东省广州市荔湾区中南街道海南连生坊300号 广州红运国际货物运输代理有限公司仓库7栋自编23号` (Guangzhou Hongyun International Freight Forwarding Co., Ltd., Bldg 7, No. 23, Liwan, Guangzhou).
  - **Referencias operativas:** Usado en `QUO-202609-21081 / 26667016-026-24TH` y `QUO-202605-18803 / 26667016-026K` (Shipping Mark `VA-C0008`). Tiempo de tránsito observado puerta a puerta (despacho fábrica Guangzhou → Venezuela): **~100–101 días** (`25-Ago-2026` → `04-Dic-2026`); referencia de flete confirmada: `853,91 USDT` por `0,9570 CBM` / `398,40 kg` (`$892,28/CBM`, `$2,14/kg`).

---

## 6. Cuentas de Pago Habituales

- **FUELTOOLS LLC** (`444 Brickell Ave Ste P60, Miami, FL 33131 US`, Cta. origen `...3767`): wire transfer a Hong Kong (comisión habitual **`$45,00 USD`**).
- **Bank of America** (*Business Advantage Sav - 3822*): wire transfer a FOB Auto Parts / Citibank HK (comisión habitual **`$45,00 USD`**).
- **Crédito bancario Banesco (Fuel Tools):** usado para compras marítimas (ej. `QUO-202609-21081`).
- Otras cuentas corporativas referidas en manual: Banesco Panamá USD, Chase Bank USA USD, Mercantil Bank Curacao USD.

---

## 7. Estructura de Columnas (`Control Maestro de Órdenes`)

Encabezados en **Fila 7** (`A7:Q7`). Las columnas prioritarias de control son **J–P**:

| Col | Encabezado | Contenido / Valores Permitidos |
| :--- | :--- | :--- |
| `A` | `Estatus Operativo` | `Por Aprobar`, `Por Aprobar / Pagar`, `En Producción`, `En Fabricación`, `Lista en Fábrica`, `Lista / Consolidada en Embarque`, `Despachada`, `En Tránsito FedEx`, `En Tránsito Marítimo`, `Entregada en Miami`, `Recibida en Almacén`, `Recibida en Venezuela` |
| `B` | `Orden / Cotización` | Nº QUO / PI / PO |
| `C` | `Factura Proforma` | Nº de factura proveedor o `FT-IMP-AAAA-XXX` |
| `D` | `Envío / Packing Ref` | Referencia de embarque / packing list |
| `E` | `Proveedor` | Ej. `FOB Auto Parts (Shannon)`, `Yiwu Great Seal (Amay)` |
| `F` | `Cantidad Piezas` | Cantidad total + resumen de códigos |
| `G` | `Monto Mercancía (USD)` | Número puro en USD (o `"Por definir"`) |
| `H` | `Flete (USD)` | Número puro en USD (o `"Incluido"`, `"EXW"`, `"Por cotizar"`) |
| `I` | `Total Orden (USD)` | **Fórmula obligatoria (locale `es_ES` con `;`):** `=IF(ISNUMBER(G<fila>); G<fila> + IF(ISNUMBER(H<fila>); H<fila>; 0); "Por definir")` |
| `J` | `Estatus de Pago` | Dropdown: `Pagado`, `Anticipo`, `Pendiente pago`, `Pendiente pago flete`, `Pendiente confirmar`, `Por aprobar` |
| `K` | `Cuándo se Pagó` | Fecha exacta del pago (ej. `01-Dic-2026`) o estado |
| `L` | `Cómo se Pagó / Ref.` | Cuenta/método + referencia bancaria + monto + wire fee |
| `M` | `¿Despachado?` | Dropdown: `Sí`, `No`, `En consolidación` |
| `N` | `Agente / Vía` | Dropdown: `FedEx`, `Yilvio (Marítimo)`, `Borralo Group (Marítimo)`, `Aéreo / Mundo Cargo`, `Aéreo`, `Aéreo (por definir)`, `Otro` |
| `O` | `¿Tracking Recibido?` | Dropdown: `Sí`, `No`, `N/A` |
| `P` | `Nº de Tracking / Guía / BL` | Guía FedEx, BL Yilvio/Borralo, o CR Mundo Cargo + bultos/peso |
| `Q` | `Pendiente Inmediato / Chequeo Manual` | Próxima acción, alertas Duty Cost, reclamos, CR por cruzar |

### Reglas al Modificar la Hoja
1. **Siempre leer antes de escribir** (`gsheets readonly read`) para verificar la fila exacta de cada orden y de `TOTAL GENERAL`.
2. **Al agregar una nueva orden:** insertar fila **antes** de `TOTAL GENERAL` (`insert-rows`), mantener fórmula en `I` con `;` (locale `es_ES`), y verificar que los rangos `SUM`/`COUNTA` de la fila 5 y de `TOTAL GENERAL` incluyan la nueva fila.
3. **Al recibir documentos del usuario (Proformas, comprobantes de wire, guías FedEx, reportes de Yilvio o correos de Mundo Cargo):** aplicar triple validación, extraer y registrar **cuándo se pagó**, **cómo se pagó**, **¿despachado?**, **agente** y **tracking**, actualizar la hoja y reportar exactamente qué se cambió.
