---
name: psk-mysql-analytics
description: >-
  Consulta y analiza en modo estrictamente de solo lectura (sin bloqueos ni modificaciones)
  las bases de datos MySQL del sistema Administrativo PSK en 100.80.166.47 para extraer
  ventas en Bs. y USD según tasa de cambio, devoluciones, cuentas por cobrar, inventario,
  compras y métricas por empresa.
---

# Habilidad: Análisis de Datos Administrativos PSK (MySQL Read-Only)

Esta habilidad permite consultar de forma **100% segura, sin bloqueos (`READ UNCOMMITTED`) y de solo lectura (`READ ONLY`)** el servidor MySQL (`100.80.166.47:3306`, MySQL `5.5.62`) y extraer información financiera, comercial y operativa de cualquiera de las empresas registradas.

---

## 1. Herramienta de Conexión Segura (Sin Bloqueos)

El script [`scripts/mysql_ro.rb`](./scripts/mysql_ro.rb) implementa el protocolo nativo de MySQL usando únicamente la librería estándar de Ruby del sistema (`/usr/bin/ruby`), sin requerir clientes externos:

- Configura automáticamente `SET SESSION TRANSACTION ISOLATION LEVEL READ UNCOMMITTED` y `SET SESSION TRANSACTION READ ONLY` al abrir la sesión para garantizar **cero bloqueos** sobre las tablas en producción.
- Bloquea por código cualquier sentencia que no sea `SELECT`, `SHOW`, `DESCRIBE`, `DESC` o `EXPLAIN`.
- Se conecta por defecto a `100.80.166.47:3306` con el usuario `ia_lector`.

### Uso del comando
```bash
/usr/bin/ruby "/Users/josecerero/Library/CloudStorage/GoogleDrive-jgcerero@gmail.com/Mi unidad/Grupo Potente CAI/12_Proyectos_Antigravity/.agents/skills/psk-mysql-analytics/scripts/mysql_ro.rb" "SQL_QUERY_1" "SQL_QUERY_2"
```
*(Nota: Intenta primero en modo sandbox; si el acceso de red a `100.80.166.47` requiere permiso fuera del sandbox, ejecuta con `BypassSandbox: true` manteniendo el mismo `toolSummary`).*

---

## 2. Directorio de Empresas y Bases de Datos

El catálogo maestro reside en `adminmatriz.empresas`. Cada organización maneja su esquema propio (normal/fiscal y gestión `G-`):

| Base de Datos | `id_empresa` | Nombre de la Empresa | RIF | Tipo |
| :--- | :--- | :--- | :--- | :--- |
| `adminyakoc2` | `YAKOC2` | **G -DIST. YAKO AUTOPARTES, C.A.** | `J000000000` | Gestión (`G-`) |
| `adminyakoca` | `YAKOCA` | **DISTRIBUIDORA YAKO AUTOPARTES, C.A.** | `J-50444956-3` | Fiscal / Normal |
| `adminfuelt2` | `FUELT2` | **G-FUELTOOLS, C.A.** | `J-404021841` | Gestión (`G-`) |
| `adminfuelto` | `FUELTO` | **FUELTOOLS, C.A.** | `J-404021841` | Fiscal / Normal |
| `adminaceit2` | `ACEIT2` | **G-SOLUCIONES INDUSTRIALES ALIANZA, C.A.** | `J-41303083-7` | Gestión (`G-`) |
| `adminaceite` | `ACEITE` | **SOLUCIONES INDUSTRIALES ALIANZA, C.A.** | `J-41303083-7` | Fiscal / Normal |
| `adminautop2` | `AUTOP2` | **G-DISTRIBUIDORA PUENTE REAL, C.A** | `J000000000` | Gestión (`G-`) |
| `adminautopa` | `AUTOPA` | **JOSE CERERO** | `J000000000` | Fiscal / Normal |
| `adminjfc200` | `JFC200` | **G- JFC AUTOPARTES ARAGUA, C.A.** | `l000000000` | Gestión (`G-`) |
| `adminjfc000` | `JFC000` | **JFC AUTOPARTES ARAGUA, C.A.** | `J-50255679-6` | Fiscal / Normal |
| `adminmatriz` | `MATRIZ` | **EMPRESA MODELO** | — | Matriz / Plantilla |

---

## 3. Reglas Críticas del Modelo de Datos PSK

### A. Monedas y Conversión a Dólares (`Bs.` a `USD`)
1. **Todos los montos en `operti`, `opermv`, `devolti` y `devolmv` están expresados en Bolívares (`Bs.`)**, incluso cuando la columna `moneda = '001'` (Dólar).
2. **Tasa de cambio del documento**:
   - Cuando `moneda = '000'` (Bolívar): `factorcamb` vale `1.000000000000` y la tasa de cambio en Bs./USD está almacenada en `factorreferencial`.
   - Cuando `moneda = '001'` (Dólar): tanto `factorcamb` como `factorreferencial` contienen la tasa de cambio en Bs./USD (ej. `889.58`).
3. **Fórmula estándar para obtener el monto en USD según tasa de cambio de cada documento**:
   ```sql
   CASE
     WHEN factorreferencial > 0 THEN totneto / factorreferencial
     WHEN factorcamb > 1 THEN totneto / factorcamb
     ELSE 0
   END
   ```
   *(Usar `totneto` para venta neta sin IVA, `totimpuest` para el IVA y `totalfinal` para el total con IVA).*

### B. Tipos de Documento en `operti` y Prevención de Duplicidad (`FAC` vs `NOT`)
En la tabla `operti` (encabezado de operaciones de clientes):
- `FAC`: Facturas de venta.
- `NOT`: Notas de entrega.
  - **Regla crítica anti-duplicidad**: Cuando una Nota de Entrega (`NOT`) se importa/convierte en Factura (`FAC`) o se emite simultáneamente con ella, el sistema PSK marca en el registro `NOT` el campo `seimporto = 1` y coloca el número de factura en `aplicadoa` (y vincula `orden`).
  - Por lo tanto, **nunca se deben sumar las `NOT` con `seimporto = 1` junto con las `FAC`**, ya que esas ventas ya están incluidas en `FAC`. Si se desean incluir Notas de Entrega pendientes no facturadas, filtrar únicamente ` (tipodoc = 'NOT' AND seimporto = 0)`.
- `REC`: Recibos de cobro / caja (pagos recibidos; no son ventas sino cobranzas).
- `PRE`: Presupuestos / cotizaciones (no son ventas ejecutadas).
- `PED` / `ESP`: Pedidos / En espera.
- `N/C` y `N/D`: Notas de Crédito y Notas de Débito administrativas/CxC.

### C. Devoluciones en Ventas (`devolti` / `devolmv`)
- Las devoluciones de mercancía sobre facturas se registran en `devolti` (`tipodoc = 'DEV'`), donde sí se conserva el `factorreferencial` (tasa de cambio) de la devolución y la factura afectada en `aplicadoa` / `referencia`.
- Al mismo tiempo, PSK genera una `N/C` en `operti` (con `factorreferencial = 0`) para afectar Cuentas por Cobrar, y si la factura ya estaba pagada, genera una `N/D` con prefijo `*` en `operti` para compensar el saldo de CxC.
- **Para calcular Devoluciones en Ventas (en Bs. y USD)**, consultar siempre `devolti WHERE tipodoc = 'DEV'`.

### D. Estatus de Documentos (`estatusdoc`)
- `'0'`: Pendiente (a crédito / sin cobrar o por aplicar).
- `'1'`: Abonado parcialmente.
- `'2'`: Procesado / Pagado / Cancelado.
- `'3'`: Anulado.

---

## 4. Consultas Plantilla (SQL)

### Resumen de Ventas en Bs. y USD por Empresa
```sql
SELECT
  'Facturas (FAC)' AS concepto,
  COUNT(*) AS documentos,
  ROUND(SUM(totneto), 2) AS venta_sin_iva_bs,
  ROUND(SUM(totimpuest), 2) AS iva_bs,
  ROUND(SUM(totalfinal), 2) AS total_con_iva_bs,
  ROUND(SUM(CASE WHEN factorreferencial > 0 THEN totneto / factorreferencial WHEN factorcamb > 1 THEN totneto / factorcamb ELSE 0 END), 2) AS venta_sin_iva_usd,
  ROUND(SUM(CASE WHEN factorreferencial > 0 THEN totalfinal / factorreferencial WHEN factorcamb > 1 THEN totalfinal / factorcamb ELSE 0 END), 2) AS total_con_iva_usd
FROM adminyakoc2.operti
WHERE tipodoc = 'FAC' AND estatusdoc != '3'
UNION ALL
SELECT
  'Devoluciones (DEV)' AS concepto,
  COUNT(*) AS documentos,
  ROUND(SUM(totneto), 2) AS venta_sin_iva_bs,
  ROUND(SUM(totimpuest), 2) AS iva_bs,
  ROUND(SUM(totalfinal), 2) AS total_con_iva_bs,
  ROUND(SUM(CASE WHEN factorreferencial > 0 THEN totneto / factorreferencial WHEN factorcamb > 1 THEN totneto / factorcamb ELSE 0 END), 2) AS venta_sin_iva_usd,
  ROUND(SUM(CASE WHEN factorreferencial > 0 THEN totalfinal / factorreferencial WHEN factorcamb > 1 THEN totalfinal / factorcamb ELSE 0 END), 2) AS total_con_iva_usd
FROM adminyakoc2.devolti
WHERE tipodoc = 'DEV' AND estatusdoc != '3';
```

### Ventas Mensuales en Bs. y USD
```sql
SELECT
  DATE_FORMAT(emision, '%Y-%m') AS mes,
  COUNT(*) AS facturas,
  ROUND(SUM(totneto), 2) AS neto_bs,
  ROUND(SUM(totimpuest), 2) AS iva_bs,
  ROUND(SUM(totalfinal), 2) AS total_bs,
  ROUND(SUM(CASE WHEN factorreferencial > 0 THEN totneto / factorreferencial WHEN factorcamb > 1 THEN totneto / factorcamb ELSE 0 END), 2) AS neto_usd,
  ROUND(SUM(CASE WHEN factorreferencial > 0 THEN totalfinal / factorreferencial WHEN factorcamb > 1 THEN totalfinal / factorcamb ELSE 0 END), 2) AS total_usd
FROM adminyakoc2.operti
WHERE tipodoc = 'FAC' AND estatusdoc != '3'
GROUP BY mes
ORDER BY mes;
```
