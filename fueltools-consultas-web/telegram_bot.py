"""
Integración Telegram Bot (Long Polling, cero dependencias externas) para
escalamiento técnico Human-in-the-Loop (Opción A: borrador + botón Aprobar/Guardar).

Soporta respuestas de José Gregorio en:
  - Texto
  - Notas de voz (voice / audio .ogg -> transcritas por Gemini 2.5 Flash)
  - Fotos / imágenes (photo / image -> analizadas por Gemini 2.5 Flash)
"""

import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Optional, Tuple

from ai_assistant import is_gemini_configured, parse_admin_escalation_reply
from db import (
    ESCALATION_MEDIA_DIR,
    get_connection,
    get_setting,
    normalize_code,
    normalize_text,
    set_setting,
    utc_now,
)
from sync_sheets import build_search_blob, detect_injection_type, parse_year_range

PENDING_MD_PATH = os.environ.get(
    "FUELTOOLS_PENDING_MD",
    "/Users/josecerero/Library/CloudStorage/GoogleDrive-jgcerero@gmail.com/Mi unidad/Grupo Potente CAI/11_Tecnico_y_Comercial_Solo_Jose_Gregorio/PENDIENTES_VALIDACION_TECNICA.md",
)
POR_VALIDAR_DIR = os.path.join(os.path.dirname(PENDING_MD_PATH), "00_Por_Validar")
POR_VALIDAR_REGISTRY = os.path.join(POR_VALIDAR_DIR, "_registro_pendientes.json")


def _load_folder_pendientes() -> Tuple[list, list, list, list]:
    """Lee carpetas, tareas de productos y pendientes normativos en 00_Por_Validar."""
    items = []
    normativos = []
    tareas_prod = []
    if os.path.isfile(POR_VALIDAR_REGISTRY):
        try:
            with open(POR_VALIDAR_REGISTRY, "r", encoding="utf-8") as f:
                data = json.load(f)
                items = data.get("items") or []
                normativos = data.get("pendientes_normativos") or []
                tareas_prod = data.get("tareas_productos") or []
        except Exception:
            items = []
            normativos = []
            tareas_prod = []

    known_folders = {it.get("carpeta") for it in items if it.get("estatus") != "resuelto"}
    if os.path.isdir(POR_VALIDAR_DIR):
        try:
            for entry in sorted(os.listdir(POR_VALIDAR_DIR)):
                full = os.path.join(POR_VALIDAR_DIR, entry)
                if os.path.isdir(full) and not entry.startswith(".") and entry not in known_folders:
                    items.append(
                        {
                            "carpeta": entry,
                            "nombre_inyector": entry,
                            "estatus": "pendiente",
                            "resumen_inicial": "",
                            "fecha_ingreso": "",
                        }
                    )
        except Exception:
            pass

    pendientes = [it for it in items if it.get("estatus", "pendiente") != "resuelto"]
    resueltos = [it for it in items if it.get("estatus") == "resuelto"]
    norm_pend = [n for n in normativos if n.get("estatus", "pendiente") != "resuelto"]
    prod_pend = [t for t in tareas_prod if t.get("estatus", "pendiente") != "resuelto"]
    return pendientes, resueltos, norm_pend, prod_pend


def sync_pending_markdown() -> None:
    """
    Sincroniza automáticamente un archivo Markdown legible en la carpeta técnica oficial
    con TODAS las tareas pendientes: carpetas en 00_Por_Validar + escalamientos de Telegram.
    """
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, user_name, user_company, query_text, reason, status, admin_reply_raw, created_at, updated_at
            FROM escalations
            WHERE status IN ('research_todo', 'open', 'draft_ready')
            ORDER BY
              CASE status WHEN 'research_todo' THEN 0 WHEN 'draft_ready' THEN 1 ELSE 2 END,
              id DESC
            """
        ).fetchall()
    finally:
        conn.close()

    folder_pend, folder_res, norm_pend, prod_pend = _load_folder_pendientes()
    todos = [r for r in rows if r["status"] == "research_todo"]
    drafts = [r for r in rows if r["status"] == "draft_ready"]
    opens = [r for r in rows if r["status"] == "open"]

    lines = [
        "# Pendientes de Investigación y Validación Técnica — Fueltools",
        f"_Actualizado automáticamente: {utc_now()}_",
        "",
        "## 📁 Carpetas de Inyectores y Componentes por Validar (`00_Por_Validar/`)",
        "",
    ]
    if folder_pend:
        for it in folder_pend:
            nota = f" — {it['resumen_inicial']}" if it.get("resumen_inicial") else ""
            arch = f" ({it['archivos_count']} archivos)" if it.get("archivos_count") else ""
            fecha = f" · Ingreso: {it['fecha_ingreso'][:10]}" if it.get("fecha_ingreso") else ""
            lines.append(
                f"- [ ] **{it.get('nombre_inyector') or it.get('carpeta')}** (`00_Por_Validar/{it.get('carpeta')}/`){arch}{fecha}{nota}"
            )
    else:
        lines.append("- _Sin carpetas pendientes en `00_Por_Validar/`._")

    if prod_pend:
        lines.extend(["", "## 🔧 Tareas Pendientes sobre Productos (`PT-`)", ""])
        for t in prod_pend:
            prod = f"[`{t['producto']}`] " if t.get("producto") else ""
            det = f" — {t['detalle']}" if t.get("detalle") else ""
            lines.append(f"- [ ] **{t.get('id', '')} · {prod}{t.get('titulo', '')}**{det}")

    if norm_pend:
        lines.extend(["", "## 📐 Pendientes Normativos y de Codificación (`FT-NOR-TEC-001`)", ""])
        for n in norm_pend:
            det = f" — {n['detalle']}" if n.get("detalle") else ""
            lines.append(f"- [ ] **{n.get('id', '')} · {n.get('titulo', '')}**{det}")

    lines.extend([
        "",
        "## 📌 Tareas Pendientes por Investigar (Telegram — Sin información al momento)",
        "",
    ])
    if todos:
        for r in todos:
            note = f" — Nota JG: _{r['admin_reply_raw']}_" if r["admin_reply_raw"] else ""
            lines.append(
                f"- [ ] **#ESC-{r['id']}** · **{r['query_text']}** "
                f"(solicitado por {r['user_name']} / {r['user_company']} el {(r['created_at'] or '')[:10]}){note}"
            )
    else:
        lines.append("- _Sin tareas pendientes por investigar desde Telegram._")

    lines.extend(["", "## 📝 Borradores Listos por Aprobar (Telegram)", ""])
    if drafts:
        for r in drafts:
            lines.append(
                f"- [ ] **#ESC-{r['id']}** · **{r['query_text']}** (borrador listo en Telegram / Panel Admin)"
            )
    else:
        lines.append("- _Sin borradores pendientes._")

    lines.extend(["", "## ⏳ Consultas Nuevas Sin Responder (Telegram)", ""])
    if opens:
        for r in opens:
            lines.append(
                f"- [ ] **#ESC-{r['id']}** · **{r['query_text']}** "
                f"({r['user_name']} / {r['user_company']}, {(r['created_at'] or '')[:10]})"
            )
    else:
        lines.append("- _Sin consultas nuevas abiertas._")

    if folder_res:
        lines.extend(["", "## ✅ Carpetas Validadas y Resueltas", ""])
        for it in folder_res[-25:]:
            cod = f" → **`{it['codigo_asignado']}`**" if it.get("codigo_asignado") else ""
            fres = f" ({it['fecha_resolucion'][:10]})" if it.get("fecha_resolucion") else ""
            lines.append(f"- [x] ~~{it.get('nombre_inyector') or it.get('carpeta')}~~{cod}{fres}")

    lines.append("")
    try:
        parent = os.path.dirname(PENDING_MD_PATH)
        if os.path.isdir(parent):
            with open(PENDING_MD_PATH, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
    except Exception as exc:
        sys.stderr.write(f"[Telegram] No se pudo escribir {PENDING_MD_PATH}: {exc}\n")


def get_telegram_config() -> dict:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip() or get_setting("telegram_bot_token", "").strip()
    chat_id = os.environ.get("TELEGRAM_ADMIN_CHAT_ID", "").strip() or get_setting("telegram_admin_chat_id", "").strip()
    return {
        "token": token,
        "chat_id": chat_id,
        "token_configured": bool(token),
        "chat_linked": bool(chat_id),
        "ready": bool(token and chat_id),
    }


def save_telegram_config(token: str, chat_id: str = "") -> dict:
    clean_token = (token or "").strip()
    clean_chat = (chat_id or "").strip()
    if clean_token:
        set_setting("telegram_bot_token", clean_token)
    elif token == "":
        # Keep existing token if user only updated chat_id unless explicitly clearing both
        if not clean_chat and not get_setting("telegram_bot_token", ""):
            set_setting("telegram_bot_token", "")
    if clean_chat:
        set_setting("telegram_admin_chat_id", clean_chat)
    return get_telegram_config()


def clear_telegram_config() -> None:
    set_setting("telegram_bot_token", "")
    set_setting("telegram_admin_chat_id", "")


def _tg_api(token: str, method: str, payload: Optional[dict] = None, timeout: int = 25) -> dict:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _tg_download_file(token: str, file_id: str) -> Tuple[bytes, str]:
    info = _tg_api(token, "getFile", {"file_id": file_id}, timeout=15)
    if not info.get("ok"):
        raise RuntimeError(f"Telegram getFile falló: {info}")
    file_path = info["result"]["file_path"]
    dl_url = f"https://api.telegram.org/file/bot{token}/{file_path}"
    with urllib.request.urlopen(dl_url, timeout=30) as resp:
        return resp.read(), file_path


def send_telegram_message(
    text: str,
    chat_id: Optional[str] = None,
    reply_markup: Optional[dict] = None,
    reply_to_message_id: Optional[int] = None,
) -> Tuple[bool, Optional[int], str]:
    cfg = get_telegram_config()
    target_chat = (chat_id or cfg["chat_id"]).strip()
    if not cfg["token"] or not target_chat:
        return False, None, "Telegram no configurado o Chat ID pendiente de vincular."

    payload = {
        "chat_id": target_chat,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    if reply_to_message_id:
        payload["reply_to_message_id"] = reply_to_message_id

    try:
        res = _tg_api(cfg["token"], "sendMessage", payload, timeout=15)
        if res.get("ok"):
            return True, res["result"]["message_id"], "Enviado"
        return False, None, str(res)
    except urllib.error.HTTPError as err:
        detail = ""
        try:
            detail = err.read().decode("utf-8")[:200]
        except Exception:
            pass
        return False, None, f"Error HTTP {err.code} en Telegram: {detail}"
    except Exception as exc:
        return False, None, f"Error conectando con Telegram: {exc}"


def send_telegram_test() -> Tuple[bool, str]:
    cfg = get_telegram_config()
    if not cfg["token"]:
        return False, "Primero pega tu Bot Token de @BotFather y guarda."
    if not cfg["chat_id"]:
        return (
            False,
            "Token guardado, pero falta vincular tu Chat ID: abre tu bot en Telegram y envíale /start (se vinculará automáticamente).",
        )
    ok, _, note = send_telegram_message(
        "✅ <b>Conexión exitosa con Fueltools · Portal Técnico</b>\n\n"
        "A partir de ahora te avisaré por aquí cuando el equipo haga una pregunta sin confirmar en el catálogo. "
        "Podrás responder con <b>texto</b>, <b>nota de voz</b> o <b>foto</b>."
    )
    if ok:
        return True, f"Mensaje de prueba enviado correctamente al Chat ID {cfg['chat_id']}."
    return False, note


def _html_escape(text: str) -> str:
    return (
        str(text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def should_auto_escalate(search_data: dict) -> Tuple[bool, str]:
    results = search_data.get("results") or []
    if len(results) == 0:
        return True, "sin_resultados"
    top = results[0]
    if top.get("confirmado") != "SI":
        return True, "por_validar"
    if top.get("score", 0) < 40:
        return True, "baja_confianza"
    return False, ""


def create_escalation(user: dict, query_text: str, reason: str = "sin_resultados") -> dict:
    """
    Crea (o reutiliza si ya hay uno abierto para la misma consulta) un ticket de escalamiento
    y notifica inmediatamente a José Gregorio por Telegram si está configurado.
    """
    q_clean = (query_text or "").strip()
    q_norm = normalize_text(q_clean)
    now = utc_now()

    conn = get_connection()
    try:
        # Evitar duplicados abiertos o en investigación para la misma consulta exacta
        existing = conn.execute(
            """
            SELECT * FROM escalations
            WHERE status IN ('open', 'research_todo', 'draft_ready')
            ORDER BY id DESC LIMIT 40
            """
        ).fetchall()
        for row in existing:
            if normalize_text(row["query_text"]) == q_norm:
                return {
                    "id": row["id"],
                    "status": row["status"],
                    "reused": True,
                    "telegram_sent": bool(row["telegram_message_id"]),
                }

        cur = conn.execute(
            """
            INSERT INTO escalations (
                user_id, user_name, user_email, user_company,
                query_text, reason, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'open', ?, ?)
            """,
            (
                user.get("id"),
                user.get("full_name", ""),
                user.get("email", ""),
                user.get("company", ""),
                q_clean,
                reason,
                now,
                now,
            ),
        )
        esc_id = cur.lastrowid
        conn.commit()
    finally:
        conn.close()

    reason_label = {
        "sin_resultados": "Sin coincidencias en el catálogo actual",
        "por_validar": "Solo hay registros marcados 'Por validar'",
        "baja_confianza": "Coincidencia de baja confianza (requiere confirmación)",
        "solicitud_manual": "Confirmación solicitada manualmente por el usuario",
    }.get(reason, reason)

    msg = (
        f"🔧 <b>CONSULTA TÉCNICA POR CONFIRMAR (#ESC-{esc_id})</b>\n"
        f"👤 <b>Usuario:</b> {_html_escape(user.get('full_name', ''))} ({_html_escape(user.get('company', ''))})\n"
        f"❓ <b>Pregunta:</b> «{_html_escape(q_clean)}»\n"
        f"📋 <b>Motivo:</b> {_html_escape(reason_label)}\n\n"
        "Responde a este mensaje con <b>texto</b>, <b>nota de voz</b> 🎙️ o <b>foto</b> 📸.\n"
        "Si ahorita no tienes el dato, responde «no tengo la info» o toca el botón abajo para anotarlo como tarea pendiente."
    )

    alert_keyboard = {
        "inline_keyboard": [
            [{"text": "📌 No tengo la info (Anotar pendiente)", "callback_data": f"todo:{esc_id}"}]
        ]
    }

    tg_ok, tg_msg_id, tg_note = send_telegram_message(msg, reply_markup=alert_keyboard)
    if tg_ok and tg_msg_id:
        conn = get_connection()
        try:
            conn.execute(
                "UPDATE escalations SET telegram_message_id = ?, updated_at = ? WHERE id = ?",
                (tg_msg_id, utc_now(), esc_id),
            )
            conn.commit()
        finally:
            conn.close()

    sync_pending_markdown()

    return {
        "id": esc_id,
        "status": "open",
        "reused": False,
        "telegram_sent": tg_ok,
        "telegram_note": tg_note,
    }


def _format_draft_telegram_message(esc_id: int, original_query: str, draft: dict, note: str) -> str:
    veh = " ".join(x for x in [draft.get("marca"), draft.get("modelo")] if x).strip() or "No especificado"
    if draft.get("rango_anos"):
        veh += f" ({draft['rango_anos']})"
    motor_parts = [x for x in [draft.get("motor"), f"{draft['cilindros']} cil" if draft.get("cilindros") else ""] if x]
    motor_str = " · ".join(motor_parts) if motor_parts else "—"

    despiece = []
    if draft.get("microfiltro_mf"):
        despiece.append(f"MF: {draft['microfiltro_mf']}")
    if draft.get("sellos_s"):
        despiece.append(f"Sellos: {draft['sellos_s']}")
    if draft.get("partes_plasticas_pp"):
        despiece.append(f"PP: {draft['partes_plasticas_pp']}")
    if draft.get("partes_metalicas_mp_clp"):
        despiece.append(f"MP/CLP: {draft['partes_metalicas_mp_clp']}")

    lines = [
        f"📋 <b>BORRADOR TÉCNICO (#ESC-{esc_id}) — FT-NOR-TEC-001</b>",
        f"❓ <i>Consulta:</i> «{_html_escape(original_query)}»",
        "",
        f"🚗 <b>Vehículo:</b> {_html_escape(veh)}",
        f"⚙️ <b>Motor:</b> {_html_escape(motor_str)}",
    ]
    if draft.get("codigo_morfologico"):
        lines.append(f"🔩 <b>Morfología:</b> <code>{_html_escape(draft['codigo_morfologico'])}</code>")
    if draft.get("kit_aplicable"):
        lines.append(f"🧰 <b>Kit(s):</b> <code>{_html_escape(draft['kit_aplicable'])}</code>")
    if draft.get("sku_principal") and draft.get("sku_principal") != draft.get("kit_aplicable"):
        lines.append(f"🏷️ <b>SKU Principal:</b> <code>{_html_escape(draft['sku_principal'])}</code>")
    if draft.get("oem_codes"):
        lines.append(f"🔖 <b>OEM:</b> {_html_escape(draft['oem_codes'])}")
    if despiece:
        lines.append(f"🔧 <b>Despiece:</b> {_html_escape(' | '.join(despiece))}")
    if draft.get("observaciones"):
        lines.append(f"📝 <b>Notas técnicas:</b> {_html_escape(draft['observaciones'])}")
    lines.append("")
    lines.append(f"💬 <b>Respuesta para el equipo:</b>\n{_html_escape(draft.get('respuesta_equipo', ''))}")
    lines.append(f"\n<i>({_html_escape(note)})</i>")
    return "\n".join(lines)


def approve_escalation(esc_id: int) -> Tuple[bool, str]:
    """
    Aprueba un borrador (#ESC-X), lo guarda en el catálogo oficial (`applications` y
    `morphologies` si corresponde) y lo deja disponible de inmediato para todo el equipo.
    """
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM escalations WHERE id = ?", (esc_id,)).fetchone()
        if not row:
            return False, f"No se encontró el caso #ESC-{esc_id}."
        if row["status"] == "approved":
            return True, f"#ESC-{esc_id} ya estaba aprobado."

        draft = {}
        if row["structured_json"]:
            try:
                draft = json.loads(row["structured_json"])
            except Exception:
                draft = {}

        final_answer = (draft.get("respuesta_equipo") or row["admin_reply_raw"] or "").strip()
        if not final_answer:
            return False, f"El caso #ESC-{esc_id} aún no tiene una respuesta cargada para aprobar."

        now = utc_now()
        should_save = draft.get("guardar_en_catalogo", True)

        if should_save and any(
            [
                draft.get("marca"),
                draft.get("modelo"),
                draft.get("codigo_morfologico"),
                draft.get("kit_aplicable"),
                draft.get("sku_principal"),
                draft.get("oem_codes"),
            ]
        ):
            marca = str(draft.get("marca", "")).strip()
            modelo = str(draft.get("modelo", "")).strip() or row["query_text"][:100]
            rango_raw = str(draft.get("rango_anos", "")).strip()
            y1, y2, y_display = parse_year_range(rango_raw)
            motor = str(draft.get("motor", "")).strip()
            cil = str(draft.get("cilindros", "")).strip()
            morf = normalize_code(str(draft.get("codigo_morfologico", "")))
            kit = str(draft.get("kit_aplicable", "")).strip()
            sku = str(draft.get("sku_principal", "")).strip() or kit or morf
            oem = str(draft.get("oem_codes", "")).strip()
            mf = str(draft.get("microfiltro_mf", "")).strip()
            sellos = str(draft.get("sellos_s", "")).strip()
            pp = str(draft.get("partes_plasticas_pp", "")).strip()
            mp_clp = str(draft.get("partes_metalicas_mp_clp", "")).strip()
            obs = str(draft.get("observaciones", "")).strip() or final_answer
            inj_type = detect_injection_type(morf, f"{motor} {obs}")

            blob = build_search_blob(
                marca, modelo, y_display, motor, f"{cil} cil" if cil else "",
                morf, kit, sku, oem, mf, sellos, pp, mp_clp, obs, row["query_text"]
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
                    'Validado_Telegram_JG', 1, 'SI', ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, 'Validado por Dirección Técnica (JG)', 'KITS PARA SERVICIO INYECTORES', ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, '', '', ?,
                    ?, ?
                )
                """,
                (
                    marca, modelo,
                    y1, y2, y_display, motor, cil,
                    inj_type, inj_type,
                    sku, morf, kit, oem,
                    final_answer[:240], mf, sellos, pp,
                    mp_clp, obs,
                    blob, now,
                ),
            )

            if morf:
                despiece_str = " | ".join(
                    p
                    for p in [
                        f"MF: {mf}" if mf else "",
                        f"Sellos: {sellos}" if sellos else "",
                        f"PP: {pp}" if pp else "",
                        f"MP/CLP: {mp_clp}" if mp_clp else "",
                    ]
                    if p
                )
                m_blob = build_search_blob(morf, marca, modelo, motor, kit, oem, despiece_str, obs)
                conn.execute(
                    """
                    INSERT OR IGNORE INTO morphologies (
                        codigo_morfologico, tipo_inyeccion, fabricante_base, familia_inyector,
                        kits_disponibles, alcance_kit, microfiltro_mf, sellos_s,
                        partes_plasticas_pp, partes_metalicas_mp_clp, despiece_texto,
                        cotas_mm, notas_tecnicas, fuente, search_blob, updated_at
                    ) VALUES (?, ?, '', ?, ?, 'Full / Half', ?, ?, ?, ?, ?, '', ?, 'Validado_Telegram_JG', ?, ?)
                    """,
                    (
                        morf, inj_type, f"{marca} {modelo} {motor}".strip(),
                        kit, mf, sellos, pp, mp_clp, despiece_str, obs, m_blob, now,
                    ),
                )

        conn.execute(
            """
            UPDATE escalations
            SET status = 'approved', final_answer = ?, approved_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (final_answer, now, now, esc_id),
        )
        conn.commit()
        sync_pending_markdown()
        return True, f"#ESC-{esc_id} aprobado, guardado en el catálogo y visible para todo el equipo."
    finally:
        conn.close()


def mark_escalation_research_todo(esc_id: int, note: str = "", reply_type: str = "button") -> Tuple[bool, str, Optional[dict]]:
    """Marca un caso como tarea pendiente por investigar/validar para que nunca se pierda."""
    now = utc_now()
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM escalations WHERE id = ?", (esc_id,)).fetchone()
        if not row:
            return False, f"Caso #ESC-{esc_id} no encontrado.", None
        clean_note = (note or "").strip() or "Pendiente por investigar y validar por Dirección Técnica."
        conn.execute(
            """
            UPDATE escalations
            SET status = 'research_todo',
                admin_reply_type = ?,
                admin_reply_raw = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (reply_type, clean_note, now, esc_id),
        )
        conn.commit()
        esc_dict = dict(row)
        esc_dict["admin_reply_raw"] = clean_note
    finally:
        conn.close()
    sync_pending_markdown()
    return True, f"#ESC-{esc_id} anotado en tu lista de pendientes por investigar y validar.", esc_dict


def discard_escalation(esc_id: int) -> Tuple[bool, str]:
    conn = get_connection()
    try:
        cur = conn.execute(
            "UPDATE escalations SET status = 'discarded', updated_at = ? WHERE id = ?",
            (utc_now(), esc_id),
        )
        conn.commit()
        if cur.rowcount == 0:
            return False, f"Caso #ESC-{esc_id} no encontrado."
    finally:
        conn.close()
    sync_pending_markdown()
    return True, f"#ESC-{esc_id} descartado."


def list_escalations(limit: int = 40) -> list:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT * FROM escalations
            ORDER BY
              CASE status WHEN 'research_todo' THEN 0 WHEN 'draft_ready' THEN 1 WHEN 'open' THEN 2 WHEN 'approved' THEN 3 ELSE 4 END,
              id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["structured"] = json.loads(d["structured_json"]) if d["structured_json"] else None
            except Exception:
                d["structured"] = None
            out.append(d)
        return out
    finally:
        conn.close()


def list_user_escalations(user_id: int, limit: int = 12) -> list:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, query_text, reason, status, final_answer, created_at, approved_at
            FROM escalations
            WHERE user_id = ? AND status != 'discarded'
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ==================== TELEGRAM POLLING WORKER ====================

class TelegramBotWorker:
    def __init__(self) -> None:
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._offset = 0

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run_loop, name="TelegramBotWorker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run_loop(self) -> None:
        while not self._stop.is_set():
            cfg = get_telegram_config()
            token = cfg["token"]
            if not token:
                self._stop.wait(4.0)
                continue
            try:
                res = _tg_api(
                    token,
                    "getUpdates",
                    {
                        "offset": self._offset,
                        "timeout": 20,
                        "allowed_updates": ["message", "callback_query"],
                    },
                    timeout=28,
                )
                if res.get("ok"):
                    for upd in res.get("result") or []:
                        self._offset = max(self._offset, int(upd["update_id"]) + 1)
                        try:
                            self._handle_update(token, upd)
                        except Exception as exc:
                            sys.stderr.write(f"[Telegram] Error procesando update: {exc}\n")
                else:
                    self._stop.wait(5.0)
            except Exception as exc:
                sys.stderr.write(f"[Telegram] Polling espera tras error: {exc}\n")
                self._stop.wait(5.0)

    def _handle_update(self, token: str, upd: dict) -> None:
        cfg = get_telegram_config()
        admin_chat = cfg["chat_id"]

        # 1. Inline button clicks (Opción A: Aprobar / Corregir / Descartar)
        if "callback_query" in upd:
            cb = upd["callback_query"]
            cb_id = cb["id"]
            cb_chat = str(cb.get("message", {}).get("chat", {}).get("id", ""))
            cb_msg_id = cb.get("message", {}).get("message_id")
            data_str = cb.get("data", "")

            if not admin_chat or cb_chat != admin_chat:
                _tg_api(token, "answerCallbackQuery", {"callback_query_id": cb_id, "text": "No autorizado."})
                return

            parts = data_str.split(":", 1)
            action = parts[0] if parts else ""
            esc_id = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0

            if action == "approve" and esc_id:
                ok, msg = approve_escalation(esc_id)
                _tg_api(token, "answerCallbackQuery", {"callback_query_id": cb_id, "text": "✅ Guardado en catálogo" if ok else "Error"})
                send_telegram_message(f"✅ <b>{_html_escape(msg)}</b>", chat_id=admin_chat, reply_to_message_id=cb_msg_id)
            elif action == "todo" and esc_id:
                ok, msg, esc_obj = mark_escalation_research_todo(esc_id, "Marcado como pendiente por investigar desde Telegram.", reply_type="button")
                _tg_api(token, "answerCallbackQuery", {"callback_query_id": cb_id, "text": "📌 Anotado como pendiente"})
                q_txt = esc_obj["query_text"] if esc_obj else f"#ESC-{esc_id}"
                send_telegram_message(
                    f"📌 <b>Anotado en tus pendientes por investigar (#ESC-{esc_id}):</b>\n"
                    f"❓ «{_html_escape(q_txt)}»\n\n"
                    "No se te perderá. Cuando tengas el dato, responde citando <code>#ESC-"
                    f"{esc_id}</code> (texto, voz o foto) o pregúntame /pendientes (o en Antigravity «qué tengo pendiente»).",
                    chat_id=admin_chat,
                    reply_to_message_id=cb_msg_id,
                )
            elif action == "edit" and esc_id:
                conn = get_connection()
                try:
                    conn.execute("UPDATE escalations SET status = 'open', updated_at = ? WHERE id = ?", (utc_now(), esc_id))
                    conn.commit()
                finally:
                    conn.close()
                _tg_api(token, "answerCallbackQuery", {"callback_query_id": cb_id, "text": "Envía tu corrección"})
                send_telegram_message(
                    f"✏️ Perfecto. Envíame tu corrección para <b>#ESC-{esc_id}</b> (en texto, nota de voz o foto) y regenero el borrador.",
                    chat_id=admin_chat,
                    reply_to_message_id=cb_msg_id,
                )
            elif action == "discard" and esc_id:
                ok, msg = discard_escalation(esc_id)
                _tg_api(token, "answerCallbackQuery", {"callback_query_id": cb_id, "text": "Descartado"})
                send_telegram_message(f"🗑️ {_html_escape(msg)}", chat_id=admin_chat, reply_to_message_id=cb_msg_id)
            return

        # 2. Messages (text, voice, audio, photo)
        msg = upd.get("message")
        if not msg:
            return
        chat_id = str(msg.get("chat", {}).get("id", ""))
        text = (msg.get("text") or msg.get("caption") or "").strip()

        # Auto-vinculación segura con /start cuando aún no hay Chat ID guardado
        if text.startswith("/start"):
            if not admin_chat:
                set_setting("telegram_admin_chat_id", chat_id)
                send_telegram_message(
                    "✅ <b>¡Telegram vinculado como Dirección Técnica (José Gregorio)!</b>\n\n"
                    f"Tu Chat ID quedó bloqueado en <code>{chat_id}</code> (nadie más podrá dar órdenes al bot).\n\n"
                    "Comandos útiles:\n"
                    "• /pendientes — ver consultas sin responder\n"
                    "• /estado — ver estado del portal y Gemini AI",
                    chat_id=chat_id,
                )
                return
            if chat_id == admin_chat:
                send_telegram_message(
                    "✅ Bot activo y vinculado a tu cuenta de Dirección Técnica.\n"
                    "Usa /pendientes para ver casos abiertos o /estado para revisar el sistema.",
                    chat_id=chat_id,
                )
                return
            return

        # Seguridad estricta: ignorar cualquier otro chat
        if not admin_chat or chat_id != admin_chat:
            return

        if text.startswith("/estado"):
            conn = get_connection()
            try:
                apps = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
                todo_cnt = conn.execute("SELECT COUNT(*) FROM escalations WHERE status = 'research_todo'").fetchone()[0]
                open_cnt = conn.execute("SELECT COUNT(*) FROM escalations WHERE status IN ('open', 'draft_ready')").fetchone()[0]
            finally:
                conn.close()
            send_telegram_message(
                "📊 <b>Estado Portal Fueltools</b>\n"
                f"• Aplicaciones en catálogo: <b>{apps}</b>\n"
                f"• 📌 Tareas pendientes por investigar: <b>{todo_cnt}</b>\n"
                f"• ⏳ Consultas nuevas / borradores: <b>{open_cnt}</b>\n"
                f"• Gemini AI (voz y fotos): <b>{'ACTIVO' if is_gemini_configured() else 'Pendiente configurar API Key'}</b>",
                chat_id=chat_id,
            )
            return

        if text.startswith("/pendientes") or text.startswith("/por_investigar"):
            conn = get_connection()
            try:
                rows = conn.execute(
                    """
                    SELECT id, user_name, user_company, query_text, status, admin_reply_raw, created_at
                    FROM escalations
                    WHERE status IN ('research_todo', 'open', 'draft_ready')
                    ORDER BY CASE status WHEN 'research_todo' THEN 0 WHEN 'draft_ready' THEN 1 ELSE 2 END, id DESC
                    LIMIT 20
                    """
                ).fetchall()
            finally:
                conn.close()
            folder_pend, _, norm_pend, prod_pend = _load_folder_pendientes()
            if not rows and not folder_pend and not norm_pend and not prod_pend:
                send_telegram_message("✅ No tienes tareas ni consultas técnicas pendientes en este momento.", chat_id=chat_id)
                return
            todos = [r for r in rows if r["status"] == "research_todo"]
            drafts = [r for r in rows if r["status"] == "draft_ready"]
            opens = [r for r in rows if r["status"] == "open"]

            lines = []
            if folder_pend:
                lines.append("📁 <b>CARPETAS EN 00_Por_Validar (Inyectores/Componentes):</b>")
                for it in folder_pend[:15]:
                    nota = f" — <i>{_html_escape(it['resumen_inicial'][:70])}</i>" if it.get("resumen_inicial") else ""
                    lines.append(f"• <b>{_html_escape(it.get('nombre_inyector') or it.get('carpeta'))}</b>{nota}")
                lines.append("")
            if prod_pend:
                lines.append("🔧 <b>TAREAS SOBRE PRODUCTOS (PT-):</b>")
                for t in prod_pend[:15]:
                    prod = f"[{_html_escape(t['producto'])}] " if t.get("producto") else ""
                    lines.append(f"• <b>{_html_escape(t.get('id', ''))}</b>: {prod}{_html_escape(t.get('titulo', ''))}")
                lines.append("")
            if norm_pend:
                lines.append("📐 <b>PENDIENTES NORMATIVOS (FT-NOR-TEC-001):</b>")
                for n in norm_pend[:10]:
                    lines.append(f"• <b>{_html_escape(n.get('id', ''))}</b>: {_html_escape(n.get('titulo', ''))}")
                lines.append("")
            if todos:
                lines.append("📌 <b>POR INVESTIGAR Y VALIDAR (tus tareas pendientes):</b>")
                for r in todos:
                    note = f" — <i>{_html_escape(r['admin_reply_raw'][:80])}</i>" if r["admin_reply_raw"] else ""
                    lines.append(f"• <b>#ESC-{r['id']}</b>: «{_html_escape(r['query_text'])}» ({_html_escape(r['user_name'])}){note}")
                lines.append("")
            if drafts:
                lines.append("📝 <b>BORRADORES LISTOS POR APROBAR:</b>")
                for r in drafts:
                    lines.append(f"• <b>#ESC-{r['id']}</b>: «{_html_escape(r['query_text'])}»")
                lines.append("")
            if opens:
                lines.append("⏳ <b>NUEVAS SIN RESPONDER:</b>")
                for r in opens:
                    lines.append(f"• <b>#ESC-{r['id']}</b>: «{_html_escape(r['query_text'])}» ({_html_escape(r['user_name'])})")
                lines.append("")
            lines.append("<i>Cuando tengas la info de cualquiera, responde con #ESC-ID (texto, voz o foto) para cargarlo al catálogo.</i>")
            send_telegram_message("\n".join(lines), chat_id=chat_id)
            return

        # Identificar qué caso #ESC-X está respondiendo José Gregorio
        esc = self._resolve_target_escalation(msg, text)
        if not esc:
            send_telegram_message(
                "ℹ️ No encontré ninguna consulta técnica pendiente en este momento. "
                "Cuando tu equipo pregunte algo sin confirmar en el portal, te avisaré por aquí automáticamente.",
                chat_id=chat_id,
            )
            return

        # Extraer media si envió nota de voz, audio o foto
        reply_type = "text"
        media_bytes = None
        media_mime = ""
        saved_media_path = ""

        try:
            if "voice" in msg:
                reply_type = "voice"
                fid = msg["voice"]["file_id"]
                media_mime = msg["voice"].get("mime_type") or "audio/ogg"
                media_bytes, fpath = _tg_download_file(token, fid)
                ext = os.path.splitext(fpath)[1] or ".ogg"
                saved_media_path = os.path.join(ESCALATION_MEDIA_DIR, f"esc_{esc['id']}_{int(time.time())}{ext}")
                with open(saved_media_path, "wb") as f:
                    f.write(media_bytes)
            elif "audio" in msg:
                reply_type = "voice"
                fid = msg["audio"]["file_id"]
                media_mime = msg["audio"].get("mime_type") or "audio/mpeg"
                media_bytes, fpath = _tg_download_file(token, fid)
                ext = os.path.splitext(fpath)[1] or ".mp3"
                saved_media_path = os.path.join(ESCALATION_MEDIA_DIR, f"esc_{esc['id']}_{int(time.time())}{ext}")
                with open(saved_media_path, "wb") as f:
                    f.write(media_bytes)
            elif "photo" in msg and msg["photo"]:
                reply_type = "photo"
                fid = msg["photo"][-1]["file_id"]  # máxima resolución
                media_mime = "image/jpeg"
                media_bytes, fpath = _tg_download_file(token, fid)
                ext = os.path.splitext(fpath)[1] or ".jpg"
                saved_media_path = os.path.join(ESCALATION_MEDIA_DIR, f"esc_{esc['id']}_{int(time.time())}{ext}")
                with open(saved_media_path, "wb") as f:
                    f.write(media_bytes)
            elif "document" in msg and (msg["document"].get("mime_type") or "").startswith(("image/", "audio/")):
                doc = msg["document"]
                media_mime = doc["mime_type"]
                reply_type = "photo" if media_mime.startswith("image/") else "voice"
                media_bytes, fpath = _tg_download_file(token, doc["file_id"])
                ext = os.path.splitext(fpath)[1] or ".bin"
                saved_media_path = os.path.join(ESCALATION_MEDIA_DIR, f"esc_{esc['id']}_{int(time.time())}{ext}")
                with open(saved_media_path, "wb") as f:
                    f.write(media_bytes)
        except Exception as exc:
            send_telegram_message(
                f"⚠️ No pude descargar el archivo adjunto para #ESC-{esc['id']}: {_html_escape(str(exc))}",
                chat_id=chat_id,
            )
            return

        if not text and not media_bytes:
            return

        send_telegram_message(
            f"⏳ Procesando tu respuesta ({'nota de voz' if reply_type == 'voice' else ('imagen' if reply_type == 'photo' else 'texto')}) para <b>#ESC-{esc['id']}</b>...",
            chat_id=chat_id,
        )

        ok, draft, note = parse_admin_escalation_reply(
            esc["query_text"],
            text_reply=text,
            media_bytes=media_bytes,
            media_mime=media_mime,
        )

        if not ok:
            send_telegram_message(f"⚠️ {_html_escape(note)}", chat_id=chat_id)
            return

        # Si José Gregorio dijo (por texto o nota de voz) que NO tiene la información aún -> anotar tarea pendiente!
        if draft.get("no_tengo_informacion"):
            transcript = (draft.get("transcripcion_o_resumen") or text or "Pendiente por investigar").strip()
            mark_escalation_research_todo(esc["id"], transcript, reply_type=reply_type)
            send_telegram_message(
                f"📌 <b>Anotado como tarea pendiente por investigar (#ESC-{esc['id']}):</b>\n"
                f"🚗 <b>Consulta:</b> «{_html_escape(esc['query_text'])}»\n"
                f"📝 <b>Tu nota:</b> {_html_escape(transcript)}\n\n"
                "Quedó guardado en tu lista de pendientes (y en <code>PENDIENTES_VALIDACION_TECNICA.md</code>) para que no se te pierda.\n"
                "Cuando la tengas, responde con <code>#ESC-"
                f"{esc['id']}</code> o pregúntame en Antigravity «qué tengo pendiente».",
                chat_id=chat_id,
            )
            return

        # Guardar borrador en BD (Opción A: pendiente de clic en Aprobar y guardar)
        conn = get_connection()
        try:
            conn.execute(
                """
                UPDATE escalations
                SET status = 'draft_ready',
                    admin_reply_type = ?,
                    admin_reply_raw = ?,
                    admin_media_path = ?,
                    structured_json = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    reply_type,
                    draft.get("transcripcion_o_resumen") or text,
                    saved_media_path,
                    json.dumps(draft, ensure_ascii=False),
                    utc_now(),
                    esc["id"],
                ),
            )
            conn.commit()
        finally:
            conn.close()
        sync_pending_markdown()

        summary_msg = _format_draft_telegram_message(esc["id"], esc["query_text"], draft, note)
        keyboard = {
            "inline_keyboard": [
                [
                    {"text": "✅ Aprobar y guardar", "callback_data": f"approve:{esc['id']}"},
                    {"text": "✏️ Corregir", "callback_data": f"edit:{esc['id']}"},
                ],
                [
                    {"text": "📌 Anotar pendiente", "callback_data": f"todo:{esc['id']}"},
                    {"text": "❌ Descartar", "callback_data": f"discard:{esc['id']}"},
                ],
            ]
        }
        send_telegram_message(summary_msg, chat_id=chat_id, reply_markup=keyboard)

    def _resolve_target_escalation(self, msg: dict, text: str) -> Optional[dict]:
        active_statuses = "('open', 'research_todo', 'draft_ready')"
        conn = get_connection()
        try:
            # 1. Reply directo al mensaje de alerta de Telegram
            reply_to = msg.get("reply_to_message")
            if reply_to and reply_to.get("message_id"):
                row = conn.execute(
                    f"SELECT * FROM escalations WHERE telegram_message_id = ? AND status IN {active_statuses} LIMIT 1",
                    (reply_to["message_id"],),
                ).fetchone()
                if row:
                    return dict(row)
                rtext = reply_to.get("text") or ""
                m = re.search(r"#ESC-(\d+)", rtext, flags=re.IGNORECASE)
                if m:
                    row2 = conn.execute(
                        f"SELECT * FROM escalations WHERE id = ? AND status IN {active_statuses}",
                        (int(m.group(1)),),
                    ).fetchone()
                    if row2:
                        return dict(row2)

            # 2. Mención explícita #ESC-N en el texto
            m = re.search(r"#(?:ESC-?)?(\d+)", text or "", flags=re.IGNORECASE)
            if m:
                row = conn.execute(
                    f"SELECT * FROM escalations WHERE id = ? AND status IN {active_statuses}",
                    (int(m.group(1)),),
                ).fetchone()
                if row:
                    return dict(row)

            # 3. Último caso abierto (priorizando 'open', luego 'draft_ready', luego 'research_todo')
            row = conn.execute(
                f"""
                SELECT * FROM escalations
                WHERE status IN {active_statuses}
                ORDER BY CASE status WHEN 'open' THEN 0 WHEN 'draft_ready' THEN 1 ELSE 2 END, id DESC
                LIMIT 1
                """
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()


bot_worker = TelegramBotWorker()
