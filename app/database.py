"""Camada de acesso ao banco SQLite 3 + FTS5 com busca insensível a acentos e persistência completa."""

from __future__ import annotations

import os
import re
import sqlite3
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = Path(os.environ.get("ESCRITURAS_DB_PATH", str(BASE_DIR / "data" / "escrituras.db")))


def normalize_text(text: str) -> str:
    """Remove acentos e normaliza espaços para consultas em português."""
    nfkd = unicodedata.normalize("NFKD", text or "")
    stripped = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", stripped).strip().lower()


def build_fts_query(raw_query: str) -> str:
    """Converte entrada livre do usuário em consulta FTS5 segura com suporte a prefixo."""
    cleaned = re.sub(r"[^\w\sÀ-ÿ]", " ", raw_query or "", flags=re.UNICODE)
    tokens = [tok.strip() for tok in cleaned.split() if len(tok.strip()) >= 2]
    if not tokens:
        return ""
    return " AND ".join(f'"{tok}"*' for tok in tokens[:8])


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


@contextmanager
def db_session(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY,
    name_pt TEXT NOT NULL,
    abbrev_pt TEXT NOT NULL,
    name_en TEXT NOT NULL,
    testament TEXT NOT NULL CHECK (testament IN ('AT', 'NT')),
    category_pt TEXT NOT NULL,
    chapters INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS bible_versions (
    code TEXT PRIMARY KEY,
    short_title TEXT NOT NULL,
    title TEXT NOT NULL,
    lang TEXT NOT NULL DEFAULT 'por',
    author TEXT DEFAULT '',
    publish_date TEXT DEFAULT '',
    description TEXT DEFAULT '',
    license TEXT DEFAULT 'Domínio Público',
    is_default INTEGER NOT NULL DEFAULT 0,
    verse_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS verses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version_code TEXT NOT NULL,
    book_id INTEGER NOT NULL,
    chapter INTEGER NOT NULL,
    verse INTEGER NOT NULL,
    heading TEXT DEFAULT '',
    subheading TEXT DEFAULT '',
    text_plain TEXT NOT NULL,
    text_html TEXT NOT NULL,
    footnotes_json TEXT NOT NULL DEFAULT '[]',
    crossrefs_json TEXT NOT NULL DEFAULT '[]',
    UNIQUE(version_code, book_id, chapter, verse),
    FOREIGN KEY (version_code) REFERENCES bible_versions(code) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id)
);

CREATE INDEX IF NOT EXISTS idx_verses_lookup
    ON verses(version_code, book_id, chapter, verse);

CREATE VIRTUAL TABLE IF NOT EXISTS verses_fts USING fts5(
    text_plain,
    heading,
    version_code UNINDEXED,
    book_id UNINDEXED,
    chapter UNINDEXED,
    verse UNINDEXED,
    tokenize='unicode61 remove_diacritics 2'
);

CREATE TABLE IF NOT EXISTS cross_references (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_book INTEGER NOT NULL,
    from_chapter INTEGER NOT NULL,
    from_verse INTEGER NOT NULL,
    to_book INTEGER NOT NULL,
    to_chapter INTEGER NOT NULL,
    to_verse_start INTEGER NOT NULL,
    to_verse_end INTEGER NOT NULL,
    source_version TEXT NOT NULL DEFAULT 'ARC1911'
);

CREATE INDEX IF NOT EXISTS idx_xref_from
    ON cross_references(from_book, from_chapter, from_verse);

CREATE TABLE IF NOT EXISTS modules (
    code TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    module_type TEXT NOT NULL CHECK (module_type IN ('commentary', 'dictionary', 'book')),
    lang TEXT NOT NULL DEFAULT 'por',
    author TEXT DEFAULT '',
    description TEXT DEFAULT '',
    license TEXT DEFAULT 'Domínio Público / Livre',
    source_file TEXT DEFAULT '',
    entry_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS module_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    module_code TEXT NOT NULL,
    title TEXT NOT NULL,
    book_id INTEGER DEFAULT NULL,
    chapter INTEGER DEFAULT NULL,
    verse_start INTEGER DEFAULT NULL,
    verse_end INTEGER DEFAULT NULL,
    content_html TEXT NOT NULL,
    content_plain TEXT NOT NULL,
    tags TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (module_code) REFERENCES modules(code) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_mod_entries_verse
    ON module_entries(book_id, chapter, verse_start, verse_end);
CREATE INDEX IF NOT EXISTS idx_mod_entries_module
    ON module_entries(module_code);

CREATE VIRTUAL TABLE IF NOT EXISTS module_entries_fts USING fts5(
    title,
    content_plain,
    tags,
    entry_id UNINDEXED,
    module_code UNINDEXED,
    tokenize='unicode61 remove_diacritics 2'
);

CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT UNIQUE NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL,
    summary TEXT NOT NULL,
    keywords TEXT NOT NULL,
    key_verses_json TEXT NOT NULL DEFAULT '[]',
    study_notes_html TEXT NOT NULL DEFAULT ''
);

CREATE VIRTUAL TABLE IF NOT EXISTS topics_fts USING fts5(
    title,
    category,
    summary,
    keywords,
    topic_id UNINDEXED,
    tokenize='unicode61 remove_diacritics 2'
);

CREATE TABLE IF NOT EXISTS lexicon (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    strong_code TEXT UNIQUE NOT NULL,
    lemma TEXT NOT NULL,
    transliteration TEXT NOT NULL,
    language TEXT NOT NULL CHECK (language IN ('hebrew', 'greek')),
    pos TEXT NOT NULL,
    gloss_pt TEXT NOT NULL,
    definition_pt TEXT NOT NULL,
    occurrences INTEGER NOT NULL DEFAULT 0,
    sample_verses_json TEXT NOT NULL DEFAULT '[]'
);

CREATE VIRTUAL TABLE IF NOT EXISTS lexicon_fts USING fts5(
    strong_code,
    lemma,
    transliteration,
    gloss_pt,
    definition_pt,
    lexicon_id UNINDEXED,
    tokenize='unicode61 remove_diacritics 2'
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS bookmarks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    version_code TEXT NOT NULL,
    book_id INTEGER NOT NULL,
    chapter INTEGER NOT NULL,
    verse INTEGER NOT NULL,
    label TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, version_code, book_id, chapter, verse),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS user_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    book_id INTEGER NOT NULL,
    chapter INTEGER NOT NULL,
    verse INTEGER NOT NULL,
    note_text TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(user_id, book_id, chapter, verse),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================================================
-- Módulos Sola Scriptura: Estudos Bíblicos, Sermões, Citações e Curadoria Privada
-- ============================================================================

CREATE TABLE IF NOT EXISTS studies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    passage TEXT NOT NULL DEFAULT '',
    theme TEXT NOT NULL DEFAULT '',
    blocks_json TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_studies_user ON studies(user_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS sermons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    theme TEXT NOT NULL DEFAULT '',
    style TEXT NOT NULL DEFAULT 'Expositivo',
    passage TEXT NOT NULL DEFAULT '',
    audience TEXT NOT NULL DEFAULT 'Igreja Local',
    proposition TEXT NOT NULL DEFAULT '',
    exegetical_basis TEXT NOT NULL DEFAULT '',
    sections_json TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sermons_user ON sermons(user_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS citations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    author TEXT NOT NULL,
    title TEXT NOT NULL,
    publisher TEXT NOT NULL DEFAULT '',
    city TEXT NOT NULL DEFAULT '',
    year TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_citations_user ON citations(user_id, created_at DESC);

-- Fontes privadas do Curador: NUNCA expostas em endpoints públicos
CREATE TABLE IF NOT EXISTS curator_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    url TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT 'Acervo Privado',
    author TEXT NOT NULL DEFAULT '',
    tags TEXT NOT NULL DEFAULT '',
    directive TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Telemetria anônima real (sem dados pessoais ou IPs armazenados)
CREATE TABLE IF NOT EXISTS telemetry_pages (
    page_key TEXT PRIMARY KEY,
    page_label TEXT NOT NULL,
    visits INTEGER NOT NULL DEFAULT 0,
    last_visit TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Índice complementar para grafo bidirecional de referências cruzadas (50.905+)
CREATE INDEX IF NOT EXISTS idx_xref_to
    ON cross_references(to_book, to_chapter, to_verse_start);

-- Acervo RAG Privado do Curador (PDF, DOCX, EPUB, TXT, MD — NUNCA exposto publicamente)
CREATE TABLE IF NOT EXISTS curator_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    filename TEXT NOT NULL,
    doc_type TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Acervo Privado',
    directive TEXT NOT NULL DEFAULT '',
    chunk_count INTEGER NOT NULL DEFAULT 0,
    char_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS curator_rag_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    tokens_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (doc_id) REFERENCES curator_documents(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_rag_chunks_doc ON curator_rag_chunks(doc_id, chunk_index);

CREATE VIRTUAL TABLE IF NOT EXISTS curator_rag_fts USING fts5(
    content,
    chunk_id UNINDEXED,
    doc_id UNINDEXED,
    tokenize='unicode61 remove_diacritics 2'
);

-- Workspace de Igrejas & Seminários: Séries Expositivas
CREATE TABLE IF NOT EXISTS sermon_series (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    book_id INTEGER NOT NULL,
    start_date TEXT NOT NULL DEFAULT '',
    weeks_count INTEGER NOT NULL DEFAULT 8,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id)
);

CREATE INDEX IF NOT EXISTS idx_series_user ON sermon_series(user_id, updated_at DESC);

CREATE TABLE IF NOT EXISTS series_weeks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    series_id INTEGER NOT NULL,
    week_number INTEGER NOT NULL,
    preach_date TEXT NOT NULL DEFAULT '',
    passage TEXT NOT NULL,
    title TEXT NOT NULL,
    theme TEXT NOT NULL DEFAULT '',
    sermon_id INTEGER DEFAULT NULL,
    study_id INTEGER DEFAULT NULL,
    devotional_text TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'planejado',
    FOREIGN KEY (series_id) REFERENCES sermon_series(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_series_weeks ON series_weeks(series_id, week_number);

-- Links Compartilháveis (Somente Leitura) para EBD, Células e Igreja
CREATE TABLE IF NOT EXISTS shared_links (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    resource_type TEXT NOT NULL CHECK (resource_type IN ('study', 'sermon', 'series')),
    resource_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    snapshot_json TEXT NOT NULL,
    views INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
"""


def init_db(db_path: Path | None = None) -> None:
    """Inicializa todas as tabelas, índices FTS5 e migrações leves de colunas."""
    with db_session(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        # Migração segura caso o banco tenha sido criado antes da coluna role em users
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
        if "role" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")
