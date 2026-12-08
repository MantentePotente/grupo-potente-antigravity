"""
Sincronizador seguro (READ ONLY / READ UNCOMMITTED, cero bloqueos) de existencias
desde las bases de GESTIÓN (G-) en PSK MySQL (100.80.166.47):
  - Fueltools:   adminfuelt2 (FT)
  - YAKO:        adminyakoc2 (YK)
  - Puente Real: adminautop2 (PR)

Política comercial: Almacena y expone al equipo ÚNICAMENTE si hay disponibilidad
(disponible = 1/0) y qué empresa lo tiene, NUNCA las cantidades exactas.
"""

import json
import os
import subprocess
from typing import Dict, List, Optional, Tuple

from db import get_connection, init_db, normalize_code, utc_now

MYSQL_RO_SCRIPT = os.environ.get(
    "PSK_MYSQL_RO_SCRIPT",
    "/Users/josecerero/Library/CloudStorage/GoogleDrive-jgcerero@gmail.com/Mi unidad/Grupo Potente CAI/12_Proyectos_Antigravity/.agents/skills/psk-mysql-analytics/scripts/mysql_ro.rb",
)

# Exclusivamente bases de GESTIÓN (G-), nunca fiscales
COMPANIES = [
    {"db": "adminfuelt2", "code": "FT", "name": "Fueltools"},
    {"db": "adminyakoc2", "code": "YK", "name": "YAKO"},
    {"db": "adminautop2", "code": "PR", "name": "Puente Real"},
]


def _run_mysql_ro(sql: str, timeout: int = 25) -> str:
    if not os.path.isfile(MYSQL_RO_SCRIPT):
        raise RuntimeError(f"No se encontró el script read-only de PSK en: {MYSQL_RO_SCRIPT}")
    res = subprocess.run(
        ["/usr/bin/ruby", MYSQL_RO_SCRIPT, sql],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if res.returncode != 0:
        err = (res.stderr or res.stdout or "").strip()
        if "ETIMEDOUT" in err or "ECONNREFUSED" in err or "Operation timed out" in err:
            raise ConnectionError(
                "No se pudo conectar al servidor PSK (100.80.166.47:3306). "
                "Verifica que Tailscale esté conectado y el servidor PSK encendido."
            )
        raise RuntimeError(f"Error consultando PSK: {err[:300]}")
    return res.stdout


def _parse_tsv_output(raw: str) -> List[Dict[str, str]]:
    """Parse tab-separated output produced by mysql_ro.rb."""
    lines = [ln for ln in raw.splitlines() if ln.strip() and not ln.startswith("---")]
    if len(lines) < 2:
        return []
    headers = [h.strip().lower() for h in lines[0].split("\t")]
    rows = []
    for ln in lines[1:]:
        cols = ln.split("\t")
        if len(cols) < len(headers):
            cols.extend([""] * (len(headers) - len(cols)))
        rows.append({headers[i]: cols[i].strip() for i in range(len(headers))})
    return rows


def _discover_inventory_table(db_name: str) -> Optional[Tuple[str, str, str, str]]:
    """
    Auto-detecta la tabla principal de artículos/existencias en PSK
    (habitualmente `articulo` con columnas `codigo`, `nombre`, `existencia`).
    Retorna (table_name, code_col, name_col, stock_col).
    """
    sql = f"""
    SELECT table_name, GROUP_CONCAT(LOWER(column_name)) AS cols
    FROM information_schema.columns
    WHERE table_schema = '{db_name}'
      AND LOWER(table_name) IN ('articulo', 'articulos', 'inventario', 'productos')
    GROUP BY table_name;
    """
    rows = _parse_tsv_output(_run_mysql_ro(sql, timeout=15))
    for r in rows:
        tname = r.get("table_name", "")
        cols = set(c.strip() for c in r.get("cols", "").split(",") if c.strip())
        code_col = next((c for c in ("codigo", "codart", "sku", "id_articulo") if c in cols), None)
        stock_col = next((c for c in ("existencia", "existenc", "stock", "cantidad", "exis") if c in cols), None)
        name_col = next((c for c in ("nombre", "descrip", "descripcion") if c in cols), code_col)
        if tname and code_col and stock_col:
            return tname, code_col, name_col or code_col, stock_col
    return None


def sync_psk_inventory() -> dict:
    init_db()
    now = utc_now()
    summary = {
        "ok": True,
        "companies": {},
        "total_skus": 0,
        "available_skus": 0,
    }

    fetched_rows = []
    try:
        for comp in COMPANIES:
            db_name = comp["db"]
            schema = _discover_inventory_table(db_name)
            if not schema:
                summary["companies"][comp["name"]] = {"ok": False, "error": "Tabla de artículos no detectada"}
                continue

            table_name, code_col, name_col, stock_col = schema
            # Sólo extraemos el indicador booleano (disponible = 1 o 0), jamás cantidades exactas
            sql = f"""
            SELECT
              TRIM({code_col}) AS sku,
              TRIM({name_col}) AS descripcion,
              CASE WHEN SUM(COALESCE({stock_col}, 0)) > 0 THEN 1 ELSE 0 END AS disponible
            FROM {db_name}.{table_name}
            WHERE {code_col} IS NOT NULL AND TRIM({code_col}) <> ''
            GROUP BY TRIM({code_col});
            """
            rows = _parse_tsv_output(_run_mysql_ro(sql, timeout=45))
            avail_count = 0
            for r in rows:
                sku = normalize_code(r.get("sku", ""))
                if not sku:
                    continue
                disp = 1 if r.get("disponible") == "1" else 0
                if disp:
                    avail_count += 1
                fetched_rows.append(
                    (
                        sku,
                        comp["code"],
                        comp["name"],
                        disp,
                        comp["name"] if disp else "",
                        (r.get("descripcion") or "")[:240],
                        now,
                    )
                )
            summary["companies"][comp["name"]] = {
                "ok": True,
                "total": len(rows),
                "disponibles": avail_count,
            }

        if not fetched_rows:
            raise RuntimeError("No se recibieron artículos de ninguna base PSK.")

        conn = get_connection()
        try:
            conn.execute("DELETE FROM inventory_availability")
            conn.executemany(
                """
                INSERT INTO inventory_availability
                  (sku, empresa_codigo, empresa_nombre, disponible, almacenes, descripcion_psk, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(sku, empresa_codigo) DO UPDATE SET
                  disponible = excluded.disponible,
                  almacenes = excluded.almacenes,
                  descripcion_psk = excluded.descripcion_psk,
                  updated_at = excluded.updated_at
                """,
                fetched_rows,
            )
            conn.commit()
        finally:
            conn.close()

        summary["total_skus"] = len(fetched_rows)
        summary["available_skus"] = sum(1 for r in fetched_rows if r[3] == 1)
        _log_sync("psk_gestion", "ok", summary["total_skus"], json.dumps(summary["companies"], ensure_ascii=False))
        return summary
    except Exception as exc:
        _log_sync("psk_gestion", "error", 0, str(exc))
        return {"ok": False, "error": str(exc)}


def _log_sync(source: str, status: str, count: int, details: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO sync_logs (source, status, records_count, details, created_at) VALUES (?, ?, ?, ?, ?)",
            (source, status, count, details, utc_now()),
        )
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    print(json.dumps(sync_psk_inventory(), indent=2, ensure_ascii=False))
