# Proyecto: Reorganización Administrativa de las Empresas — Consorcio Potente

- **Código de Proyecto:** `GP-PRY-ADM-001` *(Versión 1.0 · Apertura: 14-Dic-2026)*
- **Alcance:** Las 5 empresas del grupo — **Fueltools, C.A. (`FT`)**, **Distribuidora YAKO Autopartes, C.A. (`YK`)**, **Distribuidora Puente Real, C.A. (`PR`)**, **Soluciones Industriales Alianza, C.A. (`AL`)** y **JFC Autopartes, C.A. (`JFC`)**.
- **Sponsor / Dirección:** José Cerero *(define prioridades, aprobaciones y responsables)*
- **Gestor de Proyecto (PMO):** Antigravity — Sala Situacional *(estructura, ordena, asigna entregables, actualiza manual/correlativos y lleva el seguimiento continuo hasta Junio 2027)*
- **Líder Administrativo / Contable:** Odelis Gómez *(con apoyo contable/PSK de Fernando Guevara y soporte tecnológico de Frederick Moreno)*
- **Meta Norte (Horizonte: Junio 2027):** Consolidar un **Núcleo Único Administrativo y Contable** operando con disciplina de caja, procesos estandarizados, formatos con correlativo y automatización Lean (mínimo personal posible), permitiendo que **Odelis Gómez** delegue la operación diaria y asuma la **Dirección / Gerencia General** antes de mediados de 2027.

---

## 1. Objetivos Clave del Proyecto *(definidos por Dirección — 14-Dic-2026)*

1. **Contabilidad integral de las 5 empresas:** llevar formalmente la contabilidad (fiscal y gerencial) de **FT, YK, PR, AL y JFC** bajo un solo núcleo.
2. **Consolidación de gastos dentro de PSK:** registrar y consolidar todos los gastos operativos y administrativos directamente dentro del sistema administrativo **PSK**.
3. **Homologación de formatos de trabajo:** reutilizar y adecuar los formatos existentes para manejar **un único formato estándar** (con correlativo oficial) en todo el Consorcio.
4. **Manual de Procedimientos completo:** elaborar y mantener actualizado un manual completo que documente cada proceso administrativo, financiero y operativo.
5. **Monitoreo en tiempo casi real de cuotas de ventas (global y por producto) y evaluación integral de asesoras:** tablero vivo que cruza dos fuentes para generar automáticamente la **evaluación final** de cada asesora:
   - **Capa Numérica (`PSK MySQL`, solo lectura):** ventas netas USD/Bs., devoluciones, **% de cumplimiento de cuota global y cuotas por producto** por asesora.
   - **Capa de Atención al Cliente (`GoHighLevel / GHL`):** tiempos de respuesta, detección de insatisfacción o reclamos de clientes, calidad de atención y disciplina de seguimiento en CRM.
6. **Infraestructura habilitadora incluida:** correos institucionales `@grupopotente` por área, reestructuración de Google Drive (`SS-010`), Buzón `00_Bandeja_de_Entrada_IA` y automatización Lean rumbo al relevo de **Odelis Gómez** en junio 2027 *(abierto a sumar otros objetivos según avance la reorganización)*.

---

## 2. Mapa de Fases y Entregables

| Fase | Nombre del Frente | Líder / Apoyo | Entregables Clave | Horizonte | Estatus |
| :-: | :--- | :--- | :--- | :--- | :---: |
| **F1** | **Gobernanza, Estrategia y Roles** | José Cerero *(con Odelis)* | Misión y Visión de las 5 C.A. (`SS-002`); Perfiles de cargo (`SS-001`); organigrama; plan de transición de Elías (YAKO) y relevo de Odelis (Jun 2027). | Dic 2026 – Ene 2027 | 🟡 Iniciada |
| **F2** | **Infraestructura Digital, Correos `@grupopotente`, Archivo IA y Manual** | José Cerero, Odelis y Fernando | Correos institucionales por área (`@grupopotente` con Cuenta Google vinculada); reestructuración Google Drive (`SS-010`); `00_Bandeja_de_Entrada_IA` + `Indice_Archivo_IA`; control de correlativos en formatos; **Manual Operativo vivo**. | Dic 2026 – Ene 2027 | 🟡 Propuesta lista (`SS-010`) |
| **F3** | **Núcleo Único Contable y Director Contable IA** | Odelis Gómez y Fernando Guevara *(+ José)* | Reunión de arranque de los 4 (`SS-008`); homologación de **Plataforma Fiscal** y **Plataforma Gerencial (no fiscal)** en las 5 C.A.; cierres mensuales estandarizados; integración de solo lectura con **PSK MySQL**. | Dic 2026 – Feb 2027 | 🔴 Arranque hoy (`SS-008`) |
| **F4** | **Disciplina de Flujo de Caja, Presupuesto y Compras China** | Odelis Gómez y José Cerero *(apoyo: Fernando)* | Auditoría de flujos semanales YAKO y Fueltools (`SS-003`); cumplimiento estricto de presupuesto; regla de reserva de caja para importaciones China (ciclo 60–70+ días cruzado contra mínimos en PSK y Control Maestro China). | Dic 2026 – Feb 2027 | 🔴 Prioridad alta |
| **F5** | **Automatización Lean, Tablero de Cuotas/Evaluación (PSK + GHL) y Pantallas Propias** | José Cerero, Frederick Moreno y Sirvelis Requena *(apoyo: Fernando)* | **Monitoreo casi en tiempo real de cuotas por asesora y por producto** (`PSK MySQL`) + **capa de atención al cliente (`GoHighLevel / GHL`: tiempos de respuesta, satisfacción/quejas)** para evaluación final; mapeo BD MySQL PSK y pantallas propias; interfaz comercial unificada (detal/mayor/gran mayor + GHL). | Dic 2026 – May 2027 | 🟡 En curso *(conexión GHL 14–15 Dic)* |
| **F6** | **Delegación Operativa y Relevo a Dirección General** | José Cerero y Odelis Gómez | Odelis delega tareas operativas diarias de administración/contabilidad a su equipo con manuales vigentes y asume formalmente la **Dirección / Gerencia General**. | Abr – Jun 2027 | ⚪ Meta Norte |

---

## 3. Estándares Transversales del Proyecto

1. **Correlativos en todos los formatos y documentos:** todo formato oficial, manual o normativa llevará código correlativo y versión (ej. `GP-MAN-ADM-001`, `FT-FOR-CMP-001`, `GP-PRY-ADM-001`).
2. **Manual Operativo Vivo:** cada proceso que se defina o ajuste en estas fases se documenta en un manual único de consulta rápida para que cualquier miembro actual o futuro pueda ejecutarlo sin depender de memoria verbal.
3. **Permisos por Área (no por persona):** toda carpeta, hoja y sistema se asigna al correo institucional del cargo (`@grupopotente`), nunca a correos personales.
4. **Disciplina de Acuerdos (Cero Postergaciones):** cada reunión produce acuerdos cerrados (`Qué + Quién + Fecha límite`) registrados en [equipo-y-empresas.md](file:///Users/josecerero/Library/CloudStorage/GoogleDrive-jgcerero@gmail.com/Mi%20unidad/Grupo%20Potente%20CAI/12_Proyectos_Antigravity/sala-situacional/equipo-y-empresas.md) con conteo visible de reprogramaciones.

---

## 4. Próximos Hitos Inmediatos (Semana del 14 al 18 de Diciembre 2026)

- [ ] **Hoy 14-Dic (`SS-008`):** Fijar hora y arrancar reunión de los 4 (José, Odelis, Fernando y Director Contable IA).
- [ ] **Hoy 14-Dic (`SS-003`):** Revisar flujos de caja de YAKO (1:30 PM) y Fueltools (2:30 PM) y subir fotos para diagnóstico.
- [ ] **Esta semana (`SS-010`):** Crear correos institucionales `@grupopotente` por área y validar [propuesta-drive-y-permisos-SS010.md](file:///Users/josecerero/Library/CloudStorage/GoogleDrive-jgcerero@gmail.com/Mi%20unidad/Grupo%20Potente%20CAI/12_Proyectos_Antigravity/sala-situacional/propuesta-drive-y-permisos-SS010.md).
- [ ] **Esta semana (`SS-001` y `SS-002`):** Subir perfiles de cargo y Misión/Visión de las 5 empresas.
- [ ] **14–15 Dic (`SS-011`):** Terminar conexión con **GoHighLevel (GHL)** (capa de atención al cliente: tiempos de respuesta y satisfacción) para cruzarla con **PSK MySQL** (cuotas por asesora y por producto).
- [ ] **Por definir:** Abrir el documento base del **Manual Operativo del Consorcio (`GP-MAN-ADM-001`)** y el **Maestro de Correlativos de Formatos**.

---

## 5. Bitácora de Decisiones del Proyecto

| Fecha | Decisión | Impacto |
| :--- | :--- | :--- |
| **2026-12-11** | Fijada Meta Norte: relevo de **Odelis Gómez** a Dirección/Gerencia General antes de mediados de 2027 y creación del Núcleo Único Administrativo/Contable. | Define el horizonte de 6 meses de todo el proyecto. |
| **2026-12-14** | Acceso a Google Drive se migrará a **correos institucionales `@grupopotente` por área** + habilitación de **`00_Bandeja_de_Entrada_IA`** + control estricto de correlativos + Manual Operativo vivo. | Evita rehacer permisos ante cambios de rol y homologa el archivo de las 5 empresas. |
| **2026-12-14** | Apertura formal del proyecto **`GP-PRY-ADM-001`** en la Sala Situacional con **meta confirmada Junio 2027** y rol de **PMO asignado a Antigravity** (José define dirección y responsables; Antigravity estructura, documenta y hace seguimiento). | Centraliza fases, hitos, entregables, manual operativo y seguimiento ejecutivo sin carga administrativa para Dirección. |
| **2026-12-14** | Incorporado Objetivo Clave #5: **monitoreo en tiempo casi real de cuotas de ventas por asesora y generación de evaluación final (numérica + atención al cliente)**, articulado con PSK MySQL, Sirvelis Requena y la reunión mensual de cuotas del día 27. | Alimenta el nuevo modelo de Gerencia de Ventas automatizada y objetiva las evaluaciones del equipo comercial. |
