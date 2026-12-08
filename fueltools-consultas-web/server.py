#!/usr/bin/env python3
"""
Servidor Web Privado — Fueltools Consultas Técnicas (FT-NOR-TEC-001)
Cero dependencias externas (Python 3 stdlib + SQLite3).
"""

import http.cookies
import json
import mimetypes
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Optional
from urllib.parse import parse_qs, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)


def load_dotenv(filename: str = ".env.local") -> None:
    path = os.path.join(BASE_DIR, filename)
    if not os.path.isfile(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v


load_dotenv(".env.local")
load_dotenv(".env")

from ai_assistant import generate_technical_answer, get_gemini_api_key, is_gemini_configured
from auth import (
    SESSION_COOKIE_NAME,
    SESSION_TTL_DAYS,
    change_admin_password,
    consume_reset_token,
    create_password_reset_token,
    ensure_default_admin,
    get_smtp_config,
    get_user_from_token,
    list_active_reset_tokens,
    list_all_users,
    login_user,
    logout_token,
    register_user,
    save_smtp_config,
    send_test_email,
    update_user_status,
    validate_reset_token,
)
from db import IMAGES_DIR, get_connection, init_db, normalize_code, set_setting, utc_now
from search_engine import (
    analyze_vehicle_completeness,
    get_catalog_mode,
    get_catalog_stats,
    search_catalog,
    set_catalog_mode,
)
from sync_psk import sync_psk_inventory
from sync_sheets import sync_all_sheets
from telegram_bot import (
    approve_escalation,
    bot_worker,
    create_escalation,
    discard_escalation,
    get_telegram_config,
    list_escalations,
    list_user_escalations,
    save_telegram_config,
    send_telegram_test,
    should_auto_escalate,
)

STATIC_DIR = os.path.join(BASE_DIR, "static")


class FueltoolsHandler(BaseHTTPRequestHandler):
    server_version = "FueltoolsTechPortal/1.0"

    def log_message(self, format: str, *args) -> None:
        # Clean concise console log
        sys.stderr.write(f"[{utc_now()}] {self.address_string()} {format % args}\n")

    def _get_base_url(self) -> str:
        env_base = os.environ.get("PUBLIC_BASE_URL", "").strip()
        if env_base:
            return env_base.rstrip("/")
        host_hdr = self.headers.get("Host", "").strip()
        if host_hdr:
            proto = self.headers.get("X-Forwarded-Proto", "http").strip()
            return f"{proto}://{host_hdr}"
        return "http://127.0.0.1:8080"

    def _get_session_token(self) -> Optional[str]:
        cookie_header = self.headers.get("Cookie", "")
        if not cookie_header:
            return None
        jar = http.cookies.SimpleCookie()
        try:
            jar.load(cookie_header)
        except Exception:
            return None
        morsel = jar.get(SESSION_COOKIE_NAME)
        return morsel.value if morsel else None

    def _get_current_user(self) -> Optional[dict]:
        return get_user_from_token(self._get_session_token())

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        if length > 2_000_000:
            raise ValueError("Payload demasiado grande")
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def _send_json(self, status: int, data: dict, extra_headers: Optional[dict] = None) -> None:
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(payload)

    def _send_file(self, filepath: str) -> None:
        if not os.path.isfile(filepath):
            self._send_json(404, {"error": "Archivo no encontrado"})
            return
        ctype, _ = mimetypes.guess_type(filepath)
        if not ctype:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        with open(filepath, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)

    def _require_approved_user(self) -> Optional[dict]:
        user = self._get_current_user()
        if not user:
            self._send_json(
                401,
                {"error": "Sesión no válida, expirada o cuenta desactivada. Inicia sesión nuevamente."},
            )
            return None
        return user

    def _require_admin(self) -> Optional[dict]:
        user = self._require_approved_user()
        if not user:
            return None
        if user["role"] != "admin":
            self._send_json(403, {"error": "Acceso restringido solo para el administrador."})
            return None
        return user

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/" or path == "/index.html":
            self._send_file(os.path.join(STATIC_DIR, "index.html"))
            return

        if path.startswith("/static/"):
            rel = os.path.normpath(path[len("/static/"):]).lstrip("/")
            if ".." in rel:
                self._send_json(403, {"error": "Ruta no permitida"})
                return
            self._send_file(os.path.join(STATIC_DIR, rel))
            return

        if path.startswith("/images/"):
            if not self._require_approved_user():
                return
            rel = os.path.normpath(path[len("/images/"):]).lstrip("/")
            if ".." in rel:
                self._send_json(403, {"error": "Ruta no permitida"})
                return
            self._send_file(os.path.join(IMAGES_DIR, rel))
            return

        if path == "/api/auth/me":
            user = self._get_current_user()
            self._send_json(200, {"authenticated": bool(user), "user": user})
            return

        if path == "/api/auth/reset-password/validate":
            qs = parse_qs(parsed.query)
            token = (qs.get("token") or [""])[0]
            ok, msg, info = validate_reset_token(token)
            self._send_json(200 if ok else 400, {"ok": ok, "message": msg, "user": info})
            return

        if path == "/api/catalog/stats":
            if not self._require_approved_user():
                return
            stats = get_catalog_stats()
            stats["gemini_configured"] = is_gemini_configured()
            self._send_json(200, stats)
            return

        if path == "/api/admin/users":
            if not self._require_admin():
                return
            self._send_json(200, {"users": list_all_users()})
            return

        if path == "/api/admin/logs":
            if not self._require_admin():
                return
            conn = get_connection()
            try:
                queries = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT * FROM query_logs ORDER BY id DESC LIMIT 40"
                    ).fetchall()
                ]
                syncs = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT * FROM sync_logs ORDER BY id DESC LIMIT 20"
                    ).fetchall()
                ]
            finally:
                conn.close()
            self._send_json(200, {"queries": queries, "syncs": syncs})
            return

        if path == "/api/admin/assets":
            if not self._require_admin():
                return
            conn = get_connection()
            try:
                assets = [
                    dict(r)
                    for r in conn.execute(
                        "SELECT * FROM product_assets ORDER BY updated_at DESC, codigo ASC LIMIT 200"
                    ).fetchall()
                ]
            finally:
                conn.close()
            self._send_json(200, {"assets": assets, "images_dir": IMAGES_DIR})
            return

        if path == "/api/escalations/mine":
            user = self._require_approved_user()
            if not user:
                return
            self._send_json(200, {"escalations": list_user_escalations(user["id"])})
            return

        if path == "/api/admin/escalations":
            if not self._require_admin():
                return
            self._send_json(200, {"escalations": list_escalations()})
            return

        if path == "/api/admin/reset-tokens":
            if not self._require_admin():
                return
            self._send_json(200, {"tokens": list_active_reset_tokens(self._get_base_url())})
            return

        if path == "/api/admin/settings":
            if not self._require_admin():
                return
            key = get_gemini_api_key()
            masked = (key[:6] + "..." + key[-4:]) if len(key) > 12 else ("Configurada" if key else "")
            smtp = get_smtp_config()
            tg = get_telegram_config()
            self._send_json(
                200,
                {
                    "gemini_configured": bool(key),
                    "gemini_key_preview": masked,
                    "gemini_from_env": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
                    "smtp_configured": smtp["configured"],
                    "smtp_host": smtp["host"],
                    "smtp_port": smtp["port"],
                    "smtp_user": smtp["user"],
                    "smtp_from": smtp["sender"],
                    "telegram_token_configured": tg["token_configured"],
                    "telegram_chat_linked": tg["chat_linked"],
                    "telegram_chat_id": tg["chat_id"],
                    "telegram_ready": tg["ready"],
                    "catalog_mode": get_catalog_mode(),
                },
            )
            return

        self._send_json(404, {"error": "Endpoint no encontrado"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except Exception as exc:
            self._send_json(400, {"error": f"JSON inválido: {exc}"})
            return

        # --- AUTH ---
        if path == "/api/auth/register":
            ok, msg, user = register_user(
                body.get("full_name", ""),
                body.get("email", ""),
                body.get("company", "Fueltools"),
                body.get("password", ""),
            )
            self._send_json(201 if ok else 400, {"ok": ok, "message": msg, "user": user})
            return

        if path == "/api/auth/login":
            ok, msg, token, user = login_user(body.get("email", ""), body.get("password", ""))
            if not ok:
                status_code = 403 if (user and user.get("status") in ("pending", "disabled")) else 401
                self._send_json(status_code, {"ok": False, "message": msg, "user": user})
                return

            max_age = SESSION_TTL_DAYS * 86400
            cookie = f"{SESSION_COOKIE_NAME}={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={max_age}"
            self._send_json(
                200,
                {"ok": True, "message": msg, "user": user},
                extra_headers={"Set-Cookie": cookie},
            )
            return

        if path == "/api/auth/logout":
            logout_token(self._get_session_token())
            cookie = f"{SESSION_COOKIE_NAME}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0"
            self._send_json(200, {"ok": True}, extra_headers={"Set-Cookie": cookie})
            return

        if path == "/api/auth/forgot-password":
            email = (body.get("email") or "").strip().lower()
            if "@" not in email:
                self._send_json(400, {"ok": False, "message": "Ingresa un correo electrónico válido."})
                return
            res = create_password_reset_token(email, self._get_base_url(), requested_by="user", by_id=False)
            smtp_active = get_smtp_config()["configured"]
            # Mensaje seguro sin revelar si un correo existe o no, ni filtrar tokens al público
            if smtp_active and res.get("email_sent"):
                msg = "Si tu correo está registrado y activo, te enviamos un enlace de reinicio válido por 30 minutos. Revisa tu bandeja de entrada o spam."
            elif smtp_active:
                msg = "Si tu correo está registrado y activo, tu solicitud fue registrada. Si no recibes el correo en unos minutos, pide el enlace directo al administrador."
            else:
                msg = "Solicitud registrada. El envío automático por correo aún no está activado; el administrador (José Gregorio) ya tiene tu enlace temporal listo en el Panel Admin para enviártelo."
            self._send_json(200, {"ok": True, "message": msg, "smtp_configured": smtp_active})
            return

        if path == "/api/auth/reset-password":
            token = (body.get("token") or "").strip()
            new_pw = body.get("new_password", "")
            ok, msg = consume_reset_token(token, new_pw)
            self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
            return

        # --- TECHNICAL QUERY ---
        if path == "/api/query":
            user = self._require_approved_user()
            if not user:
                return
            query_text = (body.get("query") or "").strip()
            confirmed_vehicle = bool(body.get("confirmed_vehicle", False))
            if len(query_text) < 2:
                self._send_json(400, {"error": "Escribe una consulta técnica (ej. vehículo, año, motor o código de parte)."})
                return

            search_data = search_catalog(query_text, limit=18)

            # Validar completitud de vehículo (Marca + Modelo + Año + Motor) antes de mostrar piezas o escalar
            clarification = analyze_vehicle_completeness(query_text, search_data, force_complete=confirmed_vehicle)
            if clarification.get("needs_clarification"):
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "needs_clarification": True,
                        "clarification": clarification,
                        "catalog_mode": search_data.get("catalog_mode"),
                    },
                )
                return

            answer_md, used_ai, ai_note = generate_technical_answer(query_text, search_data)

            # Escalamiento automático a Telegram cuando no sabe o requiere confirmación
            escalation_info = None
            need_esc, esc_reason = should_auto_escalate(search_data)
            if need_esc:
                escalation_info = create_escalation(user, query_text, reason=esc_reason)

            conn = get_connection()
            try:
                conn.execute(
                    """
                    INSERT INTO query_logs (user_id, user_email, query_text, results_count, used_ai, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user["id"],
                        user["email"],
                        query_text,
                        search_data["total_results"],
                        1 if used_ai else 0,
                        utc_now(),
                    ),
                )
                conn.commit()
            finally:
                conn.close()

            self._send_json(
                200,
                {
                    "ok": True,
                    "answer": answer_md,
                    "used_ai": used_ai,
                    "ai_note": ai_note,
                    "search": search_data,
                    "escalation": escalation_info,
                },
            )
            return

        if path == "/api/escalations":
            user = self._require_approved_user()
            if not user:
                return
            query_text = (body.get("query") or "").strip()
            if len(query_text) < 2:
                self._send_json(400, {"error": "Indica la consulta que deseas escalar a Dirección Técnica."})
                return
            esc = create_escalation(user, query_text, reason="solicitud_manual")
            self._send_json(
                200,
                {
                    "ok": True,
                    "escalation": esc,
                    "message": (
                        f"Consulta #ESC-{esc['id']} enviada a José Gregorio por Telegram para confirmación."
                        if esc.get("telegram_sent")
                        else f"Consulta #ESC-{esc['id']} registrada para confirmación de Dirección Técnica."
                    ),
                },
            )
            return

        # --- ADMIN ACTIONS ---
        m_user = re.match(r"^/api/admin/users/(\d+)/status$", path)
        if m_user:
            admin = self._require_admin()
            if not admin:
                return
            uid = int(m_user.group(1))
            ok, msg = update_user_status(uid, body.get("status", ""), admin["email"])
            self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
            return

        m_reset = re.match(r"^/api/admin/users/(\d+)/reset-link$", path)
        if m_reset:
            admin = self._require_admin()
            if not admin:
                return
            uid = int(m_reset.group(1))
            res = create_password_reset_token(uid, self._get_base_url(), requested_by=admin["email"], by_id=True)
            if not res.get("ok"):
                self._send_json(400, {"ok": False, "error": res.get("error", "No se pudo generar el enlace.")})
                return
            self._send_json(
                200,
                {
                    "ok": True,
                    "email": res["email"],
                    "full_name": res["full_name"],
                    "reset_url": res["reset_url"],
                    "expires_minutes": res["expires_minutes"],
                    "email_sent": res["email_sent"],
                    "message": (
                        f"Enlace enviado por correo a {res['email']} (también disponible abajo para copiar)."
                        if res["email_sent"]
                        else f"Enlace generado para {res['email']} (válido 30 min). Cópialo y envíaselo o configura SMTP para envío automático."
                    ),
                },
            )
            return

        if path == "/api/admin/sync/sheets":
            if not self._require_admin():
                return
            result = sync_all_sheets()
            self._send_json(200 if result.get("ok") else 500, result)
            return

        if path == "/api/admin/sync/psk":
            if not self._require_admin():
                return
            result = sync_psk_inventory()
            self._send_json(200 if result.get("ok") else 502, result)
            return

        if path == "/api/admin/assets":
            if not self._require_admin():
                return
            codigo = normalize_code(body.get("codigo", ""))
            if not codigo:
                self._send_json(400, {"error": "Debes indicar un código Fueltools válido (ej. PP14028, INJ04104, KIT04104-4F)."})
                return
            imagen_url = (body.get("imagen_url") or "").strip()
            ficha_url = (body.get("ficha_tecnica_url") or "").strip()
            web_url = (body.get("web_url") or "").strip()
            notas = (body.get("notas") or "").strip()
            conn = get_connection()
            try:
                conn.execute(
                    """
                    INSERT INTO product_assets (codigo, imagen_url, ficha_tecnica_url, web_url, notas, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(codigo) DO UPDATE SET
                        imagen_url = excluded.imagen_url,
                        ficha_tecnica_url = excluded.ficha_tecnica_url,
                        web_url = excluded.web_url,
                        notas = excluded.notas,
                        updated_at = excluded.updated_at
                    """,
                    (codigo, imagen_url, ficha_url, web_url, notas, utc_now()),
                )
                conn.commit()
            finally:
                conn.close()
            self._send_json(200, {"ok": True, "message": f"Activos guardados para {codigo}."})
            return

        if path == "/api/admin/settings/gemini":
            if not self._require_admin():
                return
            api_key = (body.get("api_key") or "").strip()
            set_setting("gemini_api_key", api_key)
            self._send_json(
                200,
                {
                    "ok": True,
                    "gemini_configured": is_gemini_configured(),
                    "message": "Gemini API Key guardada correctamente." if api_key else "Gemini API Key eliminada (modo respaldo local activo).",
                },
            )
            return

        if path == "/api/admin/settings/smtp":
            if not self._require_admin():
                return
            save_smtp_config(
                body.get("host", ""),
                int(body.get("port", 587) or 587),
                body.get("user", ""),
                body.get("password", ""),
                body.get("sender", ""),
            )
            cfg = get_smtp_config()
            self._send_json(
                200,
                {
                    "ok": True,
                    "smtp_configured": cfg["configured"],
                    "message": (
                        f"Correo SMTP configurado ({cfg['host']}:{cfg['port']} · {cfg['user']})."
                        if cfg["configured"]
                        else "Configuración SMTP guardada (incompleta o desactivada)."
                    ),
                },
            )
            return

        if path == "/api/admin/settings/smtp/test":
            admin = self._require_admin()
            if not admin:
                return
            to_email = (body.get("to_email") or admin["email"]).strip()
            ok, msg = send_test_email(to_email)
            self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
            return

        m_esc_approve = re.match(r"^/api/admin/escalations/(\d+)/approve$", path)
        if m_esc_approve:
            if not self._require_admin():
                return
            ok, msg = approve_escalation(int(m_esc_approve.group(1)))
            self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
            return

        m_esc_discard = re.match(r"^/api/admin/escalations/(\d+)/discard$", path)
        if m_esc_discard:
            if not self._require_admin():
                return
            ok, msg = discard_escalation(int(m_esc_discard.group(1)))
            self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
            return

        if path == "/api/admin/settings/telegram":
            if not self._require_admin():
                return
            cfg = save_telegram_config(body.get("bot_token", ""), body.get("chat_id", ""))
            bot_worker.start()
            msg = (
                f"Telegram activo y vinculado al Chat ID {cfg['chat_id']}."
                if cfg["ready"]
                else (
                    "Bot Token guardado. Ahora abre tu bot en Telegram y envíale /start para vincular tu Chat ID automáticamente."
                    if cfg["token_configured"]
                    else "Configuración de Telegram actualizada."
                )
            )
            self._send_json(200, {"ok": True, "telegram": cfg, "message": msg})
            return

        if path == "/api/admin/settings/telegram/test":
            if not self._require_admin():
                return
            ok, msg = send_telegram_test()
            self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
            return

        if path == "/api/admin/settings/catalog-mode":
            if not self._require_admin():
                return
            mode = set_catalog_mode(body.get("mode", "confirmed_only"))
            labels = {
                "strict_official": "Solo base oficial nueva FT-NOR-TEC-001 + validados por Telegram",
                "confirmed_only": "Solo registros confirmados (Confirmado = SI)",
                "all": "Todo el catálogo (incluyendo Por validar)",
            }
            self._send_json(
                200,
                {
                    "ok": True,
                    "catalog_mode": mode,
                    "message": f"Visibilidad actualizada: {labels.get(mode, mode)}.",
                },
            )
            return

        if path == "/api/admin/password":
            admin = self._require_admin()
            if not admin:
                return
            ok, msg = change_admin_password(
                admin["id"], body.get("current_password", ""), body.get("new_password", "")
            )
            self._send_json(200 if ok else 400, {"ok": ok, "message": msg})
            return

        self._send_json(404, {"error": "Endpoint no encontrado"})


def main() -> None:
    init_db()
    admin_email, generated_pw = ensure_default_admin()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8080"))

    tg_cfg = get_telegram_config()
    bot_worker.start()

    print("============================================================")
    print("  FUELTOOLS — Portal Privado de Consultas Técnicas (Local)")
    print("============================================================")
    print(f"  URL local:   http://{host}:{port}")
    print(f"  Admin:       {admin_email}")
    if generated_pw:
        print(f"  Clave init:  {generated_pw}  (cámbiala en el panel Admin)")
    print(f"  Gemini API:  {'ACTIVA' if is_gemini_configured() else 'Pendiente (respaldo local activo)'}")
    print(f"  Telegram:    {'ACTIVO (Chat ' + tg_cfg['chat_id'] + ')' if tg_cfg['ready'] else ('Esperando /start' if tg_cfg['token_configured'] else 'Sin configurar')}")
    print("============================================================")

    httpd = ThreadingHTTPServer((host, port), FueltoolsHandler)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        bot_worker.stop()
        httpd.server_close()


if __name__ == "__main__":
    main()
