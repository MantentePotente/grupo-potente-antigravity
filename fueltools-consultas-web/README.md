# Fueltools — Portal Privado de Consultas Técnicas (`FT-NOR-TEC-001`)

Aplicación web privada de consultas técnicas bidireccionales (*vehículo → piezas* y *pieza/código → vehículos*) para **Fueltools C.A.**, **Distribuidora YAKO** y **Distribuidora Puente Real**.

## Funcionalidades Implementadas

1. **Control de Acceso Cerrado (Aprobación + Revocación Inmediata):**
   - Registro de nuevos usuarios en estado **`Pendiente`** (pantalla bloqueada hasta aprobación).
   - Panel Admin para **Aprobar**, **Desactivar** o **Reactivar** usuarios en 1 clic.
   - Al desactivar un usuario, sus sesiones activas se destruyen al instante.
2. **Consultas Técnicas Libres (Bidireccionales):**
   - Motor de búsqueda local inteligente + integración oficial con **Gemini 2.5 Flash** (`FT-NOR-TEC-001` estricto: cero invención de códigos Fueltools).
   - Modo respaldo automático si aún no se configura `GEMINI_API_KEY`.
3. **Sincronización con 4 Google Sheets Oficiales:**
   - `01_Maestro_Morfologia_y_Kits_Fueltools`
   - `02_Aplicaciones_Vehiculares_Inyectores`
   - `Base_Datos_Inyectores_Kits_Aplicaciones`
   - `2026 Maestro Anterior de Aplicaciones PARTES AUTOMOTRICEZ JGCERERO` (`Tabla de Aplicaciones`)
4. **Cruce Seguro de Disponibilidad PSK (Solo Gestión `G-`):**
   - Consulta en modo estrictamente `READ ONLY / READ UNCOMMITTED` a `adminfuelt2` (Fueltools), `adminyakoc2` (YAKO) y `adminautop2` (Puente Real).
   - Expone al equipo **únicamente si está Disponible y qué empresa lo tiene** (nunca cantidades exactas).
5. **Preparado para Imágenes `1200×1200` y Enlaces Web:**
   - Coloca cualquier PNG en `data/product_images/` con nombre `[CODIGO]_01_main_1200x1200_300DPI.png` o `[CODIGO].png` y aparecerá automáticamente en las tarjetas.
   - Gestiona enlaces `WEB` y `Ficha Técnica` por código directamente desde el Panel Admin.

## Cómo Iniciar en Mac

Opción 1: Haz doble clic en `iniciar.command`.

Opción 2 (Terminal):
```bash
python3 server.py
```
Luego abre: http://127.0.0.1:8080

## Credenciales Iniciales de Administrador
- **Correo:** `jgcerero@gmail.com`
- **Contraseña inicial:** `Fueltools2026!` *(puedes cambiarla desde el Panel Admin)*

## Configurar Gemini API Key
1. Entra a https://aistudio.google.com/ con tu cuenta de Google.
2. Haz clic en **Get API key → Create API key**.
3. Pégala directamente en **Panel Admin → Configuración Gemini API** (o en `.env.local` como `GEMINI_API_KEY=...`).
