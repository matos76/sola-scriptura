"""Serviço do Mapa Visual de Conexões Bíblicas (50.905+ referências cruzadas) e Estúdio Interlinear."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.database import db_session, normalize_text

# Mapeamento expandido de raízes portuguesas para lemas Hebraicos (AT) e Gregos (NT)
# Complementa a tabela lexicon do SQLite para análise interlinear palavra por palavra.
INTERLINEAR_ROOT_HINTS: dict[str, list[str]] = {
    "deus": ["H430", "G2316"],
    "senhor": ["H3068", "G2962"],
    "jehovah": ["H3068"],
    "espirito": ["H7307", "G4151"],
    "graca": ["G5485", "H2617"],
    "misericordia": ["H2617", "G5485"],
    "benignidade": ["H2617"],
    "amor": ["G26", "H2617"],
    "amou": ["G26"],
    "fe": ["G4102", "H530"],
    "crer": ["G4102"],
    "cre": ["G4102"],
    "fidelidade": ["H530", "G4102"],
    "verbo": ["G3056"],
    "palavra": ["G3056", "H1697"],
    "palavras": ["G3056", "H1697"],
    "paz": ["H7965", "G1515"],
    "justica": ["H6666", "G1343"],
    "justo": ["H6666", "G1343"],
    "justificacao": ["G1343"],
    "santo": ["H6918", "G40"],
    "santidade": ["H6918", "G40"],
    "alianca": ["H1285", "G1242"],
    "concerto": ["H1285", "G1242"],
    "pacto": ["H1285", "G1242"],
    "principio": ["H7225", "G746"],
    "criou": ["H1254"],
    "creou": ["H1254"],
    "ceus": ["H8064"],
    "ceu": ["H8064", "G3772"],
    "terra": ["H776"],
    "luz": ["H216", "G5457"],
    "vida": ["G2222", "H2416"],
    "verdade": ["G225", "H571"],
    "salvacao": ["G4991", "H3444"],
    "salvos": ["G4991"],
    "salvar": ["G4991"],
    "reino": ["G932", "H4438"],
    "igreja": ["G1577"],
    "evangelho": ["G2098"],
    "cristo": ["G5547"],
    "jesus": ["G2424"],
    "arrependimento": ["G3341"],
    "arrependei": ["G3341"],
    "gloria": ["H3519", "G1391"],
    "pecado": ["G266", "H2403"],
    "pecados": ["G266", "H2403"],
    "coracao": ["H3820", "G2588"],
    "lei": ["H8451", "G3551"],
    "sabedoria": ["H2451", "G4678"],
    "pastor": ["H7462", "G4166"],
    "cordeiro": ["G286"],
    "cruz": ["G4716"],
    "ressurreicao": ["G386"],
    "esperanca": ["G1680"],
    "comunhao": ["G2842"],
    "oracao": ["G4335"],
    "bencao": ["H1293", "G2129"],
    "bem-aventurado": ["H835", "G3107"],
    "bem-aventurados": ["H835", "G3107"],
}

PT_STOPWORDS = {
    "a", "as", "o", "os", "e", "ou", "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas",
    "por", "para", "com", "sem", "que", "se", "ao", "aos", "um", "uma", "uns", "umas", "ele", "ela",
    "eles", "elas", "meu", "teu", "seu", "sua", "nosso", "vosso", "nao", "mais", "mas", "pois", "como",
    "foi", "era", "sao", "ser", "esta", "este", "isto", "aquele", "aquela", "tudo", "todo", "toda",
    "porque", "entao", "tambem", "sobre", "ate", "entre", "desde", "assim", "pelo", "pela", "pelos",
    "pelas", "lhe", "lhes", "me", "te", "vos", "ti", "mim", "quem", "qual", "onde", "quando",
}


def build_bible_arc_graph(
    db_path: Path | None = None,
    scope: str = "ALL",
    book_id: int | None = None,
    min_links: int = 8,
) -> dict[str, Any]:
    """Agrega as 50.905+ referências cruzadas em uma matriz livro-a-livro para o Arco Canônico."""
    with db_session(db_path) as conn:
        books = [
            dict(r)
            for r in conn.execute(
                "SELECT id, name_pt, abbrev_pt, testament, category_pt, chapters FROM books ORDER BY id ASC"
            ).fetchall()
        ]
        book_map = {b["id"]: b for b in books}

        where_clauses = ["from_book != to_book"]
        params: list[Any] = []

        if book_id is not None:
            where_clauses.append("(from_book = ? OR to_book = ?)")
            params.extend([book_id, book_id])
            effective_min = 1
        else:
            effective_min = max(1, min_links)

        if scope == "OT_NT":
            where_clauses.append("((from_book <= 39 AND to_book >= 40) OR (from_book >= 40 AND to_book <= 39))")
        elif scope == "OT":
            where_clauses.append("(from_book <= 39 AND to_book <= 39)")
        elif scope == "NT":
            where_clauses.append("(from_book >= 40 AND to_book >= 40)")

        sql = f"""
            SELECT
                CASE WHEN from_book < to_book THEN from_book ELSE to_book END AS src,
                CASE WHEN from_book < to_book THEN to_book ELSE from_book END AS dst,
                COUNT(*) AS weight
            FROM cross_references
            WHERE {' AND '.join(where_clauses)}
            GROUP BY src, dst
            HAVING weight >= ?
            ORDER BY weight DESC
            LIMIT 260
        """
        params.append(effective_min)
        edges = [
            {
                "from_book": r["src"],
                "to_book": r["dst"],
                "from_name": book_map[r["src"]]["name_pt"],
                "to_name": book_map[r["dst"]]["name_pt"],
                "from_abbrev": book_map[r["src"]]["abbrev_pt"],
                "to_abbrev": book_map[r["dst"]]["abbrev_pt"],
                "cross_testament": (r["src"] <= 39 < r["dst"]),
                "weight": r["weight"],
            }
            for r in conn.execute(sql, params).fetchall()
            if r["src"] in book_map and r["dst"] in book_map
        ]

        # Contagem total de conexões por livro para dimensionar os nós
        counts_rows = conn.execute(
            """
            SELECT book_id, SUM(c) AS total FROM (
                SELECT from_book AS book_id, COUNT(*) AS c FROM cross_references GROUP BY from_book
                UNION ALL
                SELECT to_book AS book_id, COUNT(*) AS c FROM cross_references GROUP BY to_book
            ) GROUP BY book_id
            """
        ).fetchall()
        degree_map = {r["book_id"]: r["total"] for r in counts_rows}
        for b in books:
            b["connections"] = degree_map.get(b["id"], 0)

        total_xrefs = conn.execute("SELECT COUNT(*) FROM cross_references").fetchone()[0]
        ot_nt_total = conn.execute(
            "SELECT COUNT(*) FROM cross_references WHERE (from_book <= 39 AND to_book >= 40) OR (from_book >= 40 AND to_book <= 39)"
        ).fetchone()[0]

        sample_pairs: list[dict[str, Any]] = []
        if book_id is not None:
            default_ver_row = conn.execute(
                "SELECT code FROM bible_versions ORDER BY is_default DESC LIMIT 1"
            ).fetchone()
            ver = default_ver_row["code"] if default_ver_row else "ARC1911"
            pair_rows = conn.execute(
                """
                SELECT cr.from_book, cr.from_chapter, cr.from_verse,
                       cr.to_book, cr.to_chapter, cr.to_verse_start,
                       v1.text_plain AS from_text, v2.text_plain AS to_text
                FROM cross_references cr
                LEFT JOIN verses v1 ON v1.version_code = ? AND v1.book_id = cr.from_book
                                   AND v1.chapter = cr.from_chapter AND v1.verse = cr.from_verse
                LEFT JOIN verses v2 ON v2.version_code = ? AND v2.book_id = cr.to_book
                                   AND v2.chapter = cr.to_chapter AND v2.verse = cr.to_verse_start
                WHERE (cr.from_book = ? OR cr.to_book = ?) AND cr.from_book != cr.to_book
                LIMIT 12
                """,
                (ver, ver, book_id, book_id),
            ).fetchall()
            for pr in pair_rows:
                fb = book_map.get(pr["from_book"])
                tb = book_map.get(pr["to_book"])
                if not fb or not tb:
                    continue
                sample_pairs.append(
                    {
                        "from_book": pr["from_book"],
                        "from_chapter": pr["from_chapter"],
                        "from_verse": pr["from_verse"],
                        "from_ref": f"{fb['abbrev_pt']} {pr['from_chapter']}:{pr['from_verse']}",
                        "from_text": (pr["from_text"] or "")[:140],
                        "to_book": pr["to_book"],
                        "to_chapter": pr["to_chapter"],
                        "to_verse": pr["to_verse_start"],
                        "to_ref": f"{tb['abbrev_pt']} {pr['to_chapter']}:{pr['to_verse_start']}",
                        "to_text": (pr["to_text"] or "")[:140],
                    }
                )

    return {
        "total_cross_references": total_xrefs,
        "ot_nt_cross_references": ot_nt_total,
        "scope": scope,
        "book_id": book_id,
        "books": books,
        "edges": edges,
        "sample_pairs": sample_pairs,
    }


def build_chapter_web(
    book_id: int,
    chapter: int,
    version: str = "ARC1911",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Retorna a teia de conexões (saída e entrada) para um capítulo específico."""
    with db_session(db_path) as conn:
        book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if not book:
            return {"book": None, "chapter": chapter, "nodes": [], "links": []}
        books_map = {
            r["id"]: dict(r)
            for r in conn.execute("SELECT id, name_pt, abbrev_pt, testament FROM books").fetchall()
        }

        ver_exists = conn.execute("SELECT 1 FROM bible_versions WHERE code = ?", (version,)).fetchone()
        active_ver = version if ver_exists else "ARC1911"

        outgoing = conn.execute(
            """
            SELECT cr.from_verse, cr.to_book, cr.to_chapter, cr.to_verse_start,
                   v.text_plain AS target_text
            FROM cross_references cr
            LEFT JOIN verses v ON v.version_code = ? AND v.book_id = cr.to_book
                              AND v.chapter = cr.to_chapter AND v.verse = cr.to_verse_start
            WHERE cr.from_book = ? AND cr.from_chapter = ?
            ORDER BY cr.from_verse ASC
            LIMIT 48
            """,
            (active_ver, book_id, chapter),
        ).fetchall()

        incoming = conn.execute(
            """
            SELECT cr.to_verse_start AS local_verse, cr.from_book, cr.from_chapter, cr.from_verse,
                   v.text_plain AS source_text
            FROM cross_references cr
            LEFT JOIN verses v ON v.version_code = ? AND v.book_id = cr.from_book
                              AND v.chapter = cr.from_chapter AND v.verse = cr.from_verse
            WHERE cr.to_book = ? AND cr.to_chapter = ? AND NOT (cr.from_book = ? AND cr.from_chapter = ?)
            ORDER BY cr.to_verse_start ASC
            LIMIT 30
            """,
            (active_ver, book_id, chapter, book_id, chapter),
        ).fetchall()

        links: list[dict[str, Any]] = []
        seen: set[tuple[str, int, int, int, int]] = set()
        for r in outgoing:
            tb = books_map.get(r["to_book"])
            if not tb:
                continue
            key = ("out", r["from_verse"], r["to_book"], r["to_chapter"], r["to_verse_start"])
            if key in seen:
                continue
            seen.add(key)
            links.append(
                {
                    "direction": "outgoing",
                    "local_verse": r["from_verse"],
                    "target_book": r["to_book"],
                    "target_chapter": r["to_chapter"],
                    "target_verse": r["to_verse_start"],
                    "target_ref": f"{tb['abbrev_pt']} {r['to_chapter']}:{r['to_verse_start']}",
                    "target_testament": tb["testament"],
                    "excerpt": (r["target_text"] or "")[:150],
                }
            )
        for r in incoming:
            sb = books_map.get(r["from_book"])
            if not sb:
                continue
            key = ("in", r["local_verse"], r["from_book"], r["from_chapter"], r["from_verse"])
            if key in seen:
                continue
            seen.add(key)
            links.append(
                {
                    "direction": "incoming",
                    "local_verse": r["local_verse"],
                    "target_book": r["from_book"],
                    "target_chapter": r["from_chapter"],
                    "target_verse": r["from_verse"],
                    "target_ref": f"{sb['abbrev_pt']} {r['from_chapter']}:{r['from_verse']}",
                    "target_testament": sb["testament"],
                    "excerpt": (r["source_text"] or "")[:150],
                }
            )

    return {
        "book": dict(book),
        "chapter": chapter,
        "version": active_ver,
        "total_links": len(links),
        "links": links,
    }


def analyze_verse_interlinear(
    version: str,
    book_id: int,
    chapter: int,
    verse: int,
    db_path: Path | None = None,
) -> dict[str, Any] | None:
    """Produz análise interlinear palavra por palavra (Hebraico/Grego + Strong + contagem real na Bíblia)."""
    with db_session(db_path) as conn:
        book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        if not book:
            return None
        v_row = conn.execute(
            "SELECT text_plain, text_html FROM verses WHERE version_code = ? AND book_id = ? AND chapter = ? AND verse = ?",
            (version, book_id, chapter, verse),
        ).fetchone()
        if not v_row:
            return None

        testament_lang = "hebrew" if book["testament"] == "AT" else "greek"
        lex_rows = [dict(r) for r in conn.execute("SELECT * FROM lexicon").fetchall()]
        lex_by_strong = {r["strong_code"]: r for r in lex_rows}

        # Índice invertido por glosas/definições em português normalizado
        gloss_index: dict[str, list[dict[str, Any]]] = {}
        for entry in lex_rows:
            for tok in re.findall(r"[A-Za-zÀ-ÿ]+", normalize_text(entry["gloss_pt"])):
                if len(tok) >= 3 and tok not in PT_STOPWORDS:
                    gloss_index.setdefault(tok, []).append(entry)

        raw_tokens = re.findall(r"[A-Za-zÀ-ÿ-]+|[^\w\s]+", v_row["text_plain"])
        words: list[dict[str, Any]] = []
        matched_strongs: dict[str, dict[str, Any]] = {}
        freq_cache: dict[str, int] = {}

        for raw in raw_tokens:
            if not re.search(r"[A-Za-zÀ-ÿ]", raw):
                continue
            norm = normalize_text(raw)
            if not norm:
                continue

            lex_match: dict[str, Any] | None = None
            hint_codes = INTERLINEAR_ROOT_HINTS.get(norm)
            if hint_codes:
                # Prefere a língua original do testamento do versículo
                for code in hint_codes:
                    cand = lex_by_strong.get(code)
                    if cand and cand["language"] == testament_lang:
                        lex_match = cand
                        break
                if not lex_match:
                    for code in hint_codes:
                        if code in lex_by_strong:
                            lex_match = lex_by_strong[code]
                            break

            if not lex_match and norm in gloss_index:
                cands = gloss_index[norm]
                lex_match = next((c for c in cands if c["language"] == testament_lang), cands[0])

            # Frequência real do termo na Bíblia ARC 1911 (apenas palavras de conteúdo)
            bible_hits = 0
            if len(norm) >= 3 and norm not in PT_STOPWORDS:
                if norm not in freq_cache:
                    try:
                        cnt = conn.execute(
                            'SELECT COUNT(*) FROM verses_fts WHERE version_code = ? AND verses_fts MATCH ?',
                            (version, f'"{norm}"'),
                        ).fetchone()[0]
                        freq_cache[norm] = int(cnt)
                    except Exception:
                        freq_cache[norm] = 0
                bible_hits = freq_cache[norm]

            item: dict[str, Any] = {
                "surface": raw,
                "normalized": norm,
                "is_stopword": norm in PT_STOPWORDS or len(norm) < 3,
                "bible_occurrences": bible_hits,
                "lexicon": None,
            }
            if lex_match:
                item["lexicon"] = {
                    "strong_code": lex_match["strong_code"],
                    "lemma": lex_match["lemma"],
                    "transliteration": lex_match["transliteration"],
                    "language": lex_match["language"],
                    "pos": lex_match["pos"],
                    "gloss_pt": lex_match["gloss_pt"],
                    "definition_pt": lex_match["definition_pt"],
                    "occurrences": lex_match["occurrences"],
                }
                matched_strongs[lex_match["strong_code"]] = item["lexicon"]
            words.append(item)

        xref_count = conn.execute(
            "SELECT COUNT(*) FROM cross_references WHERE (from_book = ? AND from_chapter = ? AND from_verse = ?) "
            "OR (to_book = ? AND to_chapter = ? AND to_verse_start = ?)",
            (book_id, chapter, verse, book_id, chapter, verse),
        ).fetchone()[0]

    return {
        "reference": f"{book['name_pt']} {chapter}:{verse}",
        "book": dict(book),
        "chapter": chapter,
        "verse": verse,
        "version": version,
        "original_language": "Hebraico Bíblico (AT)" if testament_lang == "hebrew" else "Grego Koiné (NT)",
        "text_plain": v_row["text_plain"],
        "cross_references_count": xref_count,
        "words": words,
        "matched_roots": list(matched_strongs.values()),
    }
