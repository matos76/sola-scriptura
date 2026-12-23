"""Importador de módulos theWord (.ont, .ot, .nt e .twm SQLite) para o banco da plataforma."""

from __future__ import annotations

import html
import json
import re
import sqlite3
import tempfile
import zipfile
from pathlib import Path
from typing import Any

from app.database import db_session, init_db
from app.seed_data import BIBLE_BOOKS, seed_books

BOOK_MAP_PT = {b["id"]: b for b in BIBLE_BOOKS}

# Mapeamento padrão de 31.102 versículos (versificação KJV / theWord)
_VERSE_INDEX_CACHE: list[tuple[int, int, int]] | None = None

TAG_TS_RE = re.compile(r"<TS>(.*?)<Ts>", re.DOTALL)
TAG_TS2_RE = re.compile(r"<TS2>(.*?)<Ts>", re.DOTALL)
TAG_RF_RE = re.compile(r"<RF(?:\s+q=([^>\s]+))?>(.*?)<Rf>", re.DOTALL)
TAG_RX_RE = re.compile(r"<RX\s+(\d+)\.(\d+)\.(\d+)(?:-(\d+))?(?:\+(\d+))?(?:\s+q=([^>\s]+))?>")
TAG_FI_RE = re.compile(r"<FI>(.*?)<Fi>", re.DOTALL)
TAG_FONT_SMALL_RE = re.compile(r"<font\s+size=-1>(.*?)</font>", re.IGNORECASE | re.DOTALL)
TAG_FONT_ANY_RE = re.compile(r"</?font[^>]*>", re.IGNORECASE)
TAG_STRONG_RE = re.compile(r"<W([HG]\d+)>")
TAG_CM_RE = re.compile(r"<CM>", re.IGNORECASE)
TAG_SC_RE = re.compile(r"<sc>(.*?)</sc>", re.IGNORECASE | re.DOTALL)
TAG_HTML_STRIP_RE = re.compile(r"<[^>]+>")


def load_verse_index(index_source: Path | None = None) -> list[tuple[int, int, int]]:
    """Carrega o mapa de 31.102 versículos (book_id, chapter, verse) a partir de index.zip/index.ont ou da tabela books."""
    global _VERSE_INDEX_CACHE
    if _VERSE_INDEX_CACHE is not None and index_source is None:
        return _VERSE_INDEX_CACHE

    lines: list[str] = []
    if index_source and index_source.exists():
        if index_source.suffix.lower() == ".zip":
            with zipfile.ZipFile(index_source, "r") as zf:
                name = next((n for n in zf.namelist() if n.lower().endswith(".ont")), zf.namelist()[0])
                lines = zf.read(name).decode("utf-8-sig", errors="replace").splitlines()
        else:
            lines = index_source.read_text(encoding="utf-8-sig", errors="replace").splitlines()

    parsed: list[tuple[int, int, int]] = []
    for line in lines:
        parts = line.strip().split("|")
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            parsed.append((int(parts[0]), int(parts[1]), int(parts[2])))

    if len(parsed) == 31102:
        if index_source is None or _VERSE_INDEX_CACHE is None:
            _VERSE_INDEX_CACHE = parsed
        return parsed

    raise ValueError(f"Índice de versificação inválido ou ausente (esperado 31102, obtido {len(parsed)}).")


def sanitize_html(raw: str) -> str:
    """Remove tags e atributos potencialmente perigosos de HTML importado de módulos .twm."""
    if not raw:
        return ""
    cleaned = re.sub(r"(?is)<(script|style|iframe|object|embed|form)[^>]*>.*?</\1>", "", raw)
    cleaned = re.sub(r"(?i)\son\w+\s*=\s*(['\"]).*?\1", "", cleaned)
    cleaned = re.sub(r"(?i)javascript:", "", cleaned)
    return cleaned.strip()


def rtf_to_plain_and_html(raw: str) -> tuple[str, str]:
    """Converte conteúdo RTF ou HTML (usado em módulos .twm do theWord) em texto limpo e HTML seguro."""
    if not raw:
        return "", ""

    text = raw.strip()
    if text.startswith("{\\rtf"):
        # Decodifica sequências hex \'xx (Windows-1252) e unicode \uNNNN?
        def _decode_unicode(match: re.Match[str]) -> str:
            code = int(match.group(1))
            if code < 0:
                code += 65536
            return chr(code)

        text = re.sub(r"\\u(-?\d+)\??", _decode_unicode, text)
        text = re.sub(
            r"\\'([0-9a-fA-F]{2})",
            lambda m: bytes([int(m.group(1), 16)]).decode("cp1252", errors="replace"),
            text,
        )
        # Remove grupos de cabeçalho RTF (fonttbl, colortbl, stylesheet, info)
        text = re.sub(r"\{\\(?:fonttbl|colortbl|stylesheet|info|pict|\*\\)[^}]*\}", "", text)
        text = re.sub(r"\\par\b|\\line\b", "\n", text)
        text = re.sub(r"\\tab\b", " ", text)
        text = re.sub(r"\\[a-zA-Z]+-?\d* ?", "", text)
        text = text.replace("{", "").replace("}", "")
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        plain = "\n".join(lines)
        safe_html = "".join(f"<p>{html.escape(ln)}</p>" for ln in lines)
        return plain, safe_html

    safe_html = sanitize_html(text)
    plain = html.unescape(TAG_HTML_STRIP_RE.sub(" ", safe_html))
    plain = re.sub(r"\s+", " ", plain).strip()
    return plain, safe_html


def parse_ont_verse(raw_line: str) -> dict[str, Any]:
    """Faz o parsing completo de uma linha de versículo .ont do theWord."""
    heading = ""
    subheading = ""
    footnotes: list[dict[str, str]] = []
    crossrefs: list[dict[str, Any]] = []

    work = raw_line.strip()

    # 1. Títulos de seção <TS> e subtítulos <TS2>
    ts_matches = TAG_TS_RE.findall(work)
    if ts_matches:
        heading = " — ".join(TAG_HTML_STRIP_RE.sub("", m).strip() for m in ts_matches if m.strip())
        work = TAG_TS_RE.sub("", work)

    ts2_matches = TAG_TS2_RE.findall(work)
    if ts2_matches:
        subheading = " · ".join(TAG_HTML_STRIP_RE.sub("", m).strip() for m in ts2_matches if m.strip())
        work = TAG_TS2_RE.sub("", work)

    # 2. Notas de rodapé <RF q=a>...<Rf>
    rf_counter = 0

    def _extract_rf(match: re.Match[str]) -> str:
        nonlocal rf_counter
        rf_counter += 1
        marker = (match.group(1) or str(rf_counter)).strip()
        note_clean = TAG_HTML_STRIP_RE.sub("", match.group(2)).strip()
        idx = len(footnotes)
        footnotes.append({"marker": marker, "text": note_clean})
        return f"§§RF_{idx}_{marker}§§"

    work = TAG_RF_RE.sub(_extract_rf, work)

    # 3. Referências cruzadas <RX book.chap.verse(-end|+count) q=n>
    def _extract_rx(match: re.Match[str]) -> str:
        to_book = int(match.group(1))
        to_chap = int(match.group(2))
        to_v_start = int(match.group(3))
        if match.group(4):
            to_v_end = int(match.group(4))
        elif match.group(5):
            to_v_end = to_v_start + int(match.group(5))
        else:
            to_v_end = to_v_start
        book_info = BOOK_MAP_PT.get(to_book)
        label = (
            f"{book_info['abbrev_pt']} {to_chap}:{to_v_start}"
            + (f"-{to_v_end}" if to_v_end > to_v_start else "")
            if book_info
            else f"{to_book}.{to_chap}.{to_v_start}"
        )
        crossrefs.append(
            {
                "book_id": to_book,
                "chapter": to_chap,
                "verse_start": to_v_start,
                "verse_end": to_v_end,
                "label": label,
            }
        )
        return ""

    work = TAG_RX_RE.sub(_extract_rx, work)

    # 4. Códigos Strong <WHxxxx>/<WGxxxx>
    strongs = TAG_STRONG_RE.findall(work)
    work = TAG_STRONG_RE.sub("", work)

    # 5. Marcadores de formatação seguros (substitui por tokens antes de escapar HTML)
    work = TAG_CM_RE.sub(" ", work)
    work = TAG_FI_RE.sub(lambda m: f"§§EM_S§§{m.group(1)}§§EM_E§§", work)
    work = TAG_FONT_SMALL_RE.sub(lambda m: f"§§SC_S§§{m.group(1)}§§SC_E§§", work)
    work = TAG_SC_RE.sub(lambda m: f"§§SC_S§§{m.group(1)}§§SC_E§§", work)
    work = re.sub(r"<b>(.*?)</b>", lambda m: f"§§B_S§§{m.group(1)}§§B_E§§", work, flags=re.IGNORECASE | re.DOTALL)
    work = re.sub(r"<sup>(.*?)</sup>", lambda m: f"§§SUP_S§§{m.group(1)}§§SUP_E§§", work, flags=re.IGNORECASE | re.DOTALL)
    work = TAG_FONT_ANY_RE.sub("", work)
    work = TAG_HTML_STRIP_RE.sub("", work)

    # Escapa HTML residual do texto
    escaped = html.escape(work)

    # Reconstroi HTML seguro
    text_html = (
        escaped.replace("§§EM_S§§", "<em>")
        .replace("§§EM_E§§", "</em>")
        .replace("§§SC_S§§", '<span class="small-caps">')
        .replace("§§SC_E§§", "</span>")
        .replace("§§B_S§§", "<strong>")
        .replace("§§B_E§§", "</strong>")
        .replace("§§SUP_S§§", "<sup>")
        .replace("§§SUP_E§§", "</sup>")
    )

    # Substitui marcadores de nota de rodapé por botões interativos acessíveis
    text_html = re.sub(
        r"§§RF_(\d+)_([^§]+)§§",
        lambda m: (
            f'<button type="button" class="footnote-trigger" data-fn-index="{m.group(1)}" '
            f'aria-label="Nota de rodapé {html.escape(m.group(2))}">[{html.escape(m.group(2))}]</button>'
        ),
        text_html,
    )
    text_html = re.sub(r"\s+", " ", text_html).strip()

    # Texto plano limpo (para busca FTS5 e cópia)
    text_plain = re.sub(r"§§(?:EM_S|EM_E|SC_S|SC_E|B_S|B_E|SUP_S|SUP_E|RF_\d+_[^§]+)§§", "", work)
    text_plain = re.sub(r"\s+", " ", text_plain).strip()

    return {
        "heading": heading,
        "subheading": subheading,
        "text_plain": text_plain,
        "text_html": text_html,
        "footnotes": footnotes,
        "crossrefs": crossrefs,
        "strongs": strongs,
    }


def parse_ont_metadata(meta_lines: list[str], fallback_name: str) -> dict[str, str]:
    """Lê os metadados chave=valor do rodapé de um módulo .ont."""
    meta: dict[str, str] = {}
    current_key = ""
    for line in meta_lines:
        if "=" in line and not line.startswith(" ") and not current_key.endswith("\\"):
            key, val = line.split("=", 1)
            key = key.strip().lower()
            if re.match(r"^[a-z0-9_.]+$", key):
                meta[key] = val.strip()
                current_key = key
                continue
        if current_key and current_key in meta:
            meta[current_key] += "\n" + line

    short_title = re.sub(r"[^A-Za-z0-9_-]", "", meta.get("short.title", "").strip()) or re.sub(
        r"[^A-Za-z0-9_-]", "", fallback_name[:16].upper()
    )
    return {
        "code": short_title,
        "short_title": meta.get("short.title", short_title).strip() or short_title,
        "title": meta.get("title", meta.get("description", fallback_name)).strip() or fallback_name,
        "lang": meta.get("lang", "por").strip() or "por",
        "author": meta.get("author", "").strip(),
        "publish_date": meta.get("publish.date", "").strip(),
        "description": meta.get("description", "").strip(),
    }


def import_ont_file(
    ont_path: Path,
    index_source: Path | None = None,
    db_path: Path | None = None,
    version_code_override: str | None = None,
    is_default: bool = False,
    license_label: str = "Domínio Público",
) -> dict[str, Any]:
    """Importa um arquivo de Bíblia .ont do theWord para o banco SQLite + FTS5."""
    init_db(db_path)
    seed_books(db_path)
    verse_index = load_verse_index(index_source)

    raw_text = ont_path.read_text(encoding="utf-8-sig", errors="replace")
    all_lines = raw_text.splitlines()
    if len(all_lines) < 31102:
        raise ValueError(f"Arquivo .ont incompleto: possui {len(all_lines)} linhas (esperado >= 31102).")

    verse_lines = all_lines[:31102]
    meta_lines = all_lines[31102:]
    meta = parse_ont_metadata(meta_lines, ont_path.stem)
    code = version_code_override or meta["code"]

    verses_rows: list[tuple[Any, ...]] = []
    fts_rows: list[tuple[Any, ...]] = []
    xref_rows: list[tuple[Any, ...]] = []
    footnotes_total = 0

    for idx, line in enumerate(verse_lines):
        book_id, chapter, verse_num = verse_index[idx]
        parsed = parse_ont_verse(line)
        footnotes_total += len(parsed["footnotes"])
        verses_rows.append(
            (
                code,
                book_id,
                chapter,
                verse_num,
                parsed["heading"],
                parsed["subheading"],
                parsed["text_plain"],
                parsed["text_html"],
                json.dumps(parsed["footnotes"], ensure_ascii=False),
                json.dumps(parsed["crossrefs"], ensure_ascii=False),
            )
        )
        fts_rows.append(
            (
                parsed["text_plain"],
                parsed["heading"],
                code,
                book_id,
                chapter,
                verse_num,
            )
        )
        for xr in parsed["crossrefs"]:
            xref_rows.append(
                (
                    book_id,
                    chapter,
                    verse_num,
                    xr["book_id"],
                    xr["chapter"],
                    xr["verse_start"],
                    xr["verse_end"],
                    code,
                )
            )

    with db_session(db_path) as conn:
        if is_default:
            conn.execute("UPDATE bible_versions SET is_default = 0")

        conn.execute(
            """
            INSERT INTO bible_versions
                (code, short_title, title, lang, author, publish_date, description, license, is_default, verse_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET
                short_title=excluded.short_title,
                title=excluded.title,
                lang=excluded.lang,
                author=excluded.author,
                publish_date=excluded.publish_date,
                description=excluded.description,
                license=excluded.license,
                is_default=excluded.is_default,
                verse_count=excluded.verse_count
            """,
            (
                code,
                meta["short_title"],
                meta["title"],
                meta["lang"],
                meta["author"],
                meta["publish_date"],
                meta["description"],
                license_label,
                1 if is_default else 0,
                len(verses_rows),
            ),
        )

        # Limpa versão antiga antes de reimportar
        conn.execute("DELETE FROM verses WHERE version_code = ?", (code,))
        conn.execute("DELETE FROM verses_fts WHERE version_code = ?", (code,))
        conn.execute("DELETE FROM cross_references WHERE source_version = ?", (code,))

        conn.executemany(
            """
            INSERT INTO verses
                (version_code, book_id, chapter, verse, heading, subheading,
                 text_plain, text_html, footnotes_json, crossrefs_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            verses_rows,
        )
        conn.executemany(
            """
            INSERT INTO verses_fts
                (text_plain, heading, version_code, book_id, chapter, verse)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            fts_rows,
        )
        if xref_rows:
            conn.executemany(
                """
                INSERT INTO cross_references
                    (from_book, from_chapter, from_verse, to_book, to_chapter,
                     to_verse_start, to_verse_end, source_version)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                xref_rows,
            )

    return {
        "code": code,
        "title": meta["title"],
        "verses": len(verses_rows),
        "footnotes": footnotes_total,
        "cross_references": len(xref_rows),
    }


def _detect_twm_type(filename: str, config: dict[str, str], tables: set[str]) -> str:
    lower = filename.lower()
    if ".cmt." in lower or config.get("type") == "2" or "bible_refs" in tables:
        return "commentary"
    if ".dct." in lower or config.get("type") == "1":
        return "dictionary"
    return "book"


def import_twm_file(
    twm_path: Path,
    db_path: Path | None = None,
    license_label: str = "Módulo Importado pelo Usuário",
) -> dict[str, Any]:
    """Importa módulos não-criptografados .twm (SQLite 3: comentários, dicionários, livros) do theWord."""
    if twm_path.suffix.lower().endswith("x"):
        raise ValueError("Módulos criptografados (.twmx/.ontx) não são suportados por proteção de direitos autorais.")

    init_db(db_path)
    src = sqlite3.connect(str(twm_path))
    src.row_factory = sqlite3.Row
    try:
        tables = {
            row["name"].lower()
            for row in src.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        if "topics" not in tables or "content" not in tables:
            raise ValueError("Arquivo .twm inválido: tabelas 'topics' e 'content' não encontradas.")

        config: dict[str, str] = {}
        if "config" in tables:
            for row in src.execute("SELECT name, value FROM config").fetchall():
                config[str(row["name"]).lower()] = str(row["value"] or "")

        mod_type = _detect_twm_type(twm_path.name, config, tables)
        code = re.sub(r"[^A-Za-z0-9_-]", "_", (config.get("abbrev") or twm_path.stem.split(".")[0]).upper())[:24]
        title = config.get("title") or twm_path.stem
        author = config.get("author", "")
        lang = config.get("lang", "por")
        description = config.get("description", "")

        # Lê entradas combinando topics + content (+ bible_refs se comentário)
        topic_cols = {r["name"].lower() for r in src.execute("PRAGMA table_info(topics)").fetchall()}
        content_cols = {r["name"].lower() for r in src.execute("PRAGMA table_info(content)").fetchall()}
        data_col = "data" if "data" in content_cols else "data2"

        entries: list[dict[str, Any]] = []
        if mod_type == "commentary" and "bible_refs" in tables:
            rows = src.execute(
                f"""
                SELECT t.id, t.subject, r.bi, r.ci, r.fvi, r.tvi, c.{data_col} AS body
                FROM topics t
                JOIN content c ON c.topic_id = t.id
                LEFT JOIN bible_refs r ON r.topic_id = t.id
                """
            ).fetchall()
            for row in rows:
                body_val = row["body"]
                if isinstance(body_val, bytes):
                    body_str = body_val.decode("utf-8", errors="replace")
                else:
                    body_str = str(body_val or "")
                plain, safe_html = rtf_to_plain_and_html(body_str)
                if not plain:
                    continue
                entries.append(
                    {
                        "title": str(row["subject"] or title),
                        "book_id": row["bi"],
                        "chapter": row["ci"],
                        "verse_start": row["fvi"],
                        "verse_end": row["tvi"] or row["fvi"],
                        "content_html": safe_html,
                        "content_plain": plain,
                        "tags": f"{mod_type},{title}",
                    }
                )
        else:
            subject_col = "subject" if "subject" in topic_cols else "title"
            rows = src.execute(
                f"""
                SELECT t.id, t.{subject_col} AS subject, c.{data_col} AS body
                FROM topics t
                JOIN content c ON c.topic_id = t.id
                """
            ).fetchall()
            for row in rows:
                body_val = row["body"]
                if isinstance(body_val, bytes):
                    body_str = body_val.decode("utf-8", errors="replace")
                else:
                    body_str = str(body_val or "")
                plain, safe_html = rtf_to_plain_and_html(body_str)
                if not plain:
                    continue
                entries.append(
                    {
                        "title": str(row["subject"] or "Verbete"),
                        "book_id": None,
                        "chapter": None,
                        "verse_start": None,
                        "verse_end": None,
                        "content_html": safe_html,
                        "content_plain": plain,
                        "tags": f"{mod_type},{title}",
                    }
                )
    finally:
        src.close()

    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO modules (code, title, module_type, lang, author, description, license, source_file, entry_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET
                title=excluded.title,
                module_type=excluded.module_type,
                lang=excluded.lang,
                author=excluded.author,
                description=excluded.description,
                license=excluded.license,
                source_file=excluded.source_file,
                entry_count=excluded.entry_count
            """,
            (code, title, mod_type, lang, author, description, license_label, twm_path.name, len(entries)),
        )
        conn.execute("DELETE FROM module_entries WHERE module_code = ?", (code,))
        conn.execute("DELETE FROM module_entries_fts WHERE module_code = ?", (code,))

        for entry in entries:
            cur = conn.execute(
                """
                INSERT INTO module_entries
                    (module_code, title, book_id, chapter, verse_start, verse_end, content_html, content_plain, tags)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    code,
                    entry["title"],
                    entry["book_id"],
                    entry["chapter"],
                    entry["verse_start"],
                    entry["verse_end"],
                    entry["content_html"],
                    entry["content_plain"],
                    entry["tags"],
                ),
            )
            conn.execute(
                """
                INSERT INTO module_entries_fts (title, content_plain, tags, entry_id, module_code)
                VALUES (?, ?, ?, ?, ?)
                """,
                (entry["title"], entry["content_plain"], entry["tags"], cur.lastrowid, code),
            )

    return {
        "code": code,
        "title": title,
        "module_type": mod_type,
        "entries": len(entries),
    }


def import_uploaded_bytes(
    filename: str,
    raw_bytes: bytes,
    index_source: Path | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Importa bytes enviados via interface web (.ont ou .twm)."""
    lower = filename.lower()
    if lower.endswith(("ontx", "ntx", "otx", "twmx")):
        raise ValueError("Arquivos criptografados (.ontx/.twmx) não podem ser importados.")
    if not (lower.endswith(".ont") or lower.endswith(".twm")):
        raise ValueError("Formato não suportado. Envie arquivos .ont (Bíblia) ou .twm (Comentário/Dicionário/Livro).")

    with tempfile.NamedTemporaryFile(suffix=Path(filename).suffix, delete=False) as tmp:
        tmp.write(raw_bytes)
        tmp_path = Path(tmp.name)

    try:
        # Preserva nome amigável criando symlink ou passando stem
        if lower.endswith(".ont"):
            code_guess = re.sub(r"[^A-Za-z0-9_-]", "", Path(filename).stem[:14].upper()) or "MODULO"
            return import_ont_file(
                tmp_path,
                index_source=index_source,
                db_path=db_path,
                version_code_override=code_guess,
                license_label="Importado pelo Usuário",
            )
        return import_twm_file(tmp_path, db_path=db_path)
    finally:
        tmp_path.unlink(missing_ok=True)
