"""
Autenticación y control estricto de acceso (pendiente / aprobado / desactivado).
Usa PBKDF2-HMAC-SHA256 con salt aleatorio y sesiones validadas en BD en cada request.
"""

import hashlib
import hmac
import os
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Optional, Tuple

from db import get_connection, get_setting, set_setting, utc_now

SESSION_COOKIE_NAME = "ft_session"
SESSION_TTL_DAYS = 14
RESET_TOKEN_TTL_MINUTES = 30


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000)
    return f"pbkdf2_sha256$200000${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, iterations_str, salt, expected_hex = stored_hash.split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iterations_str)
        )
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def ensure_default_admin() -> Tuple[str, Optional[str]]:
    """
    Garantiza que exista al menos un usuario administrador (José Gregorio).
    Retorna (email, generated_password_or_None).
    """
    admin_email = os.environ.get("ADMIN_EMAIL", "jgcerero@gmail.com").strip().lower()
    admin_name = os.environ.get("ADMIN_NAME", "José Gregorio Cerero").strip()
    env_password = os.environ.get("ADMIN_PASSWORD", "").strip()

    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT id, email FROM users WHERE role = 'admin' LIMIT 1"
        ).fetchone()
        if existing:
            return existing["email"], None

        password = env_password or "Fueltools2026!"
        now = utc_now()
        conn.execute(
            """
            INSERT INTO users (full_name, email, company, role, status, password_hash, created_at, approved_at, approved_by)
            VALUES (?, ?, 'Fueltools', 'admin', 'approved', ?, ?, ?, 'sistema')
            """,
            (admin_name, admin_email, hash_password(password), now, now),
        )
        conn.commit()
        return admin_email, password
    finally:
        conn.close()


def register_user(full_name: str, email: str, company: str, password: str) -> Tuple[bool, str, Optional[dict]]:
    full_name = (full_name or "").strip()
    email = (email or "").strip().lower()
    company = (company or "Fueltools").strip()

    if len(full_name) < 3:
        return False, "Ingresa tu nombre y apellido completo.", None
    if "@" not in email or "." not in email.split("@")[-1]:
        return False, "Ingresa un correo electrónico válido.", None
    if len(password or "") < 6:
        return False, "La contraseña debe tener al menos 6 caracteres.", None

    conn = get_connection()
    try:
        exists = conn.execute("SELECT id, status FROM users WHERE email = ?", (email,)).fetchone()
        if exists:
            if exists["status"] == "pending":
                return False, "Este correo ya está registrado y pendiente de aprobación por el administrador.", None
            if exists["status"] == "disabled":
                return False, "Esta cuenta fue desactivada. Contacta al administrador.", None
            return False, "Ya existe una cuenta registrada con este correo.", None

        now = utc_now()
        cur = conn.execute(
            """
            INSERT INTO users (full_name, email, company, role, status, password_hash, created_at)
            VALUES (?, ?, ?, 'user', 'pending', ?, ?)
            """,
            (full_name, email, company, hash_password(password), now),
        )
        conn.commit()
        user_id = cur.lastrowid
        return True, "Solicitud registrada. Tu acceso quedará habilitado cuando José Gregorio lo apruebe.", {
            "id": user_id,
            "full_name": full_name,
            "email": email,
            "company": company,
            "role": "user",
            "status": "pending",
        }
    finally:
        conn.close()


def login_user(email: str, password: str) -> Tuple[bool, str, Optional[str], Optional[dict]]:
    email = (email or "").strip().lower()
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not row or not verify_password(password or "", row["password_hash"]):
            return False, "Correo o contraseña incorrectos.", None, None

        user = {
            "id": row["id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "company": row["company"],
            "role": row["role"],
            "status": row["status"],
        }

        if row["status"] == "pending":
            return False, "Tu cuenta está pendiente de validación por el administrador. Aún no puedes ingresar.", None, user
        if row["status"] == "disabled":
            return False, "Tu acceso ha sido desactivado por el administrador.", None, user

        token = secrets.token_hex(32)
        now = datetime.now(timezone.utc)
        expires = now + timedelta(days=SESSION_TTL_DAYS)
        conn.execute(
            "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (token, row["id"], now.strftime("%Y-%m-%dT%H:%M:%SZ"), expires.strftime("%Y-%m-%dT%H:%M:%SZ")),
        )
        conn.execute(
            "UPDATE users SET last_login_at = ? WHERE id = ?",
            (now.strftime("%Y-%m-%dT%H:%M:%SZ"), row["id"]),
        )
        conn.commit()
        return True, "Sesión iniciada correctamente.", token, user
    finally:
        conn.close()


def get_user_from_token(token: Optional[str]) -> Optional[dict]:
    """
    Valida el token contra la BD en CADA solicitud.
    Si el usuario fue desactivado o quedó pendiente, la sesión se invalida inmediatamente.
    """
    if not token:
        return None
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT u.id, u.full_name, u.email, u.company, u.role, u.status, s.expires_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
        if not row:
            return None
        now_str = utc_now()
        if row["expires_at"] < now_str:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            return None
        if row["status"] != "approved":
            # Revocación inmediata de sesiones si fue desactivado
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (row["id"],))
            conn.commit()
            return None
        return {
            "id": row["id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "company": row["company"],
            "role": row["role"],
            "status": row["status"],
        }
    finally:
        conn.close()


def logout_token(token: Optional[str]) -> None:
    if not token:
        return
    conn = get_connection()
    try:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()
    finally:
        conn.close()


def update_user_status(user_id: int, new_status: str, admin_email: str) -> Tuple[bool, str]:
    if new_status not in ("approved", "disabled", "pending"):
        return False, "Estatus inválido."
    conn = get_connection()
    try:
        target = conn.execute("SELECT id, email, role FROM users WHERE id = ?", (user_id,)).fetchone()
        if not target:
            return False, "Usuario no encontrado."
        if target["role"] == "admin" and new_status != "approved":
            return False, "No puedes desactivar la cuenta de administrador principal."

        now = utc_now()
        if new_status == "approved":
            conn.execute(
                "UPDATE users SET status = 'approved', approved_at = ?, approved_by = ?, disabled_at = NULL WHERE id = ?",
                (now, admin_email, user_id),
            )
        elif new_status == "disabled":
            conn.execute(
                "UPDATE users SET status = 'disabled', disabled_at = ? WHERE id = ?",
                (now, user_id),
            )
            # Expulsión inmediata de cualquier sesión activa
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        else:
            conn.execute("UPDATE users SET status = 'pending' WHERE id = ?", (user_id,))
            conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        conn.commit()
        return True, f"Estatus actualizado a '{new_status}'."
    finally:
        conn.close()


def change_admin_password(user_id: int, current_password: str, new_password: str) -> Tuple[bool, str]:
    if len(new_password or "") < 6:
        return False, "La nueva contraseña debe tener al menos 6 caracteres."
    conn = get_connection()
    try:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row or not verify_password(current_password or "", row["password_hash"]):
            return False, "La contraseña actual no es correcta."
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (hash_password(new_password), user_id),
        )
        conn.commit()
        return True, "Contraseña actualizada correctamente."
    finally:
        conn.close()


def list_all_users() -> list:
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, full_name, email, company, role, status, created_at, approved_at, approved_by, disabled_at, last_login_at
            FROM users
            ORDER BY
              CASE status WHEN 'pending' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END,
              created_at DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ==================== RECUPERACIÓN DE CONTRASEÑA + SMTP ====================

def get_smtp_config() -> dict:
    host = os.environ.get("SMTP_HOST", "").strip() or get_setting("smtp_host", "").strip()
    port_raw = os.environ.get("SMTP_PORT", "").strip() or get_setting("smtp_port", "587").strip()
    user = os.environ.get("SMTP_USER", "").strip() or get_setting("smtp_user", "").strip()
    password = os.environ.get("SMTP_PASSWORD", "").strip() or get_setting("smtp_password", "").strip()
    sender = os.environ.get("SMTP_FROM", "").strip() or get_setting("smtp_from", "").strip() or user
    try:
        port = int(port_raw)
    except Exception:
        port = 587
    configured = bool(host and user and password)
    return {
        "configured": configured,
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "sender": sender,
    }


def save_smtp_config(host: str, port: int, user: str, password: str, sender: str = "") -> None:
    clean_host = (host or "").strip()
    set_setting("smtp_host", clean_host)
    set_setting("smtp_port", str(int(port or 587)))
    set_setting("smtp_user", (user or "").strip())
    if password:
        clean_pw = password.strip()
        if "gmail.com" in clean_host.lower():
            clean_pw = clean_pw.replace(" ", "")
        set_setting("smtp_password", clean_pw)
    elif not clean_host and not user:
        set_setting("smtp_password", "")
    set_setting("smtp_from", (sender or user or "").strip())


def send_test_email(to_email: str) -> Tuple[bool, str]:
    cfg = get_smtp_config()
    if not cfg["configured"]:
        return False, "Primero guarda el Host, Correo y Contraseña de aplicación SMTP."

    msg = EmailMessage()
    msg["Subject"] = "Fueltools · Prueba exitosa de correo SMTP"
    msg["From"] = cfg["sender"]
    msg["To"] = to_email
    msg.set_content(
        "Hola,\n\n"
        "Esta es una prueba exitosa del Portal Privado de Consultas Técnicas Fueltools.\n"
        f"El correo emisor ({cfg['user']}) está correctamente configurado y listo para enviar "
        "enlaces de reinicio de contraseña.\n\n"
        "— Fueltools C.A. · Portal Técnico"
    )
    try:
        if cfg["port"] == 465:
            with smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=15) as server:
                server.login(cfg["user"], cfg["password"])
                server.send_message(msg)
        else:
            with smtplib.SMTP(cfg["host"], cfg["port"], timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(cfg["user"], cfg["password"])
                server.send_message(msg)
        return True, f"Correo de prueba enviado correctamente a {to_email} desde {cfg['user']}."
    except Exception as exc:
        return False, f"Error enviando correo SMTP: {exc}"


def send_reset_email(to_email: str, full_name: str, reset_url: str) -> Tuple[bool, str]:
    cfg = get_smtp_config()
    if not cfg["configured"]:
        return False, "SMTP no configurado."

    msg = EmailMessage()
    msg["Subject"] = "Fueltools · Enlace para reiniciar tu contraseña"
    msg["From"] = cfg["sender"]
    msg["To"] = to_email
    msg.set_content(
        f"Hola {full_name},\n\n"
        "Recibimos una solicitud para reiniciar la contraseña de tu cuenta en el "
        "Portal Técnico de Consultas Fueltools.\n\n"
        f"Abre el siguiente enlace para crear una nueva contraseña (válido por {RESET_TOKEN_TTL_MINUTES} minutos):\n\n"
        f"{reset_url}\n\n"
        "Si no solicitaste este cambio, puedes ignorar este mensaje.\n\n"
        "— Fueltools C.A. · Portal Técnico"
    )

    try:
        if cfg["port"] == 465:
            with smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=15) as server:
                server.login(cfg["user"], cfg["password"])
                server.send_message(msg)
        else:
            with smtplib.SMTP(cfg["host"], cfg["port"], timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(cfg["user"], cfg["password"])
                server.send_message(msg)
        return True, "Correo enviado correctamente."
    except Exception as exc:
        return False, f"Error enviando correo SMTP: {exc}"


def create_password_reset_token(
    email_or_user_id,
    base_url: str,
    requested_by: str = "user",
    by_id: bool = False,
) -> dict:
    """
    Genera un token único (30 min) para reiniciar clave e intenta enviarlo por correo si SMTP está activo.
    Nunca genera tokens para cuentas desactivadas (a menos que sea el admin explícitamente quien lo pide).
    """
    conn = get_connection()
    try:
        if by_id:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (int(email_or_user_id),)).fetchone()
        else:
            email = (str(email_or_user_id) or "").strip().lower()
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if not row:
            return {"ok": False, "found": False, "error": "Usuario no encontrado."}

        if row["status"] == "disabled" and requested_by == "user":
            return {"ok": False, "found": True, "disabled": True, "error": "Cuenta desactivada."}

        # Invalidar tokens previos no usados de este usuario
        conn.execute(
            "DELETE FROM password_reset_tokens WHERE user_id = ? AND used_at IS NULL",
            (row["id"],),
        )

        token = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        expires = now + timedelta(minutes=RESET_TOKEN_TTL_MINUTES)
        clean_base = (base_url or "http://127.0.0.1:8080").rstrip("/")
        reset_url = f"{clean_base}/?reset_token={token}"

        email_sent, email_note = send_reset_email(row["email"], row["full_name"], reset_url)

        conn.execute(
            """
            INSERT INTO password_reset_tokens (token, user_id, requested_by, email_sent, created_at, expires_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                token,
                row["id"],
                requested_by,
                1 if email_sent else 0,
                now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                expires.strftime("%Y-%m-%dT%H:%M:%SZ"),
            ),
        )
        conn.commit()
        return {
            "ok": True,
            "found": True,
            "token": token,
            "reset_url": reset_url,
            "email": row["email"],
            "full_name": row["full_name"],
            "expires_minutes": RESET_TOKEN_TTL_MINUTES,
            "email_sent": email_sent,
            "email_note": email_note,
        }
    finally:
        conn.close()


def validate_reset_token(token: str) -> Tuple[bool, str, Optional[dict]]:
    token = (token or "").strip()
    if not token:
        return False, "Enlace de reinicio inválido.", None
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT t.token, t.expires_at, t.used_at, u.id AS user_id, u.full_name, u.email, u.status
            FROM password_reset_tokens t
            JOIN users u ON u.id = t.user_id
            WHERE t.token = ?
            """,
            (token,),
        ).fetchone()
        if not row:
            return False, "El enlace de reinicio no existe o ya fue reemplazado.", None
        if row["used_at"]:
            return False, "Este enlace de reinicio ya fue utilizado.", None
        if row["expires_at"] < utc_now():
            return False, "Este enlace de reinicio ha expirado (validez de 30 minutos). Solicita uno nuevo.", None
        if row["status"] == "disabled":
            return False, "Esta cuenta se encuentra desactivada. Contacta al administrador.", None
        return True, "Enlace válido.", {
            "user_id": row["user_id"],
            "full_name": row["full_name"],
            "email": row["email"],
            "status": row["status"],
        }
    finally:
        conn.close()


def consume_reset_token(token: str, new_password: str) -> Tuple[bool, str]:
    if len(new_password or "") < 6:
        return False, "La nueva contraseña debe tener al menos 6 caracteres."
    ok, msg, info = validate_reset_token(token)
    if not ok or not info:
        return False, msg

    now = utc_now()
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (hash_password(new_password), info["user_id"]),
        )
        conn.execute(
            "UPDATE password_reset_tokens SET used_at = ? WHERE token = ?",
            (now, token),
        )
        # Cerrar sesiones previas por seguridad tras cambio de clave
        conn.execute("DELETE FROM sessions WHERE user_id = ?", (info["user_id"],))
        conn.commit()
        if info["status"] == "pending":
            return True, "Contraseña actualizada. Tu cuenta sigue pendiente de aprobación por el administrador."
        return True, "Contraseña actualizada correctamente. Ya puedes iniciar sesión con tu nueva clave."
    finally:
        conn.close()


def list_active_reset_tokens(base_url: str) -> list:
    now = utc_now()
    clean_base = (base_url or "http://127.0.0.1:8080").rstrip("/")
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT t.token, t.requested_by, t.email_sent, t.created_at, t.expires_at,
                   u.full_name, u.email, u.company
            FROM password_reset_tokens t
            JOIN users u ON u.id = t.user_id
            WHERE t.used_at IS NULL AND t.expires_at >= ?
            ORDER BY t.created_at DESC
            LIMIT 20
            """,
            (now,),
        ).fetchall()
        result = []
        for r in rows:
            d = dict(r)
            d["reset_url"] = f"{clean_base}/?reset_token={r['token']}"
            result.append(d)
        return result
    finally:
        conn.close()
