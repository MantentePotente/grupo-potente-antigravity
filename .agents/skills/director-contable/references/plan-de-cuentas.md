# Plan de Cuentas Contable de Referencia — Consorcio Potente / Fueltools

- **Origen:** Exportación base Profit Plus Contabilidad (`Sheet1 (2)`, fecha plantilla `08/11/2023`, personalizada con notas operativas de `FUELTOOLS03`).
- **Normativa:** Contabilidad venezolana (`BA VEN-NIF`, clasificación Monetaria `M` / No Monetaria `NM` / Neutra `N`, ajuste fiscal, flujo de efectivo).
- **Estructura jerárquica:** 4 niveles (`X.X.XX.XXX`).
- **Centro de costos base actual:** `900` *(pendiente definir apertura por sede/unidad si aplica)*.

---

## 1. ACTIVOS

### 1.1. CIRCULANTES
| Código | Cuenta Contable | Aux | Mon.Ad | Doc | Gas | Tipo | Fiscal | Excl.F | VEN-NIF 2 | Flujo E. | Notas Operativas (`FUELTOOLS03`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `1.1.01.` | **CAJAS** | | | | | | | | | | |
| `1.1.01.001` | CAJA CHICA 1 | NO | NO | NO | NO | M | NO | NO | NO | SI | **Los Laureles** |
| `1.1.01.002` | CAJA CHICA 2 | NO | NO | NO | NO | M | NO | NO | NO | SI | **Caracas** |
| `1.1.01.003` | CAJA CHICA 3 | NO | NO | NO | NO | M | NO | NO | NO | SI | **Mérida** |
| `1.1.01.004` | CAJA CHICA 4 | NO | NO | NO | NO | M | NO | NO | NO | SI | **Valencia** |
| `1.1.02.` | **BANCOS** | | | | | | | | | | |
| `1.1.02.001` | BANCO NACIONAL | NO | NO | NO | NO | M | NO | NO | NO | SI | *Pendiente abrir subcuentas por banco Bs.* |
| `1.1.02.010` | BANCO EXTERIOR ($) | NO | NO | NO | NO | M | NO | NO | NO | SI | *Recomendado `Mon.Ad = SI` y abrir subcuentas USD/Zelle* |
| `1.1.03.` | **COLOCACIONES** | | | | | | | | | | |
| `1.1.04.` | **EFECTOS POR COBRAR** | | | | | | | | | | |
| `1.1.04.001` | EFECTOS POR COBRAR NACIONALES | SI | NO | SI | NO | M | NO | NO | NO | SI | |
| `1.1.04.002` | EFECTOS POR COBRAR EXTERIOR | SI | SI | SI | NO | M | NO | NO | NO | SI | |
| `1.1.05.` | **CUENTAS POR COBRAR** | | | | | | | | | | |
| `1.1.05.001` | CUENTAS POR COBRAR NACIONALES | SI | NO | SI | NO | M | NO | NO | NO | SI | Cruce con CxC PSK |
| `1.1.05.002` | CUENTAS POR COBRAR EXTERIOR | SI | SI | SI | NO | M | NO | NO | NO | SI | |
| `1.1.05.099` | CLIENTE GENERICO | NO | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.06.` | **CUENTAS POR COBRAR TRABAJADORES** | | | | | | | | | | |
| `1.1.06.001` | PRESTAMOS DIRECTORES | SI | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.06.002` | PRESTAMOS NOMINA CONFIDENCIAL | SI | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.06.003` | PRESTAMOS NOMINA EMPLEADOS | SI | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.06.004` | PRESTAMOS NOMINA OBREROS | SI | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.07.` | **CUENTAS POR COBRAR ACCIONISTAS** | | | | | | | | | | |
| `1.1.07.001` | CUENTAS POR COBRAR ACCIONISTAS | SI | NO | NO | NO | M | NO | SI | NO | SI | Exclusión fiscal = SI |
| `1.1.08.` | **OTRAS CUENTAS POR COBRAR** | | | | | | | | | | |
| `1.1.08.001` | CUENTAS POR COBRAR INTERCOMPAÑIA | SI | NO | NO | NO | M | NO | SI | NO | SI | Clave para consolidado Consorcio Potente |
| `1.1.08.002` | ADELANTO DE PROVEEDORES | SI | NO | NO | NO | M | NO | NO | NO | SI | Cruce con anticipos Compras China |
| `1.1.08.003` | INTERESES POR COBRAR | NO | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.08.004` | CHEQUES DEVUELTOS | SI | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.09.` | **PROVISION CUENTAS INCOBRABLES** | | | | | | | | | | |
| `1.1.09.001` | PROVISION CUENTAS INCOBRABLES NACIONALES | NO | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.09.002` | PROVISION CUENTAS INCOBRABLES EXTERIOR | NO | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.10.` | **INVENTARIOS** | | | | | | | | | | |
| `1.1.10.001` | INVENTARIO MATERIA PRIMA | NO | NO | NO | NO | NM | SI | NO | SI | SI | Aplica especialmente a Alianza (químicos/empaques) |
| `1.1.10.002` | INVENTARIO PRODUCTO TERMINADO | NO | NO | NO | NO | NM | SI | NO | SI | SI | |
| `1.1.10.003` | INVENTARIO VENTA | NO | NO | NO | NO | NM | SI | NO | SI | SI | Cruce con inventario PSK (`articulo`) |
| `1.1.10.004` | INVENTARIO MERCANCIA EN TRANSITO | NO | NO | NO | NO | NM | SI | NO | SI | SI | Cruce con Compras China en tránsito (60–70+ días) |
| `1.1.11.` | **IMPUESTOS PAGADOS POR ANTICIPADO** | | | | | | | | | | |
| `1.1.11.001` | I.S.L.R. DECLARACION ESTIMADA | NO | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.11.002` | I.S.L.R. RETENIDO POR TERCEROS (CLIENTES) | NO | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.11.003` | I.V.A RETENIDO 75% (CONTRIBUYENTES ESPECIALES) | NO | NO | NO | NO | M | NO | NO | NO | SI | *Evaluar agregar 100% y excedente crédito fiscal* |
| `1.1.11.006` | I.V.A (CREDITO FISCAL) | NO | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.11.009` | PATENTE MUNICIPAL ESTIMADA | NO | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.12.` | **GASTOS PREPAGADOS** | | | | | | | | | | |
| `1.1.12.001` | SEGUROS H.C.M. PAGADOS POR ANTICIPADO | NO | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.12.002` | SEGUROS VEHICULOS PAGADOS POR ANTICIPADO | NO | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.12.003` | SEGUROS DE VIDA PAGADOS POR ANTICIPADO | NO | NO | NO | NO | M | NO | NO | NO | SI | |
| `1.1.12.004` | ALQUILERES PAGADOS POR ANTICIPADO | NO | NO | NO | NO | M | NO | NO | NO | SI | |

### 1.2. INVERSIONES A LARGO PLAZO · 1.3. PROPIEDAD, PLANTA Y EQUIPO · 1.4. INTANGIBLES · 1.7. CARGOS DIFERIDOS · 1.8. OTROS ACTIVOS
| Código | Cuenta Contable | Tipo | Fiscal | VEN-NIF 2 | Flujo E. |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `1.2.` | **INVERSIONES A LARGO PLAZO** | | | | |
| `1.3.01.001` | TERRENOS | NM | SI | SI | SI |
| `1.3.01.002` | EDIFICIOS | NM | SI | SI | SI |
| `1.3.01.003` | DEPREC. ACUM. EDIFICIO | NM | SI | SI | SI |
| `1.3.01.004` | MOBILIARIO | NM | SI | SI | SI |
| `1.3.01.005` | DEPREC. ACUM. MOBILIARIO | NM | SI | SI | SI |
| `1.3.01.006` | EQUIPOS DE COMPUTACION | NM | SI | SI | SI |
| `1.3.01.007` | DEPREC. ACUM. EQUIPOS DE COMPUTACION | NM | SI | SI | SI |
| `1.3.01.008` | VEHICULOS | NM | SI | SI | SI |
| `1.3.01.009` | DEPREC. ACUM. VEHICULOS | NM | SI | SI | SI |
| `1.4.01.001` | PATENTE (MARCA COMERCIAL) | NM | SI | SI | SI |
| `1.4.01.002` | AMORT. ACUM. PATENTE | NM | SI | SI | SI |
| `1.4.01.003` | PROGRAMAS DE COMPUTACION | NM | SI | SI | SI |
| `1.4.01.004` | AMORT. ACUM. PROGRAMAS DE COMPUTACION | NM | SI | SI | SI |
| `1.7.01.001` | GASTOS DE CONSTITUCION | NM | SI | SI | SI |
| `1.7.01.002` | AMORT. ACUM. GASTOS DE CONSTITUCION | NM | SI | SI | SI |
| `1.7.01.003` | CAMPAÑA PUBLICITARIA | NM | SI | SI | SI |
| `1.7.01.004` | AMORT. ACUM. CAMPAÑA PUBLICITARIA | NM | SI | NO *(revisar)* | SI |
| `1.7.01.005` | MEJORAS A LA PROPIEDAD ARRENDADA | NM | SI | SI | SI |
| `1.7.01.006` | AMORT. ACUM. MEJORAS A LA PROPIEDAD ARRENDADA | NM | SI | SI | SI |
| `1.8.01.001` | DEPOSITOS EN GARANTIA | M | NO | NO | SI |

---

## 2. PASIVOS

### 2.1. CIRCULANTE
| Código | Cuenta Contable | Aux | Mon.Ad | Doc | Tipo | Flujo E. | Notas |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `2.1.01.001` | EFECTOS POR PAGAR BANCARIOS | SI | NO | SI | M | SI | |
| `2.1.01.006` | EFECTOS POR PAGAR NACIONALES | SI | SI | SI | M | SI | |
| `2.1.01.007` | EFECTOS POR PAGAR EXTERIOR | SI | SI | SI | M | SI | |
| `2.1.02.001` | CUENTAS POR PAGAR NACIONALES | SI | NO | SI | M | SI | Cruce con CxP PSK |
| `2.1.02.002` | CUENTAS POR PAGAR EXTERIOR | SI | SI | SI | M | SI | Proveedores China / agentes carga |
| `2.1.04.001` | NOMINA POR PAGAR | SI | NO | NO | M | SI | |
| `2.1.04.002` | PRESTACIONES SOCIALES | SI | NO | NO | M | SI | |
| `2.1.04.003` | INTERESES DE PRESTACIONES | SI | NO | NO | M | SI | |
| `2.1.04.004` | VACACIONES | SI | NO | NO | M | SI | |
| `2.1.04.005` | BONO VACACIONAL | SI | NO | NO | M | SI | |
| `2.1.04.007` | UTILIDADES | SI | NO | NO | M | SI | |
| `2.1.07.` | **GASTOS ACUMULADOS POR PAGAR** | | | | | | *(Sin subcuentas aún)* |
| `2.1.10.001` | SEGURO SOCIAL OBLIGATORIO (TRABAJADORES) | NO | NO | NO | M | SI | |
| `2.1.10.002` | PARO FORZOSO (TRABAJADORES) | NO | NO | NO | M | SI | RPE |
| `2.1.10.003` | LEY DE POLITICA HABITACIONAL (TRABAJADORES) | NO | NO | NO | M | SI | FAOV |
| `2.1.10.004` | I.N.C.E. (TRABAJADORES) | NO | NO | NO | M | SI | INCES |
| `2.1.10.005` | I.S.L.R. RETENIDO A TRABAJADORES | NO | NO | NO | M | SI | |
| `2.1.10.010` | SEGURO SOCIAL OBLIGATORIO (PATRONAL) | NO | NO | NO | M | SI | |
| `2.1.10.011` | PARO FORZOSO (PATRONAL) | NO | NO | NO | M | SI | RPE |
| `2.1.10.012` | LEY DE POLITICA HABITACIONAL (PATRONAL) | NO | NO | NO | M | SI | FAOV |
| `2.1.10.013` | I.N.C.E. (PATRONAL) | NO | NO | NO | M | SI | INCES *(evaluar agregar Contribución Pensiones 9%)* |
| `2.1.11.001` | I.V.A. (DEBITO FISCAL) | NO | NO | NO | M | SI | |
| `2.1.11.002` | I.V.A RETENCIONES 75% POR ENTERAR (CONTRIBUYENTE ESPECIAL) | NO | NO | NO | M | SI | *Evaluar agregar 100% e IGTF por enterar* |
| `2.1.11.004` | I.S.L.R. POR PAGAR | NO | NO | NO | M | SI | |
| `2.1.11.006` | I.S.L.R. RETENCIONES A TERCEROS POR ENTERAR | NO | NO | NO | M | SI | |
| `2.1.11.009` | PATENTE MUNICIPAL | NO | NO | NO | M | SI | |
| `2.1.12.001` | CUENTAS POR PAGAR ACCIONISTAS | NO | NO | NO | M | SI | |
| `2.1.13.001` | CUENTAS POR PAGAR INTERCOMPAÑIA | SI | NO | NO | M | SI | Clave para eliminaciones intercompañía |
| `2.1.13.002` | ADELANTOS DE CLIENTES | SI | NO | NO | M | SI | Ej. preventa de máquinas |
| `2.1.13.003` | INTERESES POR PAGAR | NO | NO | NO | M | SI | |

### 2.2. LARGO PLAZO · 2.6. CREDITOS DIFERIDOS · 2.8. OTROS PASIVOS
| Código | Cuenta Contable | Tipo | Fiscal | VEN-NIF 2 | Flujo E. |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `2.2.01.001` | HIPOTECAS POR PAGAR | M | NO | NO | NO |
| `2.6.01.001` | ALQUILERES COBRADOS POR ANTICIPADO | NM | SI | SI | SI |
| `2.6.01.002` | REALIZACION ALQUILERES COBRADOS POR ANTICIPADO | NM | SI | SI | SI |
| `2.6.01.003` | INTERESES COBRADOS POR ANTICIPADO | M | NO | NO | SI |
| `2.8.` | OTROS PASIVOS *(sin subcuentas)* | | | | |

---

## 3. PATRIMONIO
| Código | Cuenta Contable | Tipo | Fiscal | VEN-NIF 2 |
| :--- | :--- | :---: | :---: | :---: |
| `3.1.01.001` | CAPITAL SOCIAL SUSCRITO | NM | SI | SI |
| `3.1.01.002` | CAPITAL SOCIAL NO PAGADO | NM | SI | SI |
| `3.3.01.001` | RESERVA ESTATUARIAS *(corregir a Estatutarias)* | NM | SI | SI |
| `3.3.01.002` | RESERVA LEGAL | NM | SI | SI |
| `3.3.01.003` | RESERVA VOLUNTARIAS | NM | SI | SI |
| `3.4.01.001` | UTILIDADES NO DISTRIBUIDAS | NM | SI | SI |
| `3.4.02.001` | UTILIDAD DEL EJERCICIO | NM | SI | SI |
| `3.4.02.002` | PERDIDA DEL EJERCICIO | NM | SI | SI |
| `3.7.01.001` | ACTUALIZACION DEL PATRIMONIO | N | NO | NO |
| `3.7.01.002` | REAJUSTE POR INFLACION | N | NO | NO |
| `3.7.01.003` | EXCLUSIONES FISCALES | N | NO | NO |

---

## 4. INGRESOS
| Código | Cuenta Contable | Tipo | Gas | VEN-NIF 2 | Notas |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `4.1.01.001` | INGRESOS POR VENTAS | M | SI *(revisar → NO)* | NO | Cruce con `operti` (`FAC`) PSK |
| `4.1.01.002` | OTROS INGRESOS | M | NO | SI *(revisar → NO)* | |
| `4.1.01.004` | DEVOLUCIONES Y AJUSTES EN VENTAS | M | NO | NO | Cruce con `devolti` (`DEV`) PSK |
| `4.1.01.005` | DESCUENTOS EN VENTAS | M | NO | NO | |

---

## 5. COSTO DE VENTAS
| Código | Cuenta Contable | Tipo | Notas |
| :--- | :--- | :---: | :--- |
| `5.1.01.001` | COSTO DE VENTA | M | |
| `5.1.01.002` | COMPRAS | M | |
| `5.1.01.003` | DEVOLUCIONES Y AJUSTES EN COMPRAS | M | |
| `5.1.01.004` | DESCUENTOS EN COMPRAS | M | |
| `5.1.01.005` | FLETES SOBRE COMPRAS | M | Nacionales / Internacionales |
| `5.1.01.006` | SEGUROS DE COMPRAS | M | |
| `5.1.01.007` | GASTOS DE IMPORTACION | M | Aduana, aranceles, logística China |
| `5.1.01.009` | OTROS GASTOS DE COMPRAS | M | |

---

## 6. GASTOS

### 6.1. GASTOS DE VENTAS
| Código | Cuenta Contable | Tipo | Notas Operativas (`FUELTOOLS03`) |
| :--- | :--- | :---: | :--- |
| `6.1.01.001` | SUELDO DE VENDEDORES | M | |
| `6.1.01.002` | COMISIONES VENDEDORAS | M | |
| `6.1.01.003` | PUBLICIDAD Y MERCADEO | M | Gestión publicidad Elías Cerero |
| `6.1.01.004` | VIATICOS Y GASTOS DE VIAJE | M | |
| `6.1.01.005` | GASTOS DE EMBALAJE | M | |
| `6.1.01.008` | FLETES Y ENCOMIENDAS | M | *(En archivo: `FLETES Y EN COMIENDAS`)* |
| `6.1.01.009` | GASTOS POR CURSOS | M | |
| `6.1.01.010` | SUMINISTROS PARA SERVICIO TECNICO | M | **Partes y piezas de máquinas y repuestos** |

### 6.2. GASTOS DE ADMINISTRACION

#### 6.2.01. GASTOS DE PERSONAL
| Código | Cuenta Contable | Tipo | Notas Operativas (`FUELTOOLS03`) |
| :--- | :--- | :---: | :--- |
| `6.2.01.001` | SUELDOS Y SALARIOS | M | |
| `6.2.01.003` | PRESTACIONES SOCIALES | M | |
| `6.2.01.004` | INTERESES PRESTACIONES SOCIALES | M | |
| `6.2.01.005` | VACACIONES | M | |
| `6.2.01.006` | BONO VACACIONAL | M | |
| `6.2.01.007` | UTILIDADES | M | |
| `6.2.01.008` | CESTATICKET SOCIALISTA | M | |
| `6.2.01.009` | BONO TODO BIEN | M | |
| `6.2.01.010` | CANATAME | M | |
| `6.2.01.011` | IVSS | M | |
| `6.2.01.012` | PARO FORZOSO | M | RPE |
| `6.2.01.013` | BANAVIH | M | FAOV |
| `6.2.01.014` | INCES | M | |
| `6.2.01.015` | BENEFICIOS AL PERSONAL | M | **Seres previsivos, odontología y afines** |
| `6.2.01.016` | SUELDOS DIRECTIVOS | M | *(En archivo: `SULEDOS DIRECTIVOS`)* |

#### 6.2.02. HONORARIOS PROFESIONALES
| Código | Cuenta Contable | Tipo | Notas Operativas (`FUELTOOLS03`) |
| :--- | :--- | :---: | :--- |
| `6.2.02.001` | ASESORIA JURIDICA | M | **Dra. Lizet** |
| `6.2.02.002` | ASESORIA FINANCIERA | M | |
| `6.2.02.003` | ASESORIA TECNICA | M | **Frederick Moreno, Dajhon Oscio** |

#### 6.2.03. IMPUESTOS Y CONTRIBUCIONES
| Código | Cuenta Contable | Tipo | Notas Operativas (`FUELTOOLS03`) |
| :--- | :--- | :---: | :--- |
| `6.2.03.001` | PATENTE MUNICIPAL | M | **Licencia de Actividades Económicas** |
| `6.2.03.002` | ASEO MUNICIPAL | M | |
| `6.2.03.003` | PUBLICIDAD Y PROPAGANDA COMERCIAL | M | |
| `6.2.03.004` | MEDIO AMBIENTE | M | |
| `6.2.03.005` | MULTAS Y REPARO | M | No deducible fiscalmente (ISLR) |
| `6.2.03.006` | IMPUESTOS NACIONALES | *(sin atributos)* | *Completar atributos en Profit Plus* |

#### 6.2.05. SERVICIOS BASICOS Y GASTOS GENERALES
| Código | Cuenta Contable | Gas | Tipo | Notas Operativas (`FUELTOOLS03`) |
| :--- | :--- | :---: | :---: | :--- |
| `6.2.05.001` | ELECTRICIDAD | SI | M | |
| `6.2.05.002` | TELEFONIA | SI | M | |
| `6.2.05.003` | CONDOMINIO | SI | M | |
| `6.2.05.004` | GASTOS DE REPARACION Y MANTENIMIENTO DE VEHICULOS | SI | M | |
| `6.2.05.006` | INTERNET | NO | M | |
| `6.2.05.007` | ENCOMIENDAS | NO | M | |
| `6.2.05.008` | ALQUILERES | NO | M | |
| `6.2.05.010` | GASTOS DE VIAJES | SI | M | |
| `6.2.05.011` | GASTOS DE REPRESENTACION | NO | M | |
| `6.2.05.012` | ARTICULOS DE OFICINA | NO | M | **Papelería, tóner, calculadoras, sacagrapas, engrapadoras** |
| `6.2.05.013` | ARTICULOS DE LIMPIEZA | NO | M | **Limpiadores, eliminadores de olor, Glade, Pride, coletos** |
| `6.2.05.015` | GASTO DE CONSUMO INTERNO | NO | M | **Café, azúcar** |
| `6.2.05.016` | SEGUROS DE VEHICULOS | NO | M | |
| `6.2.05.017` | ADIESTRAMIENTO AL PERSONAL | NO | M | |
| `6.2.05.018` | MANTENIMIENTO DE EQUIPOS | NO | M | **Impresoras, equipos de A/A, computación y maquinarias en general** |
| `6.2.05.019` | LIMPIEZA Y ASEO DE OFICINA | NO | M | **Domésticas a destajo (como Caracas) y jardinería** |
| `6.2.05.020` | DONACION | NO | M | |
| `6.2.05.021` | DOTACION | SI | M | |
| `6.2.05.028` | AMORTIZACIONES | NO | M | |
| `6.2.05.029` | DEPRECIACIONES | NO | M | |
| `6.2.05.030` | PERDIDA EN CUENTAS INCOBRABLES | NO | M | |
| `6.2.05.031` | FORMALIDADES Y TRAMITES | NO | M | *(En archivo: `FORMALIDADES Y TRAMTES`)* |
| `6.2.05.032` | AGASAJO AL PERSONAL | NO | M | *(En archivo: `AGOSAJO AL PERSONAL`)* — **Cumpleaños, torta, refrescos y bebidas con alcohol** |
| `6.2.05.033` | GASTOS DE COMIDA Y CAFETIN | NO | M | **Comidas durante reuniones y en los cierres** |
| `6.2.05.034` | CONVENIOS CON TERCEROS | NO | M | **Línea Blanca** |
| `6.2.05.035` | PLANTA FISICA | *(sin atributos)* | | **Cables, tapacantos, breakers, gastos de reparaciones** |
| `6.2.05.036` | OTROS BENEFICIOS A TRABAJADORES | *(sin atributos)* | | *Completar atributos en Profit Plus* |

---

## 8. OTROS INGRESOS Y EGRESOS
| Código | Cuenta Contable | Tipo | VEN-NIF 2 | Notas |
| :--- | :--- | :---: | :---: | :--- |
| `8.1.01.001` | INGRESOS FINANCIEROS | M | SI *(revisar)* | |
| `8.1.01.002` | ALQUILERES GANADOS | M | NO | |
| `8.1.01.003` | GANANCIA EN VENTA DE ACTIVOS FIJOS | M | NO | |
| `8.1.01.004` | DIFERENCIA EN CAMBIO | M | NO | Ganancia cambiaria |
| `8.1.01.006` | OTROS INGRESOS EXTRAORDINARIOS | M | NO | |
| `8.2.01.001` | EGRESOS FINANCIEROS | M | NO | |
| `8.2.01.002` | OTROS GASTOS BANCARIOS | M | NO | Comisiones bancarias |
| `8.2.01.003` | PERDIDA EN VENTA DE ACTIVOS FIJOS | M | NO | |
| `8.2.01.004` | PERDIDA EN ROBOS Y ACCIDENTES | M | NO | |
| `8.2.01.005` | DESINCORPORACION DE ACTIVOS OBSOLETOS | M | NO | |
| `8.2.01.006` | I.D.B. o I.T.F. | M | NO | *Actualizar/desdoblar a IGTF 3% divisas* |
| `8.2.01.007` | DIFERENCIA EN CAMBIO | M | NO | Pérdida cambiaria |

---

## 9. CUENTAS DE ORDEN
| Código | Cuenta Contable | Notas |
| :--- | :--- | :--- |
| `9.` | CUENTAS DE ORDEN | *(Solo encabezado; útil para consignaciones, garantías o bienes en custodia)* |

---

## Pendientes de Ajuste (para validar con Odelis y Fernando)
1. Completar atributos Profit Plus en `6.2.03.006`, `6.2.05.035` y `6.2.05.036`, y corregir banderas inconsistentes (`4.1.01.001` `Cta.Gas=SI`; `1.7.01.004` `VEN-NIF 2=NO`; `4.1.01.002` y `8.1.01.001` `VEN-NIF 2=SI`).
2. Abrir subcuentas reales de **Bancos y Billeteras** (`1.1.02.xxx`) en Bs. y USD/Zelle activando `Mon. Adic = SI` en cuentas en divisas.
3. Actualizar obligaciones tributarias/parafiscales Venezuela: **IGTF 3% (gasto y pasivo por enterar)**, **Retenciones IVA 100%**, **Contribución Especial de Pensiones (9% LOPPP)** y **Gasto de ISLR del Ejercicio**.
4. Evaluar apertura de **Centros de Costos** por sede (Los Laureles, Caracas, Mérida, Valencia) y por empresa del Consorcio Potente.
5. Corregir errores tipográficos menores (`SULEDOS`, `TRAMTES`, `AGOSAJO`, `ESTATUARIAS`, `APARTES`, `EN COMIENDAS`).
