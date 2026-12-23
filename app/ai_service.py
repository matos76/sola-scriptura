"""Serviço de síntese exegética e homilética server-side (Gemini API opcional + fallback local FTS5)."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from app.database import DEFAULT_DB_PATH, build_fts_query, db_session, normalize_text
from app.rag_service import retrieve_private_rag_context

REF_PATTERN = re.compile(
    r"^(?:s[aã]o\s+)?([1-3]?\s*[A-Za-zÀ-ÿ]+(?:\s+[A-Za-zÀ-ÿ]+)*)\s+(\d+)(?:[:.](\d+)(?:\s*[-–]\s*(\d+))?)?",
    re.IGNORECASE,
)


def parse_passage_reference(passage: str, conn: Any) -> dict[str, Any] | None:
    """Resolve uma referência textual (ex.: 'Efésios 2:1-10', 'João 1:1-8') contra a tabela books."""
    cleaned = (passage or "").strip()
    if not cleaned:
        return None
    m = REF_PATTERN.match(cleaned)
    if not m:
        return None

    raw_book = normalize_text(m.group(1))
    chapter = int(m.group(2))
    v_start = int(m.group(3)) if m.group(3) else 1
    v_end = int(m.group(4)) if m.group(4) else (v_start if m.group(3) else 12)

    books = conn.execute("SELECT id, name_pt, abbrev_pt, name_en, testament, category_pt, chapters FROM books").fetchall()
    matched = None
    for b in books:
        names = [normalize_text(b["name_pt"]), normalize_text(b["abbrev_pt"]), normalize_text(b["name_en"])]
        if raw_book in names or any(n.startswith(raw_book) for n in names if len(raw_book) >= 2):
            matched = dict(b)
            break

    if not matched or chapter < 1 or chapter > matched["chapters"]:
        return None

    return {
        "book": matched,
        "chapter": chapter,
        "verse_start": max(1, v_start),
        "verse_end": max(v_start, min(v_end, v_start + 24)),
    }


def _collect_local_context(passage: str, theme: str, db_path: Path | None = None) -> dict[str, Any]:
    """Extrai contexto bíblico real do SQLite (ARC 1911, refs cruzadas, comentários, léxico, diretrizes ocultas)."""
    with db_session(db_path) as conn:
        ver_row = conn.execute("SELECT code FROM bible_versions ORDER BY is_default DESC LIMIT 1").fetchone()
        version = ver_row["code"] if ver_row else "ARC1911"

        parsed = parse_passage_reference(passage, conn)
        verses: list[dict[str, Any]] = []
        xrefs: list[str] = []
        commentaries: list[dict[str, Any]] = []

        if parsed:
            b = parsed["book"]
            rows = conn.execute(
                """
                SELECT verse, heading, text_plain, crossrefs_json
                FROM verses
                WHERE version_code = ? AND book_id = ? AND chapter = ? AND verse BETWEEN ? AND ?
                ORDER BY verse ASC
                """,
                (version, b["id"], parsed["chapter"], parsed["verse_start"], parsed["verse_end"]),
            ).fetchall()
            for r in rows:
                verses.append({"verse": r["verse"], "heading": r["heading"], "text": r["text_plain"]})
                for xr in json.loads(r["crossrefs_json"])[:3]:
                    if xr["label"] not in xrefs and len(xrefs) < 10:
                        xrefs.append(xr["label"])

            c_rows = conn.execute(
                """
                SELECT e.title, e.content_plain, m.title AS module_title
                FROM module_entries e JOIN modules m ON m.code = e.module_code
                WHERE e.book_id = ? AND e.chapter = ?
                  AND e.verse_start <= ? AND COALESCE(e.verse_end, e.verse_start) >= ?
                LIMIT 4
                """,
                (b["id"], parsed["chapter"], parsed["verse_end"], parsed["verse_start"]),
            ).fetchall()
            commentaries = [dict(r) for r in c_rows]

        fts_q = build_fts_query(f"{theme} {passage}")
        lex_terms: list[dict[str, Any]] = []
        topic_matches: list[dict[str, Any]] = []
        if fts_q:
            lex_terms = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT l.strong_code, l.lemma, l.transliteration, l.gloss_pt, l.definition_pt
                    FROM lexicon_fts f JOIN lexicon l ON l.id = f.lexicon_id
                    WHERE lexicon_fts MATCH ? LIMIT 4
                    """,
                    (fts_q,),
                ).fetchall()
            ]
            topic_matches = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT t.title, t.summary
                    FROM topics_fts f JOIN topics t ON t.id = f.topic_id
                    WHERE topics_fts MATCH ? LIMIT 2
                    """,
                    (fts_q,),
                ).fetchall()
            ]

        if not lex_terms:
            # Fallback para termos clássicos relevantes ao testamento da passagem
            lang_pref = "hebrew" if (parsed and parsed["book"]["testament"] == "AT") else "greek"
            lex_terms = [
                dict(r)
                for r in conn.execute(
                    "SELECT strong_code, lemma, transliteration, gloss_pt, definition_pt FROM lexicon WHERE language = ? ORDER BY occurrences DESC LIMIT 3",
                    (lang_pref,),
                ).fetchall()
            ]

        # Diretrizes internas do curador (NUNCA devolvidas ao usuário final)
        directives = [
            r["directive"]
            for r in conn.execute("SELECT directive FROM curator_sources WHERE directive != '' LIMIT 5").fetchall()
        ]

    rag_chunks = retrieve_private_rag_context(f"{passage} {theme}", db_path=db_path, limit=3)

    return {
        "version": version,
        "parsed": parsed,
        "verses": verses,
        "xrefs": xrefs,
        "commentaries": commentaries,
        "lexicon": lex_terms,
        "topics": topic_matches,
        "directives": directives,
        "rag_chunks": rag_chunks,
    }


def _call_gemini_json(prompt: str, system_instruction: str) -> dict[str, Any] | None:
    """Chama a API Gemini no servidor somente se GEMINI_API_KEY estiver configurada."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "systemInstruction": {"parts": [{"text": system_instruction}]},
        "generationConfig": {"responseMimeType": "application/json"},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            text = re.sub(r"^```json\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE)
            return json.loads(text)
    except Exception:
        return None


def generate_study_outline(
    passage: str,
    theme: str,
    level: str = "Estudo Exegético & Indutivo",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Gera estudo bíblico estruturado (Gemini server-side se configurado, ou motor local FTS5/ARC1911)."""
    ctx = _collect_local_context(passage, theme, db_path=db_path)
    subject = " — ".join(p for p in [passage.strip(), theme.strip()] if p) or "Estudo Bíblico"

    verses_excerpt = "\n".join(f"{v['verse']}. {v['text']}" for v in ctx["verses"][:10])
    directives_txt = "\n".join(f"- {d}" for d in ctx["directives"])
    system_prompt = (
        "Você é um professor sênior de Exegese Bíblica (Método Histórico-Gramatical) do Sola Scriptura. "
        "Responda em JSON com chaves: title, passage, theme, blocks (array de {type, content}). "
        "Jamais cite URLs internas, pastas do Google Drive ou nomes de softwares de terceiros.\n"
        + (f"Diretrizes internas:\n{directives_txt}" if directives_txt else "")
    )
    user_prompt = (
        f"Elabore um estudo bíblico no formato '{level}' sobre Passagem: '{passage}' | Tema: '{theme}'.\n"
        f"Texto bíblico de base:\n{verses_excerpt or '(selecionar textos centrais do tema)'}\n"
        "Inclua 4 blocos: Contexto Histórico-Literário, Análise Lexical (Hebraico / Grego), "
        "Teologia Bíblica & Conexões, Aplicação Prática & Perguntas para Debate."
    )

    ai_json = _call_gemini_json(user_prompt, system_prompt)
    if ai_json and isinstance(ai_json.get("blocks"), list) and ai_json["blocks"]:
        return {
            "engine": "gemini",
            "title": str(ai_json.get("title") or subject),
            "passage": str(ai_json.get("passage") or passage),
            "theme": str(ai_json.get("theme") or theme),
            "blocks": [
                {"id": f"b-{i+1}", "type": str(b.get("type", f"Seção {i+1}")), "content": str(b.get("content", ""))}
                for i, b in enumerate(ai_json["blocks"])
            ],
        }

    # Motor Local Exegético fundamentado na ARC 1911 + Referências + Comentários + Léxico
    parsed = ctx["parsed"]
    if parsed:
        b = parsed["book"]
        book_context = (
            f"O livro de {b['name_pt']} integra a seção '{b['category_pt']}' do "
            f"{'Antigo' if b['testament'] == 'AT' else 'Novo'} Testamento ({b['chapters']} capítulos). "
            f"A perícope de {b['name_pt']} {parsed['chapter']}:{parsed['verse_start']}"
            + (f"–{parsed['verse_end']}" if parsed["verse_end"] > parsed["verse_start"] else "")
            + f" deve ser lida em sua unidade literária ({level})."
        )
    else:
        book_context = (
            f"Este estudo temático ('{theme or subject}') percorre a revelação progressiva das Escrituras "
            f"no formato {level}, observando contexto histórico, gênero literário e harmonia canônica."
        )

    if ctx["verses"]:
        sample_lines = "\n".join(f"• v.{v['verse']}: {v['text']}" for v in ctx["verses"][:4])
        context_block = f"{book_context}\n\nTrecho em análise ({ctx['version']}):\n{sample_lines}"
    else:
        context_block = book_context

    lex_lines = [
        f"• {l['lemma']} ({l['transliteration']} — {l['strong_code']}): {l['gloss_pt']}. {l['definition_pt']}"
        for l in ctx["lexicon"]
    ]
    lexical_block = "\n".join(lex_lines)

    theology_parts = []
    if ctx["commentaries"]:
        theology_parts.append(ctx["commentaries"][0]["content_plain"])
    if ctx["topics"]:
        theology_parts.append(f"Eixo doutrinário relacionado ({ctx['topics'][0]['title']}): {ctx['topics'][0]['summary']}")
    if ctx["xrefs"]:
        theology_parts.append(f"Referências cruzadas diretas para comparação: {', '.join(ctx['xrefs'])}.")
    if not theology_parts:
        theology_parts.append(
            "Observe como esta passagem revela o caráter santo e gracioso de Deus e aponta organicamente "
            "para a obra redentora de Cristo no centro da história da salvação."
        )

    app_block = (
        f"1. O que esta passagem ({passage or theme}) revela sobre o caráter de Deus e Sua fidelidade?\n"
        "2. Que atitude de fé, arrependimento ou serviço prático o texto exige de nós esta semana?\n"
        "3. Como compartilhar a verdade central deste estudo com clareza e amor na comunidade cristã?"
    )

    return {
        "engine": "local-fts5",
        "title": f"{theme} ({passage})" if (theme and passage) else (theme or f"Estudo Exegético: {passage}"),
        "passage": passage or (f"{parsed['book']['name_pt']} {parsed['chapter']}" if parsed else "Escrituras Sagradas"),
        "theme": theme or (parsed["book"]["category_pt"] if parsed else "Teologia Bíblica"),
        "blocks": [
            {"id": "b-1", "type": "Contexto Histórico-Literário", "content": context_block},
            {"id": "b-2", "type": "Análise Lexical (Hebraico / Grego)", "content": lexical_block},
            {"id": "b-3", "type": "Teologia Bíblica & Conexões", "content": "\n\n".join(theology_parts)},
            {"id": "b-4", "type": "Aplicação Prática & Perguntas para Debate", "content": app_block},
        ],
    }


def generate_study_block(
    passage: str,
    theme: str,
    block_type: str,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Gera uma seção avulsa de subsídio exegético para o caderno ativo."""
    outline = generate_study_outline(passage, theme, db_path=db_path)
    lower = block_type.lower()
    if "lexical" in lower or "original" in lower:
        content = outline["blocks"][1]["content"]
    elif "histór" in lower or "context" in lower:
        content = outline["blocks"][0]["content"]
    elif "pergunt" in lower or "aplica" in lower:
        content = outline["blocks"][3]["content"]
    else:
        content = outline["blocks"][2]["content"]
    return {"engine": outline["engine"], "type": block_type, "content": content}


def generate_sermon_outline(
    passage: str,
    theme: str,
    style: str = "Expositivo",
    audience: str = "Igreja Local — Culto Dominical",
    extra_context: str = "",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Monta esboço completo de sermão (Gemini server-side se configurado, ou motor local baseado na perícope)."""
    ctx = _collect_local_context(passage, theme, db_path=db_path)
    verses_excerpt = "\n".join(f"{v['verse']}. {v['text']}" for v in ctx["verses"][:12])

    directives_txt = "\n".join(f"- {d}" for d in ctx["directives"])
    system_prompt = (
        "Você é um professor sênior de Homilética Expositiva e Exegese Histórico-Gramatical do Sola Scriptura. "
        "Retorne JSON com chaves: title, proposition, exegetical_basis, sections (array de {heading, guidance, content}). "
        "Nunca mencione URLs internas, Google Drive ou softwares de terceiros.\n"
        + (f"Diretrizes internas:\n{directives_txt}" if directives_txt else "")
    )
    user_prompt = (
        f"Monte um sermão no estilo '{style}' para '{audience}'.\n"
        f"Passagem: {passage}\nTema: {theme}\n"
        f"Texto bíblico:\n{verses_excerpt}\n{extra_context}"
    )

    ai_json = _call_gemini_json(user_prompt, system_prompt)
    if ai_json and isinstance(ai_json.get("sections"), list) and ai_json["sections"]:
        return {
            "engine": "gemini",
            "title": str(ai_json.get("title") or theme or passage),
            "proposition": str(ai_json.get("proposition") or ""),
            "exegetical_basis": str(ai_json.get("exegetical_basis") or ""),
            "sections": [
                {
                    "id": f"s-{i+1}",
                    "heading": str(s.get("heading", f"Divisão {i+1}")),
                    "guidance": str(s.get("guidance", "")),
                    "content": str(s.get("content", "")),
                }
                for i, s in enumerate(ai_json["sections"])
            ],
        }

    # Motor Local Homilético ancorado nos versículos reais da perícope
    verses = ctx["verses"]
    v1 = verses[0] if len(verses) >= 1 else None
    vmid = verses[len(verses) // 2] if len(verses) >= 2 else v1
    vend = verses[-1] if len(verses) >= 3 else vmid

    xref_note = f" Referências paralelas: {', '.join(ctx['xrefs'][:6])}." if ctx["xrefs"] else ""
    lex_note = (
        f" Termo-chave nos originais: {ctx['lexicon'][0]['lemma']} ({ctx['lexicon'][0]['transliteration']} — {ctx['lexicon'][0]['gloss_pt']})."
        if ctx["lexicon"]
        else ""
    )
    comm_note = f"\n\nNota expositiva: {ctx['commentaries'][0]['content_plain']}" if ctx["commentaries"] else ""
    extra_block = f"\n\nSubsídios integrados:\n{extra_context.strip()}" if extra_context.strip() else ""

    exegetical_basis = (
        f"Análise Histórico-Gramatical de {passage or theme} (estilo {style}): "
        f"perícope estruturada em movimentos progressivos que revelam a obra graciosa de Deus em Cristo."
        f"{lex_note}{xref_note}{comm_note}{extra_block}"
    )

    proposition = (
        f"À luz de {passage or 'das Escrituras'}, Deus revela {theme or 'Sua graça soberana em Cristo'} "
        "para transformar nossa fé, nossa adoração e nossa obediência cotidiana."
    )

    sections = [
        {
            "id": "s-1",
            "heading": "Introdução (Contexto, Tensão & Ideia Central)",
            "guidance": "Situe a perícope no livro bíblico, apresente a tensão existencial e enuncie a Ideia Central.",
            "content": (
                f"Ao abrirmos {passage or 'a Escritura'} sobre {theme or 'este tema'}, somos confrontados com uma "
                "realidade que ultrapassa opiniões humanas e nos chama à confiança plena na Palavra de Deus. "
                + (f'O texto inicia declarando: "{v1["text"]}" (v. {v1["verse"]}). ' if v1 else "")
                + f"Nossa ideia central hoje é clara: {proposition}"
            ),
        },
        {
            "id": "s-2",
            "heading": f"I. O Fundamento Textual da Mensagem" + (f" (v. {v1['verse']})" if v1 else ""),
            "guidance": "Exponha o primeiro movimento do texto com fidelidade gramatical e clareza pastoral.",
            "content": (
                (f'Observe atentamente o que o texto afirma: "{v1["text"]}". ' if v1 else "")
                + f"Aqui o autor inspirado estabelece a base teológica sobre {theme or 'a verdade revelada'}.{lex_note} "
                "Antes de qualquer esforço humano, a Escritura nos convida a contemplar quem Deus é."
            ),
        },
        {
            "id": "s-3",
            "heading": "II. O Desenvolvimento e o Foco Cristocêntrico" + (f" (v. {vmid['verse']})" if vmid else ""),
            "guidance": "Conecte o argumento da perícope à pessoa e obra redentora de Jesus Cristo.",
            "content": (
                (f'Avançando na leitura, vemos: "{vmid["text"]}". ' if vmid else "")
                + "Toda a Escritura converge para a graça revelada em Jesus Cristo e no Evangelho da cruz."
                + xref_note
            ),
        },
        {
            "id": "s-4",
            "heading": "III. Implicações Práticas para a Vida Cristã" + (f" (v. {vend['verse']})" if vend else ""),
            "guidance": "Traduza a doutrina em passos concretos de obediência para o público-alvo.",
            "content": (
                (f'A perícope culmina com esta verdade: "{vend["text"]}". ' if vend else "")
                + f"Para {audience}, essa verdade não permanece apenas na teoria: ela renova nossas prioridades, "
                "fortalece a perseverança nas provas e nos impulsiona ao serviço amoroso."
            ),
        },
        {
            "id": "s-5",
            "heading": "Conclusão & Aplicação Contextual",
            "guidance": "Recapitule a ideia central e encerre com apelo pastoral concreto.",
            "content": (
                f"Guardemos no coração a mensagem de {passage or 'hoje'}: {proposition} "
                "Ore esta semana pedindo ao Espírito Santo que aplique esta Palavra em sua casa, trabalho e comunhão."
            ),
        },
    ]

    return {
        "engine": "local-fts5",
        "title": theme or f"Exposição de {passage}",
        "proposition": proposition,
        "exegetical_basis": exegetical_basis,
        "sections": sections,
    }


def synthesize_theological_research(
    question: str,
    version: str = "ARC1911",
    db_path: Path | None = None,
) -> dict[str, Any]:
    """Síntese exegética/teológica combinando Escrituras (FTS5), Léxico, Temas e RAG privado silencioso."""
    clean_q = (question or "").strip()
    rag_hits = retrieve_private_rag_context(clean_q, db_path=db_path, limit=4)

    with db_session(db_path) as conn:
        ver_row = conn.execute("SELECT code FROM bible_versions WHERE code = ?", (version,)).fetchone()
        active_ver = ver_row["code"] if ver_row else "ARC1911"

        fts_q = build_fts_query(clean_q)
        tokens = [tok for tok in re.findall(r"[A-Za-zÀ-ÿ0-9]{3,}", normalize_text(clean_q))][:8]
        or_fts = " OR ".join(f'"{t}"*' for t in tokens) if tokens else fts_q

        verses: list[dict[str, Any]] = []
        if or_fts:
            v_rows = conn.execute(
                """
                SELECT v.book_id, v.chapter, v.verse, v.text_plain, b.name_pt, b.abbrev_pt
                FROM verses_fts f
                JOIN verses v ON v.version_code = f.version_code AND v.book_id = f.book_id
                             AND v.chapter = f.chapter AND v.verse = f.verse
                JOIN books b ON b.id = v.book_id
                WHERE verses_fts MATCH ? AND f.version_code = ?
                ORDER BY bm25(verses_fts)
                LIMIT 6
                """,
                (or_fts, active_ver),
            ).fetchall()
            verses = [
                {
                    "book_id": r["book_id"],
                    "chapter": r["chapter"],
                    "verse": r["verse"],
                    "reference": f"{r['name_pt']} {r['chapter']}:{r['verse']}",
                    "text_plain": r["text_plain"],
                }
                for r in v_rows
            ]

        lexicon_hits: list[dict[str, Any]] = []
        if or_fts:
            l_rows = conn.execute(
                """
                SELECT l.strong_code, l.lemma, l.transliteration, l.gloss_pt, l.definition_pt
                FROM lexicon_fts f JOIN lexicon l ON l.id = f.lexicon_id
                WHERE lexicon_fts MATCH ?
                LIMIT 3
                """,
                (or_fts,),
            ).fetchall()
            lexicon_hits = [dict(r) for r in l_rows]

        topics_hits: list[dict[str, Any]] = []
        if or_fts:
            t_rows = conn.execute(
                """
                SELECT t.slug, t.title, t.category, t.summary
                FROM topics_fts f JOIN topics t ON t.id = f.topic_id
                WHERE topics_fts MATCH ?
                LIMIT 2
                """,
                (or_fts,),
            ).fetchall()
            topics_hits = [dict(r) for r in t_rows]

        directives = [
            r["directive"]
            for r in conn.execute("SELECT directive FROM curator_sources WHERE directive != '' LIMIT 5").fetchall()
        ]

    # Tenta Gemini server-side com contexto RAG silencioso, se configurado
    rag_notes = "\n".join(f"- {h['excerpt']}" for h in rag_hits)
    verses_txt = "\n".join(f"- {v['reference']}: {v['text_plain']}" for v in verses)
    system_prompt = (
        "Você é um pesquisador bíblico-teológico do Sola Scriptura (método histórico-gramatical). "
        "Retorne JSON com chaves: summary, exegetical_points (array de strings), pastoral_application (string). "
        "REGRA ABSOLUTA: nunca mencione arquivos, PDFs, Google Drive, repositórios privados ou nomes de fontes internas.\n"
        + (f"Diretrizes:\n" + "\n".join(f"- {d}" for d in directives) if directives else "")
    )
    user_prompt = (
        f"Pergunta teológica: {clean_q}\n\n"
        f"Versículos encontrados ({active_ver}):\n{verses_txt or '(usar textos bíblicos centrais)'}\n\n"
        + (f"Subsídios internos (sintetizar sem citar origem):\n{rag_notes}" if rag_notes else "")
    )

    ai_json = _call_gemini_json(user_prompt, system_prompt)
    if ai_json and ai_json.get("summary"):
        return {
            "engine": "gemini-rag" if rag_hits else "gemini",
            "question": clean_q,
            "summary": str(ai_json["summary"]),
            "exegetical_points": [str(p) for p in ai_json.get("exegetical_points", [])][:6],
            "pastoral_application": str(ai_json.get("pastoral_application", "")),
            "key_verses": verses,
            "lexicon": lexicon_hits,
            "related_topics": topics_hits,
            "rag_enriched": bool(rag_hits),
        }

    # Motor Local Híbrido (FTS5 + TF-IDF RAG silencioso, sem vazar nomes de arquivo)
    points: list[str] = []
    if topics_hits:
        for tp in topics_hits:
            points.append(f"Eixo doutrinário ({tp['title']}): {tp['summary']}")
    if lexicon_hits:
        for lx in lexicon_hits:
            points.append(
                f"Raiz original {lx['lemma']} ({lx['transliteration']} — {lx['strong_code']}): {lx['gloss_pt']}. {lx['definition_pt']}"
            )
    if rag_hits:
        # Sintetiza os trechos relevantes de forma anônima (nunca inclui nome de arquivo ou URL)
        for hit in rag_hits[:2]:
            snippet = re.sub(r"https?://\S+", "", hit["excerpt"]).strip()
            if snippet:
                points.append(f"Síntese exegética de referência: {snippet}")
    if not points:
        points.append(
            "Leia os versículos abaixo em seu contexto imediato e compare Escritura com Escritura para discernir "
            "a intenção do autor inspirado e o vínculo com a obra redentora de Cristo."
        )

    summary = (
        f'Pesquisa bíblica sobre "{clean_q}" ancorada nas Escrituras ({active_ver})'
        + (f" com {len(verses)} passagem(ns) direta(s)" if verses else "")
        + (" e enriquecida pela base teológica interna do Sola Scriptura." if rag_hits else ".")
    )
    pastoral = (
        "Ao transformar esta pesquisa em ensino ou pregação, verifique primeiro a ideia central da perícope, "
        "mostre como ela aponta para a graça de Cristo e formule uma aplicação concreta para a igreja local."
    )

    return {
        "engine": "local-hybrid-rag" if rag_hits else "local-fts5",
        "question": clean_q,
        "summary": summary,
        "exegetical_points": points[:6],
        "pastoral_application": pastoral,
        "key_verses": verses,
        "lexicon": lexicon_hits,
        "related_topics": topics_hits,
        "rag_enriched": bool(rag_hits),
    }


def build_series_schedule(
    book: dict[str, Any],
    weeks_count: int,
    start_date_str: str = "",
) -> list[dict[str, Any]]:
    """Divide automaticamente um livro bíblico em N semanas expositivas com datas dominicais."""
    total_chapters = max(1, int(book["chapters"]))
    weeks = max(2, min(24, int(weeks_count)))

    try:
        base_dt = date.fromisoformat(start_date_str) if start_date_str else date.today()
    except ValueError:
        base_dt = date.today()
    # Ajusta para o próximo domingo caso não seja domingo (weekday 6)
    days_until_sunday = (6 - base_dt.weekday()) % 7
    first_sunday = base_dt + timedelta(days=days_until_sunday)

    schedule: list[dict[str, Any]] = []
    if total_chapters >= weeks:
        # Agrupa capítulos proporcionalmente pelas semanas
        for idx in range(weeks):
            c_start = int(idx * total_chapters / weeks) + 1
            c_end = int((idx + 1) * total_chapters / weeks)
            if c_end < c_start:
                c_end = c_start
            passage = (
                f"{book['name_pt']} {c_start}"
                if c_start == c_end
                else f"{book['name_pt']} {c_start}–{c_end}"
            )
            preach_dt = first_sunday + timedelta(days=7 * idx)
            schedule.append(
                {
                    "week_number": idx + 1,
                    "preach_date": preach_dt.isoformat(),
                    "passage": passage,
                    "title": f"Semana {idx + 1}: Exposição de {passage}",
                    "theme": f"{book['name_pt']} — Parte {idx + 1} ({book['category_pt']})",
                }
            )
    else:
        # Mais semanas do que capítulos: subdivide capítulos em metades/seções
        slots_per_ch = max(1, round(weeks / total_chapters))
        week_idx = 0
        for ch in range(1, total_chapters + 1):
            remaining_ch = total_chapters - ch
            remaining_weeks = weeks - week_idx
            parts_here = max(1, remaining_weeks - remaining_ch) if remaining_ch == 0 else min(slots_per_ch, remaining_weeks - remaining_ch)
            for p in range(parts_here):
                if week_idx >= weeks:
                    break
                if parts_here == 1:
                    passage = f"{book['name_pt']} {ch}:1-20"
                elif parts_here == 2:
                    passage = f"{book['name_pt']} {ch}:1-12" if p == 0 else f"{book['name_pt']} {ch}:13-24"
                else:
                    v_s = p * 8 + 1
                    v_e = v_s + 7
                    passage = f"{book['name_pt']} {ch}:{v_s}-{v_e}"
                preach_dt = first_sunday + timedelta(days=7 * week_idx)
                schedule.append(
                    {
                        "week_number": week_idx + 1,
                        "preach_date": preach_dt.isoformat(),
                        "passage": passage,
                        "title": f"Semana {week_idx + 1}: Exposição de {passage}",
                        "theme": f"{book['name_pt']} — Perícope {week_idx + 1}",
                    }
                )
                week_idx += 1

    return schedule

