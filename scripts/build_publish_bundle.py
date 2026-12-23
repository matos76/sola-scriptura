"""Gera o widget HTML autocontido (focado na Bíblia Sagrada + Temas + Estudos, com Manual como complemento)
para Google Sites e o pacote ZIP pronto para publicação."""

from __future__ import annotations

import json
import re
import sqlite3
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = BASE_DIR / "dist"
GSITES_DIR = DIST_DIR / "google-sites"
DB_PATH = BASE_DIR / "data" / "escrituras.db"

# Seleção representativa de capítulos clássicos da ARC 1911 (AT + NT) para o widget autocontido (~1.300 versículos reais)
EMBED_CHAPTERS: list[tuple[int, int]] = [
    (1, 1), (1, 2), (1, 3),        # Gênesis 1-3
    (2, 20),                        # Êxodo 20
    (8, 1), (8, 2),                 # Rute 1-2
    (19, 1), (19, 23), (19, 51), (19, 91), (19, 121),  # Salmos
    (20, 1), (20, 3),               # Provérbios
    (23, 53),                       # Isaías 53
    (32, 1), (32, 2), (32, 3), (32, 4),  # Jonas 1-4
    (40, 5), (40, 6), (40, 7),      # Mateus 5-7 (Sermão do Monte)
    (42, 15),                       # Lucas 15
    (43, 1), (43, 3), (43, 14), (43, 15),  # João
    (44, 2),                        # Atos 2
    (45, 3), (45, 8), (45, 12),     # Romanos
    (46, 13),                       # 1 Coríntios 13
    (49, 1), (49, 2), (49, 4), (49, 6),    # Efésios
    (50, 2), (50, 4),               # Filipenses
    (58, 11),                       # Hebreus 11
    (59, 1),                        # Tiago 1
    (66, 21), (66, 22),             # Apocalipse 21-22
]


def _extract_bible_bundle_from_db() -> dict:
    """Extrai versículos reais ARC 1911 (+ comparação Geneva), 16 temas e 24 verbetes do léxico do SQLite."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    books_by_id = {
        r["id"]: {"id": r["id"], "name": r["name_pt"], "abbrev": r["abbrev_pt"], "testament": r["testament"]}
        for r in conn.execute("SELECT id, name_pt, abbrev_pt, testament FROM books ORDER BY id ASC").fetchall()
    }

    chapters_payload: dict[str, dict] = {}
    included_book_ids: set[int] = set()
    for book_id, chapter in EMBED_CHAPTERS:
        arc_rows = conn.execute(
            """
            SELECT verse, heading, text_plain, crossrefs_json
            FROM verses
            WHERE version_code = 'ARC1911' AND book_id = ? AND chapter = ?
            ORDER BY verse ASC
            """,
            (book_id, chapter),
        ).fetchall()
        if not arc_rows:
            continue
        included_book_ids.add(book_id)
        gen_map = {
            r["verse"]: r["text_plain"]
            for r in conn.execute(
                "SELECT verse, text_plain FROM verses WHERE version_code = 'Geneva' AND book_id = ? AND chapter = ?",
                (book_id, chapter),
            ).fetchall()
        }
        verses_list = []
        for r in arc_rows:
            xrefs = [xr.get("label", "") for xr in json.loads(r["crossrefs_json"] or "[]")[:4] if xr.get("label")]
            item = {
                "v": r["verse"],
                "t": r["text_plain"],
            }
            if r["heading"]:
                item["h"] = r["heading"]
            if xrefs:
                item["x"] = xrefs
            if r["verse"] in gen_map and (book_id, chapter) in {(1, 1), (19, 23), (43, 1), (45, 8), (49, 2)}:
                item["g"] = gen_map[r["verse"]]
            verses_list.append(item)

        chapters_payload[f"{book_id}:{chapter}"] = {
            "book_id": book_id,
            "chapter": chapter,
            "verses": verses_list,
        }

    books_list = []
    for bid in sorted(included_book_ids):
        b = books_by_id[bid]
        chs = sorted(ch for (b_id, ch) in EMBED_CHAPTERS if b_id == bid and f"{b_id}:{ch}" in chapters_payload)
        books_list.append({**b, "chapters": chs})

    topics_list = [
        {
            "slug": r["slug"],
            "title": r["title"],
            "category": r["category"],
            "summary": r["summary"],
            "keywords": r["keywords"],
        }
        for r in conn.execute("SELECT slug, title, category, summary, keywords FROM topics ORDER BY category, title").fetchall()
    ]

    lexicon_list = [
        {
            "strong": r["strong_code"],
            "lemma": r["lemma"],
            "translit": r["transliteration"],
            "lang": r["language"],
            "pos": r["pos"],
            "gloss": r["gloss_pt"],
            "def": r["definition_pt"],
            "occ": r["occurrences"],
        }
        for r in conn.execute(
            "SELECT strong_code, lemma, transliteration, language, pos, gloss_pt, definition_pt, occurrences FROM lexicon ORDER BY occurrences DESC"
        ).fetchall()
    ]

    conn.close()
    return {
        "books": books_list,
        "chapters": chapters_payload,
        "topics": topics_list,
        "lexicon": lexicon_list,
    }


def _build_standalone_google_sites_html() -> Path:
    """Empacota versão autocontida com a Bíblia Sagrada (ARC 1911) no centro + Temas (login por e-mail) + Estudos/Sermões + Léxico/Atlas + Manual como complemento."""
    manual_js = (BASE_DIR / "static" / "js" / "manual_data.js").read_text(encoding="utf-8")
    atlas_js = (BASE_DIR / "static" / "js" / "atlas_data.js").read_text(encoding="utf-8")
    bible_bundle = _extract_bible_bundle_from_db()

    manual_inline = re.sub(r"\bexport\s+const\s+", "const ", manual_js)
    atlas_inline = re.sub(r"\bexport\s+(const|function)\s+", r"\1 ", atlas_js)
    bible_json = json.dumps(bible_bundle, ensure_ascii=False, separators=(",", ":"))

    html_doc = f"""<!DOCTYPE html>
<html lang="pt-BR" data-theme="sepia">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sola Scriptura — Bíblia Sagrada, Assuntos &amp; Estudos Bíblicos</title>
<style>
  :root {{
    --bg: #fbf9f5; --surface: #ffffff; --elev: #f5f1e8; --ink: #1e1915; --sec: #52473c; --mut: #7b6f62;
    --accent: #855228; --accent-soft: #f2e5d4; --border: #e5dccd;
    --font-serif: Georgia, 'Times New Roman', serif; --font-sans: system-ui, -apple-system, sans-serif;
  }}
  [data-theme="sepia"] {{
    --bg: #f4ecd8; --surface: #fbf6e9; --elev: #efe3c8; --ink: #2b2118; --sec: #5b4a38; --mut: #7b6852;
    --accent: #7a461f; --accent-soft: #ead9be; --border: #dcccb0;
  }}
  [data-theme="dark"] {{
    --bg: #14161a; --surface: #1c1f25; --elev: #242831; --ink: #f3efe8; --sec: #bbb4a8; --mut: #8e887d;
    --accent: #d99b56; --accent-soft: rgba(217,155,86,0.16); --border: #303642;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-sans); line-height: 1.65; }}
  .topbar {{ position: sticky; top: 0; z-index: 20; background: var(--surface); border-bottom: 1px solid var(--border); padding: 0.7rem 1rem; display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: center; justify-content: space-between; }}
  .brand {{ display: flex; align-items: center; gap: 0.5rem; font-family: var(--font-serif); font-weight: 700; font-size: 1.15rem; cursor: pointer; }}
  .mark {{ width: 28px; height: 28px; border-radius: 7px; background: var(--accent); color: #fff; display: grid; place-items: center; }}
  .tabs {{ display: flex; flex-wrap: wrap; gap: 0.35rem; align-items: center; }}
  .btn {{ border: 1px solid var(--border); background: var(--elev); color: var(--sec); padding: 0.38rem 0.75rem; border-radius: 999px; font-size: 0.83rem; font-weight: 600; cursor: pointer; }}
  .btn.active, .btn.primary {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
  .btn.subtle {{ background: transparent; font-weight: 500; }}
  main {{ max-width: 1060px; margin: 0 auto; padding: 1.25rem 1rem 2.5rem; }}
  .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 1.35rem; margin-bottom: 1rem; }}
  h1, h2, h3 {{ font-family: var(--font-serif); margin-top: 0; }}
  .eyebrow {{ font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--accent); font-weight: 700; margin: 0 0 0.25rem; }}
  .bible-bar {{ display: flex; flex-wrap: wrap; gap: 0.55rem; align-items: center; justify-content: space-between; margin-bottom: 1rem; padding-bottom: 0.85rem; border-bottom: 1px solid var(--border); }}
  .bible-layout {{ display: grid; grid-template-columns: minmax(0, 1.65fr) minmax(260px, 0.9fr); gap: 1.25rem; align-items: start; }}
  @media (max-width: 820px) {{ .bible-layout {{ grid-template-columns: 1fr; }} }}
  .verse-row {{ padding: 0.55rem 0.7rem; border-radius: 10px; cursor: pointer; font-family: var(--font-serif); transition: background 0.15s ease; }}
  .verse-row:hover, .verse-row.selected {{ background: var(--accent-soft); }}
  .vnum {{ font-family: var(--font-sans); font-size: 0.75rem; font-weight: 700; color: var(--accent); margin-right: 0.45rem; vertical-align: super; }}
  .vhead {{ font-family: var(--font-serif); font-size: 1.15rem; font-weight: 700; color: var(--accent); margin: 1rem 0 0.35rem; }}
  .vgeneva {{ display: block; margin-top: 0.25rem; font-size: 0.88em; color: var(--sec); font-style: italic; }}
  .xref-pill {{ display: inline-block; font-family: var(--font-sans); font-size: 0.72rem; padding: 0.14rem 0.48rem; border-radius: 999px; background: var(--elev); border: 1px solid var(--border); color: var(--sec); margin: 0.15rem 0.2rem 0 0; }}
  .drawer {{ background: var(--elev); border: 1px solid var(--border); border-radius: 14px; padding: 1.1rem; position: sticky; top: 4.5rem; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 0.85rem; }}
  .step {{ border: 1px solid var(--border); border-radius: 12px; padding: 1rem; background: var(--elev); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; margin-top: 0.75rem; }}
  th, td {{ border-bottom: 1px solid var(--border); text-align: left; padding: 0.55rem; vertical-align: top; }}
  th {{ font-size: 0.75rem; text-transform: uppercase; color: var(--accent); background: var(--elev); }}
  .check-item {{ display: flex; gap: 0.55rem; align-items: flex-start; border: 1px solid var(--border); border-radius: 10px; padding: 0.65rem; background: var(--elev); cursor: pointer; }}
  .check-item.done {{ border-color: var(--accent); background: var(--accent-soft); }}
  textarea, input, select {{ border: 1px solid var(--border); border-radius: 10px; padding: 0.5rem 0.72rem; background: var(--surface); color: var(--ink); font-family: inherit; font-size: 0.9rem; }}
  .full {{ width: 100%; }}
  .quote {{ border-left: 3px solid var(--accent); margin: 0.75rem 0; padding: 0.45rem 0.9rem; background: var(--surface); font-family: var(--font-serif); font-style: italic; }}
  .pulpit {{ position: fixed; inset: 0; z-index: 50; background: var(--bg); overflow-y: auto; padding: 1.5rem; }}
  .badge-lock {{ font-size: 0.68rem; padding: 0.08rem 0.4rem; border-radius: 999px; background: var(--surface); color: var(--accent); margin-left: 0.25rem; }}
</style>
</head>
<body>
  <header class="topbar">
    <div class="brand" data-tab="biblia"><span class="mark">S</span> Sola Scriptura</div>
    <nav class="tabs" id="navTabs" aria-label="Seções">
      <button class="btn active" data-tab="biblia">Bíblia Sagrada</button>
      <button class="btn" data-tab="temas">Temas <span class="badge-lock" id="lockBadge">Login</span></button>
      <button class="btn" data-tab="estudos">Estudos &amp; Sermões</button>
      <button class="btn" data-tab="lexico">Léxico &amp; Atlas</button>
      <button class="btn subtle" data-tab="manual" title="Complemento de Homilética">Complemento: Manual</button>
    </nav>
    <div class="tabs">
      <button class="btn" data-theme="light">Claro</button>
      <button class="btn active" data-theme="sepia">Sépia</button>
      <button class="btn" data-theme="dark">Noite</button>
    </div>
  </header>
  <main id="app"></main>
  <div id="pulpit" class="pulpit" hidden></div>

<script>
// Opcional: informe a URL do seu servidor Sola Scriptura (ex.: https://sola-scriptura.onrender.com) para carregar todos os 66 livros ao vivo
const SOLA_API_URL = '';

const BIBLE_DATA = {bible_json};
{manual_inline}
{atlas_inline}

let currentTab = 'biblia';
let activeBookId = 43; // João
let activeChapter = 1;
let showParallel = false;
let fontSizeRem = 1.12;
let selectedVerseNum = 1;
let userEmail = localStorage.getItem('sola_embed_email') || '';
let userName = localStorage.getItem('sola_embed_name') || '';
let topicQuery = '';
let activeTopicSlug = '';
let currentEra = 'jesus';
let selectedLoc = 'jerusalem';
let lexQuery = '';
let checkedIds = new Set(JSON.parse(localStorage.getItem('sola_embed_checks') || '[]'));
let activeSermon = JSON.parse(JSON.stringify(EXPOSITORY_MANUAL.sampleSermons[0]));
let timerSec = 0, timerInt = null;
let speaking = false;

function esc(s) {{ return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }}
function norm(s) {{ return String(s ?? '').normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase(); }}

function updateAuthBadge() {{
  const b = document.getElementById('lockBadge');
  if (b) b.textContent = userEmail ? 'Liberado' : 'Login';
}}

function stopAudio() {{
  if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  speaking = false;
}}

function getCurrentChapterObj() {{
  return BIBLE_DATA.chapters[`${{activeBookId}}:${{activeChapter}}`] || Object.values(BIBLE_DATA.chapters)[0];
}}

function renderBibleTab() {{
  const book = BIBLE_DATA.books.find(b => b.id === activeBookId) || BIBLE_DATA.books[0];
  if (!book.chapters.includes(activeChapter)) activeChapter = book.chapters[0];
  const chObj = getCurrentChapterObj();
  const selV = chObj.verses.find(v => v.v === selectedVerseNum) || chObj.verses[0];
  const hasParallel = chObj.verses.some(v => v.g);

  return `
    <section class="card">
      <div class="bible-bar">
        <div class="tabs">
          <select id="selBook" aria-label="Livro bíblico">
            ${{BIBLE_DATA.books.map(b => `<option value="${{b.id}}" ${{b.id === book.id ? 'selected' : ''}}>${{esc(b.name)}} (${{b.testament}})</option>`).join('')}}
          </select>
          <select id="selChapter" aria-label="Capítulo">
            ${{book.chapters.map(c => `<option value="${{c}}" ${{c === activeChapter ? 'selected' : ''}}>Cap. ${{c}}</option>`).join('')}}
          </select>
          ${{hasParallel ? `<button class="btn ${{showParallel ? 'active' : ''}}" id="btnParallel">Comparar Geneva 1587</button>` : ''}}
        </div>
        <div class="tabs">
          <button class="btn" id="btnFontDec" title="Diminuir fonte">A−</button>
          <button class="btn" id="btnFontInc" title="Aumentar fonte">A+</button>
          <button class="btn ${{speaking ? 'active' : ''}}" id="btnSpeak">${{speaking ? '⏹ Parar' : '🔊 Ouvir'}}</button>
        </div>
      </div>

      <div class="bible-layout">
        <div>
          <p class="eyebrow">Almeida Revista e Corrigida 1911 · Domínio Público</p>
          <h1 style="margin-bottom:0.85rem;">${{esc(book.name)}} ${{activeChapter}}</h1>
          <div style="font-size:${{fontSizeRem}}rem;">
            ${{chObj.verses.map(v => `
              ${{v.h ? `<div class="vhead">${{esc(v.h)}}</div>` : ''}}
              <div class="verse-row ${{v.v === selV.v ? 'selected' : ''}}" data-v="${{v.v}}">
                <span class="vnum">${{v.v}}</span><span>${{esc(v.t)}}</span>
                ${{showParallel && v.g ? `<span class="vgeneva">Geneva 1587: ${{esc(v.g)}}</span>` : ''}}
              </div>`).join('')}}
          </div>
        </div>

        <aside class="drawer">
          <p class="eyebrow">Painel de Estudo do Versículo</p>
          <h2 style="margin-bottom:0.4rem;">${{esc(book.name)}} ${{activeChapter}}:${{selV.v}}</h2>
          <blockquote class="quote">"${{esc(selV.t)}}"</blockquote>
          ${{selV.g ? `<p style="font-size:0.85rem;color:var(--sec);"><strong>Geneva 1587:</strong> <em>${{esc(selV.g)}}</em></p>` : ''}}
          <div style="margin:0.75rem 0;">
            <p class="eyebrow">Referências Cruzadas</p>
            ${{selV.x && selV.x.length ? selV.x.map(r => `<span class="xref-pill">${{esc(r)}}</span>`).join('') : '<span style="font-size:0.84rem;color:var(--mut);">Explore mais referências no app completo.</span>'}}
          </div>
          <div class="tabs" style="margin-top:0.85rem;">
            <button class="btn primary" id="btnCopyV">Copiar Versículo</button>
            <button class="btn" data-tab="temas">Pesquisar Tema →</button>
          </div>
        </aside>
      </div>
    </section>
  `;
}}

function renderTopicsTab() {{
  if (!userEmail) {{
    return `
      <section class="card" style="max-width:560px;margin:1rem auto;">
        <p class="eyebrow">Acesso 100% Gratuito por E-mail</p>
        <h1>Pesquisa por Assuntos e Temas</h1>
        <p style="color:var(--sec);">Informe seu nome e e-mail para liberar a pesquisa bíblica por assuntos, os 16 estudos temáticos e a busca rápida nos versículos.</p>
        <form id="embedLoginForm" style="display:grid;gap:0.7rem;margin-top:1rem;">
          <input class="full" id="inName" placeholder="Seu nome" required>
          <input class="full" id="inEmail" type="email" placeholder="seu@email.com" required>
          <button class="btn primary" type="submit" style="padding:0.65rem;">Entrar Gratuitamente e Liberar Temas</button>
        </form>
      </section>
    `;
  }}

  const q = norm(topicQuery.trim());
  const matchedTopics = q
    ? BIBLE_DATA.topics.filter(t => norm(`${{t.title}} ${{t.category}} ${{t.summary}} ${{t.keywords}}`).includes(q))
    : BIBLE_DATA.topics;

  const matchedVerses = [];
  if (q.length >= 2) {{
    for (const key of Object.keys(BIBLE_DATA.chapters)) {{
      const ch = BIBLE_DATA.chapters[key];
      const bk = BIBLE_DATA.books.find(b => b.id === ch.book_id);
      for (const v of ch.verses) {{
        if (norm(v.t).includes(q)) {{
          matchedVerses.push({{ book_id: ch.book_id, chapter: ch.chapter, verse: v.v, ref: `${{bk.name}} ${{ch.chapter}}:${{v.v}}`, text: v.t }});
          if (matchedVerses.length >= 20) break;
        }}
      }}
      if (matchedVerses.length >= 20) break;
    }}
  }}

  const detailTopic = activeTopicSlug ? BIBLE_DATA.topics.find(t => t.slug === activeTopicSlug) : null;

  return `
    <section class="card">
      <div class="bible-bar">
        <div>
          <p class="eyebrow">Pesquisa Temática Liberada · ${{esc(userName || userEmail)}}</p>
          <h1 style="margin:0;">Pesquisa por Assuntos e Temas</h1>
        </div>
        <button class="btn" id="btnLogout">Sair</button>
      </div>

      <form id="topicSearchForm" style="display:flex;gap:0.55rem;margin-bottom:0.85rem;">
        <input class="full" id="topicSearchIn" value="${{esc(topicQuery)}}" placeholder="Pesquise um assunto ou palavra… ex.: graça, amor, verbo, fé, pastor, salvação">
        <button class="btn primary" type="submit">Pesquisar</button>
      </form>
      <div class="tabs" style="margin-bottom:1.1rem;">
        ${{['graça', 'amor', 'fé', 'verbo', 'oração', 'salvação', 'pastor'].map(s => `<button class="btn" data-q="${{s}}">${{s}}</button>`).join('')}}
      </div>

      ${{detailTopic ? `
        <div class="step" style="margin-bottom:1rem;border-color:var(--accent);">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <p class="eyebrow" style="margin:0;">${{esc(detailTopic.category)}}</p>
            <button class="btn" id="closeTopic">Fechar</button>
          </div>
          <h2>${{esc(detailTopic.title)}}</h2>
          <p>${{esc(detailTopic.summary)}}</p>
          <p style="font-size:0.85rem;color:var(--sec);"><strong>Palavras-chave:</strong> ${{esc(detailTopic.keywords)}}</p>
        </div>` : ''}}

      ${{matchedVerses.length ? `
        <h2 style="margin-bottom:0.6rem;">Versículos Encontrados (${{matchedVerses.length}})</h2>
        <div style="display:grid;gap:0.55rem;margin-bottom:1.25rem;">
          ${{matchedVerses.map(mv => `
            <div class="step" style="padding:0.75rem;">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
                <strong>${{esc(mv.ref)}}</strong>
                <button class="btn" data-jump="${{mv.book_id}}:${{mv.chapter}}:${{mv.verse}}">Abrir na Bíblia →</button>
              </div>
              <p style="margin:0.35rem 0 0;font-family:var(--font-serif);">${{esc(mv.text)}}</p>
            </div>`).join('')}}
        </div>` : ''}}

      <h2>Estudos Temáticos (${{matchedTopics.length}})</h2>
      <div class="grid">
        ${{matchedTopics.map(t => `
          <div class="step" style="cursor:pointer;" data-open-topic="${{esc(t.slug)}}">
            <p class="eyebrow">${{esc(t.category)}}</p>
            <h3 style="margin-bottom:0.35rem;">${{esc(t.title)}}</h3>
            <p style="font-size:0.86rem;color:var(--sec);margin:0;">${{esc(t.summary)}}</p>
          </div>`).join('')}}
      </div>
    </section>
  `;
}}

function renderStudiesTab() {{
  return `
    <section class="card">
      <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:0.5rem;align-items:center;margin-bottom:0.85rem;">
        <div><p class="eyebrow">Estudos &amp; Homilética</p><h2 style="margin:0;">Caderno de Esboço &amp; Modo Púlpito</h2></div>
        <div class="tabs">
          <button class="btn primary" id="openPulpit">Abrir Modo Púlpito (Cronômetro) →</button>
          <button class="btn" data-tab="manual">Consultar Complemento: Manual</button>
        </div>
      </div>
      <div class="grid" style="margin-bottom:0.75rem;">
        <div><label class="eyebrow">Título</label><input class="full" id="smTitle" value="${{esc(activeSermon.title)}}"></div>
        <div><label class="eyebrow">Passagem Bíblica</label><input class="full" id="smPass" value="${{esc(activeSermon.passage)}}"></div>
      </div>
      <div style="margin-bottom:0.75rem;"><label class="eyebrow">Ideia Central / Proposição</label><textarea class="full" id="smProp" rows="2">${{esc(activeSermon.proposition)}}</textarea></div>
      ${{activeSermon.sections.map((s, i) => `<div class="step" style="margin-bottom:0.65rem;"><input class="full" data-sh="${{i}}" value="${{esc(s.heading)}}" style="font-weight:700;margin-bottom:0.4rem;"><textarea class="full" data-sc="${{i}}" rows="3">${{esc(s.content)}}</textarea></div>`).join('')}}
    </section>
  `;
}}

function renderLexiconAtlasTab() {{
  const lq = norm(lexQuery.trim());
  const lexItems = lq
    ? BIBLE_DATA.lexicon.filter(l => norm(`${{l.strong}} ${{l.translit}} ${{l.gloss}} ${{l.def}}`).includes(lq))
    : BIBLE_DATA.lexicon;
  const era = ATLAS_ERAS[currentEra];
  const loc = era.locations.find(l => l.id === selectedLoc) || era.locations[0];
  const dist = haversineKm(loc.lat, loc.lng, 31.7781, 35.2353);

  return `
    <section class="card">
      <p class="eyebrow">Originais Bíblicos</p>
      <h2>Léxico Hebraico &amp; Grego (${{lexItems.length}} raízes)</h2>
      <input class="full" id="lexSearchIn" value="${{esc(lexQuery)}}" placeholder="Filtrar raiz… ex.: logos, charis, chesed, shalom, elohim, G3056" style="margin-bottom:0.85rem;">
      <div class="grid">
        ${{lexItems.slice(0, 12).map(l => `
          <div class="step">
            <div style="display:flex;justify-content:space-between;align-items:baseline;">
              <strong style="font-size:1.25rem;color:var(--accent);">${{esc(l.lemma)}}</strong>
              <span class="xref-pill">${{esc(l.strong)}} · ${{l.occ}}×</span>
            </div>
            <div style="font-size:0.84rem;color:var(--mut);">${{esc(l.translit)}} — ${{esc(l.pos)}}</div>
            <div style="font-weight:700;margin:0.25rem 0;">${{esc(l.gloss)}}</div>
            <p style="font-size:0.84rem;color:var(--sec);margin:0;">${{esc(l.def)}}</p>
          </div>`).join('')}}
      </div>
    </section>

    <section class="card">
      <p class="eyebrow">Cartografia Bíblica</p>
      <h2>Atlas: ${{esc(era.title)}} (${{esc(era.period)}})</h2>
      <div class="tabs" style="margin-bottom:0.75rem;">
        ${{Object.entries(ATLAS_ERAS).map(([k,v]) => `<button class="btn ${{k===currentEra?'active':''}}" data-era="${{k}}">${{esc(v.title)}}</button>`).join('')}}
      </div>
      <div class="tabs" style="margin-bottom:0.9rem;">
        ${{era.locations.map(l => `<button class="btn ${{l.id===loc.id?'active':''}}" data-loc="${{l.id}}">${{esc(l.name)}}</button>`).join('')}}
      </div>
      <div class="step">
        <p class="eyebrow">${{esc(loc.region)}} · ${{dist === 0 ? 'Ponto de referência' : dist + ' km de Jerusalém'}}</p>
        <h3>${{esc(loc.name)}} (${{esc(loc.refs)}})</h3>
        <p><strong>Localização atual:</strong> ${{esc(loc.modernLocation)}}<br><strong>Relevo:</strong> ${{esc(loc.relief)}}</p>
        <p style="font-family:var(--font-serif);font-size:1.03rem;">${{esc(loc.summary)}}</p>
      </div>
    </section>
  `;
}}

function renderManualTab() {{
  const m = EXPOSITORY_MANUAL;
  return `
    <section class="card">
      <div class="bible-bar">
        <div>
          <p class="eyebrow">Recurso Complementar · Formação Ministerial</p>
          <h1 style="margin:0;">${{esc(m.title)}}</h1>
        </div>
        <button class="btn" data-tab="biblia">← Voltar para a Bíblia Sagrada</button>
      </div>
      <p>${{esc(m.intro)}}</p>
      <table><thead><tr><th>Estilo</th><th>Papel do Texto</th><th>Ponto Forte</th></tr></thead><tbody>
        ${{m.comparison.map(r => `<tr><td><strong>${{esc(r.type)}}</strong></td><td>${{esc(r.textRole)}}</td><td>${{esc(r.strength)}}</td></tr>`).join('')}}
      </tbody></table>
    </section>
    <section class="card">
      <p class="eyebrow">Roteiro Prático</p>
      <h2>Os 7 Passos da Preparação Expositiva</h2>
      <div class="grid">
        ${{m.steps.map(s => `<div class="step"><p class="eyebrow">Passo ${{esc(s.num)}}</p><h3>${{esc(s.title)}}</h3><p style="font-size:0.88rem;">${{esc(s.summary)}}</p><p style="font-size:0.82rem;color:var(--sec);"><em>${{esc(s.tip)}}</em></p></div>`).join('')}}
      </div>
    </section>
    <section class="card">
      <p class="eyebrow">Verificação Pré-Púlpito (${{checkedIds.size}}/11)</p>
      <h2>Os 11 Elementos Essenciais</h2>
      <div class="grid">
        ${{m.elevenElements.map(el => `<label class="check-item ${{checkedIds.has(el.id)?'done':''}}"><input type="checkbox" data-chk="${{el.id}}" ${{checkedIds.has(el.id)?'checked':''}} style="width:auto;"><div><strong>${{el.id}}. ${{esc(el.title)}}</strong><div style="font-size:0.82rem;color:var(--sec);">${{esc(el.desc)}}</div></div></label>`).join('')}}
      </div>
    </section>
    <section class="card">
      <p class="eyebrow">Modelos Comentados</p>
      <h2>Exemplos Completos (Jonas 1 &amp; Rute 1)</h2>
      ${{m.sampleSermons.map((sm, i) => `<div class="step" style="margin-bottom:0.85rem;"><p class="eyebrow">${{esc(sm.badge)}} · ${{esc(sm.passage)}}</p><h3>${{esc(sm.title)}}</h3><blockquote class="quote">"${{esc(sm.proposition)}}"</blockquote><div class="tabs"><button class="btn" data-jump="${{sm.jump.book_id}}:${{sm.jump.chapter}}:${{sm.jump.verse}}">Ler na Bíblia →</button><button class="btn primary" data-load-sm="${{i}}">Carregar no Caderno &amp; Púlpito</button></div></div>`).join('')}}
    </section>
  `;
}}

function render() {{
  updateAuthBadge();
  document.querySelectorAll('[data-tab]').forEach(b => b.classList.toggle('active', b.dataset.tab === currentTab));
  const root = document.getElementById('app');
  if (currentTab === 'biblia') root.innerHTML = renderBibleTab();
  else if (currentTab === 'temas') root.innerHTML = renderTopicsTab();
  else if (currentTab === 'estudos') root.innerHTML = renderStudiesTab();
  else if (currentTab === 'lexico') root.innerHTML = renderLexiconAtlasTab();
  else root.innerHTML = renderManualTab();
}}

function openPulpit() {{
  activeSermon.title = document.getElementById('smTitle')?.value || activeSermon.title;
  activeSermon.passage = document.getElementById('smPass')?.value || activeSermon.passage;
  activeSermon.proposition = document.getElementById('smProp')?.value || activeSermon.proposition;
  activeSermon.sections.forEach((s, i) => {{
    s.heading = document.querySelector(`[data-sh="${{i}}"]`)?.value || s.heading;
    s.content = document.querySelector(`[data-sc="${{i}}"]`)?.value ?? s.content;
  }});
  const ov = document.getElementById('pulpit');
  ov.hidden = false;
  const fmt = s => `${{String(Math.floor(s/60)).padStart(2,'0')}}:${{String(s%60).padStart(2,'0')}}`;
  ov.innerHTML = `
    <div style="max-width:780px;margin:0 auto;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;margin-bottom:1.2rem;border-bottom:1px solid var(--border);padding-bottom:0.75rem;">
        <strong>Modo Púlpito · ${{esc(activeSermon.passage)}}</strong>
        <div style="display:flex;gap:0.45rem;align-items:center;">
          <strong id="clk">${{fmt(timerSec)}}</strong>
          <button class="btn primary" id="togClk">${{timerInt ? 'Pausar' : 'Iniciar'}}</button>
          <button class="btn" id="clsPulp">Sair</button>
        </div>
      </div>
      <h1 style="font-size:2rem;">${{esc(activeSermon.title)}}</h1>
      <blockquote class="quote">"${{esc(activeSermon.proposition)}}"</blockquote>
      ${{activeSermon.sections.map(s => `<section style="margin-bottom:1.5rem;font-size:1.2rem;font-family:var(--font-serif);"><h2 style="color:var(--accent);">${{esc(s.heading)}}</h2><div style="white-space:pre-line;">${{esc(s.content)}}</div></section>`).join('')}}
    </div>`;
  document.getElementById('clsPulp').onclick = () => {{ clearInterval(timerInt); timerInt = null; ov.hidden = true; }};
  document.getElementById('togClk').onclick = () => {{
    if (timerInt) {{ clearInterval(timerInt); timerInt = null; }}
    else {{ timerInt = setInterval(() => {{ timerSec++; const c = document.getElementById('clk'); if (c) c.textContent = fmt(timerSec); }}, 1000); }}
    openPulpit();
  }};
}}

document.addEventListener('click', (e) => {{
  const t = e.target.closest('[data-tab]');
  if (t) {{ stopAudio(); currentTab = t.dataset.tab; render(); return; }}
  const th = e.target.closest('[data-theme]');
  if (th) {{ document.documentElement.setAttribute('data-theme', th.dataset.theme); document.querySelectorAll('[data-theme]').forEach(b=>b.classList.toggle('active', b===th)); return; }}
  const vrow = e.target.closest('[data-v]');
  if (vrow) {{ selectedVerseNum = Number(vrow.dataset.v); render(); return; }}
  const jmp = e.target.closest('[data-jump]');
  if (jmp) {{
    const [b, c, v] = jmp.dataset.jump.split(':').map(Number);
    activeBookId = b; activeChapter = c; selectedVerseNum = v || 1;
    currentTab = 'biblia'; render(); return;
  }}
  const qBtn = e.target.closest('[data-q]');
  if (qBtn) {{ topicQuery = qBtn.dataset.q; render(); return; }}
  const opTop = e.target.closest('[data-open-topic]');
  if (opTop) {{ activeTopicSlug = opTop.dataset.openTopic; render(); return; }}
  const era = e.target.closest('[data-era]');
  if (era) {{ currentEra = era.dataset.era; selectedLoc = ATLAS_ERAS[currentEra].locations[0].id; render(); return; }}
  const loc = e.target.closest('[data-loc]');
  if (loc) {{ selectedLoc = loc.dataset.loc; render(); return; }}
  const lsm = e.target.closest('[data-load-sm]');
  if (lsm) {{ activeSermon = JSON.parse(JSON.stringify(EXPOSITORY_MANUAL.sampleSermons[Number(lsm.dataset.loadSm)])); currentTab = 'estudos'; render(); return; }}

  if (e.target.id === 'btnParallel') {{ showParallel = !showParallel; render(); return; }}
  if (e.target.id === 'btnFontInc') {{ fontSizeRem = Math.min(1.6, +(fontSizeRem + 0.1).toFixed(2)); render(); return; }}
  if (e.target.id === 'btnFontDec') {{ fontSizeRem = Math.max(0.92, +(fontSizeRem - 0.1).toFixed(2)); render(); return; }}
  if (e.target.id === 'btnSpeak') {{
    if (!('speechSynthesis' in window)) return;
    if (speaking) {{ stopAudio(); render(); return; }}
    const ch = getCurrentChapterObj();
    const u = new SpeechSynthesisUtterance(ch.verses.map(v => v.t).join(' '));
    u.lang = 'pt-BR'; u.onend = () => {{ speaking = false; render(); }};
    speaking = true; window.speechSynthesis.speak(u); render(); return;
  }}
  if (e.target.id === 'btnCopyV') {{
    const ch = getCurrentChapterObj();
    const bk = BIBLE_DATA.books.find(b => b.id === ch.book_id);
    const v = ch.verses.find(x => x.v === selectedVerseNum) || ch.verses[0];
    try {{ navigator.clipboard.writeText(`"${{v.t}}" — ${{bk.name}} ${{ch.chapter}}:${{v.v}} (ARC 1911)`); }} catch {{}}
    e.target.textContent = 'Copiado ✓';
    return;
  }}
  if (e.target.id === 'btnLogout') {{
    userEmail = ''; userName = '';
    localStorage.removeItem('sola_embed_email'); localStorage.removeItem('sola_embed_name');
    render(); return;
  }}
  if (e.target.id === 'closeTopic') {{ activeTopicSlug = ''; render(); return; }}
  if (e.target.id === 'openPulpit') openPulpit();
}});

document.addEventListener('change', (e) => {{
  if (e.target.id === 'selBook') {{
    stopAudio();
    activeBookId = Number(e.target.value);
    const bk = BIBLE_DATA.books.find(b => b.id === activeBookId);
    activeChapter = bk?.chapters?.[0] || 1;
    selectedVerseNum = 1;
    render(); return;
  }}
  if (e.target.id === 'selChapter') {{
    stopAudio();
    activeChapter = Number(e.target.value);
    selectedVerseNum = 1;
    render(); return;
  }}
  const chk = e.target.closest('[data-chk]');
  if (chk) {{
    const id = Number(chk.dataset.chk);
    if (chk.checked) checkedIds.add(id); else checkedIds.delete(id);
    try {{ localStorage.setItem('sola_embed_checks', JSON.stringify([...checkedIds])); }} catch {{}}
    render();
  }}
}});

document.addEventListener('input', (e) => {{
  if (e.target.id === 'lexSearchIn') {{
    lexQuery = e.target.value;
    render();
    const inp = document.getElementById('lexSearchIn');
    if (inp) {{ inp.focus(); inp.setSelectionRange(inp.value.length, inp.value.length); }}
  }}
}});

document.addEventListener('submit', (e) => {{
  if (e.target.id === 'embedLoginForm') {{
    e.preventDefault();
    userName = document.getElementById('inName').value.trim();
    userEmail = document.getElementById('inEmail').value.trim();
    localStorage.setItem('sola_embed_name', userName);
    localStorage.setItem('sola_embed_email', userEmail);
    render(); return;
  }}
  if (e.target.id === 'topicSearchForm') {{
    e.preventDefault();
    topicQuery = document.getElementById('topicSearchIn').value;
    activeTopicSlug = '';
    render();
  }}
}});

render();
</script>
</body>
</html>
"""
    GSITES_DIR.mkdir(parents=True, exist_ok=True)
    out_file = GSITES_DIR / "sola-scriptura-standalone-embed.html"
    out_file.write_text(html_doc, encoding="utf-8")
    return out_file


def build_zip_archive() -> Path:
    """Empacota todo o projeto pronto para subir em nuvem, Base44 e Google Sites."""
    zip_path = DIST_DIR / "sola-scriptura-publicacao.zip"
    include_top = [
        "app",
        "static",
        "scripts",
        "tests",
        "data/escrituras.db",
        "dist/google-sites",
        "dist/base44",
        "Dockerfile",
        "docker-compose.yml",
        "Procfile",
        "render.yaml",
        "requirements.txt",
        "README.md",
        "DEPLOY.md",
    ]
    skip_parts = {"__pycache__", ".pytest_cache", ".git", ".DS_Store"}

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in include_top:
            target = BASE_DIR / rel
            if not target.exists():
                continue
            if target.is_file():
                zf.write(target, arcname=f"sola-scriptura/{rel}")
            else:
                for p in sorted(target.rglob("*")):
                    if not p.is_file():
                        continue
                    if any(part in skip_parts for part in p.parts) or p.suffix == ".pyc":
                        continue
                    arc = f"sola-scriptura/{p.relative_to(BASE_DIR).as_posix()}"
                    zf.write(p, arcname=arc)
    return zip_path


if __name__ == "__main__":
    embed_path = _build_standalone_google_sites_html()
    archive_path = build_zip_archive()
    print(
        json.dumps(
            {
                "google_sites_embed": str(embed_path),
                "google_sites_kb": round(embed_path.stat().st_size / 1024, 1),
                "publish_zip": str(archive_path),
                "publish_zip_mb": round(archive_path.stat().st_size / (1024 * 1024), 2),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
