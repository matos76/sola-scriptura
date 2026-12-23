"""Motor RAG Privado do Curador (PDF, DOCX, EPUB, TXT, MD) com busca híbrida FTS5 + TF-IDF.

Princípio inviolável de privacidade:
- Documentos e chunks ingeridos aqui permanecem estritamente no servidor (área do Curador).
- Nas respostas públicas ou para estudantes, o motor sintetiza apenas conteúdo bíblico e
  princípios teológicos, JAMAIS revelando nomes de arquivos, URLs ou pastas pessoais do Curador.
"""

from __future__ import annotations

import io
import json
import math
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib
from collections import Counter
from html import unescape
from pathlib import Path
from typing import Any

from app.database import build_fts_query, db_session, normalize_text

STOPWORDS_RAG = {
    "a", "as", "o", "os", "e", "ou", "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas",
    "por", "para", "com", "sem", "que", "se", "ao", "aos", "um", "uma", "uns", "umas", "nao", "mais",
    "mas", "pois", "como", "foi", "era", "sao", "ser", "esta", "este", "isto", "seu", "sua", "seus",
    "suas", "nosso", "nossa", "sobre", "entre", "pelo", "pela", "pelos", "pelas", "tambem", "muito",
    "muitos", "pode", "podem", "quando", "onde", "qual", "quais", "todo", "toda", "todos", "todas",
    "the", "and", "of", "to", "in", "is", "for", "that", "with", "on", "as", "by", "from", "are",
}


# ============================================================================
# 1. Extratores Pure-Python (Zero dependências externas): TXT, MD, DOCX, EPUB, PDF
# ============================================================================


def _extract_txt_md(raw_bytes: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return raw_bytes.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw_bytes.decode("utf-8", errors="ignore")


def _extract_docx(raw_bytes: bytes) -> str:
    paragraphs: list[str] = []
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        xml_names = [n for n in zf.namelist() if n.startswith("word/") and n.endswith(".xml") and ("document" in n or "footnotes" in n)]
        for name in sorted(xml_names):
            try:
                root = ET.fromstring(zf.read(name))
            except ET.ParseError:
                continue
            for p in root.iter():
                if p.tag.endswith("}p") or p.tag == "p":
                    texts = [t.text for t in p.iter() if (t.tag.endswith("}t") or t.tag == "t") and t.text]
                    line = "".join(texts).strip()
                    if line:
                        paragraphs.append(line)
    return "\n\n".join(paragraphs)


def _strip_html(html_text: str) -> str:
    cleaned = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html_text)
    cleaned = re.sub(r"(?i)</(p|div|h[1-6]|li|br|tr)>", "\n", cleaned)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = unescape(cleaned)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in cleaned.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _extract_epub(raw_bytes: bytes) -> str:
    sections: list[str] = []
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        html_files = [
            n for n in sorted(zf.namelist())
            if n.lower().endswith((".xhtml", ".html", ".htm")) and not n.startswith("__MACOSX/")
        ]
        for name in html_files:
            try:
                raw_html = zf.read(name).decode("utf-8", errors="ignore")
            except Exception:
                continue
            text = _strip_html(raw_html)
            if len(text) > 20:
                sections.append(text)
    return "\n\n".join(sections)


def _unescape_pdf_string(s: bytes) -> str:
    # Remove parênteses externos se houver e decodifica escapes básicos do PDF
    out = bytearray()
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch == 0x5C and i + 1 < n:  # backslash
            nxt = s[i + 1]
            if nxt == ord("n"):
                out.append(0x0A)
                i += 2
            elif nxt == ord("r"):
                out.append(0x0D)
                i += 2
            elif nxt == ord("t"):
                out.append(0x09)
                i += 2
            elif nxt in (ord("("), ord(")"), ord("\\")):
                out.append(nxt)
                i += 2
            elif 48 <= nxt <= 55:  # octal \ddd
                oct_digits = s[i + 1 : i + 4]
                m = re.match(rb"[0-7]{1,3}", oct_digits)
                if m:
                    out.append(int(m.group(0), 8) & 0xFF)
                    i += 1 + len(m.group(0))
                else:
                    i += 2
            else:
                out.append(nxt)
                i += 2
        else:
            out.append(ch)
            i += 1

    raw = bytes(out)
    if raw.startswith(b"\xfe\xff"):
        return raw[2:].decode("utf-16-be", errors="ignore")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="ignore")


def _extract_pdf_text_ops(stream_bytes: bytes) -> list[str]:
    pieces: list[str] = []
    # Captura literais (texto) seguidos por Tj ou ' e arrays [(texto) -10 (texto)] TJ
    for m in re.finditer(rb"\[(.*?)\]\s*TJ|\(((?:\\.|[^\\()])*)\)\s*(?:Tj|')", stream_bytes, re.DOTALL):
        if m.group(1) is not None:
            inner = m.group(1)
            parts = [_unescape_pdf_string(sm.group(1)) for sm in re.finditer(rb"\(((?:\\.|[^\\()])*)\)", inner, re.DOTALL)]
            joined = "".join(parts).strip()
            if joined:
                pieces.append(joined)
        elif m.group(2) is not None:
            txt = _unescape_pdf_string(m.group(2)).strip()
            if txt:
                pieces.append(txt)
    return pieces


def _extract_pdf(raw_bytes: bytes) -> str:
    """Extrator pure-Python de PDF (FlateDecode + operadores Tj/TJ)."""
    if not raw_bytes.lstrip().startswith(b"%PDF"):
        raise ValueError("Arquivo PDF inválido.")

    collected: list[str] = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw_bytes, re.DOTALL):
        blob = match.group(1)
        data = blob
        try:
            data = zlib.decompress(blob)
        except zlib.error:
            try:
                data = zlib.decompress(blob, -zlib.MAX_WBITS)
            except zlib.error:
                data = blob
        if b"Tj" in data or b"TJ" in data or b"BT" in data:
            collected.extend(_extract_pdf_text_ops(data))

    if not collected:
        # Fallback: busca direta fora de streams comprimidos
        collected.extend(_extract_pdf_text_ops(raw_bytes))

    text = "\n".join(collected)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def extract_document_text(filename: str, raw_bytes: bytes) -> tuple[str, str]:
    """Extrai texto plano de PDF, DOCX, EPUB, TXT ou MD. Retorna (doc_type, text)."""
    ext = Path(filename).suffix.lower()
    if ext in (".txt", ".md"):
        doc_type = ext.lstrip(".")
        text = _extract_txt_md(raw_bytes)
    elif ext == ".docx":
        doc_type = "docx"
        text = _extract_docx(raw_bytes)
    elif ext == ".epub":
        doc_type = "epub"
        text = _extract_epub(raw_bytes)
    elif ext == ".pdf":
        doc_type = "pdf"
        text = _extract_pdf(raw_bytes)
    else:
        raise ValueError("Formato não suportado para RAG. Envie .pdf, .docx, .epub, .txt ou .md.")

    cleaned = re.sub(r"\r\n?", "\n", text or "")
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    if len(cleaned) < 20:
        raise ValueError(
            "Não foi possível extrair texto legível suficiente deste arquivo (verifique se o PDF não é apenas imagem escaneada)."
        )
    return doc_type, cleaned


# ============================================================================
# 2. Chunking Inteligente & Indexação Híbrida (SQLite FTS5 + Vetor TF)
# ============================================================================


def _tokenize_rag(text: str) -> list[str]:
    norm = normalize_text(text)
    return [tok for tok in re.findall(r"[a-z0-9]{3,}", norm) if tok not in STOPWORDS_RAG]


def _chunk_text(text: str, max_chars: int = 720, overlap: int = 110) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    chunks: list[str] = []
    buf = ""
    for para in paragraphs:
        if len(buf) + len(para) + 2 <= max_chars:
            buf = f"{buf}\n\n{para}".strip()
        else:
            if buf:
                chunks.append(buf)
                tail = buf[-overlap:].strip()
                buf = f"{tail} {para}".strip() if len(para) < max_chars else para
            else:
                buf = para
            while len(buf) > max_chars:
                cut = buf.rfind(" ", int(max_chars * 0.7), max_chars)
                if cut == -1:
                    cut = max_chars
                chunks.append(buf[:cut].strip())
                buf = buf[max(0, cut - overlap) :].strip()
    if buf:
        chunks.append(buf)
    return chunks[:400]  # limite de segurança por documento


def ingest_private_document(
    filename: str,
    raw_bytes: bytes,
    title: str = "",
    category: str = "Acervo Privado",
    directive: str = "",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Ingere um documento privado (PDF/DOCX/EPUB/TXT/MD) no índice RAG privado do Curador."""
    doc_type, text = extract_document_text(filename, raw_bytes)
    chunks = _chunk_text(text)
    clean_title = title.strip() or Path(filename).stem.replace("_", " ").replace("-", " ").strip()

    with db_session(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO curator_documents (title, filename, doc_type, category, directive, chunk_count, char_count)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (clean_title, Path(filename).name, doc_type, category.strip() or "Acervo Privado", directive.strip(), len(chunks), len(text)),
        )
        doc_id = int(cur.lastrowid)

        for idx, chunk in enumerate(chunks):
            tok_counts = Counter(_tokenize_rag(chunk))
            top_tokens = dict(tok_counts.most_common(45))
            c_cur = conn.execute(
                "INSERT INTO curator_rag_chunks (doc_id, chunk_index, content, tokens_json) VALUES (?, ?, ?, ?)",
                (doc_id, idx, chunk, json.dumps(top_tokens, ensure_ascii=False)),
            )
            chunk_id = int(c_cur.lastrowid)
            conn.execute(
                "INSERT INTO curator_rag_fts (content, chunk_id, doc_id) VALUES (?, ?, ?)",
                (chunk, chunk_id, doc_id),
            )

        row = conn.execute("SELECT * FROM curator_documents WHERE id = ?", (doc_id,)).fetchone()
    return dict(row)


def delete_private_document(doc_id: int, db_path: Path | None = None) -> None:
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM curator_rag_fts WHERE doc_id = ?", (doc_id,))
        conn.execute("DELETE FROM curator_documents WHERE id = ?", (doc_id,))


def _cosine_tf_similarity(q_tokens: Counter[str], chunk_tokens: dict[str, int]) -> float:
    if not q_tokens or not chunk_tokens:
        return 0.0
    dot = sum(q_tokens[t] * chunk_tokens.get(t, 0) for t in q_tokens)
    if dot == 0:
        return 0.0
    q_norm = math.sqrt(sum(v * v for v in q_tokens.values()))
    c_norm = math.sqrt(sum(v * v for v in chunk_tokens.values()))
    return dot / max(1e-9, q_norm * c_norm)


def retrieve_private_rag_context(
    query: str,
    db_path: Path | None = None,
    limit: int = 4,
) -> list[dict[str, Any]]:
    """Recupera trechos relevantes do acervo privado via busca híbrida (FTS5 + Cosine TF).

    Apenas o conteúdo sintetizável e a diretriz interna são retornados ao motor de IA;
    nomes de arquivos e URLs NUNCA são expostos ao usuário final.
    """
    q_tokens = Counter(_tokenize_rag(query))
    fts_q = build_fts_query(query)
    if not q_tokens and not fts_q:
        return []

    candidates: dict[int, dict[str, Any]] = {}
    with db_session(db_path) as conn:
        if fts_q:
            # Consulta OR para maior recall semântico em perguntas teológicas longas
            or_tokens = [f'"{tok}"*' for tok in list(q_tokens.keys())[:8]]
            match_expr = " OR ".join(or_tokens) if or_tokens else fts_q
            try:
                rows = conn.execute(
                    """
                    SELECT c.id, c.content, c.tokens_json, d.category, d.directive
                    FROM curator_rag_fts f
                    JOIN curator_rag_chunks c ON c.id = f.chunk_id
                    JOIN curator_documents d ON d.id = c.doc_id
                    WHERE curator_rag_fts MATCH ?
                    ORDER BY bm25(curator_rag_fts)
                    LIMIT 25
                    """,
                    (match_expr,),
                ).fetchall()
                for rank, r in enumerate(rows):
                    candidates[r["id"]] = {
                        "content": r["content"],
                        "tokens": json.loads(r["tokens_json"] or "{}"),
                        "category": r["category"],
                        "directive": r["directive"],
                        "fts_bonus": 1.0 / (rank + 2),
                    }
            except Exception:
                pass

        # Complementa com varredura vetorial leve caso existam poucos documentos ainda sem match exato
        if len(candidates) < limit:
            extra_rows = conn.execute(
                """
                SELECT c.id, c.content, c.tokens_json, d.category, d.directive
                FROM curator_rag_chunks c
                JOIN curator_documents d ON d.id = c.doc_id
                LIMIT 120
                """
            ).fetchall()
            for r in extra_rows:
                if r["id"] not in candidates:
                    candidates[r["id"]] = {
                        "content": r["content"],
                        "tokens": json.loads(r["tokens_json"] or "{}"),
                        "category": r["category"],
                        "directive": r["directive"],
                        "fts_bonus": 0.0,
                    }

    scored: list[tuple[float, dict[str, Any]]] = []
    for item in candidates.values():
        sim = _cosine_tf_similarity(q_tokens, item["tokens"])
        score = sim * 2.0 + item["fts_bonus"]
        if score > 0.08:
            scored.append((score, item))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [
        {
            "score": round(sc, 3),
            "excerpt": it["content"][:520],
            "category": it["category"],
            "directive": it["directive"],
        }
        for sc, it in scored[:limit]
    ]
