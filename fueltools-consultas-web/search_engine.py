"""
Motor de búsqueda técnica bidireccional (Vehículo ↔ Piezas/Códigos/OEM)
con cruce automático de morfologías FT-NOR-TEC-001, existencias PSK (solo disponibilidad por empresa)
y activos visuales / enlaces técnicos.
"""

import os
import re
from typing import Dict, List, Optional, Tuple

from db import (
    IMAGES_DIR,
    extract_fueltools_codes,
    get_connection,
    get_setting,
    normalize_code,
    normalize_text,
    set_setting,
)

VALID_CATALOG_MODES = ("strict_official", "confirmed_only", "all")

KNOWN_BRANDS = {
    "acura": "Acura",
    "audi": "Audi",
    "bmw": "BMW",
    "buick": "Buick",
    "cadillac": "Cadillac",
    "changan": "Changan",
    "chery": "Chery",
    "chevrolet": "Chevrolet",
    "chevy": "Chevrolet",
    "chrysler": "Chrysler",
    "citroen": "Citroën",
    "daewoo": "Daewoo",
    "daihatsu": "Daihatsu",
    "dodge": "Dodge",
    "dongfeng": "Dongfeng",
    "fiat": "Fiat",
    "ford": "Ford",
    "geely": "Geely",
    "gmc": "GMC",
    "greatwall": "Great Wall",
    "haval": "Haval",
    "honda": "Honda",
    "hummer": "Hummer",
    "hyundai": "Hyundai",
    "infiniti": "Infiniti",
    "isuzu": "Isuzu",
    "jac": "JAC",
    "jeep": "Jeep",
    "kia": "Kia",
    "landrover": "Land Rover",
    "lexus": "Lexus",
    "lincoln": "Lincoln",
    "mazda": "Mazda",
    "mercedes": "Mercedes-Benz",
    "mg": "MG",
    "mini": "Mini",
    "mitsubishi": "Mitsubishi",
    "nissan": "Nissan",
    "opel": "Opel",
    "peugeot": "Peugeot",
    "pontiac": "Pontiac",
    "ram": "RAM",
    "renault": "Renault",
    "seat": "SEAT",
    "sterling": "Sterling",
    "subaru": "Subaru",
    "suzuki": "Suzuki",
    "toyota": "Toyota",
    "volkswagen": "Volkswagen",
    "vw": "Volkswagen",
    "volvo": "Volvo",
}

GENERIC_NON_MODEL_WORDS = {
    "gdi", "gtdi", "mpi", "pfi", "tbi", "turbo", "ecoboost", "v6", "v8", "v10", "l4", "l6",
    "full", "half", "basico", "completo", "kit", "kits", "despiece", "inyector", "inyectores",
    "microfiltro", "microfiltros", "sello", "sellos", "oring", "orings", "o-ring", "tobera",
    "toberas", "clip", "clips", "separador", "bomba", "prefiltro", "filtro", "diesel", "gasolina",
    "automatico", "automatica", "sincronico", "manual", "4x4", "4x2", "8v", "12v", "16v", "24v",
    "sohc", "dohc", "vvti", "vvt-i", "mpfi", "dig", "d4", "efi",
}


def get_catalog_mode() -> str:
    mode = get_setting("catalog_visibility_mode", "confirmed_only").strip()
    return mode if mode in VALID_CATALOG_MODES else "confirmed_only"


def set_catalog_mode(mode: str) -> str:
    clean = (mode or "").strip()
    if clean not in VALID_CATALOG_MODES:
        clean = "confirmed_only"
    set_setting("catalog_visibility_mode", clean)
    return clean

STOPWORDS = {
    "a", "al", "algo", "algun", "alguna", "algunos", "aplica", "aplican", "aplicacion",
    "aplicaciones", "auto", "autos", "busco", "carro", "carros", "como", "componente",
    "componentes", "con", "cual", "cuales", "cuanto", "cuantos", "da", "dame", "de",
    "del", "dime", "disponibilidad", "disponible", "disponibles", "donde", "el", "ella",
    "en", "es", "esa", "ese", "eso", "esta", "estan", "este", "esto", "existencia",
    "existencias", "favor", "hay", "hola", "indica", "indique", "info", "informacion",
    "la", "las", "le", "les", "lleva", "llevan", "lo", "los", "me", "mi", "mostrar",
    "muestra", "muestrame", "necesito", "no", "nos", "o", "para", "parte", "partes",
    "pero", "pieza", "piezas", "por", "puede", "pueden", "que", "quien", "quienes",
    "repuesto", "repuestos", "saber", "se", "si", "sin", "sobre", "son", "stock", "su",
    "sus", "tambien", "tenemos", "tengo", "tiene", "tienen", "un", "una", "unas", "uno",
    "unos", "usa", "usan", "usar", "vehiculo", "vehiculos", "ver", "y", "yo",
    "ano", "anos", "modelo", "marca", "motor", "cilindros", "cil", "cilindro",
    "almacen", "almacenes", "bodega", "tienda", "empresa", "empresas",
}

SYNONYM_MAP = {
    "hilander": ["highlander", "hilander"],
    "highlander": ["highlander", "hilander"],
    "corola": ["corolla"],
    "chevy": ["chevrolet"],
    "vw": ["volkswagen"],
    "volkwagen": ["volkswagen"],
    "f150": ["f-150", "f150"],
    "f-150": ["f-150", "f150"],
    "4runner": ["4runner", "4 runner"],
    "terio": ["terios"],
    "oring": ["o-ring", "oring", "sello", "sellos"],
    "orings": ["o-ring", "oring", "sello", "sellos"],
    "microfiltros": ["microfiltro", "mf"],
    "microfiltro": ["microfiltro", "mf"],
    "toberas": ["tobera", "pintle", "pp"],
    "tobera": ["tobera", "pintle", "pp"],
    "separador": ["separador", "back-up", "pp"],
    "clips": ["clip", "clp"],
    "clip": ["clip", "clp"],
    "basico": ["half", "basico"],
    "completo": ["full", "completo"],
}


def _find_local_image(code: str) -> str:
    """Check if a standardized 1200x1200 image exists locally for a given code."""
    c = normalize_code(code)
    if not c or not os.path.isdir(IMAGES_DIR):
        return ""
    candidates = [
        f"{c}_01_main_1200x1200_300DPI.png",
        f"{c}_1200x1200_300DPI.png",
        f"{c}_01_main.png",
        f"{c}.png",
        f"{c}.jpg",
        f"{c}.webp",
    ]
    for fname in candidates:
        if os.path.isfile(os.path.join(IMAGES_DIR, fname)):
            return f"/images/{fname}"
    return ""


def _parse_query(query: str) -> dict:
    raw = (query or "").strip()
    norm = normalize_text(raw)
    codes = extract_fueltools_codes(raw)

    # Detect potential OEM numbers (e.g. 23250-22040, 0261500069, 06164-P0A-000, FS1-9F593-AA)
    oem_candidates = re.findall(
        r"\b(?:\d{5}-[A-Z0-9]{4,6}|[A-Z0-9]{3,5}-[A-Z0-9]{3,6}(?:-[A-Z0-9]{1,4})?|\d{7,11})\b",
        raw.upper(),
    )
    oems = []
    for o in oem_candidates:
        if o not in codes and o not in oems:
            oems.append(o)

    years = [int(y) for y in re.findall(r"\b(19[6-9]\d|20[0-3]\d)\b", norm)]
    displacements = re.findall(r"\b\d\.\d\s*l?\b", norm)

    raw_tokens = re.findall(r"[a-z0-9\-\.]+", norm)
    keywords = []
    for tok in raw_tokens:
        clean = tok.strip(".-")
        if not clean or clean in STOPWORDS:
            continue
        if re.match(r"^(19[6-9]\d|20[0-3]\d)$", clean):
            continue
        if len(clean) == 1 and not clean.isdigit():
            continue
        if clean not in keywords:
            keywords.append(clean)

    # Also detect direction hint: code-first vs vehicle-first
    is_code_query = bool(codes or oems)
    return {
        "raw": raw,
        "norm": norm,
        "codes": codes,
        "oems": oems,
        "years": years,
        "displacements": [d.replace(" ", "") for d in displacements],
        "keywords": keywords,
        "is_code_query": is_code_query,
    }


def _token_matches(token: str, blob: str) -> bool:
    if token in blob:
        return True
    # Check synonyms
    for syn in SYNONYM_MAP.get(token, []):
        if syn in blob:
            return True
    # Displacement normalization: 1.8 matches 1.8l
    if re.match(r"^\d\.\d$", token) and (f"{token}l" in blob or f"{token} " in blob):
        return True
    if token.endswith("l") and re.match(r"^\d\.\dl$", token) and token[:-1] in blob:
        return True
    # Hyphen-stripped match for codes like 2325022040 vs 23250-22040
    if "-" in token and token.replace("-", "") in blob.replace("-", ""):
        return True
    return False


def _load_availability_map(conn) -> Tuple[bool, Dict[str, List[str]]]:
    """
    Returns (psk_synced, { SKU_UPPER: ['Fueltools', 'YAKO', ...] }).
    Only companies where disponible = 1 are included. Never returns stock counts.
    """
    total = conn.execute("SELECT COUNT(*) FROM inventory_availability").fetchone()[0]
    if total == 0:
        return False, {}
    rows = conn.execute(
        "SELECT sku, empresa_nombre FROM inventory_availability WHERE disponible = 1"
    ).fetchall()
    avail: Dict[str, List[str]] = {}
    for r in rows:
        sku = normalize_code(r["sku"])
        comp = r["empresa_nombre"]
        avail.setdefault(sku, [])
        if comp not in avail[sku]:
            avail[sku].append(comp)
    return True, avail


def _load_assets_map(conn) -> Dict[str, dict]:
    rows = conn.execute("SELECT * FROM product_assets").fetchall()
    return {normalize_code(r["codigo"]): dict(r) for r in rows}


def _enrich_codes_availability(
    codes: List[str], psk_synced: bool, avail_map: Dict[str, List[str]]
) -> List[dict]:
    items = []
    seen = set()
    for code in codes:
        c = normalize_code(code)
        if not c or c in seen or c.startswith("TS-"):
            continue
        seen.add(c)
        companies = avail_map.get(c, [])
        # Also check kit without -F/-H suffix if PSK stores KITG1102-6 or similar
        if not companies and c.startswith("KIT") and c[-1] in ("F", "H"):
            alt = c[:-1]
            companies = avail_map.get(alt, [])
        items.append(
            {
                "codigo": c,
                "disponible": bool(companies),
                "empresas": companies,
                "estado": (
                    "disponible"
                    if companies
                    else ("sin_existencia" if psk_synced else "pendiente_psk")
                ),
            }
        )
    return items


def search_catalog(query: str, limit: int = 18) -> dict:
    parsed = _parse_query(query)
    conn = get_connection()
    try:
        psk_synced, avail_map = _load_availability_map(conn)
        assets_map = _load_assets_map(conn)

        # Load morphologies indexed by code
        morf_rows = [dict(r) for r in conn.execute("SELECT * FROM morphologies").fetchall()]
        morf_by_code = {normalize_code(m["codigo_morfologico"]): m for m in morf_rows}

        # Score morphologies directly (important for code/component queries like MF016, INJ03304, S032)
        matched_morphs = []
        for m in morf_rows:
            score = 0.0
            blob = m["search_blob"] or ""
            m_code = normalize_code(m["codigo_morfologico"])
            for c in parsed["codes"]:
                if c == m_code:
                    score += 120
                elif c.lower() in blob:
                    score += 80
                elif c.startswith("KIT") and m_code.replace("INJ", "KIT") in c:
                    score += 90
            for o in parsed["oems"]:
                if o.lower() in blob or o.replace("-", "").lower() in blob.replace("-", ""):
                    score += 75
            kw_hits = sum(1 for kw in parsed["keywords"] if _token_matches(kw, blob))
            if parsed["keywords"]:
                score += kw_hits * 14
            if score >= 28 or (parsed["codes"] and score >= 50):
                m_codes = extract_fueltools_codes(
                    f"{m['codigo_morfologico']} {m['kits_disponibles']} {m['despiece_texto']}"
                )
                asset = assets_map.get(m_code, {})
                local_img = _find_local_image(m_code)
                matched_morphs.append(
                    {
                        "score": score,
                        "codigo_morfologico": m["codigo_morfologico"],
                        "tipo_inyeccion": m["tipo_inyeccion"],
                        "fabricante_base": m["fabricante_base"],
                        "familia_inyector": m["familia_inyector"],
                        "kits_disponibles": m["kits_disponibles"],
                        "alcance_kit": m["alcance_kit"],
                        "microfiltro_mf": m["microfiltro_mf"],
                        "sellos_s": m["sellos_s"],
                        "partes_plasticas_pp": m["partes_plasticas_pp"],
                        "partes_metalicas_mp_clp": m["partes_metalicas_mp_clp"],
                        "despiece_texto": m["despiece_texto"],
                        "cotas_mm": m["cotas_mm"],
                        "notas_tecnicas": m["notas_tecnicas"],
                        "fuente": m["fuente"],
                        "imagen_url": asset.get("imagen_url") or local_img,
                        "ficha_tecnica_url": asset.get("ficha_tecnica_url", ""),
                        "web_url": asset.get("web_url", ""),
                        "disponibilidad_codigos": _enrich_codes_availability(m_codes, psk_synced, avail_map),
                    }
                )
        matched_morphs.sort(key=lambda x: -x["score"])
        matched_morphs = matched_morphs[:6]
        matched_morf_codes = {m["codigo_morfologico"].upper() for m in matched_morphs}

        # Score applications (filtrando estrictamente según el modo de calidad del catálogo)
        catalog_mode = get_catalog_mode()
        if catalog_mode == "strict_official":
            app_rows = conn.execute(
                "SELECT * FROM applications WHERE confirmado = 'SI' AND fuente_prioridad = 1"
            ).fetchall()
        elif catalog_mode == "confirmed_only":
            app_rows = conn.execute(
                "SELECT * FROM applications WHERE confirmado = 'SI'"
            ).fetchall()
        else:
            app_rows = conn.execute("SELECT * FROM applications").fetchall()
        scored_apps = []

        for row in app_rows:
            r = dict(row)
            blob = r["search_blob"] or ""
            morf_code = normalize_code(r["codigo_morfologico"])
            linked_morf = morf_by_code.get(morf_code)
            full_blob = blob + (" " + (linked_morf["search_blob"] or "") if linked_morf else "")

            score = 0.0
            code_hit = False

            # 1. Exact/partial Fueltools code matches
            for c in parsed["codes"]:
                c_low = c.lower()
                if c == normalize_code(r["sku_principal"]) or c == morf_code:
                    score += 130
                    code_hit = True
                elif c_low in normalize_text(r["kit_aplicable"]):
                    score += 110
                    code_hit = True
                elif c_low in full_blob:
                    score += 85
                    code_hit = True
                elif morf_code and morf_code in matched_morf_codes:
                    score += 75
                    code_hit = True

            # 2. OEM code matches
            for o in parsed["oems"]:
                o_low = o.lower()
                o_flat = o_low.replace("-", "")
                if o_low in full_blob or (len(o_flat) >= 6 and o_flat in full_blob.replace("-", "")):
                    score += 110
                    code_hit = True

            # 3. Keyword matches (brand, model, engine, component name)
            kw_hits = 0
            brand_hits = 0
            model_hits = 0
            marca_norm = normalize_text(r["marca"])
            modelo_norm = normalize_text(r["modelo"])
            motor_norm = normalize_text(r["motor"])

            generic_tech = GENERIC_NON_MODEL_WORDS
            non_generic_kws = [
                kw for kw in parsed["keywords"]
                if kw not in generic_tech and not re.match(r"^\d(\.\d)?l?$", kw)
            ]
            query_brand_kws = [kw for kw in non_generic_kws if kw in KNOWN_BRANDS]
            query_model_kws = [kw for kw in non_generic_kws if kw not in KNOWN_BRANDS]

            for kw in parsed["keywords"]:
                is_specific = kw in non_generic_kws
                if _token_matches(kw, marca_norm):
                    score += 42
                    kw_hits += 1
                    if is_specific:
                        brand_hits += 1
                elif _token_matches(kw, modelo_norm):
                    score += 48
                    kw_hits += 1
                    if is_specific:
                        model_hits += 1
                elif _token_matches(kw, motor_norm):
                    score += 22
                    kw_hits += 1
                elif _token_matches(kw, full_blob):
                    score += 14
                    kw_hits += 1

            # Require decent keyword coverage when it's not a code query
            if not code_hit:
                if not parsed["keywords"]:
                    continue
                # Si el usuario indicó un modelo específico (ej. "Corsa"), exigir que ese modelo coincida
                # para no mezclar otros modelos de la misma marca (ej. Aveo cuando pidió Corsa)
                if query_model_kws and model_hits == 0:
                    model_in_blob = sum(1 for kw in query_model_kws if _token_matches(kw, full_blob))
                    if model_in_blob == 0:
                        continue
                    score -= 30
                if query_brand_kws and brand_hits == 0 and model_hits == 0:
                    continue
                if non_generic_kws and (brand_hits + model_hits) == 0:
                    non_gen_blob_hits = sum(1 for kw in non_generic_kws if _token_matches(kw, full_blob))
                    if non_gen_blob_hits == 0:
                        continue
                    score -= 18
                if len(parsed["keywords"]) >= 2 and kw_hits < 2:
                    if model_hits == 0:
                        continue
                elif kw_hits == 0:
                    continue
                # Bonus for matching ALL keywords
                if kw_hits == len(parsed["keywords"]):
                    score += 25

            # 4. Year range scoring
            year_match_label = ""
            if parsed["years"]:
                y = parsed["years"][0]
                y1, y2 = r["ano_inicio"], r["ano_fin"]
                if y1 is not None and y2 is not None:
                    if y1 <= y <= y2:
                        score += 35
                        year_match_label = "año exacto"
                    elif abs(y - y1) <= 2 or abs(y - y2) <= 2:
                        score += 8
                    else:
                        score -= 22

            # 5. Source priority & confirmation boost (FT-NOR-TEC-001 official sources first)
            if r["fuente_prioridad"] == 1:
                score += 22
            if r["confirmado"] == "SI":
                score += 6

            if score < 24:
                continue

            # Enrich from linked morphology
            mf = r["microfiltro_mf"] or (linked_morf["microfiltro_mf"] if linked_morf else "")
            sellos = r["sellos_s"] or (linked_morf["sellos_s"] if linked_morf else "")
            pp = r["partes_plasticas_pp"] or (linked_morf["partes_plasticas_pp"] if linked_morf else "")
            mp_clp = r["partes_metalicas_mp_clp"] or (linked_morf["partes_metalicas_mp_clp"] if linked_morf else "")
            kits_all = r["kit_aplicable"]
            if linked_morf and linked_morf["kits_disponibles"]:
                if not kits_all or kits_all in linked_morf["kits_disponibles"]:
                    kits_all = linked_morf["kits_disponibles"]
                elif linked_morf["kits_disponibles"] not in kits_all:
                    kits_all = f"{kits_all} ({linked_morf['kits_disponibles']})"

            despiece_texto = linked_morf["despiece_texto"] if linked_morf else ""
            cotas_mm = linked_morf["cotas_mm"] if linked_morf else ""
            notas_morf = linked_morf["notas_tecnicas"] if linked_morf else ""

            # Collect all relevant SKUs/codes for availability & asset lookup
            related_codes = extract_fueltools_codes(
                f"{r['sku_principal']} {kits_all} {r['codigo_morfologico']} {mf} {sellos} {pp} {mp_clp} {despiece_texto}"
            )
            if r["sku_principal"] and normalize_code(r["sku_principal"]) not in related_codes:
                sku_norm = normalize_code(r["sku_principal"])
                if sku_norm not in ("DEFINE", "DEFINIR", "PENDIENTE"):
                    related_codes.insert(0, sku_norm)

            availability = _enrich_codes_availability(related_codes, psk_synced, avail_map)
            empresas_disponibles = []
            for item in availability:
                for emp in item["empresas"]:
                    if emp not in empresas_disponibles:
                        empresas_disponibles.append(emp)

            # Resolve best image, datasheet, and web link
            imagen_url = r["imagen_url"]
            web_url = r["web_url"]
            ficha_url = ""
            for c in related_codes:
                asset = assets_map.get(c)
                if asset:
                    if not imagen_url and asset.get("imagen_url"):
                        imagen_url = asset["imagen_url"]
                    if not ficha_url and asset.get("ficha_tecnica_url"):
                        ficha_url = asset["ficha_tecnica_url"]
                    if not web_url and asset.get("web_url"):
                        web_url = asset["web_url"]
                if not imagen_url:
                    local_img = _find_local_image(c)
                    if local_img:
                        imagen_url = local_img

            # If web_url points to a Google Doc datasheet, classify it cleanly
            if web_url and "docs.google.com/document" in web_url:
                if not ficha_url:
                    ficha_url = web_url
                web_url = ""

            primary_code = r["sku_principal"] or r["codigo_morfologico"] or (related_codes[0] if related_codes else "")

            scored_apps.append(
                {
                    "score": round(score, 1),
                    "id": r["id"],
                    "fuente": r["fuente"],
                    "es_oficial": r["fuente_prioridad"] == 1,
                    "confirmado": r["confirmado"],
                    "marca": r["marca"],
                    "modelo": r["modelo"],
                    "rango_anos": r["rango_anos_raw"],
                    "year_match": year_match_label,
                    "motor": r["motor"],
                    "cilindros": r["cilindros"],
                    "valvulas_tec": r["valvulas_tec"],
                    "categoria": r["categoria"],
                    "sub_categoria": r["sub_categoria"],
                    "sku_principal": primary_code,
                    "codigo_morfologico": r["codigo_morfologico"],
                    "kit_aplicable": kits_all,
                    "oem_codes": r["oem_codes"],
                    "descripcion": r["descripcion"],
                    "microfiltro_mf": mf,
                    "sellos_s": sellos,
                    "partes_plasticas_pp": pp,
                    "partes_metalicas_mp_clp": mp_clp,
                    "despiece_texto": despiece_texto,
                    "cotas_mm": cotas_mm,
                    "observaciones": " | ".join(x for x in [r["observaciones"], notas_morf] if x and x not in (r["observaciones"] if x == notas_morf else "")),
                    "imagen_url": imagen_url,
                    "ficha_tecnica_url": ficha_url,
                    "web_url": web_url,
                    "disponible_general": bool(empresas_disponibles),
                    "empresas_disponibles": empresas_disponibles,
                    "disponibilidad_codigos": availability,
                }
            )

        scored_apps.sort(key=lambda x: (-x["score"], x["fuente"], x["marca"], x["modelo"]))

        # Deduplicate near-identical entries from Maestro_2026 (e.g. same SKU + brand + model + engine + year)
        deduped = []
        seen_keys = set()
        for item in scored_apps:
            key = (
                normalize_text(item["marca"]),
                normalize_text(item["modelo"]),
                normalize_text(item["rango_anos"]),
                normalize_text(item["motor"]),
                normalize_code(item["sku_principal"]),
                normalize_code(item["codigo_morfologico"]),
            )
            if key in seen_keys:
                continue
            seen_keys.add(key)
            deduped.append(item)
            if len(deduped) >= limit:
                break

        return {
            "query": query,
            "catalog_mode": catalog_mode,
            "parsed": {
                "codes": parsed["codes"],
                "oems": parsed["oems"],
                "years": parsed["years"],
                "displacements": parsed["displacements"],
                "keywords": parsed["keywords"],
                "direction": "pieza_a_vehiculo" if parsed["is_code_query"] else "vehiculo_a_pieza",
            },
            "psk_synced": psk_synced,
            "total_results": len(deduped),
            "results": deduped,
            "morphologies": matched_morphs,
        }
    finally:
        conn.close()


def analyze_vehicle_completeness(query: str, search_data: dict, force_complete: bool = False) -> dict:
    """
    Evalúa si una consulta de vehículo incluye los 4 criterios técnicos obligatorios:
    Marca, Modelo, Año y Motor.
    - Las consultas por código Fueltools / OEM / morfología pasan directo (no requieren año ni motor).
    - Si falta algún criterio en una consulta de vehículo, retorna `needs_clarification=True`
      junto con variantes reales confirmadas del catálogo para que el usuario elija o complete.
    """
    if force_complete:
        return {"needs_clarification": False}

    parsed = _parse_query(query)
    if parsed["is_code_query"]:
        return {"needs_clarification": False}

    # Detectar marca en los tokens
    detected_brand = ""
    model_tokens = []
    engine_tokens = list(parsed["displacements"])

    # Códigos de motor conocidos o patrones típicos (ej. 1GR-FE, 2ZR-FE, 1ZZ-FE, VK56VD, 1AZ-FSE, 3SZ-VE, 2TR-FE, 1.8T, 2.0T)
    engine_code_pattern = re.compile(
        r"^(?:\d[a-z]{1,2}-?[a-z]{2,3}|vk\d{2}[a-z]*|jx4g\w+|ecoboost|cologne|\d\.\dt)$",
        re.IGNORECASE,
    )

    for kw in parsed["keywords"]:
        if kw in KNOWN_BRANDS and not detected_brand:
            detected_brand = KNOWN_BRANDS[kw]
            continue
        if re.match(r"^\d\.\dl?$", kw) or engine_code_pattern.match(kw):
            if kw not in engine_tokens:
                engine_tokens.append(kw.upper() if not kw[0].isdigit() else kw)
            continue
        if kw in GENERIC_NON_MODEL_WORDS:
            continue
        model_tokens.append(kw)

    detected_year = str(parsed["years"][0]) if parsed["years"] else ""
    detected_engine = " ".join(engine_tokens).strip()
    detected_model = " ".join(t.capitalize() if len(t) > 2 else t.upper() for t in model_tokens).strip()

    # Si no escribió marca explícita pero TODAS las coincidencias en catálogo pertenecen a una sola marca (ej. Corsa -> Chevrolet), la pre-llenamos como sugerencia
    results = search_data.get("results") or []
    inferred_brand = ""
    if not detected_brand and results:
        brands_in_res = []
        for r in results:
            b = (r.get("marca") or "").strip()
            if b and b not in brands_in_res:
                brands_in_res.append(b)
        if len(brands_in_res) == 1:
            inferred_brand = brands_in_res[0]

    missing = []
    if not detected_brand:
        missing.append("Marca")
    if not detected_model:
        missing.append("Modelo")
    if not detected_year:
        missing.append("Año")
    if not detected_engine:
        missing.append("Motor")

    # Si ya tenemos Modelo + Año + Motor y la marca fue inferida inequívocamente (ej. "Corolla 2012 1.8"),
    # aceptamos si también dijo marca; si falta Año o Motor o Modelo (o Marca cuando no está clara), pedimos validar!
    if not missing or (missing == ["Marca"] and inferred_brand and detected_model and detected_year and detected_engine):
        return {"needs_clarification": False}

    # Armar variantes sugeridas reales desde los resultados confirmados del catálogo
    variants = []
    seen_v = set()
    for r in results:
        b = (r.get("marca") or "").strip()
        m = (r.get("modelo") or "").strip()
        y = (r.get("rango_anos") or "").strip()
        eng = (r.get("motor") or "").strip()
        cil = (r.get("cilindros") or "").strip()
        if not (b or m):
            continue
        key = (normalize_text(b), normalize_text(m), normalize_text(y), normalize_text(eng))
        if key in seen_v:
            continue
        seen_v.add(key)
        # Construir etiqueta limpia y consulta completa de 1 clic
        sample_year = ""
        ym = re.search(r"\b(19\d{2}|20\d{2})\b", y)
        if ym:
            sample_year = ym.group(1)
        label_parts = [p for p in [b, m, y, eng, f"{cil} cil" if cil else ""] if p]
        variants.append(
            {
                "label": " · ".join(label_parts),
                "marca": b,
                "modelo": m.split(",")[0].strip(),
                "rango_anos": y,
                "ano_sugerido": detected_year or sample_year,
                "motor": eng,
            }
        )
        if len(variants) >= 8:
            break

    return {
        "needs_clarification": True,
        "missing": missing,
        "detected": {
            "marca": detected_brand or inferred_brand,
            "modelo": detected_model,
            "ano": detected_year,
            "motor": detected_engine,
        },
        "suggested_variants": variants,
        "message": (
            f"Para evitar errores de aplicación con «{query.strip()}», necesito confirmar: "
            f"{', '.join(missing)}. Selecciona una variante confirmada o completa los datos del vehículo."
        ),
    }


def get_catalog_stats() -> dict:
    conn = get_connection()
    try:
        catalog_mode = get_catalog_mode()
        apps_total = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
        apps_confirmed = conn.execute("SELECT COUNT(*) FROM applications WHERE confirmado = 'SI'").fetchone()[0]
        apps_official = conn.execute("SELECT COUNT(*) FROM applications WHERE confirmado = 'SI' AND fuente_prioridad = 1").fetchone()[0]
        apps_active = (
            apps_official
            if catalog_mode == "strict_official"
            else (apps_confirmed if catalog_mode == "confirmed_only" else apps_total)
        )
        morphs = conn.execute("SELECT COUNT(*) FROM morphologies").fetchone()[0]
        assets = conn.execute("SELECT COUNT(*) FROM product_assets").fetchone()[0]
        psk_total = conn.execute("SELECT COUNT(*) FROM inventory_availability").fetchone()[0]
        psk_avail = conn.execute("SELECT COUNT(*) FROM inventory_availability WHERE disponible = 1").fetchone()[0]
        last_sheets = conn.execute(
            "SELECT status, records_count, details, created_at FROM sync_logs WHERE source = 'google_sheets' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        last_psk = conn.execute(
            "SELECT status, records_count, details, created_at FROM sync_logs WHERE source = 'psk_gestion' ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return {
            "catalog_mode": catalog_mode,
            "applications": apps_active,
            "applications_total": apps_total,
            "applications_confirmed": apps_confirmed,
            "applications_official": apps_official,
            "morphologies": morphs,
            "assets": assets,
            "psk_synced": psk_total > 0,
            "psk_records": psk_total,
            "psk_available_records": psk_avail,
            "last_sheets_sync": dict(last_sheets) if last_sheets else None,
            "last_psk_sync": dict(last_psk) if last_psk else None,
        }
    finally:
        conn.close()
