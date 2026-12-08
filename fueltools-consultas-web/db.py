"""
Base de datos SQLite para Fueltools Consultas Técnicas.
Esquema diseñado 1:1 para migración limpia a PostgreSQL / Supabase al publicar.
"""

import os
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(BASE_DIR, "data"))
DB_PATH = os.path.join(DATA_DIR, "catalog.db")
IMAGES_DIR = os.path.join(DATA_DIR, "product_images")
ESCALATION_MEDIA_DIR = os.path.join(DATA_DIR, "escalation_media")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalize_text(value: str) -> str:
    """Lowercase, strip accents, collapse whitespace for reliable search."""
    if not value:
        return ""
    text = unicodedata.normalize("NFKD", str(value))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_code(value: str) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", "", str(value).strip().upper())


def extract_fueltools_codes(text: str) -> list:
    """Extract Fueltools SKUs / morphological codes from free text."""
    if not text:
        return []
    pattern = r"\b(?:KITG?\d{4,5}(?:-\d+[FHfh]?(?:-C)?)?|INJG\d{4,5}|INJ\d{3,5}|MF-?SCR\d+|MF\d{3,4}|PP\d{4,5}|MP\d{3,5}|CLP\d{2,4}|S-?GDI-[A-Z0-9]+|S\d{3,4}|TS-\d{5}(?:-\d+)?)\b"
    matches = re.findall(pattern, str(text), flags=re.IGNORECASE)
    seen = set()
    ordered = []
    for m in matches:
        c = m.upper()
        if c not in seen:
            seen.add(c)
            ordered.append(c)
    return ordered


def get_connection() -> sqlite3.Connection:
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(IMAGES_DIR, exist_ok=True)
    os.makedirs(ESCALATION_MEDIA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = DELETE;")
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                company TEXT NOT NULL DEFAULT 'Fueltools',
                role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('admin', 'user')),
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'disabled')),
                password_hash TEXT NOT NULL,
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                approved_at TEXT,
                approved_by TEXT,
                disabled_at TEXT,
                last_login_at TEXT
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                requested_by TEXT NOT NULL DEFAULT 'user',
                email_sent INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used_at TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_reset_user ON password_reset_tokens(user_id);

            CREATE TABLE IF NOT EXISTS morphologies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_morfologico TEXT NOT NULL UNIQUE,
                tipo_inyeccion TEXT DEFAULT '',
                fabricante_base TEXT DEFAULT '',
                familia_inyector TEXT DEFAULT '',
                kits_disponibles TEXT DEFAULT '',
                alcance_kit TEXT DEFAULT '',
                microfiltro_mf TEXT DEFAULT '',
                sellos_s TEXT DEFAULT '',
                partes_plasticas_pp TEXT DEFAULT '',
                partes_metalicas_mp_clp TEXT DEFAULT '',
                despiece_texto TEXT DEFAULT '',
                cotas_mm TEXT DEFAULT '',
                notas_tecnicas TEXT DEFAULT '',
                fuente TEXT DEFAULT '',
                search_blob TEXT DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fuente TEXT NOT NULL,
                fuente_prioridad INTEGER NOT NULL DEFAULT 2,
                confirmado TEXT NOT NULL DEFAULT 'SI',
                marca TEXT DEFAULT '',
                modelo TEXT DEFAULT '',
                ano_inicio INTEGER,
                ano_fin INTEGER,
                rango_anos_raw TEXT DEFAULT '',
                motor TEXT DEFAULT '',
                cilindros TEXT DEFAULT '',
                valvulas_tec TEXT DEFAULT '',
                version_notas TEXT DEFAULT '',
                categoria TEXT DEFAULT '',
                sub_categoria TEXT DEFAULT '',
                sku_principal TEXT DEFAULT '',
                codigo_morfologico TEXT DEFAULT '',
                kit_aplicable TEXT DEFAULT '',
                oem_codes TEXT DEFAULT '',
                descripcion TEXT DEFAULT '',
                microfiltro_mf TEXT DEFAULT '',
                sellos_s TEXT DEFAULT '',
                partes_plasticas_pp TEXT DEFAULT '',
                partes_metalicas_mp_clp TEXT DEFAULT '',
                imagen_url TEXT DEFAULT '',
                web_url TEXT DEFAULT '',
                observaciones TEXT DEFAULT '',
                search_blob TEXT DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_app_morf ON applications(codigo_morfologico);
            CREATE INDEX IF NOT EXISTS idx_app_sku ON applications(sku_principal);
            CREATE INDEX IF NOT EXISTS idx_app_marca ON applications(marca);
            CREATE INDEX IF NOT EXISTS idx_app_fuente ON applications(fuente);

            CREATE TABLE IF NOT EXISTS inventory_availability (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sku TEXT NOT NULL,
                empresa_codigo TEXT NOT NULL CHECK (empresa_codigo IN ('FT', 'YK', 'PR')),
                empresa_nombre TEXT NOT NULL,
                disponible INTEGER NOT NULL DEFAULT 0,
                almacenes TEXT DEFAULT '',
                descripcion_psk TEXT DEFAULT '',
                updated_at TEXT NOT NULL,
                UNIQUE(sku, empresa_codigo)
            );

            CREATE INDEX IF NOT EXISTS idx_inv_sku ON inventory_availability(sku);

            CREATE TABLE IF NOT EXISTS product_assets (
                codigo TEXT PRIMARY KEY,
                imagen_url TEXT DEFAULT '',
                ficha_tecnica_url TEXT DEFAULT '',
                web_url TEXT DEFAULT '',
                notas TEXT DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sync_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                status TEXT NOT NULL,
                records_count INTEGER DEFAULT 0,
                details TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS query_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                user_email TEXT,
                query_text TEXT NOT NULL,
                results_count INTEGER DEFAULT 0,
                used_ai INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS escalations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                user_name TEXT DEFAULT '',
                user_email TEXT DEFAULT '',
                user_company TEXT DEFAULT '',
                query_text TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT 'sin_resultados',
                status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'research_todo', 'draft_ready', 'approved', 'discarded')),
                telegram_message_id INTEGER,
                admin_reply_type TEXT DEFAULT '',
                admin_reply_raw TEXT DEFAULT '',
                admin_media_path TEXT DEFAULT '',
                structured_json TEXT DEFAULT '',
                final_answer TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                approved_at TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_esc_status ON escalations(status);
            CREATE INDEX IF NOT EXISTS idx_esc_user ON escalations(user_id);
            CREATE INDEX IF NOT EXISTS idx_esc_tg_msg ON escalations(telegram_message_id);
            """
        )

        # Migrar tabla escalations si fue creada con el CHECK anterior sin 'research_todo'
        row_sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='escalations'"
        ).fetchone()
        if row_sql and row_sql["sql"] and "research_todo" not in row_sql["sql"]:
            conn.executescript(
                """
                ALTER TABLE escalations RENAME TO escalations_old;
                CREATE TABLE escalations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    user_name TEXT DEFAULT '',
                    user_email TEXT DEFAULT '',
                    user_company TEXT DEFAULT '',
                    query_text TEXT NOT NULL,
                    reason TEXT NOT NULL DEFAULT 'sin_resultados',
                    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'research_todo', 'draft_ready', 'approved', 'discarded')),
                    telegram_message_id INTEGER,
                    admin_reply_type TEXT DEFAULT '',
                    admin_reply_raw TEXT DEFAULT '',
                    admin_media_path TEXT DEFAULT '',
                    structured_json TEXT DEFAULT '',
                    final_answer TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    approved_at TEXT
                );
                INSERT INTO escalations SELECT * FROM escalations_old;
                DROP TABLE escalations_old;
                CREATE INDEX IF NOT EXISTS idx_esc_status ON escalations(status);
                CREATE INDEX IF NOT EXISTS idx_esc_user ON escalations(user_id);
                CREATE INDEX IF NOT EXISTS idx_esc_tg_msg ON escalations(telegram_message_id);
                """
            )

        # Seed known official datasheet for PP14028 without overwriting user edits
        now = utc_now()
        conn.execute(
            """
            INSERT OR IGNORE INTO product_assets (codigo, imagen_url, ficha_tecnica_url, web_url, notas, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "PP14028",
                "",
                "https://docs.google.com/document/d/1nQtjQnO5dYpCm5kCB9W-YzkZsvE6W5ZXL1uCiSJv9t4/edit",
                "",
                "Ficha Técnica v1.3 — Separador superior inyector GDI Toyota 1AZ-FSE D4 (TS-32028)",
                now,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_setting(key: str, default: str = "") -> str:
    conn = get_connection()
    try:
        row = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default
    finally:
        conn.close()


def set_setting(key: str, value: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO app_settings (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
            """,
            (key, value, utc_now()),
        )
        conn.commit()
    finally:
        conn.close()
