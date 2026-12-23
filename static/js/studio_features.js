/**
 * Sola Scriptura v3.0 — Módulo de Recursos Avançados:
 * 1. Mapa Visual de Conexões Bíblicas (Arco Canônico 50.905+) & Estúdio Interlinear
 * 2. Consulta Exegética Inteligente (Escrituras + RAG Privado Silencioso)
 * 3. Workspace de Igrejas: Planejador de Séries Expositivas, Links Compartilháveis & TTS/PWA
 */

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function esc(str) {
  return String(str ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

// ============================================================================
// 1. Leitura em Voz Alta (Web Speech API — pt-BR) + PWA Offline
// ============================================================================

const speechState = {
  active: false,
  mode: null, // 'chapter' | 'pulpit'
};

export function stopSpeech() {
  if ('speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
  speechState.active = false;
  speechState.mode = null;
  const chBtn = $('#btn-tts-chapter');
  if (chBtn) {
    chBtn.textContent = '🔊 Ouvir';
    chBtn.classList.remove('active');
  }
  const pulpBtn = $('#pulpit-tts-btn');
  if (pulpBtn) {
    pulpBtn.textContent = '🔊 Ouvir';
    pulpBtn.classList.remove('active');
  }
}

export function toggleSpeech(text, { mode = 'chapter', rate = 1.0, onToast = () => {} } = {}) {
  if (!('speechSynthesis' in window)) {
    onToast('Seu navegador não suporta leitura em voz alta (Web Speech API).');
    return;
  }
  if (speechState.active && speechState.mode === mode) {
    stopSpeech();
    onToast('Leitura em voz alta pausada.');
    return;
  }
  stopSpeech();
  const cleanText = String(text || '').trim();
  if (!cleanText) {
    onToast('Nenhum texto disponível para leitura em voz alta.');
    return;
  }

  const utter = new SpeechSynthesisUtterance(cleanText);
  utter.lang = 'pt-BR';
  utter.rate = Math.max(0.6, Math.min(1.8, Number(rate) || 1.0));
  utter.onend = () => stopSpeech();
  utter.onerror = () => stopSpeech();

  speechState.active = true;
  speechState.mode = mode;
  window.speechSynthesis.speak(utter);

  const btn = mode === 'chapter' ? $('#btn-tts-chapter') : $('#pulpit-tts-btn');
  if (btn) {
    btn.textContent = '⏹ Parar Áudio';
    btn.classList.add('active');
  }
  onToast('Lendo em voz alta (pt-BR)…');
}

export function registerPwa(onToast = () => {}) {
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register('/sw.js').catch(() => {});
    });
  }

  let deferredPrompt = null;
  const installBtn = $('#btn-install-pwa');
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferredPrompt = e;
    if (installBtn) installBtn.hidden = false;
  });

  installBtn?.addEventListener('click', async () => {
    if (!deferredPrompt) return;
    deferredPrompt.prompt();
    const res = await deferredPrompt.userChoice;
    deferredPrompt = null;
    installBtn.hidden = true;
    if (res?.outcome === 'accepted') {
      onToast('Sola Scriptura instalado para uso offline!');
    }
  });
}

// ============================================================================
// 2. Ideia 1: Mapa Visual de Conexões (Arco Canônico) & Estúdio Interlinear
// ============================================================================

const graphState = {
  scope: 'ALL',
  bookId: null,
  lastData: null,
};

export function populateStudioBookSelectors(books) {
  const graphSel = $('#graph-book-select');
  if (graphSel && books?.length) {
    graphSel.innerHTML =
      '<option value="">Todos os 66 livros (Arco Geral)</option>' +
      books.map((b) => `<option value="${b.id}">${esc(b.name_pt)} (${b.testament})</option>`).join('');
  }
  const ilSel = $('#il-book-select');
  if (ilSel && books?.length) {
    ilSel.innerHTML = books.map((b) => `<option value="${b.id}" ${b.id === 43 ? 'selected' : ''}>${esc(b.name_pt)}</option>`).join('');
  }
  const seriesSel = $('#series-book-select');
  if (seriesSel && books?.length) {
    seriesSel.innerHTML = books
      .map((b) => `<option value="${b.id}" ${b.id === 49 ? 'selected' : ''}>${esc(b.name_pt)} (${b.chapters} cap.)</option>`)
      .join('');
  }
}

export async function renderInterlinearInto(container, { api, version, bookId, chapter, verse }) {
  if (!container) return;
  container.innerHTML = '<p class="loading-state">Analisando raízes originais (Hebraico / Grego)…</p>';
  try {
    const data = await api(`/api/interlinear/${encodeURIComponent(version)}/${bookId}/${chapter}/${verse}`);
    const rootCount = data.matched_roots.length;
    container.innerHTML = `
      <div class="panel-head-inline" style="margin-bottom:0.45rem;">
        <span class="eyebrow" style="margin:0;">${esc(data.reference)} · ${esc(data.original_language)}</span>
        <span class="count-pill">${rootCount} raiz(es) Strong</span>
      </div>
      <p class="panel-hint" style="margin:0 0 0.65rem;">Clique em qualquer palavra destacada para inspecionar o lema original, definição e frequência na Bíblia (${data.cross_references_count} refs cruzadas).</p>
      <div class="interlinear-grid">
        ${data.words
          .map((w, idx) => {
            const lx = w.lexicon;
            return `
              <button type="button" class="il-word-chip ${lx ? 'has-root' : ''}" data-il-idx="${idx}">
                <span class="il-surface">${esc(w.surface)}</span>
                ${lx ? `<span class="il-orig" lang="${lx.language === 'hebrew' ? 'he' : 'grc'}">${esc(lx.lemma)}</span>` : ''}
                <span class="il-meta">${lx ? esc(lx.strong_code) : w.bible_occurrences > 0 ? `${w.bible_occurrences}×` : '·'}</span>
              </button>`;
          })
          .join('')}
      </div>
      <div class="il-detail-card" id="il-detail-${bookId}-${chapter}-${verse}">
        ${
          data.matched_roots.length
            ? data.matched_roots
                .map(
                  (lx) => `
              <div class="commentary-card" style="margin-bottom:0.6rem;">
                <div class="lex-card-top">
                  <span class="lex-lemma" lang="${lx.language === 'hebrew' ? 'he' : 'grc'}">${esc(lx.lemma)}</span>
                  <span class="lex-strong">${esc(lx.strong_code)} · ${lx.occurrences.toLocaleString('pt-BR')}×</span>
                </div>
                <p class="lex-translit">${esc(lx.transliteration)} — ${esc(lx.pos)}</p>
                <p class="lex-gloss">${esc(lx.gloss_pt)}</p>
                <p class="lex-def">${esc(lx.definition_pt)}</p>
              </div>`
                )
                .join('')
            : '<p class="empty-state">Nenhuma raiz Strong cadastrada neste versículo ainda; consulte a contagem de ocorrências acima ou clique em uma palavra.</p>'
        }
      </div>
    `;

    const detailBox = container.querySelector(`#il-detail-${bookId}-${chapter}-${verse}`);
    container.querySelectorAll('[data-il-idx]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const w = data.words[Number(btn.dataset.ilIdx)];
        if (!w || !detailBox) return;
        if (w.lexicon) {
          const lx = w.lexicon;
          detailBox.innerHTML = `
            <div class="commentary-card">
              <div class="lex-card-top">
                <span class="lex-lemma" lang="${lx.language === 'hebrew' ? 'he' : 'grc'}">${esc(lx.lemma)}</span>
                <span class="lex-strong">${esc(lx.strong_code)} · ${lx.occurrences.toLocaleString('pt-BR')}× no original</span>
              </div>
              <p class="lex-translit"><strong>${esc(w.surface)}</strong> ← ${esc(lx.transliteration)} (${esc(lx.pos)})</p>
              <p class="lex-gloss">${esc(lx.gloss_pt)}</p>
              <p class="lex-def">${esc(lx.definition_pt)}</p>
              <p class="panel-hint" style="margin:0.5rem 0 0;">Ocorrências do termo "${esc(w.surface)}" na ${esc(data.version)}: <strong>${w.bible_occurrences}</strong> versículo(s).</p>
            </div>`;
        } else {
          detailBox.innerHTML = `
            <div class="commentary-card">
              <h4>"${esc(w.surface)}"</h4>
              <p class="panel-hint" style="margin:0;">Ocorrências em ${esc(data.version)}: <strong>${w.bible_occurrences}</strong> versículo(s).</p>
            </div>`;
        }
      });
    });
  } catch (err) {
    container.innerHTML = `<p class="form-error">${esc(err.message)}</p>`;
  }
}

export async function loadConnectionsView({ api, readerState, bookId = null, chapter = null } = {}) {
  if (bookId !== null) {
    graphState.bookId = bookId ? Number(bookId) : null;
    const sel = $('#graph-book-select');
    if (sel) sel.value = graphState.bookId ? String(graphState.bookId) : '';
    if (graphState.bookId) {
      const ilSel = $('#il-book-select');
      const ilCh = $('#il-chapter-input');
      const ilVs = $('#il-verse-input');
      if (ilSel) ilSel.value = String(graphState.bookId);
      if (ilCh && chapter) ilCh.value = String(chapter);
      if (ilVs) ilVs.value = '1';
    }
  }

  $$('[data-graph-scope]').forEach((b) => b.classList.toggle('active', b.dataset.graphScope === graphState.scope));

  const canvas = $('#bible-arc-canvas');
  const pairsBox = $('#graph-pairs-list');
  canvas.innerHTML = '<p class="loading-state">Renderizando arcos das 50.905+ referências cruzadas…</p>';

  try {
    const params = new URLSearchParams({ scope: graphState.scope, min_links: graphState.bookId ? '1' : '12' });
    if (graphState.bookId) params.set('book_id', String(graphState.bookId));
    const data = await api(`/api/graph/arc?${params.toString()}`);
    graphState.lastData = data;

    $('#graph-stats-bar').innerHTML = `
      <span><strong>${data.total_cross_references.toLocaleString('pt-BR')}</strong> referências cruzadas no banco</span>
      <span><strong>${data.ot_nt_cross_references.toLocaleString('pt-BR')}</strong> pontes Antigo ↔ Novo Testamento</span>
      <span><strong>${data.edges.length}</strong> arcos visíveis neste recorte</span>
    `;

    renderBibleArcSvg(canvas, data, (clickedBookId) => {
      graphState.bookId = graphState.bookId === clickedBookId ? null : clickedBookId;
      const sel = $('#graph-book-select');
      if (sel) sel.value = graphState.bookId ? String(graphState.bookId) : '';
      loadConnectionsView({ api, readerState });
    });

    // Painel de pares principais ou Teia do Capítulo
    if (chapter && graphState.bookId) {
      const web = await api(`/api/graph/chapter/${graphState.bookId}/${chapter}?version=${encodeURIComponent(readerState?.version || 'ARC1911')}`);
      $('#graph-pairs-heading').textContent = `Teia de ${web.book?.name_pt || ''} ${chapter} (${web.total_links} conexões)`;
      pairsBox.innerHTML = web.links.length
        ? web.links
            .slice(0, 14)
            .map(
              (lk) => `
            <div class="verse-result-card">
              <div class="verse-result-head">
                <strong>v.${lk.local_verse} ${lk.direction === 'outgoing' ? '→' : '←'} ${esc(lk.target_ref)}</strong>
                <button type="button" class="xref-jump-btn" data-jump-book="${lk.target_book}" data-jump-chapter="${lk.target_chapter}" data-jump-verse="${lk.target_verse}">Abrir →</button>
              </div>
              <p class="panel-hint" style="margin:0;">${esc(lk.excerpt)}</p>
            </div>`
            )
            .join('')
        : '<p class="empty-state">Nenhuma conexão registrada para este capítulo.</p>';
    } else if (data.sample_pairs?.length) {
      const bObj = data.books.find((b) => b.id === graphState.bookId);
      $('#graph-pairs-heading').textContent = `Conexões Reais de ${bObj?.name_pt || 'Livro Selecionado'}`;
      pairsBox.innerHTML = data.sample_pairs
        .map(
          (p) => `
          <div class="verse-result-card">
            <div class="verse-result-head">
              <strong>${esc(p.from_ref)} ↔ ${esc(p.to_ref)}</strong>
              <div class="block-controls">
                <button type="button" class="tool-chip" data-jump-book="${p.from_book}" data-jump-chapter="${p.from_chapter}" data-jump-verse="${p.from_verse}">${esc(p.from_ref)}</button>
                <button type="button" class="tool-chip" data-jump-book="${p.to_book}" data-jump-chapter="${p.to_chapter}" data-jump-verse="${p.to_verse}">${esc(p.to_ref)}</button>
              </div>
            </div>
            <p class="panel-hint" style="margin:0;">"${esc(p.from_text)}…"</p>
          </div>`
        )
        .join('');
    } else {
      $('#graph-pairs-heading').textContent = 'Maiores Pontes Entre Livros da Bíblia';
      pairsBox.innerHTML = data.edges
        .slice(0, 12)
        .map(
          (e) => `
          <div class="verse-result-card">
            <div class="verse-result-head">
              <strong>${esc(e.from_name)} ↔ ${esc(e.to_name)}</strong>
              <span class="count-pill">${e.weight} conexões</span>
            </div>
            <p class="panel-hint" style="margin:0;">${e.cross_testament ? 'Ponte Antigo ↔ Novo Testamento' : 'Conexão intratestamentária'} · Clique no livro no arco para ver os versículos.</p>
          </div>`
        )
        .join('');
    }

    // Estúdio Interlinear inicial (acompanha livro selecionado ou João 1:1)
    const ilBook = Number($('#il-book-select')?.value || graphState.bookId || 43);
    const ilCh = Number($('#il-chapter-input')?.value || chapter || 1);
    const ilVs = Number($('#il-verse-input')?.value || 1);
    await renderInterlinearInto($('#studio-interlinear-body'), {
      api,
      version: readerState?.version || 'ARC1911',
      bookId: ilBook,
      chapter: ilCh,
      verse: ilVs,
    });
  } catch (err) {
    canvas.innerHTML = `<p class="form-error">${esc(err.message)}</p>`;
  }
}

function renderBibleArcSvg(container, data, onSelectBook) {
  const W = 1100;
  const H = 370;
  const padX = 28;
  const baseY = 305;
  const books = data.books || [];
  const step = (W - padX * 2) / Math.max(1, books.length - 1);
  const posX = new Map(books.map((b, i) => [b.id, padX + i * step]));
  const maxWeight = Math.max(1, ...data.edges.map((e) => e.weight));
  const maxConn = Math.max(1, ...books.map((b) => b.connections || 1));

  const arcsSvg = data.edges
    .map((e) => {
      const x1 = posX.get(e.from_book);
      const x2 = posX.get(e.to_book);
      if (x1 === undefined || x2 === undefined) return '';
      const dist = Math.abs(x2 - x1);
      const radiusY = Math.min(baseY - 22, Math.max(26, dist * 0.42));
      const midX = (x1 + x2) / 2;
      const stroke = e.cross_testament ? '#9e5d24' : e.from_book <= 39 ? '#2c4c70' : '#4a7353';
      const sw = (0.7 + (e.weight / maxWeight) * 2.6).toFixed(2);
      const opacity = (0.18 + (e.weight / maxWeight) * 0.62).toFixed(2);
      return `<path class="arc-edge" d="M ${x1.toFixed(1)} ${baseY} Q ${midX.toFixed(1)} ${(baseY - radiusY).toFixed(1)} ${x2.toFixed(1)} ${baseY}" stroke="${stroke}" stroke-width="${sw}" stroke-opacity="${opacity}"><title>${esc(e.from_name)} ↔ ${esc(e.to_name)}: ${e.weight} referências</title></path>`;
    })
    .join('');

  const dividerX = ((posX.get(39) || 0) + (posX.get(40) || 0)) / 2;

  const ticksSvg = books
    .map((b, idx) => {
      const x = posX.get(b.id);
      const barH = 6 + Math.round(((b.connections || 0) / maxConn) * 22);
      const isSelected = data.book_id === b.id;
      const fill = isSelected ? '#9e5d24' : b.testament === 'AT' ? '#2c4c70' : '#4a7353';
      const showLabel = isSelected || idx % 3 === 0 || b.id === 1 || b.id === 19 || b.id === 23 || b.id === 40 || b.id === 43 || b.id === 45 || b.id === 66;
      return `
        <g class="arc-book-tick" data-arc-book="${b.id}" data-arc-name="${esc(b.name_pt)}" data-arc-conn="${b.connections}">
          <rect x="${(x - 5).toFixed(1)}" y="${baseY + 2}" width="10" height="${barH}" rx="2" fill="${fill}" opacity="${isSelected ? 1 : 0.72}"></rect>
          ${showLabel ? `<text x="${x.toFixed(1)}" y="${baseY + 42}" text-anchor="middle" font-size="9.5" fill="currentColor" opacity="${isSelected ? 1 : 0.78}" font-weight="${isSelected ? '700' : '500'}">${esc(b.abbrev_pt)}</text>` : ''}
        </g>`;
    })
    .join('');

  container.innerHTML = `
    <svg class="bible-arc-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Arco visual de referências cruzadas de Gênesis a Apocalipse">
      <line x1="${dividerX.toFixed(1)}" y1="20" x2="${dividerX.toFixed(1)}" y2="${baseY + 28}" stroke="currentColor" stroke-opacity="0.18" stroke-dasharray="4 4"></line>
      <text x="${(dividerX - 12).toFixed(1)}" y="24" text-anchor="end" font-size="11" fill="currentColor" opacity="0.6" font-weight="600">ANTIGO TESTAMENTO (39)</text>
      <text x="${(dividerX + 12).toFixed(1)}" y="24" text-anchor="start" font-size="11" fill="currentColor" opacity="0.6" font-weight="600">NOVO TESTAMENTO (27)</text>
      ${arcsSvg}
      <line x1="${padX}" y1="${baseY}" x2="${W - padX}" y2="${baseY}" stroke="currentColor" stroke-opacity="0.2"></line>
      ${ticksSvg}
      <g font-size="10.5" fill="currentColor" opacity="0.72">
        <circle cx="34" cy="${H - 12}" r="4" fill="#9e5d24"></circle><text x="44" y="${H - 8}">Pontes AT ↔ NT</text>
        <circle cx="170" cy="${H - 12}" r="4" fill="#2c4c70"></circle><text x="180" y="${H - 8}">Antigo Testamento</text>
        <circle cx="320" cy="${H - 12}" r="4" fill="#4a7353"></circle><text x="330" y="${H - 8}">Novo Testamento</text>
      </g>
    </svg>
  `;

  const caption = $('#graph-hover-caption');
  container.querySelectorAll('[data-arc-book]').forEach((g) => {
    g.addEventListener('mouseenter', () => {
      if (caption) {
        caption.innerHTML = `<strong>${esc(g.dataset.arcName)}</strong> · ${Number(g.dataset.arcConn).toLocaleString('pt-BR')} conexões totais. Clique para filtrar os arcos deste livro.`;
      }
    });
    g.addEventListener('click', () => onSelectBook(Number(g.dataset.arcBook)));
  });
}

export function initConnectionsEvents({ api, readerState }) {
  $('#view-conexoes')?.addEventListener('click', (e) => {
    const scopeBtn = e.target.closest('[data-graph-scope]');
    if (scopeBtn) {
      graphState.scope = scopeBtn.dataset.graphScope;
      loadConnectionsView({ api, readerState });
    }
  });

  $('#graph-book-select')?.addEventListener('change', (e) => {
    graphState.bookId = e.target.value ? Number(e.target.value) : null;
    loadConnectionsView({ api, readerState });
  });

  $('#btn-graph-reset')?.addEventListener('click', () => {
    graphState.scope = 'ALL';
    graphState.bookId = null;
    const sel = $('#graph-book-select');
    if (sel) sel.value = '';
    loadConnectionsView({ api, readerState });
  });

  $('#btn-run-interlinear')?.addEventListener('click', () => {
    const bookId = Number($('#il-book-select')?.value || 43);
    const chapter = Math.max(1, Number($('#il-chapter-input')?.value || 1));
    const verse = Math.max(1, Number($('#il-verse-input')?.value || 1));
    renderInterlinearInto($('#studio-interlinear-body'), {
      api,
      version: readerState?.version || 'ARC1911',
      bookId,
      chapter,
      verse,
    });
  });
}

// ============================================================================
// 3. Ideia 2: Pesquisa Exegética Inteligente (Escrituras + RAG Silencioso)
// ============================================================================

export function initRagResearchEvents({ api, readerState, handleApiError }) {
  const form = $('#rag-research-form');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const q = $('#rag-question-input')?.value.trim();
    if (!q || q.length < 3) return;
    const btn = $('#btn-run-rag');
    const out = $('#rag-research-results');
    btn.disabled = true;
    btn.textContent = 'Sintetizando…';
    out.hidden = false;
    out.innerHTML = '<p class="loading-state">Consultando Escrituras, léxico original e base teológica…</p>';

    try {
      const res = await api('/api/ai/research', {
        method: 'POST',
        body: JSON.stringify({ question: q, version: readerState?.version || 'ARC1911' }),
      });

      out.innerHTML = `
        <article class="rag-answer-card">
          <div class="panel-head-inline" style="margin-bottom:0.5rem;">
            <span class="eyebrow" style="margin:0;">Síntese Exegética · ${res.rag_enriched ? 'Escrituras + Base Teológica Integrada' : 'Escrituras & Léxico'}</span>
            <button type="button" class="tool-chip" id="btn-close-rag-res">Fechar</button>
          </div>
          <p style="font-family:var(--font-serif);font-size:1.08rem;margin:0 0 0.75rem;">${esc(res.summary)}</p>
          <ul class="rag-answer-list">
            ${res.exegetical_points.map((p) => `<li>${esc(p)}</li>`).join('')}
          </ul>
          <p class="panel-hint" style="margin:0.75rem 0;"><strong>Aplicação pastoral:</strong> ${esc(res.pastoral_application)}</p>
          ${
            res.key_verses?.length
              ? `<div class="pills-wrap" style="margin-top:0.75rem;">
                  ${res.key_verses
                    .map(
                      (v) => `<button type="button" class="tool-chip" data-jump-book="${v.book_id}" data-jump-chapter="${v.chapter}" data-jump-verse="${v.verse}">${esc(v.reference)} →</button>`
                    )
                    .join('')}
                </div>`
              : ''
          }
        </article>
      `;
      $('#btn-close-rag-res')?.addEventListener('click', () => {
        out.hidden = true;
      });
    } catch (err) {
      out.innerHTML = `<p class="form-error">${esc(err.message)}</p>`;
      handleApiError(err);
    } finally {
      btn.disabled = false;
      btn.textContent = '✨ Sintetizar Resposta';
    }
  });
}

// ============================================================================
// 4. Ideia 3: Workspace de Igrejas (Séries Expositivas + Links Compartilháveis)
// ============================================================================

const seriesState = {
  items: [],
  activeId: null,
};

export function getActiveSeries() {
  return seriesState.items.find((s) => s.id === seriesState.activeId) || seriesState.items[0] || null;
}

export async function refreshSeriesView({ api, getUser, handleApiError, showToast = () => {}, onOpenSermon, onOpenStudy }) {
  const logged = Boolean(getUser());
  $('#series-login-gate').hidden = logged;
  $('#series-workspace').hidden = !logged;
  $('#series-header-actions').hidden = !logged;
  if (!logged) return;

  try {
    const data = await api('/api/series');
    seriesState.items = data.series || [];
    if (!seriesState.activeId || !seriesState.items.some((s) => s.id === seriesState.activeId)) {
      seriesState.activeId = seriesState.items[0]?.id || null;
    }
    renderSeriesUI({ api, getUser, handleApiError, showToast, onOpenSermon, onOpenStudy });
  } catch (err) {
    handleApiError(err, 'Não foi possível carregar suas séries expositivas.');
  }
}

function renderSeriesUI({ api, getUser = () => true, handleApiError, showToast = () => {}, onOpenSermon, onOpenStudy }) {
  const active = getActiveSeries();
  $('#series-list').innerHTML = seriesState.items.length
    ? seriesState.items
        .map(
          (s) => `
        <button type="button" class="list-card-btn ${s.id === active?.id ? 'active' : ''}" data-select-series="${s.id}">
          <strong>${esc(s.title)}</strong>
          <span>${esc(s.book_name)} · ${s.weeks_count} domingos</span>
        </button>`
        )
        .join('')
    : '<p class="empty-state">Nenhuma série criada ainda. Escolha um livro acima para gerar o calendário.</p>';

  const detail = $('#series-detail-area');
  if (!active) {
    detail.innerHTML = '<div class="panel-box"><p class="empty-state">Crie sua primeira série expositiva acima para dividir um livro bíblico em domingos com Sermão + EBD + Devocional sincronizados.</p></div>';
    return;
  }

  detail.innerHTML = `
    <div class="editor-header-card" style="margin-bottom:1rem;">
      <div class="panel-head-inline">
        <div>
          <p class="eyebrow" style="margin:0;">Série Expositiva · ${esc(active.book_name)} (${active.weeks_count} semanas)</p>
          <h2 style="font-family:var(--font-display);font-size:1.85rem;margin:0.15rem 0 0;">${esc(active.title)}</h2>
        </div>
        <button type="button" class="btn-logout-mini" id="btn-delete-series">Excluir série</button>
      </div>
      <p class="panel-hint" style="margin:0.4rem 0 0;">Início previsto: <strong>${esc(active.start_date || 'A definir')}</strong> · Clique em "Gerar Trio da Semana" em qualquer domingo para criar automaticamente o Sermão, o Guia de Célula/EBD e o Devocional.</p>
    </div>

    ${active.weeks
      .map(
        (w) => `
      <article class="series-week-card">
        <div class="series-week-head">
          <div>
            <span class="eyebrow" style="margin:0;">Domingo ${w.week_number} · ${esc(w.preach_date)}</span>
            <h3 style="font-family:var(--font-display);font-size:1.35rem;margin:0.15rem 0;">${esc(w.title)}</h3>
            <p class="panel-hint" style="margin:0;"><strong>Passagem:</strong> ${esc(w.passage)} · ${esc(w.theme)}</p>
          </div>
          <span class="series-status-badge ${w.status === 'pronto' ? 'ready' : ''}">${w.status === 'pronto' ? 'Trio Pronto ✓' : 'Planejado'}</span>
        </div>

        <div class="sample-sermon-actions" style="margin-top:0.85rem;padding-top:0.75rem;">
          ${
            w.sermon_id
              ? `<button type="button" class="btn-primary-sm" data-open-week-sermon="${w.sermon_id}">Abrir Sermão (Púlpito) →</button>`
              : `<button type="button" class="btn-primary-sm" data-gen-week="${active.id}:${w.id}">✨ Gerar Trio (Sermão + EBD + Devocional)</button>`
          }
          ${w.study_id ? `<button type="button" class="btn-outline" data-open-week-study="${w.study_id}">Abrir Guia de EBD / Célula →</button>` : ''}
        </div>

        ${w.devotional_text ? `<div class="devotional-box">${esc(w.devotional_text)}</div>` : ''}
      </article>`
      )
      .join('')}
  `;

  $('#btn-delete-series')?.addEventListener('click', async () => {
    try {
      await api(`/api/series/${active.id}`, { method: 'DELETE' });
      seriesState.activeId = null;
      showToast('Série removida.');
      refreshSeriesView({ api, getUser, handleApiError, showToast, onOpenSermon, onOpenStudy });
    } catch (err) {
      handleApiError(err);
    }
  });
}

export function initSeriesEvents({ api, getUser, handleApiError, showToast, onOpenSermon, onOpenStudy }) {
  $('#series-create-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = $('#btn-create-series');
    btn.disabled = true;
    btn.textContent = 'Criando calendário…';
    try {
      const res = await api('/api/series', {
        method: 'POST',
        body: JSON.stringify({
          book_id: Number($('#series-book-select').value),
          weeks_count: Number($('#series-weeks-input').value || 6),
          start_date: $('#series-start-date').value || '',
          title: $('#series-title-input').value.trim(),
        }),
      });
      seriesState.activeId = res.series.id;
      $('#series-title-input').value = '';
      showToast(`Série "${res.series.title}" criada no calendário!`);
      await refreshSeriesView({ api, getUser, handleApiError, onOpenSermon, onOpenStudy });
    } catch (err) {
      handleApiError(err);
    } finally {
      btn.disabled = false;
      btn.textContent = '+ Criar Série no Calendário';
    }
  });

  $('#view-series')?.addEventListener('click', async (e) => {
    const sel = e.target.closest('[data-select-series]');
    if (sel) {
      seriesState.activeId = Number(sel.dataset.selectSeries);
      renderSeriesUI({ api, handleApiError, onOpenSermon, onOpenStudy });
      return;
    }

    const genBtn = e.target.closest('[data-gen-week]');
    if (genBtn) {
      const [sid, wid] = genBtn.dataset.genWeek.split(':').map(Number);
      genBtn.disabled = true;
      genBtn.textContent = 'Gerando trio…';
      try {
        await api(`/api/series/${sid}/weeks/${wid}/generate`, { method: 'POST' });
        showToast('Sermão, Guia de EBD/Célula e Devocional gerados e salvos!');
        await refreshSeriesView({ api, getUser, handleApiError, onOpenSermon, onOpenStudy });
      } catch (err) {
        handleApiError(err);
        genBtn.disabled = false;
        genBtn.textContent = '✨ Gerar Trio (Sermão + EBD + Devocional)';
      }
      return;
    }

    const openSm = e.target.closest('[data-open-week-sermon]');
    if (openSm) {
      onOpenSermon(Number(openSm.dataset.openWeekSermon));
      return;
    }
    const openSt = e.target.closest('[data-open-week-study]');
    if (openSt) {
      onOpenStudy(Number(openSt.dataset.openWeekStudy));
    }
  });

  $('#btn-share-series')?.addEventListener('click', () => {
    const active = getActiveSeries();
    if (active) shareResource({ api, resourceType: 'series', resourceId: active.id, showToast, handleApiError });
  });
}

export async function shareResource({ api, resourceType, resourceId, showToast, handleApiError }) {
  try {
    const res = await api('/api/share', {
      method: 'POST',
      body: JSON.stringify({ resource_type: resourceType, resource_id: resourceId }),
    });
    const fullUrl = `${window.location.origin}/${res.share_hash}`;
    try {
      await navigator.clipboard.writeText(fullUrl);
    } catch {}
    showToast(`Link público copiado! Abra em ${res.share_hash}`);
    return res;
  } catch (err) {
    handleApiError(err);
    return null;
  }
}

export async function loadSharedView({ api, token }) {
  const box = $('#shared-view-body');
  if (!box) return;
  box.innerHTML = '<p class="loading-state">Carregando material público compartilhado…</p>';
  try {
    const data = await api(`/api/share/${encodeURIComponent(token)}`);
    const c = data.content;

    let bodyHtml = '';
    if (c.type === 'study') {
      bodyHtml = `
        <p class="panel-hint"><strong>Passagem:</strong> ${esc(c.passage)} · <strong>Tema:</strong> ${esc(c.theme)}</p>
        ${(c.blocks || [])
          .map(
            (b) => `
          <section class="library-entry-card">
            <h3>${esc(b.type)}</h3>
            <div style="white-space:pre-line;font-family:var(--font-serif);font-size:1.05rem;">${esc(b.content)}</div>
          </section>`
          )
          .join('')}
      `;
    } else if (c.type === 'sermon') {
      bodyHtml = `
        <p class="panel-hint"><strong>Estilo:</strong> ${esc(c.style)} · <strong>Passagem:</strong> ${esc(c.passage)} · <strong>Público:</strong> ${esc(c.audience)}</p>
        ${c.proposition ? `<blockquote class="study-quote">"${esc(c.proposition)}"</blockquote>` : ''}
        ${(c.sections || [])
          .map(
            (s) => `
          <section class="library-entry-card">
            <h3>${esc(s.heading)}</h3>
            <div style="white-space:pre-line;font-family:var(--font-serif);font-size:1.05rem;">${esc(s.content)}</div>
          </section>`
          )
          .join('')}
      `;
    } else if (c.type === 'series') {
      bodyHtml = `
        <p class="panel-hint"><strong>Livro:</strong> ${esc(c.book_name)} · <strong>Duração:</strong> ${c.weeks_count} domingos · <strong>Início:</strong> ${esc(c.start_date)}</p>
        ${(c.weeks || [])
          .map(
            (w) => `
          <article class="series-week-card">
            <span class="eyebrow">Domingo ${w.week_number} · ${esc(w.preach_date)}</span>
            <h3 style="margin:0.15rem 0;">${esc(w.title)}</h3>
            <p class="panel-hint" style="margin:0;"><strong>Passagem:</strong> ${esc(w.passage)}</p>
            ${w.devotional_text ? `<div class="devotional-box">${esc(w.devotional_text)}</div>` : ''}
          </article>`
          )
          .join('')}
      `;
    }

    box.innerHTML = `
      <div class="shared-banner">
        <div>
          <p class="eyebrow" style="margin:0;">Sola Scriptura · Leitura Pública Compartilhada (${data.views} visualizações)</p>
          <h1 id="shared-heading" style="font-family:var(--font-display);font-size:2.1rem;margin:0.2rem 0 0;">${esc(c.title)}</h1>
          <p class="panel-hint" style="margin:0.2rem 0 0;">Compartilhado por <strong>${esc(c.author_name || 'Professor / Pastor')}</strong></p>
        </div>
        <button type="button" class="btn-outline" data-nav="biblia">Abrir Bíblia Sagrada →</button>
      </div>
      ${bodyHtml}
    `;
  } catch (err) {
    box.innerHTML = `<p class="form-error">${esc(err.message)}</p><p class="panel-hint">Verifique se o link compartilhado está completo.</p>`;
  }
}
