# Plan de Cuentas Propuesto v2 — Consorcio Potente / Fueltools

- **Archivo Excel listo para revisión:** `sala-situacional/Plan_de_Cuentas_Propuesto_Consorcio_Potente_v2.xlsx`
- **Total filas:** 279 (233 base conservadas · 17 corregidas · 29 nuevas propuestas)

## Resumen de Cambios para Validación (Odelis / Fernando)

| Tipo | Código | Referencia Original | Propuesta v2 | Justificación |
| :--- | :--- | :--- | :--- | :--- |
| Atributo faltante | `6.2.03.006` | IMPUESTOS NACIONALES (sin atributos) | Completar C.Costos=900, Tipo=M, Flujo=NO, VEN-NIF=NO | La fila fue añadida al final sin configuración Profit Plus |
| Atributo faltante | `6.2.05.035` | PLANTA FISICA (sin atributos) | Completar C.Costos=900, Tipo=M, Flujo=NO, VEN-NIF=NO | La fila fue añadida al final sin configuración Profit Plus |
| Atributo faltante | `6.2.05.036` | OTROS BENEFICIOS A TRABAJADORES (sin atributos) | Completar C.Costos=900, Tipo=M, Flujo=NO, VEN-NIF=NO | La fila fue añadida al final sin configuración Profit Plus |
| Bandera errónea | `4.1.01.001` | INGRESOS POR VENTAS (Cta. Gas = SI) | Cambiar Cta. Gas. a NO | Es una cuenta de ingresos, no de gasto |
| Bandera errónea | `1.7.01.004` | AMORT. ACUM. CAMPAÑA PUBLICITARIA (VEN-NIF 2 = NO) | Cambiar BA VEN-NIF 2 a SI | Debe coincidir con su cuenta origen 1.7.01.003 (SI) |
| Bandera a validar | `4.1.01.002 / 8.1.01.001` | OTROS INGRESOS / INGRESOS FINANCIEROS (VEN-NIF 2 = SI) | Cambiar BA VEN-NIF 2 a NO | Consistencia con el resto de partidas de resultados |
| Bandera multimoneda | `1.1.02.010` | BANCO EXTERIOR ($) (Mon. Adic = NO) | Cambiar Mon. Adic. a SI | Cuenta operada en divisas (USD) |
| Auxiliar sugerido | `2.1.12.001` | CUENTAS POR PAGAR ACCIONISTAS (Cta. Aux = NO) | Cambiar Cta. Aux. a SI | Identificar saldos por socio/accionista (ej. José Cerero, Frederick, Elías) |
| Nueva - Tesorería | `1.1.01.011–020` | (No existían cajas en USD) | Cajas Chicas Divisas por sede + Tesorería Central USD | Separar efectivo Bs. vs. USD por sede (Laureles, Ccs, Mérida, Valencia) |
| Nueva - Tesorería | `1.1.02.002 / 011–012` | (Solo 2 bancos genéricos) | Bancos Bs., Bancos Custodia $, Zelle/Billeteras $ | Conciliar saldos reales de bancos y billeteras con Presupuesto y PSK |
| Nueva - Compras China | `1.1.08.005 / 5.1.01.008` | (Todo en Adelantos/Fletes genéricos) | Adelanto Proveedores Exterior (China) + Fletes Internacionales/Courier | Cruce directo con Control Maestro Compras China y costo landed |
| Nueva - Fiscal SENIAT | `1.1.11.004 / 007` | (Solo IVA retenido 75%) | IVA Retenido 100% + Excedente Crédito Fiscal IVA | Cubre retenciones 100% de SPE y arrastre mensual de créditos fiscales |
| Nueva - Fiscal SENIAT | `2.1.11.003 / 005` | (Faltaban ret. 100% e IGTF pasivo) | IVA Retenciones 100% por Enterar + IGTF Percibido 3% por Enterar | Indispensable para empresas calificadas como Sujeto Pasivo Especial |
| Actualizada - Fiscal | `8.2.01.006` | I.D.B. o I.T.F. | I.G.T.F. (3% PAGOS EN DIVISAS) | Actualizar nomenclatura fiscal vigente (no deducible ISLR) |
| Nueva - Parafiscal | `2.1.10.014 / 6.2.01.017` | (No existía LOPPP) | Contribución Especial de Pensiones 9% (Pasivo y Gasto) | Obligación mensual vigente en Venezuela (SENIAT) |
| Nueva - Resultados | `8.3.01.001` | (Solo existía pasivo 2.1.11.004) | IMPUESTO SOBRE LA RENTA (I.S.L.R.) DEL EJERCICIO | Permitir cerrar P&L con Utilidad Antes y Después de Impuestos |
| Nueva - Activos Fijos | `1.3.01.010–011` | (Solo mobiliario/computación/vehículos) | Maquinaria, Equipos de Almacén y Seguridad + Deprec. Acum. | Registrar inversiones CAPEX (UPS, videovigilancia, control acceso, almacén) |
| Nueva - Comercial | `4.1.01.010–013` | (Una sola cuenta de ventas) | Ventas por línea: Repuestos, Máquinas, Químicos, Serv. Técnico | Opcional: medir rentabilidad por línea de negocio del Consorcio |
| Corrección ortográfica | `6 cuentas` | SULEDOS, TRAMTES, AGOSAJO, ESTATUARIAS, APARTES, EN COMIENDAS | Nombres corregidos | Limpieza formal para reportes gerenciales y estados financieros |
