"""
Asistente técnico con Gemini 2.5 Flash bajo norma estricta FT-NOR-TEC-001 (v2.0).
- CERO invención de códigos Fueltools.
- CERO exposición de cantidades exactas de inventario (solo disponibilidad + empresa).
- Modo respaldo automático si GEMINI_API_KEY aún no está configurada.
"""

import base64
import json
import os
import re
import urllib.error
import urllib.request
from typing import Optional, Tuple

from db import extract_fueltools_codes, get_setting

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_FALLBACK_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-flash-latest", "gemini-3.1-flash-lite"]

SYSTEM_PROMPT = """Eres el Asistente Técnico Oficial de Fueltools C.A. (FT), Distribuidora YAKO 2023 C.A. (YK) y Distribuidora Puente Real C.A. (PR), operando estrictamente bajo la norma FT-NOR-TEC-001 (v2.0).

REGLAS INVIOLABLES:
1. PROHIBIDO INVENTAR CÓDIGOS FUELTOOLS (MF, S, PP, MP, CLP, KIT, KITG, INJ, INJG). Solo cita los códigos que aparecen explícitamente en los DATOS DEL CATÁLOGO entregados en este prompt.
2. Si una pieza, vehículo o código NO aparece en los datos suministrados, indícalo con total transparencia y sugiere escalar a la Dirección Técnica (José Gregorio) para homologación. Nunca adivines un código Fueltools.
3. PRIVACIDAD DE INVENTARIO: Nunca indiques cantidades numéricas de stock. Informa únicamente si hay disponibilidad ("Disponible") y qué empresa lo tiene (Fueltools, YAKO y/o Puente Real), o si el inventario PSK está pendiente de sincronización.
4. Diferencia claramente cuando aplique entre Kit FULL (F: incluye 100% del despiece: sellos, microfiltros, toberas/partes plásticas y clips) y Kit HALF (H: mantenimiento básico, solo sellos y microfiltros).
5. Destaca advertencias técnicas críticas cuando estén presentes en los datos (ej.: sellos PTFE GDI no reutilizables, S084 vs S032 no intercambiables, MF016 adaptado para cavidad 6.70mm en INJ03304, etc.).
6. Sé conciso, técnico, claro y estructurado en español (ideal para vendedores y técnicos en mostrador o campo). Máximo 180 palabras; el detalle completo ya aparece en las tarjetas debajo de tu respuesta.
"""


def get_gemini_api_key() -> str:
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key
    return get_setting("gemini_api_key", "").strip()


def is_gemini_configured() -> bool:
    return bool(get_gemini_api_key())


def _build_context_payload(search_data: dict) -> str:
    psk_note = (
        "Inventario PSK (Gestión G-): SINCRONIZADO."
        if search_data.get("psk_synced")
        else "Inventario PSK (Gestión G-): PENDIENTE DE SINCRONIZACIÓN (aún no conectado a PSK)."
    )
    compact_morphs = []
    for m in search_data.get("morphologies", [])[:4]:
        compact_morphs.append(
            {
                "codigo_morfologico": m["codigo_morfologico"],
                "tipo": m["tipo_inyeccion"],
                "fabricante": m["fabricante_base"],
                "kits": m["kits_disponibles"],
                "despiece": m["despiece_texto"],
                "cotas": m["cotas_mm"],
                "notas": m["notas_tecnicas"],
                "disponibilidad": m["disponibilidad_codigos"],
            }
        )

    compact_apps = []
    for r in search_data.get("results", [])[:10]:
        compact_apps.append(
            {
                "fuente": r["fuente"],
                "confirmado": r["confirmado"],
                "vehiculo": f"{r['marca']} {r['modelo']} ({r['rango_anos']}) {r['motor']} {r['cilindros']} cil".strip(),
                "sku_principal": r["sku_principal"],
                "morfologia": r["codigo_morfologico"],
                "kit": r["kit_aplicable"],
                "oem": r["oem_codes"],
                "mf": r["microfiltro_mf"],
                "sellos": r["sellos_s"],
                "pp": r["partes_plasticas_pp"],
                "mp_clp": r["partes_metalicas_mp_clp"],
                "notas": r["observaciones"][:240],
                "empresas_disponibles": r["empresas_disponibles"],
                "disponibilidad_por_codigo": r["disponibilidad_codigos"][:6],
                "tiene_web": bool(r["web_url"]),
                "tiene_ficha": bool(r["ficha_tecnica_url"]),
            }
        )

    return (
        f"ESTADO STOCK: {psk_note}\n"
        f"DIRECCIÓN DE CONSULTA: {search_data.get('parsed', {}).get('direction')}\n"
        f"MORFOLOGÍAS ENCONTRADAS:\n{json.dumps(compact_morphs, ensure_ascii=False)}\n\n"
        f"APLICACIONES ENCONTRADAS (top {len(compact_apps)}):\n{json.dumps(compact_apps, ensure_ascii=False)}"
    )


def _fallback_summary(query: str, search_data: dict) -> str:
    results = search_data.get("results", [])
    morphs = search_data.get("morphologies", [])
    psk_synced = search_data.get("psk_synced", False)

    if not results and not morphs:
        return (
            f"No encontramos coincidencias exactas en el catálogo actual para «{query}». "
            "Prueba buscando por marca y modelo (ej. «Toyota Corolla 2012 1.8»), por número OEM "
            "(ej. «23250-22040») o por código Fueltools (ej. «PP14028», «MF016», «INJ04104»). "
            "Si es una aplicación nueva, solicita validación a Dirección Técnica (José Gregorio)."
        )

    direction = search_data.get("parsed", {}).get("direction")
    top = results[:3]

    lines = []
    if direction == "pieza_a_vehiculo":
        codes_str = ", ".join(search_data["parsed"].get("codes") or search_data["parsed"].get("oems") or [])
        lines.append(
            f"Encontramos **{len(results)} aplicación(es)**"
            + (f" y **{len(morphs)} morfología(s)**" if morphs else "")
            + (f" relacionadas con **{codes_str}**." if codes_str else " para tu consulta.")
        )
    else:
        lines.append(
            f"Encontramos **{len(results)} coincidencia(s)** en el catálogo técnico para «{query}»."
        )

    if top:
        first = top[0]
        veh = " ".join(x for x in [first["marca"], first["modelo"], first["rango_anos"], first["motor"]] if x)
        parts_summary = []
        if first["codigo_morfologico"]:
            parts_summary.append(f"Morfología **{first['codigo_morfologico']}**")
        if first["kit_aplicable"]:
            parts_summary.append(f"Kit **{first['kit_aplicable']}**")
        elif first["sku_principal"]:
            parts_summary.append(f"SKU **{first['sku_principal']}**")
        if parts_summary:
            lines.append(f"Coincidencia principal ({veh}): " + " · ".join(parts_summary) + ".")

    # Availability summary
    all_empresas = []
    for r in results:
        for e in r.get("empresas_disponibles", []):
            if e not in all_empresas:
                all_empresas.append(e)

    if psk_synced:
        if all_empresas:
            lines.append(f"**Disponibilidad confirmada en:** {', '.join(all_empresas)}.")
        else:
            lines.append("**Disponibilidad PSK:** Sin existencia registrada actualmente en Fueltools, YAKO ni Puente Real para los códigos principales.")
    else:
        lines.append(
            "*Nota:* El cruce de existencias PSK (Fueltools / YAKO / Puente Real) aún está pendiente de sincronización desde el panel admin."
        )

    return "\n\n".join(lines)


def _call_gemini(api_key: str, payload: dict, timeout: int = 25) -> Tuple[Optional[dict], str, str]:
    """Llama a Gemini intentando el modelo configurado y fallbacks activos si alguno devuelve 404."""
    models = []
    for m in [GEMINI_MODEL] + GEMINI_FALLBACK_MODELS:
        if m and m not in models:
            models.append(m)

    last_err = ""
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8")), model, ""
        except urllib.error.HTTPError as err:
            detail = ""
            try:
                detail = err.read().decode("utf-8")[:220]
            except Exception:
                pass
            last_err = f"Error HTTP {err.code} ({model}): {detail}"
            if err.code in (404, 429, 500, 502, 503) or "no longer available" in detail.lower():
                continue
            return None, model, last_err
        except Exception as exc:
            last_err = f"Error de red ({model}): {exc}"
            return None, model, last_err
    return None, GEMINI_MODEL, last_err


def generate_technical_answer(query: str, search_data: dict) -> Tuple[str, bool, str]:
    """
    Returns (answer_markdown, used_ai, ai_status_note).
    """
    api_key = get_gemini_api_key()
    if not api_key:
        return (
            _fallback_summary(query, search_data),
            False,
            "Motor local activo (configura GEMINI_API_KEY en el panel Admin para activar respuestas redactadas por Gemini AI).",
        )

    context = _build_context_payload(search_data)
    user_prompt = (
        f"PREGUNTA DEL EQUIPO:\n{query}\n\n"
        f"DATOS REALES DE LA BASE DE DATOS FUELTOOLS:\n{context}\n\n"
        "Responde de forma clara, técnica y directa cumpliendo estrictamente FT-NOR-TEC-001."
    )

    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.15,
            "maxOutputTokens": 650,
        },
    }

    body, used_model, err = _call_gemini(api_key, payload, timeout=22)
    if body:
        candidates = body.get("candidates") or []
        if candidates:
            parts = candidates[0].get("content", {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts).strip()
            if text:
                return text, True, f"Respuesta generada con {used_model}"
        return _fallback_summary(query, search_data), False, "Gemini no devolvió contenido; se usó resumen local."
    return _fallback_summary(query, search_data), False, f"{err} (respaldo local activo)."


EXTRACTION_SYSTEM_PROMPT = """Eres el analista técnico de Fueltools C.A. (norma FT-NOR-TEC-001 v2.0).
Tu tarea es analizar la respuesta de la Dirección Técnica (José Gregorio) — que puede venir en texto, nota de voz o foto/imagen — ante una consulta del equipo, y devolver ÚNICAMENTE un objeto JSON válido (sin markdown ni texto extra).

REGLAS ESTRICTAS:
1. DETECCIÓN DE PENDIENTE POR INVESTIGAR: Si José Gregorio indica que NO tiene la información en este momento, que no lo sabe aún, que debe buscarla/revisarla después, o pide anotarlo como pendiente (en texto o nota de voz), marca `"no_tengo_informacion": true` y `"guardar_en_catalogo": false`, y pon en `"transcripcion_o_resumen"` lo que dijo.
2. PROHIBIDO INVENTAR CÓDIGOS FUELTOOLS (MF, S, PP, MP, CLP, KIT, KITG, INJ, INJG). Solo incluye códigos que José Gregorio haya mencionado explícitamente en su texto/audio o que sean claramente legibles en la imagen.
3. Si un componente mencionado NO tiene código Fueltools todavía, anota su código de proveedor (ej. TS-XXXXX) o medidas + "(PENDIENTE ASIGNACIÓN CÓDIGO FUELTOOLS)".
4. Devuelve EXACTAMENTE estas claves JSON (usa "" cuando un campo no aplique o no se mencionó):
{
  "no_tengo_informacion": false,
  "transcripcion_o_resumen": "Transcripción literal del audio o lectura clave de la imagen/texto",
  "guardar_en_catalogo": true,
  "marca": "",
  "modelo": "",
  "rango_anos": "",
  "motor": "",
  "cilindros": "",
  "codigo_morfologico": "",
  "kit_aplicable": "",
  "sku_principal": "",
  "oem_codes": "",
  "microfiltro_mf": "",
  "sellos_s": "",
  "partes_plasticas_pp": "",
  "partes_metalicas_mp_clp": "",
  "observaciones": "",
  "respuesta_equipo": "Respuesta clara, técnica y directa en español lista para mostrar al vendedor/técnico"
}
"""


def _extract_json_object(raw_text: str) -> Optional[dict]:
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except Exception:
        m = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


def looks_like_no_info_reply(text: str) -> bool:
    t = (text or "").lower().strip()
    if not t:
        return False
    phrases = [
        "no tengo",
        "no lo se",
        "no lo sé",
        "no se ",
        "no sé ",
        "no la tengo",
        "debo buscar",
        "tengo que buscar",
        "hay que buscar",
        "tengo que investigar",
        "investigar",
        "buscarla",
        "buscarlo",
        "revisar despues",
        "revisar después",
        "lo reviso despues",
        "lo reviso después",
        "anotalo",
        "anótalo",
        "anota pendiente",
        "dejalo pendiente",
        "déjalo pendiente",
        "tarea pendiente",
        "por investigar",
        "por buscar",
        "sin informacion",
        "sin información",
    ]
    return any(p in t for p in phrases)


def parse_admin_escalation_reply(
    original_query: str,
    text_reply: str = "",
    media_bytes: Optional[bytes] = None,
    media_mime: str = "",
) -> Tuple[bool, dict, str]:
    """
    Procesa la respuesta de José Gregorio (texto, nota de voz o foto) y construye un borrador
    estructurado FT-NOR-TEC-001 listo para confirmación (Opción A).
    Retorna (ok, structured_dict, note).
    """
    api_key = get_gemini_api_key()
    has_media = bool(media_bytes and media_mime)

    # Detección inmediata si en texto plano indicó que no tiene la info aún
    if not has_media and looks_like_no_info_reply(text_reply):
        return (
            True,
            {
                "no_tengo_informacion": True,
                "transcripcion_o_resumen": text_reply.strip(),
                "guardar_en_catalogo": False,
            },
            "Detectado como pendiente por investigar.",
        )

    # Fallback sin Gemini API key
    if not api_key:
        if has_media and not text_reply.strip():
            return (
                False,
                {},
                "Recibí tu archivo de voz/imagen, pero aún no has configurado tu GEMINI_API_KEY en el Panel Admin para transcribir audios o leer fotos automáticamente. Configúrala en Panel Admin o responde por texto mientras tanto.",
            )
        codes = extract_fueltools_codes(f"{original_query} {text_reply}")
        morf = next((c for c in codes if c.startswith("INJG") or (c.startswith("INJ") and len(c) >= 8)), "")
        kits = " / ".join(c for c in codes if c.startswith("KIT"))
        mf = ", ".join(c for c in codes if c.startswith("MF"))
        sellos = ", ".join(c for c in codes if c.startswith("S"))
        pp = ", ".join(c for c in codes if c.startswith("PP"))
        mp_clp = ", ".join(c for c in codes if c.startswith("MP") or c.startswith("CLP"))
        sku = kits.split(" / ")[0] if kits else (codes[0] if codes else "")
        draft = {
            "no_tengo_informacion": False,
            "transcripcion_o_resumen": text_reply.strip(),
            "guardar_en_catalogo": True,
            "marca": "",
            "modelo": original_query.strip()[:120],
            "rango_anos": "",
            "motor": "",
            "cilindros": "",
            "codigo_morfologico": morf,
            "kit_aplicable": kits,
            "sku_principal": sku,
            "oem_codes": "",
            "microfiltro_mf": mf,
            "sellos_s": sellos,
            "partes_plasticas_pp": pp,
            "partes_metalicas_mp_clp": mp_clp,
            "observaciones": text_reply.strip(),
            "respuesta_equipo": text_reply.strip(),
        }
        return True, draft, "Procesado en modo texto local (sin Gemini API)."

    parts = [
        {
            "text": (
                f"CONSULTA ORIGINAL DEL EQUIPO:\n{original_query}\n\n"
                f"TEXTO / PIE DE FOTO DE JOSÉ GREGORIO:\n{text_reply or '(sin texto adicional, analizar el audio/imagen adjunto)'}\n\n"
                "Extrae todos los datos técnicos y devuelve exclusivamente el JSON estructurado."
            )
        }
    ]
    if has_media and media_bytes:
        parts.append(
            {
                "inline_data": {
                    "mime_type": media_mime,
                    "data": base64.b64encode(media_bytes).decode("ascii"),
                }
            }
        )

    payload = {
        "system_instruction": {"parts": [{"text": EXTRACTION_SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 900,
            "responseMimeType": "application/json",
        },
    }

    body, used_model, err = _call_gemini(api_key, payload, timeout=35)
    if not body:
        return False, {}, err
    candidates = body.get("candidates") or []
    raw_text = ""
    if candidates:
        c_parts = candidates[0].get("content", {}).get("parts") or []
        raw_text = "".join(p.get("text", "") for p in c_parts).strip()
    parsed = _extract_json_object(raw_text)
    if not parsed:
        return False, {}, "Gemini respondió en un formato inesperado. Intenta responder de nuevo."
    defaults = {
        "no_tengo_informacion": False,
        "transcripcion_o_resumen": text_reply.strip(),
        "guardar_en_catalogo": True,
        "marca": "",
        "modelo": "",
        "rango_anos": "",
        "motor": "",
        "cilindros": "",
        "codigo_morfologico": "",
        "kit_aplicable": "",
        "sku_principal": "",
        "oem_codes": "",
        "microfiltro_mf": "",
        "sellos_s": "",
        "partes_plasticas_pp": "",
        "partes_metalicas_mp_clp": "",
        "observaciones": "",
        "respuesta_equipo": "",
    }
    defaults.update({k: (v if v is not None else "") for k, v in parsed.items()})
    if not defaults["respuesta_equipo"]:
        defaults["respuesta_equipo"] = defaults["transcripcion_o_resumen"] or text_reply.strip()
    return True, defaults, f"Analizado con {used_model}"
