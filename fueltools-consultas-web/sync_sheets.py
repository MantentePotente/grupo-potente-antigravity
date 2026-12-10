"""
Sincronizador oficial desde los 4 Google Sheets de Fueltools / Grupo Potente CAI.
Mantiene Google Sheets como fuente de edición y actualiza la base local SQLite.
"""

import csv
import json
import os
import re
import shutil
import subprocess
import tempfile
from typing import Dict, List, Optional, Tuple

from db import (
    DATA_DIR,
    extract_fueltools_codes,
    get_connection,
    init_db,
    normalize_code,
    normalize_text,
    utc_now,
)

SHEETS_CACHE_DIR = os.path.join(DATA_DIR, "sheets_cache")

SHEETS_CONFIG = {
    "maestro_morfologia": {
        "id": "175LABQrOA5diLipXLqQ3BJngDintJi1rnnHmLRhBavY",
        "name": "01_Maestro_Morfologia_y_Kits_Fueltools",
        "cache_file": "01_maestro_morfologia.csv",
    },
    "aplicaciones_oficial": {
        "id": "1713GuP058yC4PAM7tFu92xUvTqB9c0rX8XVtbRrdKbY",
        "name": "02_Aplicaciones_Vehiculares_Inyectores",
        "cache_file": "02_aplicaciones_oficial.csv",
    },
    "base_consolidada": {
        "id": "1-vEvZRCcoLRtBDepQ9rnazO3zwlhRQ9-igXf7C7ev-Y",
        "name": "Base_Datos_Inyectores_Kits_Aplicaciones",
        "cache_file": "base_consolidada.csv",
    },
    "maestro_2026": {
        "id": "1mvn6mTyrTlc0cobs1CGtheJLkmgONU1fJkooMAB5FLM",
        "name": "2026 Maestro Anterior de Aplicaciones PARTES AUTOMOTRICEZ JGCERERO",
        "sheet": "Tabla de Aplicaciones",
        "cache_file": "maestro_2026_tabla.csv",
    },
}


def find_gsheets_cli() -> Optional[str]:
    found = shutil.which("gsheets")
    if found:
        return found
    candidates = [
        os.path.expanduser("~/.gemini/config/plugins/gsheets/skills/gsheets/scripts/gsheets"),
        os.path.expanduser("~/.gemini/antigravity/bin/gsheets"),
        "/usr/local/bin/gsheets",
        "/opt/homebrew/bin/gsheets",
    ]
    for path in candidates:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return None


def _read_csv_file(csv_path: str) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cleaned = {
                (k.strip() if k else ""): (v.strip() if isinstance(v, str) else "")
                for k, v in row.items()
                if k is not None
            }
            if any(cleaned.values()):
                rows.append(cleaned)
    return rows


def load_sheet_rows(cli: Optional[str], cfg: dict, prefer_cache: bool = False) -> Tuple[List[Dict[str, str]], str]:
    os.makedirs(SHEETS_CACHE_DIR, exist_ok=True)
    cache_path = os.path.join(SHEETS_CACHE_DIR, cfg["cache_file"])

    if not prefer_cache and cli:
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
            tmp_path = tmp.name
        try:
            cmd = [cli, "readonly", "export", cfg["id"], tmp_path, "--format", "csv"]
            if cfg.get("sheet"):
                cmd.extend(["--sheet", cfg["sheet"]])
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if res.returncode == 0 and os.path.isfile(tmp_path) and os.path.getsize(tmp_path) > 0:
                shutil.copyfile(tmp_path, cache_path)
                return _read_csv_file(cache_path), "live"
        except Exception:
            pass
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    if os.path.isfile(cache_path):
        return _read_csv_file(cache_path), "cache"

    raise RuntimeError(
        f"No se pudo exportar '{cfg['name']}' desde Google Sheets ni se encontró copia local en {cache_path}."
    )


def parse_year_range(raw: str, start_raw: str = "", end_raw: str = "") -> Tuple[Optional[int], Optional[int], str]:
    """Parse years like '2010–2024+', '2011-2016', '2018', '1996'/'2006'."""
    def to_int_year(s: str) -> Optional[int]:
        m = re.search(r"\b(19\d{2}|20\d{2})\b", str(s or ""))
        return int(m.group(1)) if m else None

    if start_raw or end_raw:
        y1 = to_int_year(start_raw)
        y2 = to_int_year(end_raw) or y1
        display = f"{y1}–{y2}" if (y1 and y2 and y1 != y2) else (str(y1) if y1 else raw)
        return y1, y2, display

    clean = str(raw or "").strip()
    if not clean or clean.upper() in ("UNDEFINED", "VARIOS", "PENDIENTE", "N/A", "-"):
        return None, None, clean

    years = [int(y) for y in re.findall(r"\b(19\d{2}|20\d{2})\b", clean)]
    if len(years) >= 2:
        return min(years), max(years), clean
    if len(years) == 1:
        y = years[0]
        if "+" in clean:
            return y, 2030, clean
        return y, y, clean
    return None, None, clean


def is_valid_url(value: str) -> bool:
    v = (value or "").strip()
    return v.startswith("http://") or v.startswith("https://")


# Códigos morfológicos legados / generados por OEM en sesiones antiguas (NO oficiales por FT-NOR-TEC-001).
# Excluidos de confirmaciones y de la tabla morphologies por instrucción expresa de José Gregorio (2026-12-09).
LEGACY_UNOFFICIAL_MORPHOLOGIES = {
    "INJ-B01",
    "INJ-D01",
    "INJ-T01",
    "INJG0069",
    "INJG0593",
    "INJG0594",
    "INJG0595",
    "INJG0596",
    "INJ23250",
    "INJ23251",
    "INJ23252",
    "INJ23253",
    "INJ23254",
    "INJ23255",
    "INJ12002",
}


def is_legacy_unofficial_morphology(code: str) -> bool:
    c = normalize_code(code)
    if not c:
        return False
    if c in LEGACY_UNOFFICIAL_MORPHOLOGIES:
        return True
    # Cualquier prefijo antiguo con guion tipo INJ-B01 / INJ-D01 / INJ-T01
    if re.match(r"^INJ-[A-Z]\d+$", c):
        return True
    return False


def detect_injection_type(code: str, text: str = "") -> str:
    c = (code or "").upper()
    t = (text or "").upper()
    if c.startswith("INJG") or "GDI" in t or "GTDI" in t or "DIRECTA" in t:
        return "GDI"
    if "SIDE FEED" in t or "LATERAL" in t:
        return "Side Feed"
    if c.startswith("INJ") or "MPI" in t or "TOP-FEED" in t or "TOP FEED" in t:
        return "MPI"
    return ""


def build_search_blob(*parts: str) -> str:
    joined = " ".join(p for p in parts if p)
    return normalize_text(joined)


def sync_all_sheets(prefer_cache: bool = False) -> dict:
    init_db()
    cli = find_gsheets_cli()

    summary = {
        "ok": True,
        "mode": "live",
        "morphologies": 0,
        "applications": 0,
        "assets_updated": 0,
        "by_source": {},
        "warnings": [],
    }

    now = utc_now()
    conn = get_connection()
    try:
        # 1. Fetch all 4 sheets before modifying DB so we don't wipe data on error
        morf_rows, m1 = load_sheet_rows(cli, SHEETS_CONFIG["maestro_morfologia"], prefer_cache=prefer_cache)
        app_of_rows, m2 = load_sheet_rows(cli, SHEETS_CONFIG["aplicaciones_oficial"], prefer_cache=prefer_cache)
        base_rows, m3 = load_sheet_rows(cli, SHEETS_CONFIG["base_consolidada"], prefer_cache=prefer_cache)
        m2026_rows, m4 = load_sheet_rows(cli, SHEETS_CONFIG["maestro_2026"], prefer_cache=prefer_cache)
        if "cache" in (m1, m2, m3, m4):
            summary["mode"] = "cache"

        # Clear and rebuild synced tables atomically
        conn.execute("DELETE FROM morphologies")
        conn.execute("DELETE FROM applications")

        # --- A. 01_Maestro_Morfologia_y_Kits_Fueltools ---
        morf_count = 0
        for r in morf_rows:
            code = normalize_code(r.get("ID Morfologia", ""))
            if not code or is_legacy_unofficial_morphology(code):
                continue
            fab = r.get("Fabricante Base", "")
            fam = r.get("Tipo / Familia Inyector", "")
            kits = r.get("Codigo Kit Fueltools", "")
            comp = r.get("Componentes Kit Fueltools", "")
            cotas = r.get("Cotas y Asientos (mm)", "")
            notas = r.get("Notas Tecnicas", "")
            asnu = r.get("Equivalencias ASNU", "")
            if asnu and asnu not in notas:
                notas = f"{notas} | ASNU: {asnu}".strip(" |")
            inj_type = detect_injection_type(code, f"{fam} {notas}")

            # Extract families from despiece text
            codes = extract_fueltools_codes(comp)
            mf = ", ".join(c for c in codes if c.startswith("MF"))
            s_codes = ", ".join(c for c in codes if c.startswith("S"))
            pp = ", ".join(c for c in codes if c.startswith("PP"))
            mp_clp = ", ".join(c for c in codes if c.startswith("MP") or c.startswith("CLP"))

            blob = build_search_blob(code, fab, fam, kits, comp, cotas, notas, asnu)
            conn.execute(
                """
                INSERT INTO morphologies (
                    codigo_morfologico, tipo_inyeccion, fabricante_base, familia_inyector,
                    kits_disponibles, alcance_kit, microfiltro_mf, sellos_s,
                    partes_plasticas_pp, partes_metalicas_mp_clp, despiece_texto,
                    cotas_mm, notas_tecnicas, fuente, search_blob, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(codigo_morfologico) DO UPDATE SET
                    tipo_inyeccion=excluded.tipo_inyeccion,
                    fabricante_base=excluded.fabricante_base,
                    familia_inyector=excluded.familia_inyector,
                    kits_disponibles=excluded.kits_disponibles,
                    microfiltro_mf=excluded.microfiltro_mf,
                    sellos_s=excluded.sellos_s,
                    partes_plasticas_pp=excluded.partes_plasticas_pp,
                    partes_metalicas_mp_clp=excluded.partes_metalicas_mp_clp,
                    despiece_texto=excluded.despiece_texto,
                    cotas_mm=excluded.cotas_mm,
                    notas_tecnicas=excluded.notas_tecnicas,
                    fuente=excluded.fuente,
                    search_blob=excluded.search_blob,
                    updated_at=excluded.updated_at
                """,
                (
                    code, inj_type, fab, fam, kits, "Full / Half",
                    mf, s_codes, pp, mp_clp, comp, cotas, notas,
                    "01_Maestro_Morfologia", blob, now,
                ),
            )
            morf_count += 1

        # --- B. Base_Datos_Inyectores_Kits_Aplicaciones (Feeds both morphologies + applications) ---
        base_count = 0
        for r in base_rows:
            marca = r.get("Marca", "")
            modelo = r.get("Modelo", "")
            rango = r.get("Rango_Anos", "")
            motor = r.get("Motor_Config", "")
            cil = r.get("Cilindros", "")
            oem = r.get("Nro_Parte_OEM_Bosch_Denso", "")
            morf = normalize_code(r.get("Codigo_Morfologico", ""))
            if is_legacy_unofficial_morphology(morf):
                # Excluir filas con códigos morfológicos antiguos/inventados desde OEM
                continue
            kit = r.get("Kit_Consolidado_Venta", "")
            alcance = r.get("Alcance_Kit", "")
            mf = r.get("Microfiltro_MF", "")
            sellos = r.get("Sellos_Orings_S", "")
            pp = r.get("Partes_Plasticas_PP", "")
            mp_clp = r.get("Partes_Metalicas_MP_CLP", "")
            obs = r.get("Observaciones_Tecnicas", "")

            y1, y2, y_display = parse_year_range(rango)
            despiece_parts = [
                f"MF: {mf}" if mf else "",
                f"Sellos: {sellos}" if sellos else "",
                f"PP: {pp}" if pp else "",
                f"MP/CLP: {mp_clp}" if mp_clp else "",
            ]
            despiece_str = " | ".join(p for p in despiece_parts if p)

            if morf:
                inj_type = detect_injection_type(morf, f"{motor} {obs}")
                m_blob = build_search_blob(morf, marca, modelo, motor, oem, kit, despiece_str, obs)
                conn.execute(
                    """
                    INSERT OR IGNORE INTO morphologies (
                        codigo_morfologico, tipo_inyeccion, fabricante_base, familia_inyector,
                        kits_disponibles, alcance_kit, microfiltro_mf, sellos_s,
                        partes_plasticas_pp, partes_metalicas_mp_clp, despiece_texto,
                        cotas_mm, notas_tecnicas, fuente, search_blob, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        morf, inj_type, "", motor, kit, alcance,
                        mf, sellos, pp, mp_clp, despiece_str, "", obs,
                        "Base_Datos_Consolidada", m_blob, now,
                    ),
                )
                morf_count += 1

            blob = build_search_blob(
                marca, modelo, y_display, motor, f"{cil} cil" if cil else "",
                oem, morf, kit, alcance, mf, sellos, pp, mp_clp, obs
            )
            conn.execute(
                """
                INSERT INTO applications (
                    fuente, fuente_prioridad, confirmado, marca, modelo,
                    ano_inicio, ano_fin, rango_anos_raw, motor, cilindros,
                    valvulas_tec, version_notas, categoria, sub_categoria,
                    sku_principal, codigo_morfologico, kit_aplicable, oem_codes,
                    descripcion, microfiltro_mf, sellos_s, partes_plasticas_pp,
                    partes_metalicas_mp_clp, imagen_url, web_url, observaciones,
                    search_blob, updated_at
                ) VALUES (?, 1, 'SI', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', '', ?, ?, ?)
                """,
                (
                    "Base_Datos_Consolidada", marca, modelo,
                    y1, y2, y_display, motor, cil,
                    detect_injection_type(morf, motor), alcance,
                    "KITS PARA SERVICIO INYECTORES", detect_injection_type(morf, motor),
                    kit, morf, kit, oem,
                    f"Kit {alcance} para {marca} {modelo} {motor}".strip(),
                    mf, sellos, pp, mp_clp, obs, blob, now,
                ),
            )
            base_count += 1

        # --- C. 02_Aplicaciones_Vehiculares_Inyectores ---
        app_of_count = 0
        for r in app_of_rows:
            marca = r.get("Marca", "")
            modelo = r.get("Modelo", "")
            y1, y2, y_display = parse_year_range("", r.get("Ano Inicio", ""), r.get("Ano Fin", ""))
            motor = r.get("Motor", "")
            cil = r.get("Cilindros", "")
            valv = r.get("Valvulas / Tecnologia", "")
            notas = r.get("Variantes / Notas", "")
            morf = normalize_code(r.get("ID Morfologia Inyector", ""))
            if is_legacy_unofficial_morphology(morf):
                # Excluir filas plantilla/legadas (INJ-B01, INJ-T01, etc.) de confirmaciones oficiales
                continue
            oem = r.get("Codigo OEM / Fabricante", "")
            kit = r.get("Kit Fueltools Aplicable", "")
            confirmado = "POR_VALIDAR" if "pendiente" in normalize_text(f"{kit} {notas}") else "SI"

            blob = build_search_blob(
                marca, modelo, y_display, motor, f"{cil} cil" if cil else "",
                valv, notas, morf, oem, kit
            )
            conn.execute(
                """
                INSERT INTO applications (
                    fuente, fuente_prioridad, confirmado, marca, modelo,
                    ano_inicio, ano_fin, rango_anos_raw, motor, cilindros,
                    valvulas_tec, version_notas, categoria, sub_categoria,
                    sku_principal, codigo_morfologico, kit_aplicable, oem_codes,
                    descripcion, microfiltro_mf, sellos_s, partes_plasticas_pp,
                    partes_metalicas_mp_clp, imagen_url, web_url, observaciones,
                    search_blob, updated_at
                ) VALUES (?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'KITS PARA SERVICIO INYECTORES', ?, ?, ?, ?, ?, '', '', '', '', '', '', '', ?, ?, ?)
                """,
                (
                    "02_Aplicaciones_Oficial", confirmado, marca, modelo,
                    y1, y2, y_display, motor, cil, valv, notas,
                    detect_injection_type(morf, valv),
                    kit, morf, kit, oem, notas, blob, now,
                ),
            )
            app_of_count += 1

        # --- D. Seed Ficha Técnica PP14028 (validated FT-NOR-TEC-001 v1.3 in 01_Productos/PP14028) ---
        pp_blob = build_search_blob(
            "Toyota Lexus Camry Avensis Premio Allion Crown 1AZ-FSE D4 2.0L 4 cil GDI",
            "PP14028 TS-32028 INJG1001 INJG1002 INJG1003 INJ127 INJ130 23250-28070",
            "KITG1001-4F KITG1002-4F KITG1003-4F separador superior back-up ring PA66"
        )
        conn.execute(
            """
            INSERT INTO applications (
                fuente, fuente_prioridad, confirmado, marca, modelo,
                ano_inicio, ano_fin, rango_anos_raw, motor, cilindros,
                valvulas_tec, version_notas, categoria, sub_categoria,
                sku_principal, codigo_morfologico, kit_aplicable, oem_codes,
                descripcion, microfiltro_mf, sellos_s, partes_plasticas_pp,
                partes_metalicas_mp_clp, imagen_url, web_url, observaciones,
                search_blob, updated_at
            ) VALUES (
                'Ficha_Tecnica_Oficial', 1, 'SI', 'Toyota / Lexus',
                'Camry, Avensis, Crown, Premio, Allion, Nadia, Gaia, Vista (D4 GDI)',
                NULL, NULL, 'Versiones D4 GDI', '2.0L 1AZ-FSE D4', '4',
                'GDI Inyección Directa', 'Inyectores comerciales INJ127 / INJ130',
                'PARTES PLASTICAS (PP)', 'GDI',
                'PP14028', 'INJG1001 / INJG1002 / INJG1003',
                'KITG1001-4F / KITG1002-4F / KITG1003-4F', '23250-28070 / TS-32028',
                'SEPARADOR SUPERIOR INYECTOR GDI @INJG1001 @INJG1002 @INJG1003 TOYOTA @23250-28070 MOTOR 1AZ-FSE D4 @INJ127 @INJ130',
                '', 'Compatible con sellos 14.0mm (TS-21017 / TS-21019)',
                'PP14028 (TS-32028, PA66 14.30x9.90x1.00mm) [Solo Full: F]', '',
                '', 'https://docs.google.com/document/d/1nQtjQnO5dYpCm5kCB9W-YzkZsvE6W5ZXL1uCiSJv9t4/edit',
                'Ficha técnica oficial v1.3 (FT-NOR-TEC-001). Anillo de respaldo ranurado anti-extrusión PA66. Incluido solo en kits FULL (F).',
                ?, ?
            )
            """,
            (pp_blob, now),
        )

        # --- E. 2026 Maestro Anterior de Aplicaciones (Tabla de Aplicaciones) ---
        m2026_count = 0
        assets_count = 0
        for r in m2026_rows:
            sku = (r.get("SKU") or "").strip()
            marca = (r.get("MARCA") or "").strip()
            modelo = (r.get("MODELO") or "").strip()
            if not any([sku, marca, modelo]):
                continue

            oem_1 = (r.get("OEM") or "").strip()
            oem_2 = (r.get("OEM / OTHER / ISO") or "").strip()
            oem_3 = (r.get("NUMERO DE INYECTOR / BOMBA / PARTE ORIGINAL") or "").strip()
            oem_all = " / ".join(x for x in [oem_3, oem_1, oem_2] if x)

            cat = (r.get("CATEGORIA") or "").strip()
            subcat = (r.get("SUB CATEGORIA") or "").strip()
            conf_raw = (r.get("CONFIRMADO") or "").strip().upper()
            confirmado = "SI" if conf_raw in ("SI", "SÍ", "YES", "OK", "1") else "POR_VALIDAR"
            desc = (r.get("DESCRIPCION") or "").strip()
            ano_raw = (r.get("AÑO") or "").strip()
            y1, y2, y_display = parse_year_range(ano_raw)
            version = (r.get("VERSION") or "").strip()
            cil = (r.get("CILINDROS") or "").strip()
            motor = (r.get("MOTOR") or "").strip()
            mercado = (r.get("MERCADO") or "").strip()
            trans = (r.get("AUTOMATICA/MANUAL") or "").strip()
            obs = (r.get("OBSERVACIONES / REMARKS") or "").strip()
            img_raw = (r.get("IMAGEN INYECTOR") or "").strip()
            web_raw = (r.get("WEB") or "").strip()

            img_url = img_raw if is_valid_url(img_raw) else ""
            web_url = web_raw if is_valid_url(web_raw) else ""
            if img_raw and not img_url and img_raw.upper() != "LINK":
                obs = f"{obs} | Ref: {img_raw}".strip(" |")

            # Detect morphological code or kit code
            all_codes = extract_fueltools_codes(f"{sku} {obs} {desc}")
            morf = next((c for c in all_codes if c.startswith("INJG") or (c.startswith("INJ") and len(c) >= 8)), "")
            if not morf and sku.upper().startswith("KIT"):
                # Derive likely morphology reference only for search linking (never invents new FT codes)
                pass
            kit = sku if sku.upper().startswith("KIT") else ""
            mf = sku if sku.upper().startswith("MF") else ""
            pp = sku if sku.upper().startswith("PP") else ""
            sellos = sku if re.match(r"^S\d{3,4}$", sku.upper()) else ""
            mp_clp = sku if (sku.upper().startswith("CLP") or sku.upper().startswith("MP")) else ""

            extra_notes = " | ".join(x for x in [version, mercado, trans] if x)
            blob = build_search_blob(
                sku, cat, subcat, desc, marca, modelo, y_display,
                motor, f"{cil} cil" if cil else "", oem_all, morf, extra_notes, obs
            )

            conn.execute(
                """
                INSERT INTO applications (
                    fuente, fuente_prioridad, confirmado, marca, modelo,
                    ano_inicio, ano_fin, rango_anos_raw, motor, cilindros,
                    valvulas_tec, version_notas, categoria, sub_categoria,
                    sku_principal, codigo_morfologico, kit_aplicable, oem_codes,
                    descripcion, microfiltro_mf, sellos_s, partes_plasticas_pp,
                    partes_metalicas_mp_clp, imagen_url, web_url, observaciones,
                    search_blob, updated_at
                ) VALUES (?, 2, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "Maestro_2026", confirmado, marca, modelo,
                    y1, y2, y_display, motor, cil,
                    subcat, extra_notes, cat, subcat,
                    sku, morf, kit, oem_all, desc,
                    mf, sellos, pp, mp_clp,
                    img_url, web_url, obs, blob, now,
                ),
            )
            m2026_count += 1

            # Register valid WEB links into product_assets for that SKU
            if sku and web_url and sku.upper() not in ("DEFINE", "DEFINIR", "PENDIENTE"):
                conn.execute(
                    """
                    INSERT INTO product_assets (codigo, imagen_url, ficha_tecnica_url, web_url, notas, updated_at)
                    VALUES (?, '', '', ?, 'Importado de Maestro 2026', ?)
                    ON CONFLICT(codigo) DO UPDATE SET
                        web_url = CASE WHEN product_assets.web_url = '' THEN excluded.web_url ELSE product_assets.web_url END,
                        updated_at = excluded.updated_at
                    """,
                    (normalize_code(sku), web_url, now),
                )
                assets_count += 1

        conn.commit()

        total_morf = conn.execute("SELECT COUNT(*) FROM morphologies").fetchone()[0]
        total_apps = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
        summary["morphologies"] = total_morf
        summary["applications"] = total_apps
        summary["assets_updated"] = assets_count
        summary["by_source"] = {
            "01_Maestro_Morfologia_y_Kits_Fueltools": len(morf_rows),
            "02_Aplicaciones_Vehiculares_Inyectores": app_of_count,
            "Base_Datos_Inyectores_Kits_Aplicaciones": base_count,
            "2026_Maestro_Anterior_Tabla_Aplicaciones": m2026_count,
        }

        _log_sync(
            "google_sheets",
            "ok",
            total_apps + total_morf,
            json.dumps(summary["by_source"], ensure_ascii=False),
        )
        return summary
    except Exception as exc:
        conn.rollback()
        _log_sync("google_sheets", "error", 0, str(exc))
        return {"ok": False, "error": str(exc)}
    finally:
        conn.close()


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
    result = sync_all_sheets()
    print(json.dumps(result, indent=2, ensure_ascii=False))
