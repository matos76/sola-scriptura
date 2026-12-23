"""Aplicação principal FastAPI — Sola Scriptura (Estudos Bíblicos, Exegese & Homilética)."""

from __future__ import annotations

import html
import json
import os
import re
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.ai_service import (
    build_series_schedule,
    generate_sermon_outline,
    generate_study_block,
    generate_study_outline,
    synthesize_theological_research,
)
from app.auth import (
    authenticate_user,
    clear_session_cookie,
    create_session_token,
    ensure_curator_account,
    get_optional_user,
    register_user,
    require_admin,
    require_user,
    set_session_cookie,
    update_curator_password,
    verify_password,
)
from app.database import BASE_DIR, DEFAULT_DB_PATH, build_fts_query, db_session, init_db
from app.graph_service import analyze_verse_interlinear, build_bible_arc_graph, build_chapter_web
from app.importer import import_uploaded_bytes
from app.rag_service import delete_private_document, ingest_private_document

STATIC_DIR = BASE_DIR / "static"
INDEX_ZIP_PATH = DEFAULT_DB_PATH.parent / "index.zip"

MARK_START_TOKEN = "§§MARK_S§§"
MARK_END_TOKEN = "§§MARK_E§§"


def _safe_snippet(raw_snippet: str | None) -> str:
    """Escapa qualquer HTML residual de snippets FTS5 preservando apenas <mark>...</mark>."""
    if not raw_snippet:
        return ""
    escaped = html.escape(raw_snippet)
    return escaped.replace(MARK_START_TOKEN, "<mark>").replace(MARK_END_TOKEN, "</mark>")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db(DEFAULT_DB_PATH)
    ensure_curator_account(DEFAULT_DB_PATH)
    yield


app = FastAPI(
    title="Sola Scriptura — Estudos Bíblicos, Exegese & Homilética",
    version="3.0.0",
    lifespan=lifespan,
)

# CORS configurável para integrações externas (Base44, Google Sites, domínios customizados)
_cors_env = os.environ.get("SOLA_CORS_ORIGINS", "").strip()
if _cors_env:
    _origins = [o.strip() for o in _cors_env.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    # Permite incorporação em iframe (ex.: Google Sites) quando SOLA_ALLOW_EMBED=1
    if os.environ.get("SOLA_ALLOW_EMBED", "0").strip() != "1":
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


# ============================================================================
# Schemas Pydantic
# ============================================================================


class RegisterPayload(BaseModel):
    email: str
    password: str
    name: str = ""


class LoginPayload(BaseModel):
    email: str
    password: str


class BookmarkPayload(BaseModel):
    version_code: str = "ARC1911"
    book_id: int
    chapter: int
    verse: int
    label: str = ""


class NotePayload(BaseModel):
    book_id: int
    chapter: int
    verse: int
    note_text: str


class StudyPayload(BaseModel):
    title: str
    passage: str = ""
    theme: str = ""
    blocks: list[dict[str, Any]] = []


class SermonPayload(BaseModel):
    title: str
    theme: str = ""
    style: str = "Expositivo"
    passage: str = ""
    audience: str = "Igreja Local"
    proposition: str = ""
    exegetical_basis: str = ""
    sections: list[dict[str, Any]] = []


class CitationPayload(BaseModel):
    author: str
    title: str
    publisher: str = ""
    city: str = ""
    year: str = ""


class AiStudyPayload(BaseModel):
    passage: str = ""
    theme: str = ""
    level: str = "Estudo Exegético & Indutivo"


class AiStudyBlockPayload(BaseModel):
    passage: str = ""
    theme: str = ""
    block_type: str = "Análise Lexical (Hebraico / Grego)"


class AiSermonPayload(BaseModel):
    passage: str
    theme: str
    style: str = "Expositivo"
    audience: str = "Igreja Local — Culto Dominical"
    extra_context: str = ""


class CuratorSourcePayload(BaseModel):
    title: str
    url: str = ""
    category: str = "Acervo Privado"
    author: str = ""
    tags: str = ""
    directive: str = ""


class CuratorPasswordPayload(BaseModel):
    current_password: str = ""
    new_password: str


class AiResearchPayload(BaseModel):
    question: str
    version: str = "ARC1911"


class SeriesCreatePayload(BaseModel):
    title: str = ""
    book_id: int
    weeks_count: int = 8
    start_date: str = ""
    notes: str = ""


class ShareCreatePayload(BaseModel):
    resource_type: str  # 'study' | 'sermon' | 'series'
    resource_id: int


class TelemetryVisitPayload(BaseModel):
    page_key: str
    page_label: str


def _db_path_for(request: Request) -> Path:
    return getattr(request.app.state, "db_path", DEFAULT_DB_PATH)


def _index_path_for(request: Request) -> Path:
    return getattr(request.app.state, "index_path", INDEX_ZIP_PATH)


def _resolve_default_version(conn: Any) -> str:
    row = conn.execute(
        "SELECT code FROM bible_versions ORDER BY is_default DESC, code ASC LIMIT 1"
    ).fetchone()
    return row["code"] if row else "ARC1911"


# ============================================================================
# Autenticação por E-mail (Gratuita) + Login do Curador
# ============================================================================


@app.post("/api/auth/register")
def api_register(payload: RegisterPayload, request: Request, response: Response) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = register_user(payload.email, payload.password, payload.name, db_path=db_path)
    token = create_session_token(user["id"], user["email"], user["name"], user.get("role", "user"))
    set_session_cookie(response, token, request=request)
    return {"user": user}


@app.post("/api/auth/login")
def api_login(payload: LoginPayload, request: Request, response: Response) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = authenticate_user(payload.email, payload.password, db_path=db_path)
    token = create_session_token(user["id"], user["email"], user["name"], user.get("role", "user"))
    set_session_cookie(response, token, request=request)
    return {"user": user}


@app.post("/api/auth/logout")
def api_logout(response: Response) -> dict[str, bool]:
    clear_session_cookie(response)
    return {"ok": True}


@app.get("/api/auth/me")
def api_me(request: Request) -> dict[str, Any]:
    user = get_optional_user(request, db_path=_db_path_for(request))
    return {"user": user}


# ============================================================================
# Metadados, Telemetria Anônima e Leitor Bíblico (Acesso Aberto / Gratuito)
# ============================================================================


@app.post("/api/telemetry/visit")
def api_telemetry_visit(payload: TelemetryVisitPayload, request: Request) -> dict[str, bool]:
    """Registra apenas contagem anônima por aba (sem IP, sem dados pessoais)."""
    db_path = _db_path_for(request)
    key = payload.page_key[:32]
    label = payload.page_label[:64]
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO telemetry_pages (page_key, page_label, visits, last_visit)
            VALUES (?, ?, 1, datetime('now'))
            ON CONFLICT(page_key) DO UPDATE SET
                page_label = excluded.page_label,
                visits = visits + 1,
                last_visit = datetime('now')
            """,
            (key, label),
        )
    return {"ok": True}


@app.get("/api/meta")
def api_meta(request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = get_optional_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        versions = [
            dict(r)
            for r in conn.execute(
                "SELECT code, short_title, title, lang, publish_date, description, license, is_default, verse_count "
                "FROM bible_versions ORDER BY is_default DESC, title ASC"
            ).fetchall()
        ]
        books = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name_pt, abbrev_pt, name_en, testament, category_pt, chapters FROM books ORDER BY id ASC"
            ).fetchall()
        ]
        stats = {
            "verses": conn.execute("SELECT COUNT(*) FROM verses").fetchone()[0],
            "cross_references": conn.execute("SELECT COUNT(*) FROM cross_references").fetchone()[0],
            "topics": conn.execute("SELECT COUNT(*) FROM topics").fetchone()[0],
            "lexicon": conn.execute("SELECT COUNT(*) FROM lexicon").fetchone()[0],
            "modules": conn.execute("SELECT COUNT(*) FROM modules").fetchone()[0],
        }
    return {
        "user": user,
        "versions": versions,
        "books": books,
        "stats": stats,
    }


@app.get("/api/bible/{version}/{book_id}/{chapter}")
def api_chapter(
    version: str,
    book_id: int,
    chapter: int,
    request: Request,
    compare: str | None = Query(default=None),
) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = get_optional_user(request, db_path=db_path)

    with db_session(db_path) as conn:
        book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if not book:
            raise HTTPException(status_code=404, detail="Livro não encontrado.")
        if chapter < 1 or chapter > book["chapters"]:
            raise HTTPException(status_code=404, detail="Capítulo fora do intervalo deste livro.")

        ver_row = conn.execute(
            "SELECT code, short_title, title, lang, publish_date, description, license, is_default, verse_count "
            "FROM bible_versions WHERE code = ?",
            (version,),
        ).fetchone()
        if not ver_row:
            raise HTTPException(status_code=404, detail=f"Tradução '{version}' não encontrada.")

        rows = conn.execute(
            """
            SELECT verse, heading, subheading, text_plain, text_html, footnotes_json, crossrefs_json
            FROM verses
            WHERE version_code = ? AND book_id = ? AND chapter = ?
            ORDER BY verse ASC
            """,
            (version, book_id, chapter),
        ).fetchall()

        compare_map: dict[int, dict[str, Any]] = {}
        compare_meta: dict[str, Any] | None = None
        if compare and compare != version:
            c_ver = conn.execute(
                "SELECT code, short_title, title, lang FROM bible_versions WHERE code = ?", (compare,)
            ).fetchone()
            if c_ver:
                compare_meta = dict(c_ver)
                c_rows = conn.execute(
                    "SELECT verse, text_plain, text_html FROM verses WHERE version_code = ? AND book_id = ? AND chapter = ?",
                    (compare, book_id, chapter),
                ).fetchall()
                compare_map = {r["verse"]: {"text_plain": r["text_plain"], "text_html": r["text_html"]} for r in c_rows}

        comm_rows = conn.execute(
            """
            SELECT verse_start, verse_end
            FROM module_entries
            WHERE book_id = ? AND chapter = ?
            """,
            (book_id, chapter),
        ).fetchall()
        commented_verses: set[int] = set()
        for cr in comm_rows:
            if cr["verse_start"] is not None:
                v_end = cr["verse_end"] or cr["verse_start"]
                for v in range(cr["verse_start"], v_end + 1):
                    commented_verses.add(v)

        user_bookmarks: set[int] = set()
        user_notes_set: set[int] = set()
        if user:
            for br in conn.execute(
                "SELECT verse FROM bookmarks WHERE user_id = ? AND version_code = ? AND book_id = ? AND chapter = ?",
                (user["id"], version, book_id, chapter),
            ).fetchall():
                user_bookmarks.add(br["verse"])
            for nr in conn.execute(
                "SELECT verse FROM user_notes WHERE user_id = ? AND book_id = ? AND chapter = ?",
                (user["id"], book_id, chapter),
            ).fetchall():
                user_notes_set.add(nr["verse"])

        verses_out: list[dict[str, Any]] = []
        for r in rows:
            v_num = r["verse"]
            item: dict[str, Any] = {
                "verse": v_num,
                "heading": r["heading"],
                "subheading": r["subheading"],
                "text_plain": r["text_plain"],
                "text_html": r["text_html"],
                "footnotes": json.loads(r["footnotes_json"]),
                "crossrefs": json.loads(r["crossrefs_json"]),
                "has_commentary": v_num in commented_verses,
                "bookmarked": v_num in user_bookmarks,
                "has_note": v_num in user_notes_set,
            }
            if v_num in compare_map:
                item["compare"] = compare_map[v_num]
            verses_out.append(item)

        prev_nav = None
        next_nav = None
        if chapter > 1:
            prev_nav = {"book_id": book_id, "chapter": chapter - 1, "label": f"{book['name_pt']} {chapter - 1}"}
        elif book_id > 1:
            prev_book = conn.execute("SELECT id, name_pt, chapters FROM books WHERE id = ?", (book_id - 1,)).fetchone()
            if prev_book:
                prev_nav = {
                    "book_id": prev_book["id"],
                    "chapter": prev_book["chapters"],
                    "label": f"{prev_book['name_pt']} {prev_book['chapters']}",
                }

        if chapter < book["chapters"]:
            next_nav = {"book_id": book_id, "chapter": chapter + 1, "label": f"{book['name_pt']} {chapter + 1}"}
        elif book_id < 66:
            next_book = conn.execute("SELECT id, name_pt FROM books WHERE id = ?", (book_id + 1,)).fetchone()
            if next_book:
                next_nav = {"book_id": next_book["id"], "chapter": 1, "label": f"{next_book['name_pt']} 1"}

    return {
        "version": dict(ver_row),
        "compare_version": compare_meta,
        "book": dict(book),
        "chapter": chapter,
        "verses": verses_out,
        "prev": prev_nav,
        "next": next_nav,
    }


@app.get("/api/verse/{version}/{book_id}/{chapter}/{verse}")
def api_verse_study(
    version: str,
    book_id: int,
    chapter: int,
    verse: int,
    request: Request,
) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = get_optional_user(request, db_path=db_path)

    with db_session(db_path) as conn:
        book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        v_row = conn.execute(
            """
            SELECT verse, heading, text_plain, text_html, footnotes_json, crossrefs_json
            FROM verses
            WHERE version_code = ? AND book_id = ? AND chapter = ? AND verse = ?
            """,
            (version, book_id, chapter, verse),
        ).fetchone()
        if not book or not v_row:
            raise HTTPException(status_code=404, detail="Versículo não encontrado.")

        raw_xrefs = json.loads(v_row["crossrefs_json"])
        if not raw_xrefs:
            xr_rows = conn.execute(
                """
                SELECT xr.to_book, xr.to_chapter, xr.to_verse_start, xr.to_verse_end, b.abbrev_pt
                FROM cross_references xr
                JOIN books b ON b.id = xr.to_book
                WHERE xr.from_book = ? AND xr.from_chapter = ? AND xr.from_verse = ?
                LIMIT 16
                """,
                (book_id, chapter, verse),
            ).fetchall()
            for r in xr_rows:
                lbl = f"{r['abbrev_pt']} {r['to_chapter']}:{r['to_verse_start']}" + (
                    f"-{r['to_verse_end']}" if r["to_verse_end"] > r["to_verse_start"] else ""
                )
                raw_xrefs.append(
                    {
                        "book_id": r["to_book"],
                        "chapter": r["to_chapter"],
                        "verse_start": r["to_verse_start"],
                        "verse_end": r["to_verse_end"],
                        "label": lbl,
                    }
                )

        resolved_xrefs: list[dict[str, Any]] = []
        seen_keys: set[tuple[int, int, int]] = set()
        for xr in raw_xrefs[:14]:
            key = (xr["book_id"], xr["chapter"], xr["verse_start"])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            target = conn.execute(
                "SELECT text_plain FROM verses WHERE version_code = ? AND book_id = ? AND chapter = ? AND verse = ?",
                (version, xr["book_id"], xr["chapter"], xr["verse_start"]),
            ).fetchone()
            resolved_xrefs.append({**xr, "text": target["text_plain"] if target else ""})

        commentaries = [
            dict(r)
            for r in conn.execute(
                """
                SELECT e.id, e.module_code, m.title AS module_title,
                       e.title, e.content_html, e.verse_start, e.verse_end
                FROM module_entries e
                JOIN modules m ON m.code = e.module_code
                WHERE e.book_id = ? AND e.chapter = ? AND e.verse_start <= ? AND COALESCE(e.verse_end, e.verse_start) >= ?
                ORDER BY m.title ASC
                """,
                (book_id, chapter, verse, verse),
            ).fetchall()
        ]

        comparisons = [
            dict(r)
            for r in conn.execute(
                """
                SELECT v.version_code, bv.short_title, bv.title, v.text_plain
                FROM verses v
                JOIN bible_versions bv ON bv.code = v.version_code
                WHERE v.book_id = ? AND v.chapter = ? AND v.verse = ?
                ORDER BY bv.is_default DESC, bv.short_title ASC
                """,
                (book_id, chapter, verse),
            ).fetchall()
        ]

        personal_note = ""
        is_bookmarked = False
        if user:
            n_row = conn.execute(
                "SELECT note_text FROM user_notes WHERE user_id = ? AND book_id = ? AND chapter = ? AND verse = ?",
                (user["id"], book_id, chapter, verse),
            ).fetchone()
            if n_row:
                personal_note = n_row["note_text"]
            b_row = conn.execute(
                "SELECT id FROM bookmarks WHERE user_id = ? AND version_code = ? AND book_id = ? AND chapter = ? AND verse = ?",
                (user["id"], version, book_id, chapter, verse),
            ).fetchone()
            is_bookmarked = b_row is not None

    return {
        "reference": f"{book['name_pt']} {chapter}:{verse}",
        "book": dict(book),
        "chapter": chapter,
        "verse": verse,
        "text_plain": v_row["text_plain"],
        "text_html": v_row["text_html"],
        "footnotes": json.loads(v_row["footnotes_json"]),
        "crossrefs": resolved_xrefs,
        "commentaries": commentaries,
        "comparisons": comparisons,
        "personal_note": personal_note,
        "bookmarked": is_bookmarked,
    }


# ============================================================================
# Léxico Hebraico & Grego e Biblioteca Pública (sem expor origem de arquivos)
# ============================================================================


@app.get("/api/lexicon")
def api_lexicon(
    request: Request,
    lang: str = Query(default="all"),
    q: str = Query(default=""),
    sort: str = Query(default="freq"),
) -> dict[str, Any]:
    db_path = _db_path_for(request)
    with db_session(db_path) as conn:
        default_ver = _resolve_default_version(conn)
        fts_q = build_fts_query(q)
        params: list[Any] = []
        if fts_q:
            sql = """
                SELECT l.*
                FROM lexicon_fts f
                JOIN lexicon l ON l.id = f.lexicon_id
                WHERE lexicon_fts MATCH ?
            """
            params.append(fts_q)
            if lang in ("hebrew", "greek"):
                sql += " AND l.language = ?"
                params.append(lang)
        else:
            sql = "SELECT * FROM lexicon WHERE 1=1"
            if lang in ("hebrew", "greek"):
                sql += " AND language = ?"
                params.append(lang)

        sql += " ORDER BY " + ("transliteration ASC" if sort == "alpha" else "occurrences DESC")
        rows = conn.execute(sql, params).fetchall()

        entries: list[dict[str, Any]] = []
        for r in rows:
            samples = json.loads(r["sample_verses_json"])
            resolved_samples = []
            for s in samples:
                vr = conn.execute(
                    """
                    SELECT v.text_plain, b.name_pt, b.abbrev_pt
                    FROM verses v JOIN books b ON b.id = v.book_id
                    WHERE v.version_code = ? AND v.book_id = ? AND v.chapter = ? AND v.verse = ?
                    """,
                    (default_ver, s["book_id"], s["chapter"], s["verse"]),
                ).fetchone()
                if vr:
                    resolved_samples.append(
                        {
                            **s,
                            "reference": f"{vr['abbrev_pt']} {s['chapter']}:{s['verse']}",
                            "text": vr["text_plain"],
                        }
                    )
            entries.append(
                {
                    "id": r["id"],
                    "strong_code": r["strong_code"],
                    "lemma": r["lemma"],
                    "transliteration": r["transliteration"],
                    "language": r["language"],
                    "pos": r["pos"],
                    "gloss_pt": r["gloss_pt"],
                    "definition_pt": r["definition_pt"],
                    "occurrences": r["occurrences"],
                    "sample_verses": resolved_samples,
                }
            )
    return {"entries": entries, "total": len(entries)}


@app.get("/api/library")
def api_library(request: Request, module_type: str = Query(default="all")) -> dict[str, Any]:
    """Retorna acervo editorial público sem expor nomes de arquivos internos ou origens privadas."""
    db_path = _db_path_for(request)
    cols = "code, title, module_type, lang, description, entry_count"
    with db_session(db_path) as conn:
        if module_type in ("commentary", "dictionary", "book"):
            mods = conn.execute(
                f"SELECT {cols} FROM modules WHERE module_type = ? ORDER BY title ASC", (module_type,)
            ).fetchall()
        else:
            mods = conn.execute(f"SELECT {cols} FROM modules ORDER BY module_type ASC, title ASC").fetchall()
        return {"modules": [dict(m) for m in mods]}


@app.get("/api/library/{module_code}")
def api_library_entries(module_code: str, request: Request, q: str = Query(default="")) -> dict[str, Any]:
    db_path = _db_path_for(request)
    with db_session(db_path) as conn:
        mod = conn.execute(
            "SELECT code, title, module_type, lang, description, entry_count FROM modules WHERE code = ?",
            (module_code,),
        ).fetchone()
        if not mod:
            raise HTTPException(status_code=404, detail="Obra não encontrada.")
        fts_q = build_fts_query(q)
        if fts_q:
            rows = conn.execute(
                """
                SELECT e.id, e.title, e.book_id, e.chapter, e.verse_start, e.verse_end, e.content_html
                FROM module_entries_fts f
                JOIN module_entries e ON e.id = f.entry_id
                WHERE module_entries_fts MATCH ? AND e.module_code = ?
                LIMIT 60
                """,
                (fts_q, module_code),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, title, book_id, chapter, verse_start, verse_end, content_html
                FROM module_entries
                WHERE module_code = ?
                ORDER BY id ASC
                LIMIT 100
                """,
                (module_code,),
            ).fetchall()
        return {"module": dict(mod), "entries": [dict(r) for r in rows]}


# ============================================================================
# Pesquisa por Assuntos e Temas (Exige Login Gratuito por E-mail)
# ============================================================================


@app.get("/api/topics/preview")
def api_topics_preview(request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    with db_session(db_path) as conn:
        rows = conn.execute("SELECT slug, title, category FROM topics ORDER BY category ASC, title ASC").fetchall()
    return {"total_topics": len(rows), "sample_topics": [dict(r) for r in rows[:8]]}


@app.get("/api/topics")
def api_topics_list(request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT id, slug, title, category, summary, key_verses_json FROM topics ORDER BY category ASC, title ASC"
        ).fetchall()
        topics = [
            {
                "id": r["id"],
                "slug": r["slug"],
                "title": r["title"],
                "category": r["category"],
                "summary": r["summary"],
                "verse_count": len(json.loads(r["key_verses_json"])),
            }
            for r in rows
        ]
    return {"topics": topics}


@app.get("/api/topics/search")
def api_topics_search(
    request: Request,
    q: str = Query(default=""),
    version: str = Query(default="ARC1911"),
    testament: str = Query(default="ALL"),
    source: str = Query(default="all"),
    book_id: int | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=80),
) -> dict[str, Any]:
    db_path = _db_path_for(request)
    require_user(request, db_path=db_path)

    fts_q = build_fts_query(q)
    if not fts_q:
        return {
            "query": q,
            "topics": [],
            "verses": [],
            "modules": [],
            "lexicon": [],
            "totals": {"topics": 0, "verses": 0, "modules": 0, "lexicon": 0},
        }

    with db_session(db_path) as conn:
        ver_exists = conn.execute("SELECT 1 FROM bible_versions WHERE code = ?", (version,)).fetchone()
        active_version = version if ver_exists else _resolve_default_version(conn)

        topics_res: list[dict[str, Any]] = []
        verses_res: list[dict[str, Any]] = []
        modules_res: list[dict[str, Any]] = []
        lexicon_res: list[dict[str, Any]] = []

        if source in ("all", "topics"):
            for r in conn.execute(
                """
                SELECT t.id, t.slug, t.title, t.category, t.summary, t.key_verses_json
                FROM topics_fts f JOIN topics t ON t.id = f.topic_id
                WHERE topics_fts MATCH ? ORDER BY bm25(topics_fts) LIMIT 12
                """,
                (fts_q,),
            ).fetchall():
                topics_res.append(
                    {
                        "id": r["id"],
                        "slug": r["slug"],
                        "title": r["title"],
                        "category": r["category"],
                        "summary": r["summary"],
                        "verse_count": len(json.loads(r["key_verses_json"])),
                    }
                )

        if source in ("all", "bible"):
            v_sql = f"""
                SELECT v.version_code, v.book_id, v.chapter, v.verse, v.text_plain,
                       b.name_pt, b.abbrev_pt, b.testament,
                       snippet(verses_fts, 0, '{MARK_START_TOKEN}', '{MARK_END_TOKEN}', '…', 24) AS highlighted
                FROM verses_fts
                JOIN verses v ON v.version_code = verses_fts.version_code
                             AND v.book_id = verses_fts.book_id
                             AND v.chapter = verses_fts.chapter
                             AND v.verse = verses_fts.verse
                JOIN books b ON b.id = v.book_id
                WHERE verses_fts MATCH ? AND verses_fts.version_code = ?
            """
            v_params: list[Any] = [fts_q, active_version]
            if testament in ("AT", "NT"):
                v_sql += " AND b.testament = ?"
                v_params.append(testament)
            if book_id:
                v_sql += " AND v.book_id = ?"
                v_params.append(book_id)
            v_sql += " ORDER BY bm25(verses_fts) LIMIT ?"
            v_params.append(limit)

            for r in conn.execute(v_sql, v_params).fetchall():
                verses_res.append(
                    {
                        "version_code": r["version_code"],
                        "book_id": r["book_id"],
                        "chapter": r["chapter"],
                        "verse": r["verse"],
                        "reference": f"{r['name_pt']} {r['chapter']}:{r['verse']}",
                        "abbrev": f"{r['abbrev_pt']} {r['chapter']}:{r['verse']}",
                        "testament": r["testament"],
                        "text_plain": r["text_plain"],
                        "highlighted": _safe_snippet(r["highlighted"]),
                    }
                )

        if source in ("all", "modules"):
            modules_res = [
                {
                    **dict(r),
                    "excerpt": _safe_snippet(r["excerpt"]),
                }
                for r in conn.execute(
                    f"""
                    SELECT e.id, e.module_code, m.title AS module_title, m.module_type,
                           e.title, e.book_id, e.chapter, e.verse_start,
                           snippet(module_entries_fts, 1, '{MARK_START_TOKEN}', '{MARK_END_TOKEN}', '…', 28) AS excerpt
                    FROM module_entries_fts f
                    JOIN module_entries e ON e.id = f.entry_id
                    JOIN modules m ON m.code = e.module_code
                    WHERE module_entries_fts MATCH ?
                    ORDER BY bm25(module_entries_fts) LIMIT 20
                    """,
                    (fts_q,),
                ).fetchall()
            ]

        if source in ("all", "lexicon"):
            lexicon_res = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT l.strong_code, l.lemma, l.transliteration, l.language, l.pos, l.gloss_pt, l.definition_pt, l.occurrences
                    FROM lexicon_fts f JOIN lexicon l ON l.id = f.lexicon_id
                    WHERE lexicon_fts MATCH ? ORDER BY bm25(lexicon_fts) LIMIT 10
                    """,
                    (fts_q,),
                ).fetchall()
            ]

    return {
        "query": q,
        "version": active_version,
        "topics": topics_res,
        "verses": verses_res,
        "modules": modules_res,
        "lexicon": lexicon_res,
        "totals": {
            "topics": len(topics_res),
            "verses": len(verses_res),
            "modules": len(modules_res),
            "lexicon": len(lexicon_res),
        },
    }


@app.get("/api/topics/{slug}")
def api_topic_detail(slug: str, request: Request, version: str = Query(default="ARC1911")) -> dict[str, Any]:
    db_path = _db_path_for(request)
    require_user(request, db_path=db_path)

    with db_session(db_path) as conn:
        topic = conn.execute("SELECT * FROM topics WHERE slug = ?", (slug,)).fetchone()
        if not topic:
            raise HTTPException(status_code=404, detail="Tema não encontrado.")

        ver_exists = conn.execute("SELECT 1 FROM bible_versions WHERE code = ?", (version,)).fetchone()
        active_ver = version if ver_exists else _resolve_default_version(conn)

        resolved_verses = []
        for kv in json.loads(topic["key_verses_json"]):
            vr = conn.execute(
                """
                SELECT v.text_plain, v.text_html, b.name_pt, b.abbrev_pt
                FROM verses v JOIN books b ON b.id = v.book_id
                WHERE v.version_code = ? AND v.book_id = ? AND v.chapter = ? AND v.verse = ?
                """,
                (active_ver, kv["book_id"], kv["chapter"], kv["verse"]),
            ).fetchone()
            if vr:
                resolved_verses.append(
                    {
                        **kv,
                        "reference": f"{vr['name_pt']} {kv['chapter']}:{kv['verse']}",
                        "text_plain": vr["text_plain"],
                        "text_html": vr["text_html"],
                    }
                )

        fts_q = build_fts_query(topic["title"])
        related_modules = []
        if fts_q:
            related_modules = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT e.id, e.module_code, m.title AS module_title, m.module_type, e.title, e.content_html
                    FROM module_entries_fts f
                    JOIN module_entries e ON e.id = f.entry_id
                    JOIN modules m ON m.code = e.module_code
                    WHERE module_entries_fts MATCH ? LIMIT 6
                    """,
                    (fts_q,),
                ).fetchall()
            ]

    return {
        "topic": {
            "id": topic["id"],
            "slug": topic["slug"],
            "title": topic["title"],
            "category": topic["category"],
            "summary": topic["summary"],
            "study_notes_html": topic["study_notes_html"],
        },
        "version": active_ver,
        "key_verses": resolved_verses,
        "related_modules": related_modules,
    }


# ============================================================================
# Estudos Bíblicos, Sermões, Citações, Favoritos e Anotações (Usuário Logado)
# ============================================================================


@app.get("/api/studies")
def api_list_studies(request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT id, title, passage, theme, blocks_json, updated_at FROM studies WHERE user_id = ? ORDER BY updated_at DESC, id DESC",
            (user["id"],),
        ).fetchall()
    return {
        "studies": [
            {
                "id": r["id"],
                "title": r["title"],
                "passage": r["passage"],
                "theme": r["theme"],
                "blocks": json.loads(r["blocks_json"]),
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]
    }


@app.post("/api/studies")
def api_create_study(payload: StudyPayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO studies (user_id, title, passage, theme, blocks_json) VALUES (?, ?, ?, ?, ?)",
            (
                user["id"],
                payload.title.strip() or "Novo Estudo Bíblico",
                payload.passage.strip(),
                payload.theme.strip(),
                json.dumps(payload.blocks, ensure_ascii=False),
            ),
        )
        row = conn.execute("SELECT * FROM studies WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {
        "study": {
            "id": row["id"],
            "title": row["title"],
            "passage": row["passage"],
            "theme": row["theme"],
            "blocks": json.loads(row["blocks_json"]),
            "updated_at": row["updated_at"],
        }
    }


@app.put("/api/studies/{study_id}")
def api_update_study(study_id: int, payload: StudyPayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            UPDATE studies
            SET title = ?, passage = ?, theme = ?, blocks_json = ?, updated_at = datetime('now')
            WHERE id = ? AND user_id = ?
            """,
            (
                payload.title.strip() or "Estudo sem título",
                payload.passage.strip(),
                payload.theme.strip(),
                json.dumps(payload.blocks, ensure_ascii=False),
                study_id,
                user["id"],
            ),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Estudo não encontrado.")
    return {"saved": True, "id": study_id}


@app.delete("/api/studies/{study_id}")
def api_delete_study(study_id: int, request: Request) -> dict[str, bool]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM studies WHERE id = ? AND user_id = ?", (study_id, user["id"]))
    return {"ok": True}


@app.get("/api/sermons")
def api_list_sermons(request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, title, theme, style, passage, audience, proposition, exegetical_basis, sections_json, updated_at
            FROM sermons WHERE user_id = ? ORDER BY updated_at DESC, id DESC
            """,
            (user["id"],),
        ).fetchall()
    return {
        "sermons": [
            {
                "id": r["id"],
                "title": r["title"],
                "theme": r["theme"],
                "style": r["style"],
                "passage": r["passage"],
                "audience": r["audience"],
                "proposition": r["proposition"],
                "exegetical_basis": r["exegetical_basis"],
                "sections": json.loads(r["sections_json"]),
                "updated_at": r["updated_at"],
            }
            for r in rows
        ]
    }


@app.post("/api/sermons")
def api_create_sermon(payload: SermonPayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO sermons
                (user_id, title, theme, style, passage, audience, proposition, exegetical_basis, sections_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user["id"],
                payload.title.strip() or "Novo Sermão",
                payload.theme.strip(),
                payload.style.strip() or "Expositivo",
                payload.passage.strip(),
                payload.audience.strip() or "Igreja Local",
                payload.proposition.strip(),
                payload.exegetical_basis.strip(),
                json.dumps(payload.sections, ensure_ascii=False),
            ),
        )
        row = conn.execute("SELECT * FROM sermons WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {
        "sermon": {
            "id": row["id"],
            "title": row["title"],
            "theme": row["theme"],
            "style": row["style"],
            "passage": row["passage"],
            "audience": row["audience"],
            "proposition": row["proposition"],
            "exegetical_basis": row["exegetical_basis"],
            "sections": json.loads(row["sections_json"]),
            "updated_at": row["updated_at"],
        }
    }


@app.put("/api/sermons/{sermon_id}")
def api_update_sermon(sermon_id: int, payload: SermonPayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            UPDATE sermons
            SET title = ?, theme = ?, style = ?, passage = ?, audience = ?,
                proposition = ?, exegetical_basis = ?, sections_json = ?, updated_at = datetime('now')
            WHERE id = ? AND user_id = ?
            """,
            (
                payload.title.strip() or "Sermão sem título",
                payload.theme.strip(),
                payload.style.strip() or "Expositivo",
                payload.passage.strip(),
                payload.audience.strip(),
                payload.proposition.strip(),
                payload.exegetical_basis.strip(),
                json.dumps(payload.sections, ensure_ascii=False),
                sermon_id,
                user["id"],
            ),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Sermão não encontrado.")
    return {"saved": True, "id": sermon_id}


@app.delete("/api/sermons/{sermon_id}")
def api_delete_sermon(sermon_id: int, request: Request) -> dict[str, bool]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM sermons WHERE id = ? AND user_id = ?", (sermon_id, user["id"]))
    return {"ok": True}


@app.get("/api/citations")
def api_list_citations(request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = get_optional_user(request, db_path=db_path)
    if not user:
        # Visitantes veem 2 exemplos clássicos de demonstração
        return {
            "citations": [
                {"id": 0, "author": "BERKHOF, Louis", "title": "Teologia Sistemática", "publisher": "Cultura Cristã", "city": "São Paulo", "year": "2012"},
                {"id": -1, "author": "CARDOSO, Dario", "title": "A Forma da Pregação Expositiva", "publisher": "Fides Reformata, v. 23, n. 2", "city": "São Paulo", "year": "2018"},
            ],
            "persisted": False,
        }
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT id, author, title, publisher, city, year FROM citations WHERE user_id = ? ORDER BY id DESC",
            (user["id"],),
        ).fetchall()
    return {"citations": [dict(r) for r in rows], "persisted": True}


@app.post("/api/citations")
def api_create_citation(payload: CitationPayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    if not payload.author.strip() or not payload.title.strip():
        raise HTTPException(status_code=400, detail="Informe autor e título da obra.")
    with db_session(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO citations (user_id, author, title, publisher, city, year) VALUES (?, ?, ?, ?, ?, ?)",
            (
                user["id"],
                payload.author.strip(),
                payload.title.strip(),
                payload.publisher.strip(),
                payload.city.strip(),
                payload.year.strip(),
            ),
        )
        row = conn.execute("SELECT id, author, title, publisher, city, year FROM citations WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"citation": dict(row)}


@app.delete("/api/citations/{citation_id}")
def api_delete_citation(citation_id: int, request: Request) -> dict[str, bool]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM citations WHERE id = ? AND user_id = ?", (citation_id, user["id"]))
    return {"ok": True}


@app.get("/api/bookmarks")
def api_get_bookmarks(request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT bm.id, bm.version_code, bm.book_id, bm.chapter, bm.verse, bm.label, bm.created_at,
                   b.name_pt, b.abbrev_pt, v.text_plain
            FROM bookmarks bm
            JOIN books b ON b.id = bm.book_id
            LEFT JOIN verses v ON v.version_code = bm.version_code AND v.book_id = bm.book_id
                              AND v.chapter = bm.chapter AND v.verse = bm.verse
            WHERE bm.user_id = ?
            ORDER BY bm.created_at DESC
            """,
            (user["id"],),
        ).fetchall()
    return {"bookmarks": [dict(r) for r in rows]}


@app.post("/api/bookmarks")
def api_add_bookmark(payload: BookmarkPayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO bookmarks (user_id, version_code, book_id, chapter, verse, label)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, version_code, book_id, chapter, verse) DO UPDATE SET label=excluded.label
            """,
            (user["id"], payload.version_code, payload.book_id, payload.chapter, payload.verse, payload.label[:120]),
        )
        row = conn.execute(
            "SELECT * FROM bookmarks WHERE user_id = ? AND version_code = ? AND book_id = ? AND chapter = ? AND verse = ?",
            (user["id"], payload.version_code, payload.book_id, payload.chapter, payload.verse),
        ).fetchone()
    return {"bookmark": dict(row)}


@app.delete("/api/bookmarks/{bookmark_id}")
def api_delete_bookmark(bookmark_id: int, request: Request) -> dict[str, bool]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM bookmarks WHERE id = ? AND user_id = ?", (bookmark_id, user["id"]))
    return {"ok": True}


@app.get("/api/notes")
def api_get_notes(request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        rows = conn.execute(
            """
            SELECT n.id, n.book_id, n.chapter, n.verse, n.note_text, n.updated_at, b.name_pt, b.abbrev_pt
            FROM user_notes n
            JOIN books b ON b.id = n.book_id
            WHERE n.user_id = ?
            ORDER BY n.updated_at DESC
            """,
            (user["id"],),
        ).fetchall()
    return {"notes": [dict(r) for r in rows]}


@app.put("/api/notes")
def api_upsert_note(payload: NotePayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    clean_text = payload.note_text.strip()
    with db_session(db_path) as conn:
        if not clean_text:
            conn.execute(
                "DELETE FROM user_notes WHERE user_id = ? AND book_id = ? AND chapter = ? AND verse = ?",
                (user["id"], payload.book_id, payload.chapter, payload.verse),
            )
            return {"deleted": True}
        conn.execute(
            """
            INSERT INTO user_notes (user_id, book_id, chapter, verse, note_text, updated_at)
            VALUES (?, ?, ?, ?, ?, datetime('now'))
            ON CONFLICT(user_id, book_id, chapter, verse)
            DO UPDATE SET note_text=excluded.note_text, updated_at=datetime('now')
            """,
            (user["id"], payload.book_id, payload.chapter, payload.verse, clean_text[:4000]),
        )
    return {"saved": True}


# ============================================================================
# Rotas Assistidas Server-Side (Gemini opcional + Motor Local FTS5)
# ============================================================================


@app.post("/api/ai/study")
def api_ai_study(payload: AiStudyPayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    require_user(request, db_path=db_path)
    if not payload.passage.strip() and not payload.theme.strip():
        raise HTTPException(status_code=400, detail="Informe uma passagem bíblica ou tema teológico.")
    return generate_study_outline(payload.passage, payload.theme, payload.level, db_path=db_path)


@app.post("/api/ai/study-block")
def api_ai_study_block(payload: AiStudyBlockPayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    require_user(request, db_path=db_path)
    return generate_study_block(payload.passage, payload.theme, payload.block_type, db_path=db_path)


@app.post("/api/ai/sermon")
def api_ai_sermon(payload: AiSermonPayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    require_user(request, db_path=db_path)
    if not payload.passage.strip() and not payload.theme.strip():
        raise HTTPException(status_code=400, detail="Informe a passagem bíblica e o tema.")
    return generate_sermon_outline(
        payload.passage,
        payload.theme,
        payload.style,
        payload.audience,
        payload.extra_context,
        db_path=db_path,
    )


@app.post("/api/ai/research")
def api_ai_research(payload: AiResearchPayload, request: Request) -> dict[str, Any]:
    """Síntese exegética combinando Escrituras + RAG privado silencioso (sem expor origens)."""
    db_path = _db_path_for(request)
    require_user(request, db_path=db_path)
    if len(payload.question.strip()) < 3:
        raise HTTPException(status_code=400, detail="Digite uma pergunta bíblica ou teológica (mínimo 3 caracteres).")
    return synthesize_theological_research(payload.question, payload.version, db_path=db_path)


# ============================================================================
# Ideia 1: Mapa Visual de Conexões Bíblicas (50.905+) & Estúdio Interlinear
# ============================================================================


@app.get("/api/graph/arc")
def api_graph_arc(
    request: Request,
    scope: str = Query(default="ALL"),
    book_id: int | None = Query(default=None),
    min_links: int = Query(default=8, ge=1, le=200),
) -> dict[str, Any]:
    return build_bible_arc_graph(
        db_path=_db_path_for(request),
        scope=scope if scope in ("ALL", "OT_NT", "OT", "NT") else "ALL",
        book_id=book_id,
        min_links=min_links,
    )


@app.get("/api/graph/chapter/{book_id}/{chapter}")
def api_graph_chapter(
    book_id: int,
    chapter: int,
    request: Request,
    version: str = Query(default="ARC1911"),
) -> dict[str, Any]:
    return build_chapter_web(book_id, chapter, version=version, db_path=_db_path_for(request))


@app.get("/api/interlinear/{version}/{book_id}/{chapter}/{verse}")
def api_interlinear(
    version: str,
    book_id: int,
    chapter: int,
    verse: int,
    request: Request,
) -> dict[str, Any]:
    res = analyze_verse_interlinear(version, book_id, chapter, verse, db_path=_db_path_for(request))
    if not res:
        raise HTTPException(status_code=404, detail="Versículo não encontrado para análise interlinear.")
    return res


# ============================================================================
# Ideia 3: Workspace de Igrejas — Séries Expositivas & Links Compartilháveis
# ============================================================================


@app.get("/api/series")
def api_series_list(request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        s_rows = conn.execute(
            """
            SELECT s.*, b.name_pt AS book_name, b.abbrev_pt AS book_abbrev, b.chapters AS book_chapters
            FROM sermon_series s
            JOIN books b ON b.id = s.book_id
            WHERE s.user_id = ?
            ORDER BY s.updated_at DESC
            """,
            (user["id"],),
        ).fetchall()
        series_list: list[dict[str, Any]] = []
        for s in s_rows:
            weeks = [
                dict(w)
                for w in conn.execute(
                    "SELECT * FROM series_weeks WHERE series_id = ? ORDER BY week_number ASC",
                    (s["id"],),
                ).fetchall()
            ]
            item = dict(s)
            item["weeks"] = weeks
            series_list.append(item)
    return {"series": series_list}


@app.post("/api/series")
def api_series_create(payload: SeriesCreatePayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        book = conn.execute("SELECT * FROM books WHERE id = ?", (payload.book_id,)).fetchone()
        if not book:
            raise HTTPException(status_code=404, detail="Livro bíblico não encontrado.")
        book_d = dict(book)
        weeks = max(2, min(24, payload.weeks_count))
        title = payload.title.strip() or f"Série Expositiva em {book_d['name_pt']} ({weeks} semanas)"
        schedule = build_series_schedule(book_d, weeks, payload.start_date)

        cur = conn.execute(
            """
            INSERT INTO sermon_series (user_id, title, book_id, start_date, weeks_count, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user["id"], title, book_d["id"], schedule[0]["preach_date"], len(schedule), payload.notes.strip()),
        )
        series_id = int(cur.lastrowid)
        for wk in schedule:
            conn.execute(
                """
                INSERT INTO series_weeks (series_id, week_number, preach_date, passage, title, theme)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (series_id, wk["week_number"], wk["preach_date"], wk["passage"], wk["title"], wk["theme"]),
            )

        s_row = conn.execute(
            """
            SELECT s.*, b.name_pt AS book_name, b.abbrev_pt AS book_abbrev, b.chapters AS book_chapters
            FROM sermon_series s JOIN books b ON b.id = s.book_id WHERE s.id = ?
            """,
            (series_id,),
        ).fetchone()
        w_rows = conn.execute(
            "SELECT * FROM series_weeks WHERE series_id = ? ORDER BY week_number ASC", (series_id,)
        ).fetchall()
        res = dict(s_row)
        res["weeks"] = [dict(w) for w in w_rows]
    return {"series": res}


@app.delete("/api/series/{series_id}")
def api_series_delete(series_id: int, request: Request) -> dict[str, bool]:
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM sermon_series WHERE id = ? AND user_id = ?", (series_id, user["id"]))
    return {"ok": True}


@app.post("/api/series/{series_id}/weeks/{week_id}/generate")
def api_series_generate_week_pack(series_id: int, week_id: int, request: Request) -> dict[str, Any]:
    """Gera o trio sincronizado da semana: Sermão Expositivo + Guia de Estudo EBD/Célula + Devocional."""
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    with db_session(db_path) as conn:
        series = conn.execute(
            "SELECT * FROM sermon_series WHERE id = ? AND user_id = ?", (series_id, user["id"])
        ).fetchone()
        if not series:
            raise HTTPException(status_code=404, detail="Série não encontrada.")
        week = conn.execute(
            "SELECT * FROM series_weeks WHERE id = ? AND series_id = ?", (week_id, series_id)
        ).fetchone()
        if not week:
            raise HTTPException(status_code=404, detail="Semana da série não encontrada.")
        wk = dict(week)

    sermon_gen = generate_sermon_outline(
        passage=wk["passage"],
        theme=wk["theme"] or wk["title"],
        style="Expositivo",
        audience="Igreja Local — Série Expositiva",
        db_path=db_path,
    )
    study_gen = generate_study_outline(
        passage=wk["passage"],
        theme=f"Guia de Célula / EBD — {wk['theme'] or wk['title']}",
        level="Guia de Grupo Pequeno & EBD",
        db_path=db_path,
    )
    devotional = (
        f"Devocional da Semana {wk['week_number']} ({wk['passage']}):\n\n"
        f"Leitura: {wk['passage']}.\n"
        f"Verdade Central: {sermon_gen['proposition']}\n\n"
        "Reflexão Diária:\n"
        "• Segunda e Terça: Leia a passagem em voz alta e sublinhe o que ela revela sobre o caráter de Deus.\n"
        "• Quarta e Quinta: Medite em como esta verdade aponta para a graça de Jesus Cristo.\n"
        "• Sexta e Sábado: Ore pelos irmãos da sua comunidade e pratique um passo concreto de obediência."
    )

    with db_session(db_path) as conn:
        s_cur = conn.execute(
            """
            INSERT INTO sermons (user_id, title, theme, style, passage, audience, proposition, exegetical_basis, sections_json)
            VALUES (?, ?, ?, 'Expositivo', ?, 'Igreja Local — Série Expositiva', ?, ?, ?)
            """,
            (
                user["id"],
                sermon_gen["title"],
                wk["theme"],
                wk["passage"],
                sermon_gen["proposition"],
                sermon_gen["exegetical_basis"],
                json.dumps(sermon_gen["sections"], ensure_ascii=False),
            ),
        )
        sermon_id = int(s_cur.lastrowid)

        st_cur = conn.execute(
            """
            INSERT INTO studies (user_id, title, passage, theme, blocks_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user["id"],
                study_gen["title"],
                study_gen["passage"],
                study_gen["theme"],
                json.dumps(study_gen["blocks"], ensure_ascii=False),
            ),
        )
        study_id = int(st_cur.lastrowid)

        conn.execute(
            """
            UPDATE series_weeks
            SET sermon_id = ?, study_id = ?, devotional_text = ?, status = 'pronto'
            WHERE id = ?
            """,
            (sermon_id, study_id, devotional, week_id),
        )
        conn.execute("UPDATE sermon_series SET updated_at = datetime('now') WHERE id = ?", (series_id,))
        updated_week = dict(conn.execute("SELECT * FROM series_weeks WHERE id = ?", (week_id,)).fetchone())

    return {"week": updated_week, "sermon_id": sermon_id, "study_id": study_id}


@app.post("/api/share")
def api_create_share_link(payload: ShareCreatePayload, request: Request) -> dict[str, Any]:
    """Publica um snapshot somente leitura de Estudo, Sermão ou Série para alunos/igreja."""
    db_path = _db_path_for(request)
    user = require_user(request, db_path=db_path)
    rtype = payload.resource_type.strip().lower()
    if rtype not in ("study", "sermon", "series"):
        raise HTTPException(status_code=400, detail="Tipo de recurso inválido para compartilhamento.")

    with db_session(db_path) as conn:
        snapshot: dict[str, Any]
        if rtype == "study":
            row = conn.execute(
                "SELECT id, title, passage, theme, blocks_json, updated_at FROM studies WHERE id = ? AND user_id = ?",
                (payload.resource_id, user["id"]),
            ).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Estudo não encontrado.")
            snapshot = {
                "type": "study",
                "title": row["title"],
                "passage": row["passage"],
                "theme": row["theme"],
                "blocks": json.loads(row["blocks_json"]),
                "author_name": user["name"],
                "updated_at": row["updated_at"],
            }
        elif rtype == "sermon":
            row = conn.execute(
                "SELECT id, title, theme, style, passage, audience, proposition, exegetical_basis, sections_json, updated_at FROM sermons WHERE id = ? AND user_id = ?",
                (payload.resource_id, user["id"]),
            ).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Sermão não encontrado.")
            snapshot = {
                "type": "sermon",
                "title": row["title"],
                "theme": row["theme"],
                "style": row["style"],
                "passage": row["passage"],
                "audience": row["audience"],
                "proposition": row["proposition"],
                "exegetical_basis": row["exegetical_basis"],
                "sections": json.loads(row["sections_json"]),
                "author_name": user["name"],
                "updated_at": row["updated_at"],
            }
        else:
            row = conn.execute(
                """
                SELECT s.id, s.title, s.start_date, s.weeks_count, s.notes, b.name_pt AS book_name
                FROM sermon_series s JOIN books b ON b.id = s.book_id
                WHERE s.id = ? AND s.user_id = ?
                """,
                (payload.resource_id, user["id"]),
            ).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Série não encontrada.")
            weeks = [
                {
                    "week_number": w["week_number"],
                    "preach_date": w["preach_date"],
                    "passage": w["passage"],
                    "title": w["title"],
                    "theme": w["theme"],
                    "devotional_text": w["devotional_text"],
                    "status": w["status"],
                }
                for w in conn.execute(
                    "SELECT * FROM series_weeks WHERE series_id = ? ORDER BY week_number ASC", (row["id"],)
                ).fetchall()
            ]
            snapshot = {
                "type": "series",
                "title": row["title"],
                "book_name": row["book_name"],
                "start_date": row["start_date"],
                "weeks_count": row["weeks_count"],
                "notes": row["notes"],
                "weeks": weeks,
                "author_name": user["name"],
            }

        token = secrets.token_urlsafe(9)
        conn.execute(
            """
            INSERT INTO shared_links (token, user_id, resource_type, resource_id, title, snapshot_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (token, user["id"], rtype, payload.resource_id, snapshot["title"], json.dumps(snapshot, ensure_ascii=False)),
        )

    return {"token": token, "share_hash": f"#compartilhado/{token}", "title": snapshot["title"]}


@app.get("/api/share/{token}")
def api_get_shared_link(token: str, request: Request) -> dict[str, Any]:
    """Endpoint público somente leitura para abrir um estudo/sermão/série compartilhado."""
    db_path = _db_path_for(request)
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT token, resource_type, title, snapshot_json, views, created_at FROM shared_links WHERE token = ?",
            (token,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Link compartilhado não encontrado ou expirado.")
        conn.execute("UPDATE shared_links SET views = views + 1 WHERE token = ?", (token,))
        snapshot = json.loads(row["snapshot_json"])
    return {
        "token": row["token"],
        "resource_type": row["resource_type"],
        "title": row["title"],
        "views": row["views"] + 1,
        "created_at": row["created_at"],
        "content": snapshot,
    }


# ============================================================================
# Área Privada do Curador (ESTRITAMENTE ADMIN — 403 para visitantes e alunos)
# ============================================================================


@app.get("/api/curator/overview")
def api_curator_overview(request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    require_admin(request, db_path=db_path)
    with db_session(db_path) as conn:
        sources = [
            dict(r)
            for r in conn.execute("SELECT * FROM curator_sources ORDER BY id DESC").fetchall()
        ]
        documents = [
            dict(r)
            for r in conn.execute("SELECT * FROM curator_documents ORDER BY id DESC").fetchall()
        ]
        rag_chunks_count = conn.execute("SELECT COUNT(*) FROM curator_rag_chunks").fetchone()[0]
        telemetry = [
            dict(r)
            for r in conn.execute("SELECT page_key, page_label, visits, last_visit FROM telemetry_pages ORDER BY visits DESC").fetchall()
        ]
        modules = [
            dict(r)
            for r in conn.execute("SELECT code, title, module_type, source_file, license, entry_count FROM modules ORDER BY title ASC").fetchall()
        ]
        bibles = [
            dict(r)
            for r in conn.execute("SELECT code, short_title, title, lang, verse_count, license FROM bible_versions ORDER BY is_default DESC").fetchall()
        ]
        users_count = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'user'").fetchone()[0]

    return {
        "sources": sources,
        "documents": documents,
        "rag_chunks_count": rag_chunks_count,
        "telemetry": telemetry,
        "modules": modules,
        "bibles": bibles,
        "users_count": users_count,
        "gemini_configured": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
    }


@app.post("/api/curator/sources")
def api_curator_add_source(payload: CuratorSourcePayload, request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    require_admin(request, db_path=db_path)
    if not payload.title.strip():
        raise HTTPException(status_code=400, detail="Informe o título da fonte privada.")
    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO curator_sources (title, url, category, author, tags, directive)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload.title.strip(),
                payload.url.strip(),
                payload.category.strip() or "Acervo Privado",
                payload.author.strip(),
                payload.tags.strip(),
                payload.directive.strip(),
            ),
        )
        row = conn.execute("SELECT * FROM curator_sources WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"source": dict(row)}


@app.delete("/api/curator/sources/{source_id}")
def api_curator_delete_source(source_id: int, request: Request) -> dict[str, bool]:
    db_path = _db_path_for(request)
    require_admin(request, db_path=db_path)
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM curator_sources WHERE id = ?", (source_id,))
    return {"ok": True}


@app.post("/api/curator/documents/upload")
async def api_curator_upload_rag_document(request: Request) -> dict[str, Any]:
    """Ingestão privada RAG de PDF, DOCX, EPUB, TXT ou MD restrita ao Curador (Admin)."""
    db_path = _db_path_for(request)
    require_admin(request, db_path=db_path)

    filename = unquote(request.headers.get("x-filename", "").strip())
    if not filename:
        raise HTTPException(status_code=400, detail="Cabeçalho X-Filename ausente.")
    title = unquote(request.headers.get("x-doc-title", "").strip())
    category = unquote(request.headers.get("x-doc-category", "Acervo Privado").strip())
    directive = unquote(request.headers.get("x-doc-directive", "").strip())

    raw_bytes = await request.body()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Arquivo vazio.")
    if len(raw_bytes) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Documento excede o limite de 25 MB.")

    try:
        doc = ingest_private_document(
            filename=filename,
            raw_bytes=raw_bytes,
            title=title,
            category=category,
            directive=directive,
            db_path=db_path,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"document": doc}


@app.delete("/api/curator/documents/{doc_id}")
def api_curator_delete_rag_document(doc_id: int, request: Request) -> dict[str, bool]:
    db_path = _db_path_for(request)
    require_admin(request, db_path=db_path)
    delete_private_document(doc_id, db_path=db_path)
    return {"ok": True}


@app.post("/api/curator/modules/upload")
async def api_curator_upload_module(request: Request) -> dict[str, Any]:
    """Importador de módulos .ont/.twm restrito exclusivamente ao Curador (Admin)."""
    db_path = _db_path_for(request)
    require_admin(request, db_path=db_path)

    filename = unquote(request.headers.get("x-filename", "").strip())
    if not filename:
        raise HTTPException(status_code=400, detail="Cabeçalho X-Filename ausente.")

    raw_bytes = await request.body()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Arquivo vazio.")
    if len(raw_bytes) > 40 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Arquivo excede o limite de 40 MB.")

    try:
        result = import_uploaded_bytes(
            filename=filename,
            raw_bytes=raw_bytes,
            index_source=_index_path_for(request),
            db_path=db_path,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"imported": result}


@app.post("/api/curator/password")
def api_curator_password(payload: CuratorPasswordPayload, request: Request) -> dict[str, bool]:
    db_path = _db_path_for(request)
    admin = require_admin(request, db_path=db_path)
    if payload.current_password:
        with db_session(db_path) as conn:
            row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (admin["id"],)).fetchone()
        if not row or not verify_password(payload.current_password, row["password_hash"]):
            raise HTTPException(status_code=400, detail="Senha atual incorreta.")
    update_curator_password(admin["id"], payload.new_password, db_path=db_path)
    return {"updated": True}


@app.get("/api/curator/export")
def api_curator_export(request: Request) -> dict[str, Any]:
    db_path = _db_path_for(request)
    require_admin(request, db_path=db_path)
    with db_session(db_path) as conn:
        sources = [dict(r) for r in conn.execute("SELECT * FROM curator_sources ORDER BY id DESC").fetchall()]
        documents = [dict(r) for r in conn.execute("SELECT * FROM curator_documents ORDER BY id DESC").fetchall()]
        telemetry = [dict(r) for r in conn.execute("SELECT * FROM telemetry_pages ORDER BY visits DESC").fetchall()]
    return {"sources": sources, "documents": documents, "telemetry": telemetry}


# ============================================================================
# Servir Assets Estáticos, PWA (Manifest + Service Worker) e SPA Editorial
# ============================================================================

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/manifest.webmanifest", include_in_schema=False)
def serve_manifest() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "manifest.webmanifest"), media_type="application/manifest+json")


@app.get("/sw.js", include_in_schema=False)
def serve_sw() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "sw.js"), media_type="application/javascript")


@app.get("/", include_in_schema=False)
def serve_home() -> FileResponse:
    return FileResponse(str(STATIC_DIR / "index.html"))
