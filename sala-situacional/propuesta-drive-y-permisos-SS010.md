# Propuesta de Reestructuración de Google Drive y Matriz de Permisos — `SS-010`

**Fecha:** Lunes 14 de diciembre de 2026 *(v1.1 — actualizada con correos institucionales por área + Buzón de Archivo IA)*  
**Estatus:** ⏸️ **En borrador / En espera** — no se ejecuta ningún cambio en Drive hasta definir correos institucionales y alinear con el equipo.  
**Preparado para:** Reunión de José Cerero, Odelis Gómez y Fernando Guevara  
**Objetivo:** Sincronizar el **Control Maestro de Órdenes de China** con permisos diferenciados por **área/cargo** (correos institucionales), ordenar Google Drive bajo una arquitectura escalable y habilitar una **Bandeja de Entrada IA** donde el equipo suelte archivos y Antigravity los clasifique, archive y notifique automáticamente.

---

## 1. Diagnóstico Real de tu Google Drive Hoy (Auditado en Vivo)

Al revisar directamente tu raíz de Google Drive y los permisos vigentes, aparecen **4 hallazgos clave** que conviene corregir de una vez:

1. **Compras China aún no está compartido:** ni el archivo oficial [**Control Maestro de Órdenes y Compras China**](https://docs.google.com/spreadsheets/d/1yXJlVbqruxD0qtx0s4N-YwTcslHFRtdZpIPzWs4DSAM/edit) ni la carpeta **`01_Importaciones China`** tienen acceso compartido todavía (actualmente solo figura `jgcerero@gmail.com` como propietario).
2. **Riesgo de archivo duplicado en la raíz:** en `Mi unidad` conviven dos hojas de cálculo parecidas:
   - ✅ **Oficial:** `Control Maestro de Órdenes y Compras...` (`23 órdenes`, actualizada al 13-Dic-2026).
   - ⚠️ **Anterior / duplicada:** `Control de Ordenes de Compra - China...` (conviene renombrarla `[ARCHIVADO - NO USAR]` y moverla a archivo histórico para evitar que alguien edite la equivocada).
3. **Carpetas compartidas organizadas por nombres de personas:** hoy hay **5 carpetas sueltas** en la raíz (`000 Compartido con Odelis`, `000 Compartido Sirbelis Fernando`, `001 Compartido Odelis Fernando Jose G...`, `002 Compartido Fernando Frederick Jose`, `Compartido FERNANDO JOSE GREGORIO`). Ese esquema genera duplicados y se rompe cuando alguien cambia de rol (como el paso de **Odelis** a Dirección General en 2027 o la salida de **Elías** del rol de tienda).
4. **Carpetas sueltas y taxonomía mixta:** `07_Normativas y Procesos`, `08_Identidad y Marca`, `Grupo MantentePotente`, `002 Ordenar`, `000 Borrar` y `DROPBOX` están fuera del núcleo `Grupo Potente CAI`; y dentro de `01_Importaciones China` conviven las carpetas numeradas (`00_` a `04_`) con 4 carpetas heredadas por estatus (`En producción`, `En tránsito`, `Por pagar` —vacía—, `Recibidos por chequear`).

---

## 2. Principio Clave #1: Permisos por Correo Institucional de Área (No por Persona)

En lugar de asignar accesos a correos personales (`@gmail.com` / `@hotmail.com`), **todos los permisos de Google Drive y Sheets se otorgarán a correos institucionales por cargo/área**. Cuando una persona cambie de rol (como el paso de **Odelis** a Dirección General en 2027 o la salida de **Elías** del rol de encargado de tienda), **no se pierde historial ni hay que rehacer permisos**: solo cambia quién opera la cuenta del cargo.

> **Tip técnico sin pagar Google Workspace todavía:** si los correos institucionales se crean en su dominio propio (ej. Namecheap/hosting actual), basta con registrar una **Cuenta de Google gratuita vinculada a cada correo institucional** para que puedan abrir y editar Google Drive y Google Sheets nativamente.

### Mapa Sugerido de Correos Institucionales por Área
*(Los dominios/nombres exactos se ajustan al dominio oficial que estén configurando)*

| Área / Cargo | Correo Institucional Sugerido | Responsable Actual | Rol en Control Maestro China |
| :--- | :--- | :--- | :--- |
| **Dirección General** | `direccion@...` *(+ `jgcerero@gmail.com` Owner)* | José Cerero *(relevo 2027: Odelis)* | **Propietario / Aprobación total** (montos FOB, fórmulas `Col. I`) |
| **Administración y Finanzas** | `administracion@...` | Odelis Gómez | **Editora (rangos protegidos):** pagos/tesorería (`Cols. J–L`) y caja (`Col. Q`) + comprobantes en `01_Operaciones_Activas` |
| **Compras y Logística** | `logistica@...` *(o `compras@...`)* | Fernando Guevara | **Opción A:** Lector/Comentarista en Hoja Maestra + Editor en `01_Operaciones_Activas` (Packing Lists y Registros de Compra PSK)<br>**Opción B:** Editor solo en logística (`Cols. M–Q`) y `Requerimientos por Pedir`, con costos/pagos (`G–L`) bloqueados |
| **Operaciones / Alianza & Tecnología** | `operaciones@...` / `tecnologia@...` | Frederick Moreno | Lector solo en compras compartidas (`FREGO` / Alianza) |
| **Comercial / Ventas** | `ventas@...` | Sirvelis Requena | Sin acceso a costos China *(acceso a área Comercial y Catálogos)* |
| **Publicidad y Marketing** | `publicidad@...` | Elías Cerero | Sin acceso a costos China *(acceso a área Publicidad y YAKO)* |

> **Regla de oro para mantener 0 errores:** todas las columnas de **fórmulas (`I`)**, **totales (`Fila 5` y `TOTAL GENERAL`)** y **estructura de filas** quedan protegidas exclusivamente para Dirección (`jgcerero@gmail.com` + Antigravity).

---

## 3. Principio Clave #2: Buzón de Archivo Inteligente (`00_Bandeja_de_Entrada_IA`)

Para eliminar la fricción de *"¿en qué carpeta guardo esto?"* y asegurar que **el 100% de la documentación quede homologada**, se crea una carpeta dedicada de depósito automático:

### Cómo funcionará paso a paso
1. **Depósito sin fricción:** cualquier miembro del equipo suelta el archivo (PDF, Excel, foto de flujo de caja, comprobante wire, cierre de mes, Registro de Compra PSK, factura) dentro de `00_Bandeja_de_Entrada_IA`.
   - *Detalle de privacidad recomendado:* dividirla en **sub-buzones por área** (`Inbox_Administracion`, `Inbox_Logistica`, `Inbox_Ventas`, `Inbox_Publicidad`, `Inbox_Operaciones`, `Inbox_Direccion`) para que cada correo institucional solo vea lo que suelta su propia área antes de que se archive (evitando exponer bancos/nómina/pagos a otras áreas).
2. **Clasificación automática por Antigravity:**
   - Lee el archivo e identifica **empresa** (`FT`, `YK`, `PR`, `AL`, `JFC`, `FREGO`), **tipo de documento** y **fecha/referencia**.
   - Lo renombra bajo estándar único (`AAAA-MM-DD_EMPRESA_Tipo_Referencia.ext`).
   - Lo mueve a su carpeta definitiva dentro de `Grupo Potente CAI`.
3. **Bitácora Maestra (`Indice_Archivo_IA`):**
   - Cada movimiento queda registrado en una hoja índice (Fecha, Archivo original, Nombre final, Empresa, Carpeta destino, Link directo de Drive, Remitente).
4. **Notificación y búsqueda instantánea:**
   - Antigravity envía un correo breve al área que subió el archivo confirmando: *"Tu archivo `X` quedó archivado en `[Ruta]` — Link directo"*.
   - Si más adelante alguien no consigue un documento, solo pregunta en el chat/correo y Antigravity le devuelve de inmediato la ruta y el enlace exacto.
   - *(Esta rutina se puede dejar programada periódicamente con una automatización recurrente o correr a demanda cuando avisen que subieron archivos).*

---

## 4. Arquitectura Propuesta para Google Drive (`Grupo Potente CAI`)

**Principio rector:** *Una sola carpeta raíz corporativa (`Grupo Potente CAI`), organizada por **ÁREAS y PROCESOS** (nunca por nombres de personas), con permisos heredados por correo institucional.*

```text
Mi unidad/
└── Grupo Potente CAI/                            ← ÚNICO NÚCLEO CORPORATIVO (Dueño: jgcerero@gmail.com)
    ├── 00_Bandeja_de_Entrada_IA/                 ← BUZÓN DE DEPÓSITO AUTOMÁTICO (Antigravity clasifica y archiva)
    │   ├── Inbox_Direccion/
    │   ├── Inbox_Administracion/
    │   ├── Inbox_Logistica/
    │   ├── Inbox_Ventas/
    │   ├── Inbox_Publicidad/
    │   └── Inbox_Operaciones/
    ├── 00_Direccion_y_Sala_Situacional/          ← Estrategia, Misión/Visión, Minutas, Acuerdos, Índice Archivo IA
    ├── 01_Compras_e_Importaciones_China/         ← Fuente única de importaciones (FT, YK, PR, AL, JFC, FREGO)
    │   ├── 00_Control_Maestro/                   ← Mover aquí la hoja oficial Control Maestro de Órdenes
    │   ├── 01_Operaciones_Activas/               ← Carpetas correlativas FT-IMP-2026-XXX / FREGO-IMP-...
    │   ├── 02_Operaciones_Recibidas_Cerradas/    ← Solo expedientes cerrados con Registro de Compra PSK
    │   ├── 03_Proveedores_y_Catalogos/           ← Maestros de costos, FOB, Yiwu, Tenso, Yilvio
    │   └── 04_Plantillas_y_Formatos/             ← Formatos oficiales (FT-FOR-CMP-001, etc.)
    ├── 02_Administracion_y_Finanzas/             ← Núcleo Único Administrativo y Contable (administracion@ + logistica@)
    │   ├── 01_Flujos_de_Caja_y_Presupuesto/      ← Presupuestos, previsiones China y flujos por empresa
    │   ├── 02_Cierres_Mensuales/                 ← Subcarpetas 2026 / 2027 por empresa (FT, YK, PR, AL, JFC)
    │   ├── 03_Plataforma_Fiscal/                 ← Libros, declaraciones, retenciones, SENIAT
    │   └── 04_Plataforma_Gerencial/              ← Reportes gerenciales, CxC/CxP, bancos, conciliaciones
    ├── 03_Operaciones_Almacen_y_Logistica/       ← Stock y mínimos PSK, despachos, Mundo Cargo, galpón Alianza
    ├── 04_Comercial_Ventas_y_Catalogos/          ← Catálogos, fichas técnicas, listas de precios, cuotas, CRM
    ├── 05_Publicidad_Marca_y_Marketing/          ← Absorbe 08_Identidad y Marca + campañas del Consorcio
    ├── 06_Talento_Humano_y_Perfiles/             ← Perfiles de cargo (SS-001), organigrama, evaluaciones
    ├── 07_Normativas_y_Procesos/                 ← Mover desde raíz: manuales FT-MAN-..., normas FT-NOR-...
    ├── 08_Tecnologia_y_PSK/                      ← Mapa BD PSK, proyecto sistema propio Lean 2027
    ├── 09_Empresas_Expedientes_Legales/          ← Subcarpetas FT, YK, PR, AL, JFC (actas, RIF, permisos)
    ├── 12_Proyectos_Antigravity/                 ← Workspace IA, Skills compartidas y Sala Situacional
    └── 99_Archivo_Historico_y_Migracion/         ← Cuarentena ordenada de carpetas viejas ("000 Compartido...", DROPBOX)
```

---

## 5. Matriz General de Permisos por Carpeta (Por Correo Institucional de Área)

| Carpeta | `direccion@` | `administracion@` | `logistica@` | `operaciones@` / `tecnologia@` | `ventas@` | `publicidad@` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `00_Bandeja_de_Entrada_IA` | Owner | Solo su sub-inbox | Solo su sub-inbox | Solo su sub-inbox | Solo su sub-inbox | Solo su sub-inbox |
| `00_Direccion_y_Sala_Situacional` | Owner | Editor | Lector *(minutas)* | Lector *(minutas)* | Lector *(minutas)* | Lector *(minutas)* |
| `01_Compras_e_Importaciones_China` | Owner | Editor *(pagos/activas)* | Lector / Editor *(activas)* | Lector *(FREGO/Alianza)* | — | — |
| `02_Administracion_y_Finanzas` | Owner | **Editor (Líder)** | Editor *(fiscal/gerencial)* | Lector *(Alianza/JFC)* | — | Lector *(Flujo YAKO)* |
| `03_Operaciones_Almacen_y_Logistica` | Owner | Lector | **Editor (Líder)** | Editor *(galpón Alianza)* | Lector | Lector *(YAKO)* |
| `04_Comercial_Ventas_y_Catalogos` | Owner | Lector | Editor *(precios/costos)* | Lector | **Editor (Líder)** | Editor *(catálogos/YAKO)* |
| `05_Publicidad_Marca_y_Marketing` | Owner | Lector | — | Lector | Comentarista | **Editor (Líder)** |
| `06_Talento_Humano_y_Perfiles` | Owner | **Editor** | — | — | — | — |
| `07_Normativas_y_Procesos` | Owner | Editor | Lector | Lector | Lector | Lector |
| `08_Tecnologia_y_PSK` | Owner | Lector | Comentarista *(reglas PSK)* | **Editor (Líder)** | — | — |
| `09_Empresas_Expedientes_Legales` | Owner | **Editor** | Lector *(fiscal)* | Lector *(Alianza/JFC)* | — | Lector *(YAKO)* |
| `12_Proyectos_Antigravity` | Owner | Lector *(skills)* | Lector *(skills)* | Editor *(skills/técnico)* | Lector *(skills)* | Lector *(skills)* |

---

## 6. Plan de Migración Seguro (En Espera hasta Tener Correos Institucionales)

1. **Prerrequisito (en curso):** Crear los **correos institucionales por área** y vincular cada uno a una Cuenta de Google para acceso a Drive/Sheets.
2. **Fase 1 — Arranque Compras China + Buzón IA:**
   - Renombrar la hoja vieja duplicada a `[ARCHIVADO - NO USAR] Control de Ordenes de Compra - China` y moverla a `99_Archivo_Historico`.
   - Mover la hoja oficial a `00_Control_Maestro`, aplicar **rangos protegidos** y otorgar permisos a `administracion@` y `logistica@`.
   - Crear `00_Bandeja_de_Entrada_IA` con sub-buzones por área y activar la rutina automática de clasificación + notificación + `Indice_Archivo_IA`.
3. **Fase 2 — Ordenamiento de Áreas:**
   - Crear las carpetas numeradas `00_`–`09_` y `99_` dentro de `Grupo Potente CAI`, mover ahí `07_Normativas y Procesos` y `08_Identidad y Marca`, y retirar las 4 subcarpetas vacías/legacy dentro de `01_Importaciones China`.
4. **Fase 3 — Cierre de Carpetas Viejas por Personas:**
   - Migrar gradualmente los archivos vigentes de las 5 carpetas `000 Compartido con...` hacia su carpeta de área definitiva y resguardar el historial en `99_Archivo_Historico_y_Migracion`.

---

## 7. Cinco Decisiones Rápidas para Alinear Hoy (Sin Ejecutar Aún)

1. **Lista definitiva de correos institucionales:** confirmar dominio y nombres exactos por área (`administracion@`, `logistica@`, `ventas@`, `publicidad@`, `operaciones@`, `direccion@`).
2. **Permiso de `logistica@` en Control Maestro China:** ¿**Opción A** (Lector/Comentarista en Hoja Maestra + Editor en carpeta de expedientes) u **Opción B** (Editor solo en logística `M–Q` y `Requerimientos por Pedir`, con costos/pagos bloqueados)?
3. **Privacidad del Buzón IA (`00_Bandeja_de_Entrada_IA`):** ¿confirmamos el esquema de **sub-buzones por área** (`Inbox_Administracion`, `Inbox_Logistica`, etc.) para que nadie vea documentos sensibles de otra área antes de clasificarse?
4. **Frecuencia de barrido del Buzón IA:** ¿prefieres que revise y clasifique automáticamente en horarios fijos (ej. 12:00 PM y 5:00 PM usando `/automation`) o solo cuando alguien avise?
5. **Fecha objetivo de puesta en marcha:** definir qué día de esta semana quedan activos los correos institucionales para disparar la Fase 1.
