"""Gera o widget HTML autocontido para Google Sites e o pacote ZIP pronto para publicação."""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = BASE_DIR / "dist"
GSITES_DIR = DIST_DIR / "google-sites"


def _build_standalone_google_sites_html() -> Path:
    """Empacota uma versão 100% autocontida (zero dependências) para colar direto no Google Sites."""
    manual_js = (BASE_DIR / "static" / "js" / "manual_data.js").read_text(encoding="utf-8")
    atlas_js = (BASE_DIR / "static" / "js" / "atlas_data.js").read_text(encoding="utf-8")

    # Converte exports ES module em constantes inline para rodar dentro do iframe sandbox do Google Sites
    manual_inline = re.sub(r"\bexport\s+const\s+", "const ", manual_js)
    atlas_inline = re.sub(r"\bexport\s+(const|function)\s+", r"\1 ", atlas_js)

    html_doc = f"""<!DOCTYPE html>
<html lang="pt-BR" data-theme="sepia">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sola Scriptura — Widget Editorial (Google Sites)</title>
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
  body {{ margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font-sans); line-height: 1.6; }}
  .topbar {{ position: sticky; top: 0; z-index: 20; background: var(--surface); border-bottom: 1px solid var(--border); padding: 0.75rem 1rem; display: flex; flex-wrap: wrap; gap: 0.65rem; align-items: center; justify-content: space-between; }}
  .brand {{ display: flex; align-items: center; gap: 0.5rem; font-family: var(--font-serif); font-weight: 700; font-size: 1.15rem; }}
  .mark {{ width: 28px; height: 28px; border-radius: 7px; background: var(--accent); color: #fff; display: grid; place-items: center; }}
  .tabs {{ display: flex; flex-wrap: wrap; gap: 0.35rem; }}
  .btn {{ border: 1px solid var(--border); background: var(--elev); color: var(--sec); padding: 0.4rem 0.78rem; border-radius: 999px; font-size: 0.84rem; font-weight: 600; cursor: pointer; }}
  .btn.active, .btn.primary {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
  main {{ max-width: 980px; margin: 0 auto; padding: 1.25rem 1rem 2.5rem; }}
  .card {{ background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 1.3rem; margin-bottom: 1rem; }}
  h1, h2, h3 {{ font-family: var(--font-serif); margin-top: 0; }}
  .eyebrow {{ font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--accent); font-weight: 700; margin: 0 0 0.25rem; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; margin-top: 0.75rem; }}
  th, td {{ border-bottom: 1px solid var(--border); text-align: left; padding: 0.55rem; vertical-align: top; }}
  th {{ font-size: 0.75rem; text-transform: uppercase; color: var(--accent); background: var(--elev); }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 0.85rem; }}
  .step {{ border: 1px solid var(--border); border-radius: 12px; padding: 1rem; background: var(--elev); }}
  .check-item {{ display: flex; gap: 0.55rem; align-items: flex-start; border: 1px solid var(--border); border-radius: 10px; padding: 0.65rem; background: var(--elev); cursor: pointer; }}
  .check-item.done {{ border-color: var(--accent); background: var(--accent-soft); }}
  textarea, input, select {{ width: 100%; border: 1px solid var(--border); border-radius: 10px; padding: 0.55rem 0.7rem; background: var(--surface); color: var(--ink); font-family: inherit; }}
  .quote {{ border-left: 3px solid var(--accent); margin: 0.75rem 0; padding: 0.45rem 0.9rem; background: var(--elev); font-family: var(--font-serif); font-style: italic; }}
  .pulpit {{ position: fixed; inset: 0; z-index: 50; background: var(--bg); overflow-y: auto; padding: 1.5rem; }}
</style>
</head>
<body>
  <header class="topbar">
    <div class="brand"><span class="mark">S</span> Sola Scriptura</div>
    <nav class="tabs" id="navTabs">
      <button class="btn active" data-tab="manual">Manual Expositivo</button>
      <button class="btn" data-tab="sermon">Oficina &amp; Púlpito</button>
      <button class="btn" data-tab="atlas">Atlas Bíblico</button>
      <button class="btn" data-tab="citations">Citações ABNT/SBL</button>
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
{manual_inline}
{atlas_inline}

let currentTab = 'manual';
let currentEra = 'jesus';
let selectedLoc = 'jerusalem';
let citFormat = 'ABNT';
let checkedIds = new Set(JSON.parse(localStorage.getItem('sola_embed_checks') || '[]'));
let citations = [
  {{ author: 'BERKHOF, Louis', title: 'Teologia Sistemática', publisher: 'Cultura Cristã', city: 'São Paulo', year: '2012' }},
  {{ author: 'CARDOSO, Dario', title: 'A Forma da Pregação Expositiva', publisher: 'Fides Reformata', city: 'São Paulo', year: '2018' }}
];
let activeSermon = JSON.parse(JSON.stringify(EXPOSITORY_MANUAL.sampleSermons[0]));
let timerSec = 0, timerInt = null;

function esc(s) {{ return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }}

function render() {{
  document.querySelectorAll('[data-tab]').forEach(b => b.classList.toggle('active', b.dataset.tab === currentTab));
  const root = document.getElementById('app');
  if (currentTab === 'manual') {{
    const m = EXPOSITORY_MANUAL;
    root.innerHTML = `
      <section class="card">
        <p class="eyebrow">Formação Ministerial · Método Histórico-Gramatical</p>
        <h1>${{esc(m.title)}}</h1>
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
        <p class="eyebrow">Modelos Completos</p>
        <h2>Exemplos Comentados (Jonas 1 &amp; Rute 1)</h2>
        ${{m.sampleSermons.map((sm, i) => `<div class="step" style="margin-bottom:0.85rem;"><p class="eyebrow">${{esc(sm.badge)}} · ${{esc(sm.passage)}}</p><h3>${{esc(sm.title)}}</h3><blockquote class="quote">"${{esc(sm.proposition)}}"</blockquote><button class="btn primary" data-load-sm="${{i}}">Carregar na Oficina &amp; Púlpito →</button></div>`).join('')}}
      </section>`;
  }} else if (currentTab === 'sermon') {{
    root.innerHTML = `
      <section class="card">
        <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:0.5rem;align-items:center;margin-bottom:0.85rem;">
          <div><p class="eyebrow">Oficina Homilética</p><h2 style="margin:0;">Esboço Expositivo &amp; Modo Púlpito</h2></div>
          <button class="btn primary" id="openPulpit">Abrir Modo Púlpito (Cronômetro) →</button>
        </div>
        <div class="grid" style="margin-bottom:0.75rem;">
          <div><label class="eyebrow">Título</label><input id="smTitle" value="${{esc(activeSermon.title)}}"></div>
          <div><label class="eyebrow">Passagem</label><input id="smPass" value="${{esc(activeSermon.passage)}}"></div>
        </div>
        <div style="margin-bottom:0.75rem;"><label class="eyebrow">Ideia Central</label><textarea id="smProp" rows="2">${{esc(activeSermon.proposition)}}</textarea></div>
        ${{activeSermon.sections.map((s, i) => `<div class="step" style="margin-bottom:0.65rem;"><input data-sh="${{i}}" value="${{esc(s.heading)}}" style="font-weight:700;margin-bottom:0.4rem;"><textarea data-sc="${{i}}" rows="3">${{esc(s.content)}}</textarea></div>`).join('')}}
      </section>`;
  }} else if (currentTab === 'atlas') {{
    const era = ATLAS_ERAS[currentEra];
    const loc = era.locations.find(l => l.id === selectedLoc) || era.locations[0];
    const dist = haversineKm(loc.lat, loc.lng, 31.7781, 35.2353);
    root.innerHTML = `
      <section class="card">
        <p class="eyebrow">Cartografia Bíblica</p>
        <h2>${{esc(era.title)}} (${{esc(era.period)}})</h2>
        <div class="tabs" style="margin-bottom:0.85rem;">
          ${{Object.entries(ATLAS_ERAS).map(([k,v]) => `<button class="btn ${{k===currentEra?'active':''}}" data-era="${{k}}">${{esc(v.title)}}</button>`).join('')}}
        </div>
        <div class="tabs" style="margin-bottom:1rem;">
          ${{era.locations.map(l => `<button class="btn ${{l.id===loc.id?'active':''}}" data-loc="${{l.id}}">${{esc(l.name)}}</button>`).join('')}}
        </div>
        <div class="step">
          <p class="eyebrow">${{esc(loc.region)}} · ${{dist === 0 ? 'Ponto de referência' : dist + ' km de Jerusalém'}}</p>
          <h3>${{esc(loc.name)}} (${{esc(loc.refs)}})</h3>
          <p><strong>Localização atual:</strong> ${{esc(loc.modernLocation)}}<br><strong>Relevo:</strong> ${{esc(loc.relief)}}</p>
          <p style="font-family:var(--font-serif);font-size:1.05rem;">${{esc(loc.summary)}}</p>
        </div>
      </section>`;
  }} else {{
    root.innerHTML = `
      <section class="card">
        <p class="eyebrow">Integridade Bibliográfica</p>
        <h2>Citações (${{citFormat}})</h2>
        <div class="tabs" style="margin-bottom:1rem;">
          <button class="btn ${{citFormat==='ABNT'?'active':''}}" data-cf="ABNT">ABNT</button>
          <button class="btn ${{citFormat==='SBL'?'active':''}}" data-cf="SBL">SBL</button>
        </div>
        ${{citations.map(c => `<div class="step" style="margin-bottom:0.6rem;">${{esc(citFormat==='ABNT' ? `${{c.author.toUpperCase()}}. ${{c.title}}. ${{c.city}}: ${{c.publisher}}, ${{c.year}}.` : `${{c.author}}, ${{c.title}} (${{c.city}}, ${{c.publisher}}, ${{c.year}}).`)}}</div>`).join('')}}
      </section>`;
  }}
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
  const t = e.target.closest('[data-tab]'); if (t) {{ currentTab = t.dataset.tab; render(); return; }}
  const th = e.target.closest('[data-theme]'); if (th) {{ document.documentElement.setAttribute('data-theme', th.dataset.theme); document.querySelectorAll('[data-theme]').forEach(b=>b.classList.toggle('active', b===th)); return; }}
  const era = e.target.closest('[data-era]'); if (era) {{ currentEra = era.dataset.era; selectedLoc = ATLAS_ERAS[currentEra].locations[0].id; render(); return; }}
  const loc = e.target.closest('[data-loc]'); if (loc) {{ selectedLoc = loc.dataset.loc; render(); return; }}
  const cf = e.target.closest('[data-cf]'); if (cf) {{ citFormat = cf.dataset.cf; render(); return; }}
  const lsm = e.target.closest('[data-load-sm]'); if (lsm) {{ activeSermon = JSON.parse(JSON.stringify(EXPOSITORY_MANUAL.sampleSermons[Number(lsm.dataset.loadSm)])); currentTab = 'sermon'; render(); return; }}
  if (e.target.id === 'openPulpit') openPulpit();
}});
document.addEventListener('change', (e) => {{
  const chk = e.target.closest('[data-chk]');
  if (!chk) return;
  const id = Number(chk.dataset.chk);
  if (chk.checked) checkedIds.add(id); else checkedIds.delete(id);
  try {{ localStorage.setItem('sola_embed_checks', JSON.stringify([...checkedIds])); }} catch {{}}
  render();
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
                "google_sites_bytes": embed_path.stat().st_size,
                "publish_zip": str(archive_path),
                "publish_zip_mb": round(archive_path.stat().st_size / (1024 * 1024), 2),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
