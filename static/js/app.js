/**
 * Sola Scriptura — Aplicação Editorial Unificada
 * Leitor Bíblico, Assuntos e Temas, Estudos, Sermões + Modo Púlpito, Atlas, Léxico,
 * Biblioteca, Citações ABNT/SBL, Impressão PDF A4 e Área Privada do Curador (Backend Admin).
 */

import { ATLAS_ERAS, SERMON_TEMPLATES, haversineKm } from './atlas_data.js';
import { EXPOSITORY_MANUAL } from './manual_data.js';
import {
  initConnectionsEvents,
  initRagResearchEvents,
  initSeriesEvents,
  loadConnectionsView,
  loadSharedView,
  populateStudioBookSelectors,
  refreshSeriesView,
  registerPwa,
  renderInterlinearInto,
  shareResource,
  stopSpeech,
  toggleSpeech,
} from './studio_features.js';

const state = {
  user: null,
  versions: [],
  books: [],
  stats: {},
  currentView: 'inicio',
  reader: {
    version: 'ARC1911',
    compare: '',
    bookId: 43,
    chapter: 1,
    selectedVerse: null,
    showRefs: true,
    fontSize: 1.24,
    chapterData: null,
    prev: null,
    next: null,
  },
  topics: {
    lastSearch: null,
    activeDetail: null,
  },
  studies: {
    items: [],
    activeId: null,
    saveTimer: null,
  },
  sermons: {
    items: [],
    activeId: null,
    saveTimer: null,
    pulpitFontSize: 22,
    pulpitSeconds: 0,
    pulpitRunning: false,
    pulpitTimer: null,
  },
  manual: {
    tab: 'all',
    checkedIds: JSON.parse(localStorage.getItem('sola_manual_checks') || '[]'),
  },
  atlas: {
    era: 'jesus',
    layer: 'voyager',
    selectedId: 'jerusalem',
    mapInstance: null,
  },
  lexicon: {
    lang: 'all',
    q: '',
    sort: 'freq',
  },
  library: {
    type: 'all',
    modules: [],
    activeCode: null,
  },
  citations: {
    format: 'ABNT',
    items: [],
  },
  pdfDocType: 'sermon',
  modalAuthMode: 'login',
  modalCuratorIntent: false,
  gateAuthMode: 'register',
  versionTapCount: 0,
  versionTapTimer: null,
};

const HERO_VERSES = {
  john1: {
    pt: 'No princípio era o Verbo, e o Verbo estava com Deus, e o Verbo era Deus.',
    orig: 'ἐν ἀρχῇ ἦν ὁ λόγος,<br>καὶ ὁ λόγος ἦν πρὸς<br>τὸν θεόν, καὶ θεὸς ἦν ὁ<br>λόγος.',
    lang: 'grc',
    dir: 'ltr',
    caption: 'Textus Receptus · João 1:1 · Grego Koiné',
  },
  gen1: {
    pt: 'No princípio creou Deus os céus e a terra. E disse Deus: Haja luz: e houve luz.',
    orig: 'בְּרֵאשִׁית בָּרָא אֱלֹהִים<br>אֵת הַשָּׁמַיִם וְאֵת הָאָרֶץ<br>וַיֹּאמֶר אֱלֹהִים יְהִי אוֹר',
    lang: 'he',
    dir: 'rtl',
    caption: 'Códice de Leningrado · Gênesis 1:1, 3 · Hebraico Bíblico',
  },
};

const VIEW_LABELS = {
  inicio: 'Início',
  biblia: 'Bíblia Sagrada',
  conexoes: 'Conexões & Interlinear',
  temas: 'Assuntos e Temas',
  estudos: 'Estudos Bíblicos',
  sermoes: 'Sermões & Homilética',
  series: 'Séries Expositivas',
  manual: 'Manual de Pregação Expositiva',
  atlas: 'Atlas Bíblico',
  lexico: 'Léxico Hebraico & Grego',
  biblioteca: 'Biblioteca',
  citacoes: 'Citações ABNT / SBL',
  compartilhado: 'Leitura Compartilhada',
  conta: 'Favoritos e Anotações',
  curador: 'Curadoria Privada',
};

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function escapeHtml(str) {
  return String(str ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

async function api(url, options = {}) {
  const res = await fetch(url, {
    credentials: 'same-origin',
    headers: {
      ...(options.body && !(options.body instanceof ArrayBuffer) && !(options.body instanceof Blob)
        ? { 'Content-Type': 'application/json' }
        : {}),
      ...(options.headers || {}),
    },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.detail || `Erro ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return data;
}

let toastTimer = null;
function showToast(message) {
  const el = $('#toast');
  el.textContent = message;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    el.hidden = true;
  }, 3200);
}

// ============================================================================
// 1. Ambientes de Leitura (Claro / Sépia / Noturno)
// ============================================================================

function setTheme(theme) {
  const valid = ['light', 'sepia', 'dark'].includes(theme) ? theme : 'sepia';
  document.documentElement.setAttribute('data-theme', valid);
  localStorage.setItem('sola_theme', valid);
  $$('[data-theme-set]').forEach((btn) => btn.classList.toggle('active', btn.dataset.themeSet === valid));
}

function initTheme() {
  const saved = localStorage.getItem('sola_theme') || 'sepia';
  setTheme(saved);
  $$('[data-theme-set]').forEach((btn) => {
    btn.addEventListener('click', () => setTheme(btn.dataset.themeSet));
  });
}

// ============================================================================
// 2. Roteamento e Telemetria Anônima Real
// ============================================================================

function trackVisit(viewKey) {
  if (viewKey === 'curador' || viewKey === 'compartilhado') return;
  fetch('/api/telemetry/visit', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ page_key: viewKey, page_label: VIEW_LABELS[viewKey] || viewKey }),
  }).catch(() => {});
}

function handleApiError(err, fallbackMsg = 'Ocorreu um erro ao carregar os dados.') {
  if (err?.status === 401) {
    state.user = null;
    renderAuthUI();
    showToast('Sua sessão expirou. Faça login novamente com seu e-mail.');
    return;
  }
  showToast(err?.message || fallbackMsg);
}

function navigateTo(viewName, { pushHash = true, graphBookId = null, graphChapter = null } = {}) {
  stopSpeech();
  let shareToken = null;
  let cleanView = viewName || 'inicio';
  if (cleanView.startsWith('compartilhado/')) {
    shareToken = cleanView.split('/')[1] || '';
    cleanView = 'compartilhado';
  }

  const valid = [
    'inicio', 'biblia', 'conexoes', 'temas', 'estudos', 'sermoes', 'series',
    'manual', 'atlas', 'lexico', 'biblioteca', 'citacoes', 'compartilhado', 'conta', 'curador',
  ];
  const target = valid.includes(cleanView) ? cleanView : 'inicio';

  if (target === 'curador' && state.user?.role !== 'admin') {
    openCuratorLogin();
    return;
  }
  if (target === 'conta' && !state.user) {
    openAuthDialog('login');
    return;
  }

  state.currentView = target;
  $$('.view').forEach((sec) => sec.classList.toggle('active', sec.id === `view-${target}`));
  $$('[data-nav]').forEach((link) => link.classList.toggle('active', link.dataset.nav === target));

  const moreActive = ['series', 'atlas', 'lexico', 'biblioteca', 'citacoes'].includes(target);
  $('#nav-more-btn')?.classList.toggle('active', moreActive);
  if ($('#nav-more-menu')) $('#nav-more-menu').hidden = true;
  if ($('#mobile-drawer')) $('#mobile-drawer').hidden = true;

  const targetHash = shareToken ? `#compartilhado/${shareToken}` : `#${target}`;
  if (pushHash && location.hash !== targetHash) {
    history.pushState(null, '', targetHash);
  }
  window.scrollTo({ top: 0, behavior: 'instant' });
  trackVisit(target);

  if (target === 'biblia' && !state.reader.chapterData) loadChapter();
  else if (target === 'conexoes') loadConnectionsView({ api, readerState: state.reader, bookId: graphBookId, chapter: graphChapter });
  else if (target === 'temas') refreshTopicsView();
  else if (target === 'estudos') refreshStudiesView();
  else if (target === 'sermoes') refreshSermonsView();
  else if (target === 'series') {
    refreshSeriesView({
      api,
      getUser: () => state.user,
      handleApiError,
      onOpenSermon: (id) => {
        state.sermons.activeId = id;
        navigateTo('sermoes');
      },
      onOpenStudy: (id) => {
        state.studies.activeId = id;
        navigateTo('estudos');
      },
    });
  } else if (target === 'manual') renderManualView();
  else if (target === 'atlas') renderAtlasView();
  else if (target === 'lexico') loadLexicon();
  else if (target === 'biblioteca') loadLibrary();
  else if (target === 'citacoes') loadCitations();
  else if (target === 'compartilhado' && shareToken) loadSharedView({ api, token: shareToken });
  else if (target === 'conta') loadAccountData();
  else if (target === 'curador') loadCuratorDashboard();
}

function jumpToVerse(bookId, chapter, verse = null) {
  state.reader.bookId = Number(bookId);
  state.reader.chapter = Number(chapter);
  state.reader.selectedVerse = verse ? Number(verse) : null;
  syncReaderSelectors();
  navigateTo('biblia');
  loadChapter().then(() => {
    if (verse) {
      selectVerse(Number(verse));
      const row = document.querySelector(`.verse-row[data-verse="${verse}"]`);
      if (row) row.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  });
}

// ============================================================================
// 3. Metadados e Estado de Autenticação (Usuário + Curador Silencioso)
// ============================================================================

async function loadMeta() {
  const data = await api('/api/meta');
  state.user = data.user;
  state.versions = data.versions;
  state.books = data.books;
  state.stats = data.stats;

  const defaultVer = state.versions.find((v) => v.is_default) || state.versions[0];
  if (defaultVer && !state.versions.some((v) => v.code === state.reader.version)) {
    state.reader.version = defaultVer.code;
  }

  if (state.stats.cross_references) {
    $('#stat-xrefs').textContent = `${state.stats.cross_references.toLocaleString('pt-BR')} referências cruzadas`;
  }
  if (state.stats.topics) {
    $('#stat-topics').textContent = `${state.stats.topics} estudos temáticos`;
  }

  populateReaderSelectors();
  populateTopicsVersionFilter();
  populateStudioBookSelectors(state.books);
  renderAuthUI();
}

function renderAuthUI() {
  const slot = $('#nav-auth-slot');
  const badge = $('#nav-topics-badge');
  const isAdmin = state.user?.role === 'admin';

  $('#nav-curator-li').hidden = !isAdmin;
  $('#mobile-curator-link').hidden = !isAdmin;

  if (state.user) {
    const initial = (state.user.name || state.user.email || 'U').charAt(0).toUpperCase();
    slot.innerHTML = `
      <div class="user-pill-wrap">
        <button type="button" class="user-pill" id="btn-open-account" title="Ver meus favoritos e anotações">
          <span class="user-avatar" aria-hidden="true">${escapeHtml(initial)}</span>
          <span>${escapeHtml(state.user.name || state.user.email.split('@')[0])}</span>
        </button>
        <button type="button" class="btn-logout-mini" id="btn-logout">Sair</button>
      </div>
    `;
    $('#btn-open-account').addEventListener('click', () => navigateTo('conta'));
    $('#btn-logout').addEventListener('click', handleLogout);

    badge.textContent = 'Liberado';
    badge.classList.add('unlocked');
  } else {
    slot.innerHTML = `<button type="button" class="btn-nav-auth" id="open-auth-btn">Entrar</button>`;
    $('#open-auth-btn').addEventListener('click', () => openAuthDialog('login'));

    badge.textContent = 'Login';
    badge.classList.remove('unlocked');
  }

  if (state.reader.selectedVerse) {
    $('#notes-login-prompt').hidden = Boolean(state.user);
    $('#verse-note-form').hidden = !state.user;
  }

  if (state.currentView === 'temas') refreshTopicsView();
  if (state.currentView === 'estudos') refreshStudiesView();
  if (state.currentView === 'sermoes') refreshSermonsView();
  if (state.currentView === 'series') {
    refreshSeriesView({
      api,
      getUser: () => state.user,
      handleApiError,
      onOpenSermon: (id) => {
        state.sermons.activeId = id;
        navigateTo('sermoes');
      },
      onOpenStudy: (id) => {
        state.studies.activeId = id;
        navigateTo('estudos');
      },
    });
  }
  if (state.currentView === 'citacoes') loadCitations();
}

async function handleLogout() {
  await api('/api/auth/logout', { method: 'POST' });
  state.user = null;
  state.studies.items = [];
  state.sermons.items = [];
  renderAuthUI();
  showToast('Sessão encerrada.');
  if (['conta', 'curador'].includes(state.currentView)) navigateTo('inicio');
}

function openAuthDialog(mode = 'login', { curator = false } = {}) {
  state.modalAuthMode = curator ? 'login' : mode;
  state.modalCuratorIntent = curator;
  syncModalAuthMode();
  $('#modal-auth-error').textContent = '';
  const dlg = $('#auth-dialog');
  if (!dlg.open) dlg.showModal();
  setTimeout(() => ($('#modal-email') || {}).focus?.(), 40);
}

function openCuratorLogin() {
  if (state.user?.role === 'admin') {
    navigateTo('curador');
    return;
  }
  openAuthDialog('login', { curator: true });
}

function syncModalAuthMode() {
  const isCurator = state.modalCuratorIntent;
  const isReg = !isCurator && state.modalAuthMode === 'register';
  $('#modal-auth-tabs').hidden = isCurator;
  $$('[data-modal-mode]').forEach((b) => {
    const active = b.dataset.modalMode === state.modalAuthMode;
    b.classList.toggle('active', active);
    b.setAttribute('aria-selected', String(active));
  });
  $('#modal-name-field').hidden = !isReg;
  $('#auth-dialog-eyebrow').textContent = isCurator ? 'Área Restrita' : 'Acesso Gratuito';
  $('#auth-dialog-title').textContent = isCurator
    ? 'Acesso do Curador'
    : isReg
      ? 'Criar Conta Gratuita'
      : 'Entrar com E-mail';
  $('#modal-submit-btn').textContent = isCurator
    ? 'Entrar como Curador'
    : isReg
      ? 'Criar conta gratuita'
      : 'Entrar';
  $('#modal-password').setAttribute('autocomplete', isReg ? 'new-password' : 'current-password');
}

function initAuthForms() {
  const dlg = $('#auth-dialog');
  $('#close-auth-dialog').addEventListener('click', () => dlg.close());
  dlg.addEventListener('click', (e) => {
    if (e.target === dlg) dlg.close();
  });

  $$('[data-modal-mode]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.modalAuthMode = btn.dataset.modalMode;
      $('#modal-auth-error').textContent = '';
      syncModalAuthMode();
    });
  });

  $('#modal-auth-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const errEl = $('#modal-auth-error');
    errEl.textContent = '';
    const email = $('#modal-email').value.trim();
    const password = $('#modal-password').value;
    const name = $('#modal-name').value.trim();

    try {
      const endpoint =
        !state.modalCuratorIntent && state.modalAuthMode === 'register'
          ? '/api/auth/register'
          : '/api/auth/login';
      const body = endpoint.endsWith('register') ? { email, password, name } : { email, password };
      const res = await api(endpoint, { method: 'POST', body: JSON.stringify(body) });
      if (state.modalCuratorIntent && res.user.role !== 'admin') {
        errEl.textContent = 'Esta conta não possui permissão de Curador.';
        return;
      }
      state.user = res.user;
      dlg.close();
      $('#modal-auth-form').reset();
      renderAuthUI();
      if (state.modalCuratorIntent) {
        navigateTo('curador');
        showToast('Sessão privada do Curador ativada.');
      } else {
        showToast(`Bem-vindo(a), ${state.user.name}!`);
      }
    } catch (err) {
      errEl.textContent = err.message;
    }
  });

  $$('[data-gate-mode]').forEach((btn) => {
    btn.addEventListener('click', () => {
      state.gateAuthMode = btn.dataset.gateMode;
      const isReg = state.gateAuthMode === 'register';
      $$('[data-gate-mode]').forEach((b) => {
        const active = b.dataset.gateMode === state.gateAuthMode;
        b.classList.toggle('active', active);
        b.setAttribute('aria-selected', String(active));
      });
      $('#gate-name-field').hidden = !isReg;
      $('#gate-submit-btn').textContent = isReg
        ? 'Criar conta gratuita e liberar acesso'
        : 'Entrar e liberar acesso';
      $('#gate-password').setAttribute('autocomplete', isReg ? 'new-password' : 'current-password');
      $('#gate-auth-error').textContent = '';
    });
  });

  $('#gate-auth-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const errEl = $('#gate-auth-error');
    errEl.textContent = '';
    const email = $('#gate-email').value.trim();
    const password = $('#gate-password').value;
    const name = $('#gate-name').value.trim();

    try {
      const endpoint = state.gateAuthMode === 'register' ? '/api/auth/register' : '/api/auth/login';
      const body = state.gateAuthMode === 'register' ? { email, password, name } : { email, password };
      const res = await api(endpoint, { method: 'POST', body: JSON.stringify(body) });
      state.user = res.user;
      $('#gate-auth-form').reset();
      renderAuthUI();
      window.scrollTo({ top: 0, behavior: 'smooth' });
      showToast(`Acesso liberado para ${state.user.name}!`);
    } catch (err) {
      errEl.textContent = err.message;
    }
  });

  // Gatilho silencioso do Curador: 3 cliques rápidos no rodapé ou Ctrl+Shift+L
  $('#curator-version-trigger').addEventListener('click', () => {
    state.versionTapCount += 1;
    clearTimeout(state.versionTapTimer);
    state.versionTapTimer = setTimeout(() => {
      state.versionTapCount = 0;
    }, 900);
    if (state.versionTapCount >= 3) {
      state.versionTapCount = 0;
      openCuratorLogin();
    }
  });

  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === 'l') {
      e.preventDefault();
      openCuratorLogin();
    }
  });
}

// ============================================================================
// 4. Leitor Bíblico + Painel Lateral de Estudo
// ============================================================================

function populateReaderSelectors() {
  const verSel = $('#select-version');
  const cmpSel = $('#select-compare');
  const bookSel = $('#select-book');

  verSel.innerHTML = state.versions
    .map((v) => `<option value="${escapeHtml(v.code)}">${escapeHtml(v.short_title)} — ${escapeHtml(v.title)}</option>`)
    .join('');

  cmpSel.innerHTML =
    '<option value="">Sem comparação paralela</option>' +
    state.versions
      .map((v) => `<option value="${escapeHtml(v.code)}">Comparar: ${escapeHtml(v.short_title)}</option>`)
      .join('');

  const atBooks = state.books.filter((b) => b.testament === 'AT');
  const ntBooks = state.books.filter((b) => b.testament === 'NT');
  bookSel.innerHTML = `
    <optgroup label="Antigo Testamento">
      ${atBooks.map((b) => `<option value="${b.id}">${escapeHtml(b.name_pt)}</option>`).join('')}
    </optgroup>
    <optgroup label="Novo Testamento">
      ${ntBooks.map((b) => `<option value="${b.id}">${escapeHtml(b.name_pt)}</option>`).join('')}
    </optgroup>
  `;
  syncReaderSelectors();
}

function syncReaderSelectors() {
  $('#select-version').value = state.reader.version;
  $('#select-compare').value = state.reader.compare;
  $('#select-book').value = String(state.reader.bookId);

  const book = state.books.find((b) => b.id === state.reader.bookId);
  const chapSel = $('#select-chapter');
  if (book) {
    chapSel.innerHTML = Array.from({ length: book.chapters }, (_, i) => `<option value="${i + 1}">Cap. ${i + 1}</option>`).join('');
    chapSel.value = String(state.reader.chapter);
  }
}

async function loadChapter() {
  const { version, compare, bookId, chapter } = state.reader;
  const container = $('#verses-container');
  container.innerHTML = '<p class="loading-state">Carregando texto bíblico…</p>';
  $('#footnote-popover').hidden = true;

  try {
    const qs = compare && compare !== version ? `?compare=${encodeURIComponent(compare)}` : '';
    const data = await api(`/api/bible/${encodeURIComponent(version)}/${bookId}/${chapter}${qs}`);
    state.reader.chapterData = data;
    state.reader.prev = data.prev;
    state.reader.next = data.next;

    $('#reader-meta-line').textContent =
      `${data.version.title} · ${data.version.license}` +
      (data.compare_version ? `  |  Paralelo: ${data.compare_version.title}` : '');
    $('#reader-chapter-title').textContent = `${data.book.name_pt} ${data.chapter}`;

    const prevBtn = $('#btn-prev-chapter');
    const nextBtn = $('#btn-next-chapter');
    prevBtn.disabled = !data.prev;
    prevBtn.textContent = data.prev ? `← ${data.prev.label}` : '← Início';
    nextBtn.disabled = !data.next;
    nextBtn.textContent = data.next ? `${data.next.label} →` : 'Fim →';

    renderChapterVerses(data);
  } catch (err) {
    container.innerHTML = `<p class="form-error">Não foi possível carregar este capítulo: ${escapeHtml(err.message)}</p>`;
  }
}

function renderChapterVerses(data) {
  const container = $('#verses-container');
  const isParallel = Boolean(data.compare_version);
  const parts = [];

  for (const v of data.verses) {
    if (v.heading) parts.push(`<h2 class="verse-heading">${escapeHtml(v.heading)}</h2>`);
    if (v.subheading) parts.push(`<p class="verse-subheading">${escapeHtml(v.subheading)}</p>`);

    const badges = [];
    if (state.reader.showRefs && v.crossrefs.length > 0) {
      badges.push(`<span class="verse-badge">${v.crossrefs.length} ref</span>`);
    }
    if (v.has_commentary) badges.push('<span class="verse-badge comm">Com.</span>');
    if (v.bookmarked) badges.push('<span class="verse-badge saved">★</span>');

    const selectedClass = state.reader.selectedVerse === v.verse ? ' selected' : '';
    const primaryHtml = `<span class="verse-num">${v.verse}</span><span class="verse-body">${v.text_html}</span>${
      badges.length ? `<span class="verse-indicators">${badges.join('')}</span>` : ''
    }`;

    if (isParallel) {
      const secondaryHtml = v.compare
        ? `<div class="parallel-col-secondary"><span class="verse-num">${v.verse}</span>${v.compare.text_html}</div>`
        : '<div class="parallel-col-secondary"><em>—</em></div>';
      parts.push(`<div class="verse-row parallel-row${selectedClass}" data-verse="${v.verse}" role="button" tabindex="0"><div>${primaryHtml}</div>${secondaryHtml}</div>`);
    } else {
      parts.push(`<div class="verse-row${selectedClass}" data-verse="${v.verse}" role="button" tabindex="0">${primaryHtml}</div>`);
    }
  }
  container.innerHTML = parts.join('');
}

async function selectVerse(verseNum) {
  state.reader.selectedVerse = verseNum;
  $$('.verse-row').forEach((el) => el.classList.toggle('selected', Number(el.dataset.verse) === verseNum));

  const { version, bookId, chapter } = state.reader;
  $('#study-empty').hidden = true;
  $('#study-content').hidden = false;
  $('#study-verse-actions').hidden = false;
  $('#study-verse-ref').textContent = 'Carregando estudo…';

  try {
    const detail = await api(`/api/verse/${encodeURIComponent(version)}/${bookId}/${chapter}/${verseNum}`);
    $('#study-verse-ref').textContent = detail.reference;
    $('#study-verse-quote').textContent = detail.text_plain;
    $('#count-xrefs').textContent = String(detail.crossrefs.length);
    $('#count-comms').textContent = String(detail.commentaries.length);

    const bmBtn = $('#btn-bookmark-verse');
    bmBtn.classList.toggle('active', detail.bookmarked);
    bmBtn.textContent = detail.bookmarked ? '★ Salvo' : '★ Salvar';

    $('#panel-xrefs').innerHTML = detail.crossrefs.length
      ? detail.crossrefs
          .map(
            (xr) => `
          <div class="xref-card">
            <div class="xref-card-head">
              <button type="button" class="xref-jump-btn" data-jump-book="${xr.book_id}" data-jump-chapter="${xr.chapter}" data-jump-verse="${xr.verse_start}">${escapeHtml(xr.label)} →</button>
            </div>
            <p class="xref-text">${escapeHtml(xr.text || 'Abrir passagem no leitor')}</p>
          </div>`
          )
          .join('')
      : '<p class="empty-state">Nenhuma referência cruzada registrada para este versículo.</p>';

    $('#panel-commentaries').innerHTML = detail.commentaries.length
      ? detail.commentaries
          .map(
            (c) => `
          <article class="commentary-card">
            <p class="commentary-source">${escapeHtml(c.module_title)}</p>
            <h4>${escapeHtml(c.title)}</h4>
            <div class="commentary-body">${c.content_html}</div>
          </article>`
          )
          .join('')
      : '<p class="empty-state">Nenhum comentário expositivo indexado para este versículo ainda.</p>';

    $('#panel-compare').innerHTML = detail.comparisons
      .map(
        (cmp) => `
        <div class="compare-card">
          <p class="commentary-source">${escapeHtml(cmp.short_title)} — ${escapeHtml(cmp.title)}</p>
          <p class="xref-text">${escapeHtml(cmp.text_plain)}</p>
        </div>`
      )
      .join('');

    $('#notes-login-prompt').hidden = Boolean(state.user);
    $('#verse-note-form').hidden = !state.user;
    $('#verse-note-textarea').value = detail.personal_note || '';
    $('#note-status').textContent = '';

    renderInterlinearInto($('#panel-interlinear'), {
      api,
      version: state.reader.version,
      bookId: state.reader.bookId,
      chapter: state.reader.chapter,
      verse: verseNum,
    });
  } catch (err) {
    $('#study-verse-ref').textContent = 'Erro ao carregar';
  }
}

function initReaderEvents() {
  $('#select-version').addEventListener('change', (e) => {
    stopSpeech();
    state.reader.version = e.target.value;
    loadChapter();
    if (state.reader.selectedVerse) selectVerse(state.reader.selectedVerse);
  });
  $('#select-compare').addEventListener('change', (e) => {
    state.reader.compare = e.target.value;
    loadChapter();
  });
  $('#select-book').addEventListener('change', (e) => {
    stopSpeech();
    state.reader.bookId = Number(e.target.value);
    state.reader.chapter = 1;
    state.reader.selectedVerse = null;
    syncReaderSelectors();
    loadChapter();
  });
  $('#select-chapter').addEventListener('change', (e) => {
    stopSpeech();
    state.reader.chapter = Number(e.target.value);
    state.reader.selectedVerse = null;
    loadChapter();
  });
  $('#btn-prev-chapter').addEventListener('click', () => {
    if (state.reader.prev) jumpToVerse(state.reader.prev.book_id, state.reader.prev.chapter);
  });
  $('#btn-next-chapter').addEventListener('click', () => {
    if (state.reader.next) jumpToVerse(state.reader.next.book_id, state.reader.next.chapter);
  });
  $('#font-inc').addEventListener('click', () => {
    state.reader.fontSize = Math.min(1.75, +(state.reader.fontSize + 0.1).toFixed(2));
    document.documentElement.style.setProperty('--reader-font-size', `${state.reader.fontSize}rem`);
  });
  $('#font-dec').addEventListener('click', () => {
    state.reader.fontSize = Math.max(0.98, +(state.reader.fontSize - 0.1).toFixed(2));
    document.documentElement.style.setProperty('--reader-font-size', `${state.reader.fontSize}rem`);
  });
  $('#toggle-refs-btn').addEventListener('click', (e) => {
    state.reader.showRefs = !state.reader.showRefs;
    e.currentTarget.classList.toggle('active', state.reader.showRefs);
    if (state.reader.chapterData) renderChapterVerses(state.reader.chapterData);
  });

  $('#btn-tts-chapter')?.addEventListener('click', () => {
    const ch = state.reader.chapterData;
    if (!ch?.verses?.length) return;
    const rate = Number($('#tts-rate-select')?.value || 1.0);
    const fullText = `${ch.book?.name_pt || ''} capítulo ${ch.chapter}. ` + ch.verses.map((v) => v.text_plain).join(' ');
    toggleSpeech(fullText, { mode: 'chapter', rate, onToast: showToast });
  });

  $('#btn-chapter-graph')?.addEventListener('click', () => {
    navigateTo('conexoes', { graphBookId: state.reader.bookId, graphChapter: state.reader.chapter });
  });

  $('#verses-container').addEventListener('click', (e) => {
    const fnBtn = e.target.closest('.footnote-trigger');
    if (fnBtn) {
      e.stopPropagation();
      const row = fnBtn.closest('.verse-row');
      const vObj = state.reader.chapterData?.verses.find((x) => x.verse === Number(row.dataset.verse));
      const fnObj = vObj?.footnotes?.[Number(fnBtn.dataset.fnIndex)];
      if (fnObj) {
        $('#footnote-popover-body').textContent = `[${fnObj.marker}] ${fnObj.text}`;
        $('#footnote-popover').hidden = false;
      }
      return;
    }
    const row = e.target.closest('.verse-row');
    if (row) selectVerse(Number(row.dataset.verse));
  });

  $('#verses-container').addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') {
      const row = e.target.closest('.verse-row');
      if (row && !e.target.closest('.footnote-trigger')) {
        e.preventDefault();
        selectVerse(Number(row.dataset.verse));
      }
    }
  });

  $('#close-footnote-popover').addEventListener('click', () => {
    $('#footnote-popover').hidden = true;
  });

  $$('[data-study-tab]').forEach((tab) => {
    tab.addEventListener('click', () => {
      const target = tab.dataset.studyTab;
      $$('[data-study-tab]').forEach((t) => {
        t.classList.toggle('active', t.dataset.studyTab === target);
        t.setAttribute('aria-selected', String(t.dataset.studyTab === target));
      });
      ['xrefs', 'interlinear', 'commentaries', 'compare', 'notes'].forEach((id) => {
        const el = $(`#panel-${id}`);
        if (el) el.hidden = id !== target;
      });
    });
  });

  $('#btn-bookmark-verse').addEventListener('click', async () => {
    if (!state.user) {
      openAuthDialog('register');
      return;
    }
    const { version, bookId, chapter, selectedVerse } = state.reader;
    if (!selectedVerse) return;
    await api('/api/bookmarks', {
      method: 'POST',
      body: JSON.stringify({ version_code: version, book_id: bookId, chapter, verse: selectedVerse }),
    });
    showToast('Versículo salvo nos favoritos!');
    loadChapter();
    selectVerse(selectedVerse);
  });

  $('#btn-copy-verse').addEventListener('click', async () => {
    const text = `"${$('#study-verse-quote').textContent}" — ${$('#study-verse-ref').textContent} (${state.reader.version})`;
    try {
      await navigator.clipboard.writeText(text);
    } catch {}
    showToast('Versículo copiado.');
  });

  $('#verse-note-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const { bookId, chapter, selectedVerse } = state.reader;
    if (!selectedVerse) return;
    await api('/api/notes', {
      method: 'PUT',
      body: JSON.stringify({ book_id: bookId, chapter, verse: selectedVerse, note_text: $('#verse-note-textarea').value }),
    });
    $('#note-status').textContent = 'Anotação salva.';
    showToast('Anotação pessoal salva.');
  });
}

// ============================================================================
// 5. Pesquisa por Assuntos e Temas (Protegida por Login Gratuito)
// ============================================================================

function populateTopicsVersionFilter() {
  const sel = $('#filter-version');
  if (sel) {
    sel.innerHTML = state.versions
      .map((v) => `<option value="${escapeHtml(v.code)}">${escapeHtml(v.short_title)}</option>`)
      .join('');
  }
}

async function refreshTopicsView() {
  const gate = $('#topics-auth-gate');
  const workspace = $('#topics-workspace');
  $('#btn-print-topics').hidden = !state.user;

  if (!state.user) {
    gate.hidden = false;
    workspace.hidden = true;
    try {
      const preview = await api('/api/topics/preview');
      $('#gate-preview-pills').innerHTML = preview.sample_topics
        .map((t) => `<span class="preview-pill">${escapeHtml(t.title)}</span>`)
        .join('');
    } catch {}
    return;
  }

  gate.hidden = true;
  workspace.hidden = false;
  loadTopicsDirectory();
}

async function loadTopicsDirectory() {
  const dir = $('#topics-directory');
  try {
    const data = await api('/api/topics');
    const grouped = new Map();
    for (const t of data.topics) {
      if (!grouped.has(t.category)) grouped.set(t.category, []);
      grouped.get(t.category).push(t);
    }
    const html = [];
    for (const [category, items] of grouped.entries()) {
      html.push(`
        <section class="topic-category-section">
          <h2 class="topic-category-title">${escapeHtml(category)}</h2>
          <div class="topics-grid">
            ${items
              .map(
                (item) => `
              <button type="button" class="topic-card" data-topic-slug="${escapeHtml(item.slug)}">
                <div>
                  <h3>${escapeHtml(item.title)}</h3>
                  <p>${escapeHtml(item.summary)}</p>
                </div>
                <span class="topic-card-meta">${item.verse_count} versículos-chave · Abrir estudo →</span>
              </button>`
              )
              .join('')}
          </div>
        </section>`);
    }
    dir.innerHTML = html.join('');
  } catch (err) {
    if (err.status === 401) {
      state.user = null;
      renderAuthUI();
    }
  }
}

async function openTopicDetail(slug) {
  const detailBox = $('#topic-detail-view');
  detailBox.hidden = false;
  detailBox.innerHTML = '<p class="loading-state">Carregando estudo temático…</p>';
  detailBox.scrollIntoView({ behavior: 'smooth', block: 'start' });

  let data;
  try {
    const ver = $('#filter-version').value || state.reader.version;
    data = await api(`/api/topics/${encodeURIComponent(slug)}?version=${encodeURIComponent(ver)}`);
  } catch (err) {
    detailBox.innerHTML = `<p class="form-error">${escapeHtml(err.message)}</p>`;
    handleApiError(err);
    return;
  }
  state.topics.activeDetail = data;
  const t = data.topic;

  detailBox.innerHTML = `
    <div class="topic-detail-header">
      <div>
        <p class="eyebrow">${escapeHtml(t.category)}</p>
        <h2>${escapeHtml(t.title)}</h2>
      </div>
      <div class="header-actions-group">
        <button type="button" class="btn-outline" id="btn-topic-to-study">+ Criar Caderno de Estudo</button>
        <button type="button" class="btn-outline" id="close-topic-detail">Fechar</button>
      </div>
    </div>
    <p class="lead">${escapeHtml(t.summary)}</p>
    <div class="topic-notes-box">${t.study_notes_html}</div>
    <h3 class="topic-category-title">Versículos Fundamentais (${escapeHtml(data.version)})</h3>
    <div>
      ${data.key_verses
        .map(
          (v) => `
        <div class="verse-result-card">
          <div class="verse-result-head">
            <strong>${escapeHtml(v.reference)}</strong>
            <button type="button" class="xref-jump-btn" data-jump-book="${v.book_id}" data-jump-chapter="${v.chapter}" data-jump-verse="${v.verse}">Ler no capítulo →</button>
          </div>
          <p class="verse-result-text">${escapeHtml(v.text_plain)}</p>
        </div>`
        )
        .join('')}
    </div>
  `;

  $('#close-topic-detail').addEventListener('click', () => {
    detailBox.hidden = true;
  });
  $('#btn-topic-to-study').addEventListener('click', async () => {
    const versesText = data.key_verses.map((v) => `• ${v.reference}: ${v.text_plain}`).join('\n');
    const created = await api('/api/studies', {
      method: 'POST',
      body: JSON.stringify({
        title: t.title,
        passage: data.key_verses[0]?.reference || '',
        theme: t.category,
        blocks: [
          { id: 'b-1', type: 'Síntese Teológica', content: t.summary },
          { id: 'b-2', type: 'Versículos Fundamentais', content: versesText },
          { id: 'b-3', type: 'Aplicação Prática', content: '' },
        ],
      }),
    });
    state.studies.activeId = created.study.id;
    showToast(`Caderno "${t.title}" criado em Estudos Bíblicos!`);
    navigateTo('estudos');
  });
}

async function runTopicsSearch(queryText) {
  const q = (queryText ?? $('#topics-query').value).trim();
  const resBox = $('#topics-search-results');
  const clearBtn = $('#clear-topics-search');
  if (!q) {
    resBox.hidden = true;
    clearBtn.hidden = true;
    return;
  }

  $('#topics-query').value = q;
  $('#topic-detail-view').hidden = true;
  clearBtn.hidden = false;
  resBox.hidden = false;
  resBox.innerHTML = '<p class="loading-state">Pesquisando em toda a Bíblia, temas, comentários e léxico…</p>';

  const params = new URLSearchParams({
    q,
    version: $('#filter-version').value || state.reader.version,
    testament: $('#filter-testament').value,
    source: $('#filter-source').value,
  });

  let data;
  try {
    data = await api(`/api/topics/search?${params.toString()}`);
  } catch (err) {
    resBox.innerHTML = `<p class="form-error">${escapeHtml(err.message)}</p>`;
    handleApiError(err);
    return;
  }
  state.topics.lastSearch = data;
  const totalAll = data.totals.topics + data.totals.verses + data.totals.modules + data.totals.lexicon;
  if (totalAll === 0) {
    resBox.innerHTML = `<p class="empty-state">Nenhum resultado encontrado para "${escapeHtml(q)}".</p>`;
    return;
  }

  const blocks = [`<p class="eyebrow">Resultados para "${escapeHtml(q)}" · ${totalAll} correspondências</p>`];
  if (data.topics.length) {
    blocks.push(`
      <div class="result-group">
        <h2>Estudos Temáticos (${data.topics.length})</h2>
        <div class="topics-grid">
          ${data.topics
            .map(
              (t) => `
            <button type="button" class="topic-card" data-topic-slug="${escapeHtml(t.slug)}">
              <div><p class="eyebrow">${escapeHtml(t.category)}</p><h3>${escapeHtml(t.title)}</h3><p>${escapeHtml(t.summary)}</p></div>
              <span class="topic-card-meta">Abrir estudo →</span>
            </button>`
            )
            .join('')}
        </div>
      </div>`);
  }
  if (data.verses.length) {
    blocks.push(`
      <div class="result-group">
        <h2>Versículos Bíblicos (${data.verses.length} · ${escapeHtml(data.version)})</h2>
        ${data.verses
          .map(
            (v) => `
          <div class="verse-result-card">
            <div class="verse-result-head">
              <strong>${escapeHtml(v.reference)}</strong>
              <button type="button" class="xref-jump-btn" data-jump-book="${v.book_id}" data-jump-chapter="${v.chapter}" data-jump-verse="${v.verse}">Abrir no leitor →</button>
            </div>
            <p class="verse-result-text">${v.highlighted || escapeHtml(v.text_plain)}</p>
          </div>`
          )
          .join('')}
      </div>`);
  }
  if (data.modules.length) {
    blocks.push(`
      <div class="result-group">
        <h2>Comentários, Dicionários e Livros (${data.modules.length})</h2>
        ${data.modules
          .map(
            (m) => `
          <article class="commentary-card">
            <p class="commentary-source">${escapeHtml(m.module_title)}</p>
            <h4>${escapeHtml(m.title)}</h4>
            <p class="module-excerpt">${m.excerpt || ''}</p>
          </article>`
          )
          .join('')}
      </div>`);
  }
  if (data.lexicon.length) {
    blocks.push(`
      <div class="result-group">
        <h2>Léxico Hebraico e Grego (${data.lexicon.length})</h2>
        <div class="lexicon-grid">
          ${data.lexicon
            .map(
              (l) => `
            <article class="lex-card">
              <div class="lex-card-top"><span class="lex-lemma">${escapeHtml(l.lemma)}</span><span class="lex-strong">${escapeHtml(l.strong_code)}</span></div>
              <p class="lex-translit">${escapeHtml(l.transliteration)}</p>
              <p class="lex-gloss">${escapeHtml(l.gloss_pt)}</p>
              <p class="lex-def">${escapeHtml(l.definition_pt)}</p>
            </article>`
            )
            .join('')}
        </div>
      </div>`);
  }
  resBox.innerHTML = blocks.join('');
}

function initTopicsEvents() {
  $('#topics-search-form').addEventListener('submit', (e) => {
    e.preventDefault();
    runTopicsSearch();
  });
  ['#filter-source', '#filter-testament', '#filter-version'].forEach((sel) => {
    $(sel).addEventListener('change', () => {
      if ($('#topics-query').value.trim()) runTopicsSearch();
    });
  });
  $('#clear-topics-search').addEventListener('click', () => {
    $('#topics-query').value = '';
    $('#topics-search-results').hidden = true;
    $('#clear-topics-search').hidden = true;
  });
  $$('[data-suggest]').forEach((btn) => btn.addEventListener('click', () => runTopicsSearch(btn.dataset.suggest)));
  $('#view-temas').addEventListener('click', (e) => {
    const card = e.target.closest('[data-topic-slug]');
    if (card) openTopicDetail(card.dataset.topicSlug);
  });
  $('#btn-print-topics').addEventListener('click', () => openPdfDialog('topics'));
}

// ============================================================================
// 6. Caderno de Estudos Bíblicos (Persistido no SQLite)
// ============================================================================

async function refreshStudiesView() {
  const logged = Boolean(state.user);
  $('#studies-login-gate').hidden = logged;
  $('#studies-workspace').hidden = !logged;
  $('#studies-header-actions').hidden = !logged;
  if (!logged) return;

  try {
    const data = await api('/api/studies');
    state.studies.items = data.studies;
    if (!state.studies.activeId || !state.studies.items.some((s) => s.id === state.studies.activeId)) {
      state.studies.activeId = state.studies.items[0]?.id || null;
    }
    renderStudiesUI();
  } catch (err) {
    handleApiError(err, 'Não foi possível carregar seus estudos.');
  }
}

function getActiveStudy() {
  return state.studies.items.find((s) => s.id === state.studies.activeId) || state.studies.items[0] || null;
}

function scheduleStudyAutoSave() {
  const pill = $('#study-autosave-status');
  if (pill) pill.textContent = 'Alterações pendentes…';
  clearTimeout(state.studies.saveTimer);
  state.studies.saveTimer = setTimeout(() => {
    saveActiveStudy({ silent: true });
  }, 1500);
}

function renderStudiesUI() {
  const listEl = $('#studies-list');
  const active = getActiveStudy();

  listEl.innerHTML = state.studies.items.length
    ? state.studies.items
        .map(
          (st) => `
        <button type="button" class="list-card-btn ${st.id === active?.id ? 'active' : ''}" data-select-study="${st.id}">
          <strong>${escapeHtml(st.title)}</strong>
          <span>${escapeHtml(st.passage || st.theme || 'Caderno')} · ${st.blocks.length} seções</span>
        </button>`
        )
        .join('')
    : '<p class="empty-state">Nenhum caderno criado.</p>';

  const editor = $('#study-editor-area');
  if (!active) {
    editor.innerHTML = '<div class="panel-box"><p class="empty-state">Crie um novo estudo ou use o gerador acima.</p></div>';
    return;
  }

  editor.innerHTML = `
    <div class="editor-header-card">
      <input type="text" class="editor-title-input" id="study-edit-title" value="${escapeHtml(active.title)}" placeholder="Título do Estudo">
      <div class="form-row-2">
        <div class="form-field">
          <label for="study-edit-passage">Passagem Base</label>
          <input type="text" id="study-edit-passage" value="${escapeHtml(active.passage)}" placeholder="Ex.: Efésios 2:1-10">
        </div>
        <div class="form-field">
          <label for="study-edit-theme">Tema Teológico</label>
          <input type="text" id="study-edit-theme" value="${escapeHtml(active.theme)}" placeholder="Ex.: Soteriologia">
        </div>
      </div>
      <div class="note-form-footer" style="margin-top:1rem;">
        <button type="button" class="btn-logout-mini" id="btn-delete-study">Excluir caderno</button>
        <div class="header-actions-group" style="align-items:center;">
          <span id="study-autosave-status" class="autosave-pill" aria-live="polite">Salvo ✓</span>
          <button type="button" class="btn-primary-sm" id="btn-save-study">Salvar alterações</button>
        </div>
      </div>
    </div>

    ${active.blocks
      .map(
        (b, idx) => `
      <div class="editor-block-card" data-block-idx="${idx}">
        <div class="editor-block-head">
          <input type="text" class="editor-block-title-input" data-block-type-input="${idx}" value="${escapeHtml(b.type)}">
          <div class="block-controls">
            ${idx > 0 ? `<button type="button" class="tool-chip" data-move-block="${idx}:-1">↑</button>` : ''}
            ${idx < active.blocks.length - 1 ? `<button type="button" class="tool-chip" data-move-block="${idx}:1">↓</button>` : ''}
            <button type="button" class="tool-chip" data-del-block="${idx}">×</button>
          </div>
        </div>
        <textarea class="editor-textarea" rows="5" data-block-content-input="${idx}" placeholder="Escreva suas notas exegéticas…">${escapeHtml(b.content)}</textarea>
      </div>`
      )
      .join('')}

    <div class="panel-box">
      <p class="eyebrow">Adicionar seção ao caderno</p>
      <div class="pills-wrap">
        ${['Contexto Histórico', 'Análise Lexical (Hebraico / Grego)', 'Referências Cruzadas', 'Teologia Bíblica', 'Aplicação Prática', 'Nota Geográfica']
          .map((t) => `<button type="button" class="tool-chip" data-add-study-block="${escapeHtml(t)}">+ ${escapeHtml(t)}</button>`)
          .join('')}
      </div>
    </div>
  `;

  $('#btn-save-study').addEventListener('click', () => saveActiveStudy({ silent: false }));
  $('#btn-delete-study').addEventListener('click', async () => {
    try {
      await api(`/api/studies/${active.id}`, { method: 'DELETE' });
      state.studies.activeId = null;
      showToast('Estudo removido.');
      refreshStudiesView();
    } catch (err) {
      handleApiError(err);
    }
  });
}

function collectStudyFromDom(active) {
  active.title = $('#study-edit-title')?.value.trim() || active.title;
  active.passage = $('#study-edit-passage')?.value.trim() || '';
  active.theme = $('#study-edit-theme')?.value.trim() || '';
  active.blocks = active.blocks.map((b, idx) => ({
    ...b,
    type: document.querySelector(`[data-block-type-input="${idx}"]`)?.value || b.type,
    content: document.querySelector(`[data-block-content-input="${idx}"]`)?.value ?? b.content,
  }));
}

async function saveActiveStudy({ silent = false } = {}) {
  const active = getActiveStudy();
  if (!active) return;
  clearTimeout(state.studies.saveTimer);
  collectStudyFromDom(active);
  try {
    await api(`/api/studies/${active.id}`, {
      method: 'PUT',
      body: JSON.stringify({ title: active.title, passage: active.passage, theme: active.theme, blocks: active.blocks }),
    });
    const pill = $('#study-autosave-status');
    if (pill) pill.textContent = 'Salvo automaticamente ✓';
    if (!silent) {
      showToast('Estudo bíblico salvo na sua conta!');
      renderStudiesUI();
    }
  } catch (err) {
    handleApiError(err);
  }
}

function initStudiesEvents() {
  $('#study-editor-area').addEventListener('input', () => {
    if (getActiveStudy()) scheduleStudyAutoSave();
  });

  $('#study-generator-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = $('#btn-generate-study');
    btn.disabled = true;
    btn.textContent = 'Gerando estudo…';
    try {
      const passage = $('#gen-study-passage').value.trim();
      const theme = $('#gen-study-theme').value.trim();
      const level = $('#gen-study-level').value;
      const gen = await api('/api/ai/study', { method: 'POST', body: JSON.stringify({ passage, theme, level }) });
      const created = await api('/api/studies', {
        method: 'POST',
        body: JSON.stringify({ title: gen.title, passage: gen.passage, theme: gen.theme, blocks: gen.blocks }),
      });
      state.studies.activeId = created.study.id;
      await refreshStudiesView();
      showToast('Estudo bíblico estruturado e salvo!');
    } catch (err) {
      handleApiError(err);
    } finally {
      btn.disabled = false;
      btn.textContent = '✨ Gerar Estudo Completo';
    }
  });

  $('#btn-new-study').addEventListener('click', async () => {
    try {
      if (state.studies.saveTimer) await saveActiveStudy({ silent: true });
      const created = await api('/api/studies', {
        method: 'POST',
        body: JSON.stringify({
          title: 'Novo Estudo Bíblico',
          passage: '',
          theme: '',
          blocks: [
            { id: 'b-1', type: 'Contexto Histórico-Literário', content: '' },
            { id: 'b-2', type: 'Análise Lexical (Hebraico / Grego)', content: '' },
            { id: 'b-3', type: 'Aplicação Prática', content: '' },
          ],
        }),
      });
      state.studies.activeId = created.study.id;
      await refreshStudiesView();
      showToast('Novo caderno criado.');
    } catch (err) {
      handleApiError(err);
    }
  });

  $('#btn-study-to-sermon').addEventListener('click', async () => {
    const st = getActiveStudy();
    if (!st) return;
    await saveActiveStudy({ silent: true });
    $('#gen-sermon-passage').value = st.passage || 'Efésios 2:1-10';
    $('#gen-sermon-theme').value = st.title || st.theme || 'Mensagem Expositiva';
    navigateTo('sermoes');
    showToast(`Estudo "${st.title}" carregado no Assistente Homilético.`);
  });

  $('#btn-print-study').addEventListener('click', () => openPdfDialog('study'));
  $('#btn-share-study')?.addEventListener('click', async () => {
    const st = getActiveStudy();
    if (!st) return;
    await saveActiveStudy({ silent: true });
    shareResource({ api, resourceType: 'study', resourceId: st.id, showToast, handleApiError });
  });

  $('#view-estudos').addEventListener('click', async (e) => {
    const sel = e.target.closest('[data-select-study]');
    if (sel) {
      const nextId = Number(sel.dataset.selectStudy);
      if (nextId !== state.studies.activeId && state.studies.saveTimer) {
        await saveActiveStudy({ silent: true });
      }
      state.studies.activeId = nextId;
      renderStudiesUI();
      return;
    }

    const genBlk = e.target.closest('[data-gen-block]');
    if (genBlk) {
      const active = getActiveStudy();
      if (!active) return;
      collectStudyFromDom(active);
      try {
        const res = await api('/api/ai/study-block', {
          method: 'POST',
          body: JSON.stringify({ passage: active.passage, theme: active.theme || active.title, block_type: genBlk.dataset.genBlock }),
        });
        active.blocks.push({ id: `b-${Date.now()}`, type: res.type, content: res.content });
        await saveActiveStudy({ silent: false });
      } catch (err) {
        handleApiError(err);
      }
      return;
    }

    const addBlk = e.target.closest('[data-add-study-block]');
    if (addBlk) {
      const active = getActiveStudy();
      if (!active) return;
      collectStudyFromDom(active);
      active.blocks.push({ id: `b-${Date.now()}`, type: addBlk.dataset.addStudyBlock, content: '' });
      renderStudiesUI();
      scheduleStudyAutoSave();
      return;
    }

    const mv = e.target.closest('[data-move-block]');
    if (mv) {
      const active = getActiveStudy();
      if (!active) return;
      collectStudyFromDom(active);
      const [i, dir] = mv.dataset.moveBlock.split(':').map(Number);
      const target = i + dir;
      if (target >= 0 && target < active.blocks.length) {
        [active.blocks[i], active.blocks[target]] = [active.blocks[target], active.blocks[i]];
        renderStudiesUI();
        scheduleStudyAutoSave();
      }
      return;
    }

    const del = e.target.closest('[data-del-block]');
    if (del) {
      const active = getActiveStudy();
      if (!active || active.blocks.length <= 1) return;
      collectStudyFromDom(active);
      active.blocks.splice(Number(del.dataset.delBlock), 1);
      renderStudiesUI();
      scheduleStudyAutoSave();
    }
  });
}

// ============================================================================
// 7. Sermões & Homilética + Modo Púlpito (Persistido no SQLite)
// ============================================================================

async function refreshSermonsView() {
  const logged = Boolean(state.user);
  $('#sermons-login-gate').hidden = logged;
  $('#sermons-workspace').hidden = !logged;
  $('#sermons-header-actions').hidden = !logged;
  if (!logged) return;

  try {
    const data = await api('/api/sermons');
    state.sermons.items = data.sermons;
    if (!state.sermons.activeId || !state.sermons.items.some((s) => s.id === state.sermons.activeId)) {
      state.sermons.activeId = state.sermons.items[0]?.id || null;
    }
    renderSermonsUI();
  } catch (err) {
    handleApiError(err, 'Não foi possível carregar seus sermões.');
  }
}

function getActiveSermon() {
  return state.sermons.items.find((s) => s.id === state.sermons.activeId) || state.sermons.items[0] || null;
}

function scheduleSermonAutoSave() {
  const pill = $('#sermon-autosave-status');
  if (pill) pill.textContent = 'Alterações pendentes…';
  clearTimeout(state.sermons.saveTimer);
  state.sermons.saveTimer = setTimeout(() => {
    saveActiveSermon({ silent: true });
  }, 1500);
}

function updateSermonChecklist(active) {
  if (!active) {
    $('#sermon-checklist-box').innerHTML = '';
    return;
  }
  const allText = [active.proposition, ...active.sections.map((s) => s.content)].join(' ').trim();
  const words = allText ? allText.split(/\s+/).length : 0;
  const estMin = Math.max(1, Math.round(words / 125));
  const combined = `${active.exegetical_basis} ${active.proposition} ${active.sections.map((s) => `${s.heading} ${s.content}`).join(' ')}`;

  const checks = [
    { label: 'Unidade da Perícope Definida', ok: Boolean((active.passage || '').trim()) },
    { label: 'Análise Histórico-Gramatical', ok: (active.exegetical_basis || '').trim().length > 25 },
    { label: 'Ideia Central Clara (1 frase)', ok: (active.proposition || '').trim().length > 15 },
    { label: 'Divisões Nascidas do Texto', ok: active.sections.filter((s) => (s.content || '').trim().length > 15).length >= 3 },
    { label: 'Conexão Cristocêntrica', ok: /cristo|jesus|evangelho|cruz|redenção|messias|graça/i.test(combined) },
    { label: 'Aplicação Contextual Concreta', ok: /aplica|prática|hoje|semana|ore|servir|obediência/i.test(combined) },
  ];
  const okCount = checks.filter((c) => c.ok).length;

  $('#sermon-checklist-box').innerHTML = `
    <div class="panel-head-inline">
      <p class="eyebrow" style="margin:0;">Checklist Expositivo</p>
      <span class="count-pill">${okCount}/${checks.length}</span>
    </div>
    <p class="panel-hint">${words} palavras · Tempo estimado no púlpito: <strong>~${estMin} min</strong></p>
    <ul class="checklist-list">
      ${checks
        .map(
          (c) => `
        <li class="checklist-item ${c.ok ? 'done' : ''}">
          <span class="check-dot">${c.ok ? '✓' : '·'}</span>
          <span>${escapeHtml(c.label)}</span>
        </li>`
        )
        .join('')}
    </ul>
  `;
}

function renderSermonsUI() {
  const active = getActiveSermon();
  $('#sermons-list').innerHTML = state.sermons.items.length
    ? state.sermons.items
        .map(
          (sm) => `
        <button type="button" class="list-card-btn ${sm.id === active?.id ? 'active' : ''}" data-select-sermon="${sm.id}">
          <strong>${escapeHtml(sm.title)}</strong>
          <span>${escapeHtml(sm.passage || 'Texto base')} · ${escapeHtml(sm.style)}</span>
        </button>`
        )
        .join('')
    : '<p class="empty-state">Nenhum sermão cadastrado.</p>';

  const editor = $('#sermon-editor-area');
  if (!active) {
    editor.innerHTML = '<div class="panel-box"><p class="empty-state">Crie um esboço manual ou monte um sermão expositivo acima.</p></div>';
    updateSermonChecklist(null);
    return;
  }

  updateSermonChecklist(active);

  editor.innerHTML = `
    <div class="editor-header-card">
      <input type="text" class="editor-title-input" id="sermon-edit-title" value="${escapeHtml(active.title)}" placeholder="Título da Mensagem">
      <div class="form-row-2" style="margin-bottom:0.75rem;">
        <div class="form-field">
          <label for="sermon-edit-passage">Texto Bíblico</label>
          <input type="text" id="sermon-edit-passage" value="${escapeHtml(active.passage)}">
        </div>
        <div class="form-field">
          <label for="sermon-edit-theme">Tema</label>
          <input type="text" id="sermon-edit-theme" value="${escapeHtml(active.theme)}">
        </div>
      </div>
      <div class="form-row-2">
        <div class="form-field">
          <label for="sermon-edit-style">Estilo</label>
          <select id="sermon-edit-style" class="editorial-select">
            ${Object.keys(SERMON_TEMPLATES)
              .map((k) => `<option value="${k}" ${active.style === k ? 'selected' : ''}>${k}</option>`)
              .join('')}
          </select>
        </div>
        <div class="form-field">
          <label for="sermon-edit-audience">Público</label>
          <input type="text" id="sermon-edit-audience" value="${escapeHtml(active.audience)}">
        </div>
      </div>

      <div class="proposition-box">
        <label class="field-label" for="sermon-edit-proposition">Ideia Central / Proposição</label>
        <textarea id="sermon-edit-proposition" class="editor-textarea" rows="2">${escapeHtml(active.proposition)}</textarea>
      </div>

      <div class="form-field" style="margin-top:0.9rem;">
        <label for="sermon-edit-exegesis">Base Exegética (Histórico-Gramatical)</label>
        <textarea id="sermon-edit-exegesis" class="editor-textarea" rows="3">${escapeHtml(active.exegetical_basis)}</textarea>
      </div>

      <div class="note-form-footer" style="margin-top:1rem;">
        <button type="button" class="btn-logout-mini" id="btn-delete-sermon">Excluir sermão</button>
        <div class="header-actions-group" style="align-items:center;">
          <span id="sermon-autosave-status" class="autosave-pill" aria-live="polite">Salvo ✓</span>
          <button type="button" class="btn-primary-sm" id="btn-save-sermon">Salvar sermão</button>
        </div>
      </div>
    </div>

    ${active.sections
      .map(
        (sec, idx) => `
      <div class="editor-block-card">
        <div class="editor-block-head">
          <input type="text" class="editor-block-title-input" data-sec-head="${idx}" value="${escapeHtml(sec.heading)}">
          <div class="block-controls">
            ${idx > 0 ? `<button type="button" class="tool-chip" data-move-sec="${idx}:-1">↑</button>` : ''}
            ${idx < active.sections.length - 1 ? `<button type="button" class="tool-chip" data-move-sec="${idx}:1">↓</button>` : ''}
            <button type="button" class="tool-chip" data-dup-sec="${idx}" title="Duplicar">⧉</button>
            <button type="button" class="tool-chip" data-del-sec="${idx}">×</button>
          </div>
        </div>
        ${sec.guidance ? `<p class="panel-hint">${escapeHtml(sec.guidance)}</p>` : ''}
        <textarea class="editor-textarea" rows="5" data-sec-content="${idx}">${escapeHtml(sec.content)}</textarea>
      </div>`
      )
      .join('')}

    <button type="button" class="btn-outline" id="btn-add-sermon-sec">+ Adicionar Divisão ao Sermão</button>
  `;

  $('#btn-save-sermon').addEventListener('click', () => saveActiveSermon({ silent: false }));
  $('#btn-add-sermon-sec').addEventListener('click', () => {
    collectSermonFromDom(active);
    active.sections.push({
      id: `s-${Date.now()}`,
      heading: `Nova Divisão (${active.sections.length + 1})`,
      guidance: 'Desenvolva explicação textual e aplicação prática.',
      content: '',
    });
    renderSermonsUI();
    scheduleSermonAutoSave();
  });
  $('#btn-delete-sermon').addEventListener('click', async () => {
    try {
      await api(`/api/sermons/${active.id}`, { method: 'DELETE' });
      state.sermons.activeId = null;
      showToast('Sermão removido.');
      refreshSermonsView();
    } catch (err) {
      handleApiError(err);
    }
  });
}

function collectSermonFromDom(active) {
  active.title = $('#sermon-edit-title')?.value.trim() || active.title;
  active.passage = $('#sermon-edit-passage')?.value.trim() || '';
  active.theme = $('#sermon-edit-theme')?.value.trim() || '';
  active.style = $('#sermon-edit-style')?.value || active.style;
  active.audience = $('#sermon-edit-audience')?.value.trim() || '';
  active.proposition = $('#sermon-edit-proposition')?.value.trim() || '';
  active.exegetical_basis = $('#sermon-edit-exegesis')?.value.trim() || '';
  active.sections = active.sections.map((s, idx) => ({
    ...s,
    heading: document.querySelector(`[data-sec-head="${idx}"]`)?.value || s.heading,
    content: document.querySelector(`[data-sec-content="${idx}"]`)?.value ?? s.content,
  }));
}

async function saveActiveSermon({ silent = false } = {}) {
  const active = getActiveSermon();
  if (!active) return;
  clearTimeout(state.sermons.saveTimer);
  state.sermons.saveTimer = null;
  collectSermonFromDom(active);
  try {
    await api(`/api/sermons/${active.id}`, {
      method: 'PUT',
      body: JSON.stringify(active),
    });
    const pill = $('#sermon-autosave-status');
    if (pill) pill.textContent = 'Salvo automaticamente ✓';
    updateSermonChecklist(active);
    if (!silent) {
      showToast('Sermão salvo na sua conta!');
      renderSermonsUI();
    }
  } catch (err) {
    handleApiError(err);
  }
}

// Modo Púlpito com Cronômetro Real
function formatClock(sec) {
  const m = String(Math.floor(sec / 60)).padStart(2, '0');
  const s = String(sec % 60).padStart(2, '0');
  return `${m}:${s}`;
}

function openPulpitMode() {
  const active = getActiveSermon();
  if (!active) return;
  collectSermonFromDom(active);
  renderPulpitOverlay();
  $('#pulpit-overlay').hidden = false;
  document.body.style.overflow = 'hidden';
}

function closePulpitMode() {
  stopSpeech();
  clearInterval(state.sermons.pulpitTimer);
  state.sermons.pulpitRunning = false;
  $('#pulpit-overlay').hidden = true;
  document.body.style.overflow = '';
}

function renderPulpitOverlay() {
  const sm = getActiveSermon();
  if (!sm) return;
  const fs = state.sermons.pulpitFontSize;
  const ov = $('#pulpit-overlay');

  ov.innerHTML = `
    <div class="pulpit-topbar">
      <div>
        <span class="eyebrow" style="margin:0;">Modo Púlpito · ${escapeHtml(sm.style)}</span>
        <strong>${escapeHtml(sm.passage)}</strong>
      </div>
      <div class="header-actions-group" style="align-items:center;">
        <span class="pulpit-clock" id="pulpit-clock">${formatClock(state.sermons.pulpitSeconds)}</span>
        <button type="button" class="btn-primary-sm" id="pulpit-toggle-timer">${state.sermons.pulpitRunning ? 'Pausar' : 'Iniciar'}</button>
        <button type="button" class="tool-chip" id="pulpit-reset-timer" title="Reiniciar cronômetro">↻</button>
        <button type="button" class="tool-chip" id="pulpit-tts-btn" title="Ouvir sermão em voz alta">🔊 Ouvir</button>
        <button type="button" class="tool-chip" id="pulpit-font-dec">A−</button>
        <button type="button" class="tool-chip" id="pulpit-font-inc">A+</button>
        <button type="button" class="btn-outline" id="pulpit-pdf">PDF</button>
        <button type="button" class="btn-danger-sm" id="pulpit-close">Sair</button>
      </div>
    </div>
    <article class="pulpit-body" style="font-size:${fs}px;">
      <header class="chapter-header">
        <p class="chapter-meta">${escapeHtml(sm.style)} · ${escapeHtml(sm.passage)}</p>
        <h1 style="font-family:var(--font-display);font-size:${fs + 14}px;margin:0;">${escapeHtml(sm.title)}</h1>
        ${sm.proposition ? `<blockquote class="study-quote" style="margin-top:1rem;font-size:${fs}px;">"${escapeHtml(sm.proposition)}"</blockquote>` : ''}
      </header>
      ${sm.sections
        .map(
          (s) => `
        <section style="margin-bottom:2rem;">
          <h2 style="font-family:var(--font-display);color:var(--accent);font-size:${fs + 5}px;margin:0 0 0.5rem;">${escapeHtml(s.heading)}</h2>
          <div style="white-space:pre-line;">${escapeHtml(s.content || '')}</div>
        </section>`
        )
        .join('')}
    </article>
  `;

  $('#pulpit-close').addEventListener('click', closePulpitMode);
  $('#pulpit-tts-btn').addEventListener('click', () => {
    const full = `${sm.title}. ${sm.passage}. ${sm.proposition || ''}. ` + sm.sections.map((s) => `${s.heading}. ${s.content}`).join(' ');
    toggleSpeech(full, { mode: 'pulpit', rate: 1.0, onToast: showToast });
  });
  $('#pulpit-pdf').addEventListener('click', () => {
    closePulpitMode();
    openPdfDialog('sermon');
  });
  $('#pulpit-font-dec').addEventListener('click', () => {
    state.sermons.pulpitFontSize = Math.max(16, state.sermons.pulpitFontSize - 2);
    renderPulpitOverlay();
  });
  $('#pulpit-font-inc').addEventListener('click', () => {
    state.sermons.pulpitFontSize = Math.min(34, state.sermons.pulpitFontSize + 2);
    renderPulpitOverlay();
  });
  $('#pulpit-reset-timer').addEventListener('click', () => {
    clearInterval(state.sermons.pulpitTimer);
    state.sermons.pulpitRunning = false;
    state.sermons.pulpitSeconds = 0;
    renderPulpitOverlay();
  });
  $('#pulpit-toggle-timer').addEventListener('click', () => {
    if (state.sermons.pulpitRunning) {
      clearInterval(state.sermons.pulpitTimer);
      state.sermons.pulpitRunning = false;
    } else {
      state.sermons.pulpitRunning = true;
      state.sermons.pulpitTimer = setInterval(() => {
        state.sermons.pulpitSeconds += 1;
        const clk = $('#pulpit-clock');
        if (clk) clk.textContent = formatClock(state.sermons.pulpitSeconds);
      }, 1000);
    }
    renderPulpitOverlay();
  });
}

function initSermonsEvents() {
  $('#sermon-editor-area').addEventListener('input', () => {
    const active = getActiveSermon();
    if (!active) return;
    collectSermonFromDom(active);
    updateSermonChecklist(active);
    scheduleSermonAutoSave();
  });

  $('#sermon-editor-area').addEventListener('change', (e) => {
    if (e.target.matches('select')) {
      const active = getActiveSermon();
      if (active) scheduleSermonAutoSave();
    }
  });

  $('#sermon-generator-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = $('#btn-generate-sermon');
    btn.disabled = true;
    btn.textContent = 'Elaborando sermão…';
    try {
      const passage = $('#gen-sermon-passage').value.trim();
      const theme = $('#gen-sermon-theme').value.trim();
      const style = $('#gen-sermon-style').value;
      const audience = $('#gen-sermon-audience').value.trim();
      const gen = await api('/api/ai/sermon', {
        method: 'POST',
        body: JSON.stringify({ passage, theme, style, audience }),
      });
      const created = await api('/api/sermons', {
        method: 'POST',
        body: JSON.stringify({
          title: gen.title,
          theme,
          style,
          passage,
          audience,
          proposition: gen.proposition,
          exegetical_basis: gen.exegetical_basis,
          sections: gen.sections,
        }),
      });
      state.sermons.activeId = created.sermon.id;
      await refreshSermonsView();
      showToast('Sermão completo montado e salvo!');
    } catch (err) {
      handleApiError(err);
    } finally {
      btn.disabled = false;
      btn.textContent = '✨ Montar Sermão Completo';
    }
  });

  $('#btn-new-sermon').addEventListener('click', async () => {
    try {
      if (state.sermons.saveTimer) await saveActiveSermon({ silent: true });
      const tpl = SERMON_TEMPLATES.Expositivo;
      const created = await api('/api/sermons', {
        method: 'POST',
        body: JSON.stringify({
          title: 'Novo Esboço Expositivo',
          style: 'Expositivo',
          passage: 'Romanos 8:1-4',
          audience: 'Igreja Local',
          sections: tpl.sections.map((s, i) => ({ id: `s-${i + 1}`, heading: s.heading, guidance: s.guidance, content: '' })),
        }),
      });
      state.sermons.activeId = created.sermon.id;
      await refreshSermonsView();
    } catch (err) {
      handleApiError(err);
    }
  });

  $('#btn-open-pulpit').addEventListener('click', openPulpitMode);
  $('#btn-print-sermon').addEventListener('click', () => openPdfDialog('sermon'));
  $('#btn-share-sermon')?.addEventListener('click', async () => {
    const active = getActiveSermon();
    if (!active) return;
    await saveActiveSermon({ silent: true });
    shareResource({ api, resourceType: 'sermon', resourceId: active.id, showToast, handleApiError });
  });

  $('#view-sermoes').addEventListener('click', async (e) => {
    const sel = e.target.closest('[data-select-sermon]');
    if (sel) {
      const nextId = Number(sel.dataset.selectSermon);
      if (nextId !== state.sermons.activeId && state.sermons.saveTimer) {
        await saveActiveSermon({ silent: true });
      }
      state.sermons.activeId = nextId;
      renderSermonsUI();
      return;
    }
    const active = getActiveSermon();
    if (!active) return;

    const mv = e.target.closest('[data-move-sec]');
    if (mv) {
      collectSermonFromDom(active);
      const [i, d] = mv.dataset.moveSec.split(':').map(Number);
      const t = i + d;
      if (t >= 0 && t < active.sections.length) {
        [active.sections[i], active.sections[t]] = [active.sections[t], active.sections[i]];
        renderSermonsUI();
        scheduleSermonAutoSave();
      }
      return;
    }
    const dup = e.target.closest('[data-dup-sec]');
    if (dup) {
      collectSermonFromDom(active);
      const i = Number(dup.dataset.dupSec);
      const orig = active.sections[i];
      active.sections.splice(i + 1, 0, { ...orig, id: `s-${Date.now()}`, heading: `${orig.heading} (Cópia)` });
      renderSermonsUI();
      scheduleSermonAutoSave();
      return;
    }
    const del = e.target.closest('[data-del-sec]');
    if (del && active.sections.length > 1) {
      collectSermonFromDom(active);
      active.sections.splice(Number(del.dataset.delSec), 1);
      renderSermonsUI();
      scheduleSermonAutoSave();
    }
  });
}

// ============================================================================
// 7b. Manual de Pregação Expositiva (Guia Interativo + Modelos Completos)
// ============================================================================

function renderManualView() {
  const box = $('#manual-content');
  if (!box) return;
  const tab = state.manual.tab || 'all';
  const checked = new Set(state.manual.checkedIds || []);
  const m = EXPOSITORY_MANUAL;

  $$('[data-manual-tab]').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.manualTab === tab);
  });

  const sections = [];

  if (tab === 'all') {
    sections.push(`
      <section class="manual-section">
        <p class="eyebrow">Fundamento Teológico</p>
        <h2>O que é a Pregação Expositiva?</h2>
        <p class="manual-lead">${escapeHtml(m.intro)}</p>
        <div class="manual-table-wrap">
          <table class="manual-table">
            <thead>
              <tr>
                <th>Estilo de Pregação</th>
                <th>Papel do Texto Bíblico</th>
                <th>Ponto Forte</th>
                <th>Cuidado Necessário</th>
              </tr>
            </thead>
            <tbody>
              ${m.comparison
                .map(
                  (row) => `
                <tr>
                  <td><strong>${escapeHtml(row.type)}</strong></td>
                  <td>${escapeHtml(row.textRole)}</td>
                  <td>${escapeHtml(row.strength)}</td>
                  <td>${escapeHtml(row.caution)}</td>
                </tr>`
                )
                .join('')}
            </tbody>
          </table>
        </div>
      </section>
    `);
  }

  if (tab === 'all' || tab === 'steps') {
    sections.push(`
      <section class="manual-section">
        <p class="eyebrow">Roteiro Prático</p>
        <h2>Os 7 Passos da Preparação Expositiva</h2>
        <div class="manual-steps-grid">
          ${m.steps
            .map(
              (st) => `
            <article class="manual-step-card">
              <div class="manual-step-head">
                <span class="manual-step-num">${escapeHtml(st.num)}</span>
                <h3>${escapeHtml(st.title)}</h3>
              </div>
              <p class="manual-step-summary">${escapeHtml(st.summary)}</p>
              <ul class="manual-checklist">
                ${st.checklist.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}
              </ul>
              <p class="manual-tip"><strong>Dica pastoral:</strong> ${escapeHtml(st.tip)}</p>
            </article>`
            )
            .join('')}
        </div>
      </section>
    `);
  }

  if (tab === 'all' || tab === 'genres') {
    sections.push(`
      <section class="manual-section">
        <p class="eyebrow">Hermenêutica Aplicada</p>
        <h2>Respeitando os Gêneros Literários da Escritura</h2>
        <div class="manual-table-wrap">
          <table class="manual-table">
            <thead>
              <tr>
                <th>Gênero Literário</th>
                <th>Foco Exegético Principal</th>
                <th>Armadilha a Evitar</th>
              </tr>
            </thead>
            <tbody>
              ${m.genres
                .map(
                  (g) => `
                <tr>
                  <td><strong>${escapeHtml(g.genre)}</strong></td>
                  <td>${escapeHtml(g.focus)}</td>
                  <td>${escapeHtml(g.pitfall)}</td>
                </tr>`
                )
                .join('')}
            </tbody>
          </table>
        </div>
      </section>
    `);
  }

  if (tab === 'all' || tab === 'elements') {
    const doneCount = m.elevenElements.filter((el) => checked.has(el.id)).length;
    sections.push(`
      <section class="manual-section">
        <div class="panel-head-inline" style="margin-bottom:0.75rem;">
          <div>
            <p class="eyebrow" style="margin:0;">Verificação Pré-Púlpito</p>
            <h2 style="margin:0.2rem 0 0;">Os 11 Elementos Essenciais do Sermão Expositivo</h2>
          </div>
          <span class="count-pill" id="manual-elements-progress">${doneCount}/${m.elevenElements.length} revisados</span>
        </div>
        <p class="panel-hint" style="margin-bottom:1.1rem;">Marque cada elemento à medida que prepara sua mensagem — seu progresso fica salvo automaticamente neste navegador.</p>
        <div class="eleven-grid">
          ${m.elevenElements
            .map((el) => {
              const isChecked = checked.has(el.id);
              return `
                <label class="eleven-card ${isChecked ? 'checked' : ''}">
                  <input type="checkbox" data-manual-check="${el.id}" ${isChecked ? 'checked' : ''}>
                  <div>
                    <strong>${String(el.id).padStart(2, '0')}. ${escapeHtml(el.title)}</strong>
                    <p>${escapeHtml(el.desc)}</p>
                  </div>
                </label>`;
            })
            .join('')}
        </div>
      </section>
    `);
  }

  if (tab === 'all' || tab === 'models') {
    sections.push(`
      <section class="manual-section">
        <p class="eyebrow">Exemplos Comentados</p>
        <h2>Modelos Completos de Sermão Expositivo</h2>
        <p class="panel-hint" style="margin-bottom:1.25rem;">Estude os esboços abaixo passo a passo ou carregue qualquer modelo diretamente na sua Oficina de Sermões para editar, imprimir em PDF ou apresentar no Modo Púlpito.</p>
        <div class="sample-sermons-grid">
          ${m.sampleSermons
            .map(
              (sm) => `
            <article class="sample-sermon-card">
              <div class="sample-sermon-head">
                <p class="eyebrow">${escapeHtml(sm.badge)} · ${escapeHtml(sm.passage)}</p>
                <h3>${escapeHtml(sm.title)}</h3>
                <blockquote class="study-quote" style="margin:0.75rem 0;">"${escapeHtml(sm.proposition)}"</blockquote>
                <p class="panel-hint" style="margin:0;"><strong>Base exegética:</strong> ${escapeHtml(sm.exegetical_basis)}</p>
              </div>
              <div class="sample-sermon-outline">
                ${sm.sections
                  .map(
                    (sec) => `
                  <div class="sample-outline-item">
                    <h4>${escapeHtml(sec.heading)}</h4>
                    <p>${escapeHtml(sec.content)}</p>
                  </div>`
                  )
                  .join('')}
              </div>
              <div class="sample-sermon-actions">
                <button type="button" class="btn-outline" data-jump-book="${sm.jump.book_id}" data-jump-chapter="${sm.jump.chapter}" data-jump-verse="${sm.jump.verse}">Ler ${escapeHtml(sm.passage)} no Leitor →</button>
                <button type="button" class="btn-primary-sm" data-load-sample-sermon="${escapeHtml(sm.key)}">✨ Carregar na Oficina de Sermões</button>
              </div>
            </article>`
            )
            .join('')}
        </div>
      </section>
    `);
  }

  box.innerHTML = sections.join('');
}

async function loadSampleSermonIntoWorkshop(sampleKey) {
  const sample = EXPOSITORY_MANUAL.sampleSermons.find((s) => s.key === sampleKey);
  if (!sample) return;
  if (!state.user) {
    openAuthDialog('register');
    showToast('Entre gratuitamente com seu e-mail para carregar o modelo na Oficina de Sermões.');
    return;
  }
  try {
    const created = await api('/api/sermons', {
      method: 'POST',
      body: JSON.stringify({
        title: sample.title,
        theme: sample.theme,
        style: sample.style,
        passage: sample.passage,
        audience: sample.audience,
        proposition: sample.proposition,
        exegetical_basis: sample.exegetical_basis,
        sections: sample.sections,
      }),
    });
    state.sermons.activeId = created.sermon.id;
    showToast(`Modelo "${sample.title}" carregado na Oficina de Sermões!`);
    navigateTo('sermoes');
  } catch (err) {
    handleApiError(err);
  }
}

function initManualEvents() {
  const view = $('#view-manual');
  if (!view) return;

  view.addEventListener('click', (e) => {
    const tabBtn = e.target.closest('[data-manual-tab]');
    if (tabBtn) {
      state.manual.tab = tabBtn.dataset.manualTab;
      renderManualView();
      return;
    }

    const loadBtn = e.target.closest('[data-load-sample-sermon]');
    if (loadBtn) {
      loadSampleSermonIntoWorkshop(loadBtn.dataset.loadSampleSermon);
    }
  });

  view.addEventListener('change', (e) => {
    const chk = e.target.closest('[data-manual-check]');
    if (!chk) return;
    const id = Number(chk.dataset.manualCheck);
    const set = new Set(state.manual.checkedIds || []);
    if (chk.checked) set.add(id);
    else set.delete(id);
    state.manual.checkedIds = [...set];
    try {
      localStorage.setItem('sola_manual_checks', JSON.stringify(state.manual.checkedIds));
    } catch {}
    chk.closest('.eleven-card')?.classList.toggle('checked', chk.checked);
    const prog = $('#manual-elements-progress');
    if (prog) {
      prog.textContent = `${state.manual.checkedIds.length}/${EXPOSITORY_MANUAL.elevenElements.length} revisados`;
    }
  });

  $('#btn-print-manual')?.addEventListener('click', () => openPdfDialog('manual'));
}

// ============================================================================
// 8. Atlas Bíblico Interativo (Leaflet.js + Fallback Cartográfico SVG)
// ============================================================================

function getActiveAtlasLocation() {
  const era = ATLAS_ERAS[state.atlas.era] || ATLAS_ERAS.jesus;
  return era.locations.find((l) => l.id === state.atlas.selectedId) || era.locations[0];
}

function renderAtlasView() {
  const era = ATLAS_ERAS[state.atlas.era] || ATLAS_ERAS.jesus;
  const loc = getActiveAtlasLocation();
  state.atlas.selectedId = loc.id;

  $('#atlas-era-tabs').innerHTML = Object.entries(ATLAS_ERAS)
    .map(
      ([k, v]) => `
      <button type="button" class="tool-chip ${k === state.atlas.era ? 'active' : ''}" data-atlas-era="${k}">${escapeHtml(v.title)}</button>`
    )
    .join('');

  $('#atlas-era-title').textContent = era.title;
  $('#atlas-era-period').textContent = era.period;

  const dist = haversineKm(loc.lat, loc.lng, 31.7781, 35.2353);
  $('#atlas-coords-text').innerHTML = `Coordenadas: <strong>${loc.lat.toFixed(4)}° N, ${loc.lng.toFixed(4)}° E</strong>`;
  $('#atlas-distance-text').innerHTML = `Distância até Jerusalém: <strong>${dist === 0 ? 'Ponto de referência' : `${dist} km`}</strong>`;

  $('#atlas-location-card').innerHTML = `
    <p class="eyebrow">${escapeHtml(loc.region)}</p>
    <h2 style="font-family:var(--font-display);font-size:1.85rem;margin:0 0 0.2rem;">${escapeHtml(loc.name)}</h2>
    <p class="panel-hint">${escapeHtml(loc.modernLocation)} · <strong>${escapeHtml(loc.refs)}</strong></p>
    <p style="font-size:0.86rem;color:var(--ink-secondary);margin:0.75rem 0;"><strong>Relevo:</strong> ${escapeHtml(loc.relief)}</p>
    <p style="font-family:var(--font-serif);font-size:1.08rem;margin:0 0 1.1rem;">${escapeHtml(loc.summary)}</p>
    <div class="stack-buttons">
      ${loc.jump ? `<button type="button" class="btn-outline" data-jump-book="${loc.jump.book_id}" data-jump-chapter="${loc.jump.chapter}" data-jump-verse="${loc.jump.verse}">Ler passagem no Leitor Bíblico →</button>` : ''}
      <button type="button" class="btn-primary-sm" id="btn-atlas-to-study">+ Anexar aos Estudos Bíblicos</button>
    </div>
  `;

  $('#atlas-location-pills').innerHTML = era.locations
    .map(
      (l) => `<button type="button" class="tool-chip ${l.id === loc.id ? 'active' : ''}" data-atlas-loc="${l.id}">${escapeHtml(l.name)}</button>`
    )
    .join('');

  $('#btn-atlas-to-study').addEventListener('click', async () => {
    if (!state.user) {
      openAuthDialog('register');
      showToast('Entre gratuitamente com seu e-mail para anexar dossiês geográficos aos Estudos.');
      return;
    }
    const created = await api('/api/studies', {
      method: 'POST',
      body: JSON.stringify({
        title: `Geografia Bíblica — ${loc.name}`,
        passage: loc.refs,
        theme: `${era.title} (${loc.region})`,
        blocks: [
          { id: 'b-1', type: `Dossiê Geográfico — ${loc.name}`, content: `Localização: ${loc.modernLocation}\nCoordenadas: ${loc.lat.toFixed(4)}° N, ${loc.lng.toFixed(4)}° E\nRelevo: ${loc.relief}\n\n${loc.summary}` },
          { id: 'b-2', type: 'Referências Bíblicas', content: loc.refs },
        ],
      }),
    });
    state.studies.activeId = created.study.id;
    showToast(`Dossiê de ${loc.name} salvo em Estudos Bíblicos!`);
  });

  renderAtlasMapCanvas(era, loc);
}

function renderAtlasMapCanvas(era, selected) {
  const container = $('#atlas-map-container');
  if (state.atlas.mapInstance) {
    state.atlas.mapInstance.remove();
    state.atlas.mapInstance = null;
  }

  if (typeof window.L !== 'undefined') {
    const L = window.L;
    container.innerHTML = '';
    const tileLayers = {
      voyager: L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', { maxZoom: 18 }),
      topo: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Physical_Map/MapServer/tile/{z}/{y}/{x}', { maxZoom: 8 }),
      satellite: L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', { maxZoom: 18 }),
    };

    const map = L.map(container, {
      center: [selected.lat, selected.lng],
      zoom: era.zoom,
      layers: [tileLayers[state.atlas.layer] || tileLayers.voyager],
    });
    state.atlas.mapInstance = map;

    if (era.routeCoords?.length > 1) {
      L.polyline(era.routeCoords, { color: '#9e6526', weight: 2.5, dashArray: '6,6', opacity: 0.85 }).addTo(map);
    }

    for (const loc of era.locations) {
      const active = loc.id === selected.id;
      const icon = L.divIcon({
        html: `<div style="width:${active ? 18 : 13}px;height:${active ? 18 : 13}px;border-radius:999px;background:${active ? '#9e6526' : '#1e3a5f'};border:2.5px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,0.35);"></div>`,
        className: '',
        iconSize: [active ? 18 : 13, active ? 18 : 13],
      });
      const marker = L.marker([loc.lat, loc.lng], { icon }).addTo(map);
      marker.bindTooltip(`<strong>${escapeHtml(loc.name)}</strong> · ${escapeHtml(loc.refs)}`, { direction: 'top' });
      marker.on('click', () => {
        state.atlas.selectedId = loc.id;
        renderAtlasView();
      });
    }
    setTimeout(() => map.invalidateSize(), 120);
    return;
  }

  // Fallback cartográfico editorial SVG (garante mapa clicável mesmo 100% offline!)
  const lats = era.locations.map((l) => l.lat);
  const lngs = era.locations.map((l) => l.lng);
  const minLat = Math.min(...lats) - 0.6;
  const maxLat = Math.max(...lats) + 0.6;
  const minLng = Math.min(...lngs) - 0.9;
  const maxLng = Math.max(...lngs) + 0.9;
  const projX = (lng) => 70 + ((lng - minLng) / Math.max(0.1, maxLng - minLng)) * 660;
  const projY = (lat) => 380 - ((lat - minLat) / Math.max(0.1, maxLat - minLat)) * 310;

  const routePoints = era.locations.map((l) => `${projX(l.lng).toFixed(1)},${projY(l.lat).toFixed(1)}`).join(' ');
  container.innerHTML = `
    <svg class="atlas-fallback-svg" viewBox="0 0 800 440" role="img" aria-label="Mapa editorial de ${escapeHtml(era.title)}">
      <defs>
        <linearGradient id="atlasParchment" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#e9ddc5"></stop>
          <stop offset="100%" stop-color="#d7c3a1"></stop>
        </linearGradient>
      </defs>
      <rect width="800" height="440" fill="url(#atlasParchment)"></rect>
      <g stroke="rgba(90,65,40,0.16)" stroke-width="1">
        <line x1="0" y1="110" x2="800" y2="110"></line>
        <line x1="0" y1="220" x2="800" y2="220"></line>
        <line x1="0" y1="330" x2="800" y2="330"></line>
        <line x1="200" y1="0" x2="200" y2="440"></line>
        <line x1="400" y1="0" x2="400" y2="440"></line>
        <line x1="600" y1="0" x2="600" y2="440"></line>
      </g>
      <polyline points="${routePoints}" fill="none" stroke="#9e6526" stroke-width="2.5" stroke-dasharray="7 6"></polyline>
      ${era.locations
        .map((l) => {
          const cx = projX(l.lng).toFixed(1);
          const cy = projY(l.lat).toFixed(1);
          const isSel = l.id === selected.id;
          return `
            <g data-atlas-loc="${l.id}" style="cursor:pointer;">
              <circle cx="${cx}" cy="${cy}" r="${isSel ? 11 : 7}" fill="${isSel ? '#855228' : '#1e3a5f'}" stroke="#fff" stroke-width="2.5"></circle>
              <text x="${cx}" y="${Number(cy) - 14}" text-anchor="middle" fill="#241d17" font-family="Georgia,serif" font-size="${isSel ? 15 : 13}" font-weight="${isSel ? 'bold' : 'normal'}">${escapeHtml(l.name)}</text>
            </g>`;
        })
        .join('')}
      <text x="20" y="422" fill="#534638" font-family="Inter,sans-serif" font-size="11">Carta Histórica · ${escapeHtml(era.title)} (${escapeHtml(era.period)})</text>
    </svg>
  `;
}

function initAtlasEvents() {
  $('#view-atlas').addEventListener('click', (e) => {
    const eraBtn = e.target.closest('[data-atlas-era]');
    if (eraBtn) {
      state.atlas.era = eraBtn.dataset.atlasEra;
      state.atlas.selectedId = ATLAS_ERAS[state.atlas.era].locations[0].id;
      renderAtlasView();
      return;
    }
    const locBtn = e.target.closest('[data-atlas-loc]');
    if (locBtn) {
      state.atlas.selectedId = locBtn.dataset.atlasLoc;
      renderAtlasView();
      return;
    }
    const layerBtn = e.target.closest('[data-atlas-layer]');
    if (layerBtn) {
      state.atlas.layer = layerBtn.dataset.atlasLayer;
      $$('[data-atlas-layer]').forEach((b) => b.classList.toggle('active', b === layerBtn));
      renderAtlasView();
    }
  });
  $('#btn-print-atlas').addEventListener('click', () => openPdfDialog('atlas'));
}

// ============================================================================
// 9. Léxico, Biblioteca Pública (sem fontes pessoais) & Citações ABNT/SBL
// ============================================================================

async function loadLexicon() {
  const grid = $('#lexicon-grid');
  grid.innerHTML = '<p class="loading-state">Carregando léxico…</p>';
  try {
    const params = new URLSearchParams({ lang: state.lexicon.lang, q: state.lexicon.q, sort: state.lexicon.sort });
    const data = await api(`/api/lexicon?${params.toString()}`);
    grid.innerHTML = data.entries.length
      ? data.entries
          .map(
            (item) => `
          <article class="lex-card">
            <div class="lex-card-top">
              <span class="lex-lemma" lang="${item.language === 'hebrew' ? 'he' : 'grc'}">${escapeHtml(item.lemma)}</span>
              <span class="lex-strong">${escapeHtml(item.strong_code)} · ${item.occurrences.toLocaleString('pt-BR')}×</span>
            </div>
            <p class="lex-translit">${escapeHtml(item.transliteration)} — ${escapeHtml(item.pos)}</p>
            <p class="lex-gloss">${escapeHtml(item.gloss_pt)}</p>
            <p class="lex-def">${escapeHtml(item.definition_pt)}</p>
            <div class="lex-samples">
              ${item.sample_verses
                .map(
                  (sv) => `<button type="button" class="tool-chip" data-jump-book="${sv.book_id}" data-jump-chapter="${sv.chapter}" data-jump-verse="${sv.verse}">${escapeHtml(sv.reference)}</button>`
                )
                .join('')}
            </div>
          </article>`
          )
          .join('')
      : '<p class="empty-state">Nenhum verbete encontrado.</p>';
  } catch (err) {
    grid.innerHTML = `<p class="form-error">${escapeHtml(err.message)}</p>`;
    handleApiError(err);
  }
}

function initLexiconEvents() {
  let t = null;
  $('#lexicon-search').addEventListener('input', (e) => {
    state.lexicon.q = e.target.value;
    clearTimeout(t);
    t = setTimeout(loadLexicon, 200);
  });
  $$('[data-lex-lang]').forEach((btn) =>
    btn.addEventListener('click', () => {
      state.lexicon.lang = btn.dataset.lexLang;
      $$('[data-lex-lang]').forEach((b) => b.classList.toggle('active', b === btn));
      loadLexicon();
    })
  );
  $('#lexicon-sort').addEventListener('change', (e) => {
    state.lexicon.sort = e.target.value;
    loadLexicon();
  });
}

const MODULE_TYPE_LABEL = { commentary: 'Comentário', dictionary: 'Dicionário', book: 'Livro / Estudo' };

async function loadLibrary() {
  try {
    const data = await api(`/api/library?module_type=${encodeURIComponent(state.library.type)}`);
    state.library.modules = data.modules;
    if (!state.library.activeCode || !data.modules.some((m) => m.code === state.library.activeCode)) {
      state.library.activeCode = data.modules[0]?.code || null;
    }
    $('#library-modules-list').innerHTML = data.modules
      .map(
        (m) => `
        <button type="button" class="module-item-btn ${m.code === state.library.activeCode ? 'active' : ''}" data-module-code="${escapeHtml(m.code)}">
          <span class="eyebrow">${escapeHtml(MODULE_TYPE_LABEL[m.module_type] || m.module_type)} · ${m.entry_count} entradas</span>
          <h3>${escapeHtml(m.title)}</h3>
        </button>`
      )
      .join('');
    if (state.library.activeCode) loadLibraryModule(state.library.activeCode);
  } catch (err) {
    $('#library-modules-list').innerHTML = `<p class="form-error">${escapeHtml(err.message)}</p>`;
    handleApiError(err);
  }
}

async function loadLibraryModule(code) {
  state.library.activeCode = code;
  $$('[data-module-code]').forEach((b) => b.classList.toggle('active', b.dataset.moduleCode === code));
  try {
    const data = await api(`/api/library/${encodeURIComponent(code)}`);
    const m = data.module;
    $('#library-reader').innerHTML = `
      <header class="chapter-header">
        <p class="chapter-meta">${escapeHtml(MODULE_TYPE_LABEL[m.module_type] || m.module_type)}</p>
        <h2 style="font-family:var(--font-display);font-size:2.1rem;margin:0;">${escapeHtml(m.title)}</h2>
        <p class="chapter-hint">${escapeHtml(m.description || '')}</p>
      </header>
      ${data.entries
        .map(
          (e) => `
        <article class="library-entry-card">
          <div class="verse-result-head">
            <h3>${escapeHtml(e.title)}</h3>
            ${e.book_id && e.chapter ? `<button type="button" class="xref-jump-btn" data-jump-book="${e.book_id}" data-jump-chapter="${e.chapter}" data-jump-verse="${e.verse_start || 1}">Ler texto bíblico →</button>` : ''}
          </div>
          <div class="library-entry-body">${e.content_html}</div>
        </article>`
        )
        .join('')}
    `;
  } catch (err) {
    $('#library-reader').innerHTML = `<p class="form-error">${escapeHtml(err.message)}</p>`;
    handleApiError(err);
  }
}

function initLibraryEvents() {
  $$('[data-lib-type]').forEach((btn) =>
    btn.addEventListener('click', () => {
      state.library.type = btn.dataset.libType;
      $$('[data-lib-type]').forEach((b) => b.classList.toggle('active', b === btn));
      loadLibrary();
    })
  );
  $('#library-modules-list').addEventListener('click', (e) => {
    const btn = e.target.closest('[data-module-code]');
    if (btn) loadLibraryModule(btn.dataset.moduleCode);
  });
}

function formatCitation(item, fmt = 'ABNT') {
  const author = item.author || 'AUTOR';
  const title = item.title || 'Sem título';
  const pub = item.publisher || '';
  const city = item.city || '';
  const year = item.year || 's.d.';
  if (fmt === 'SBL') {
    const info = [city, pub, year].filter(Boolean).join(', ');
    return `${author}, ${title}${info ? ` (${info})` : ''}.`;
  }
  return `${author.toUpperCase()}. ${title}. ${city ? `${city}: ` : ''}${pub ? `${pub}, ` : ''}${year}.`;
}

async function loadCitations() {
  try {
    const data = await api('/api/citations');
    state.citations.items = data.citations;
    renderCitationsList();
  } catch (err) {
    handleApiError(err, 'Não foi possível carregar as referências.');
  }
}

function renderCitationsList() {
  const fmt = state.citations.format;
  $('#citations-list-heading').textContent = `Bibliografia Formatada (${fmt})`;
  $('#citations-count').textContent = String(state.citations.items.length);
  $('#citations-list').innerHTML = state.citations.items.length
    ? state.citations.items
        .map(
          (c) => `
        <div class="verse-result-card">
          <div class="verse-result-head">
            <span class="eyebrow" style="margin:0;">${fmt}</span>
            <div class="block-controls">
              <button type="button" class="tool-chip" data-copy-cit="${c.id}">Copiar</button>
              ${c.id > 0 ? `<button type="button" class="tool-chip" data-del-cit="${c.id}">×</button>` : ''}
            </div>
          </div>
          <p class="verse-result-text">${escapeHtml(formatCitation(c, fmt))}</p>
        </div>`
        )
        .join('')
    : '<p class="empty-state">Nenhuma obra registrada.</p>';
}

function initCitationsEvents() {
  $$('[data-cit-fmt]').forEach((btn) =>
    btn.addEventListener('click', () => {
      state.citations.format = btn.dataset.citFmt;
      $$('[data-cit-fmt]').forEach((b) => b.classList.toggle('active', b === btn));
      renderCitationsList();
    })
  );

  $('#citation-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!state.user) {
      openAuthDialog('register');
      showToast('Entre gratuitamente com seu e-mail para salvar sua bibliografia.');
      return;
    }
    try {
      await api('/api/citations', {
        method: 'POST',
        body: JSON.stringify({
          author: $('#cit-author').value.trim(),
          title: $('#cit-title').value.trim(),
          publisher: $('#cit-publisher').value.trim(),
          city: $('#cit-city').value.trim(),
          year: $('#cit-year').value.trim(),
        }),
      });
      $('#citation-form').reset();
      showToast('Referência salva na sua conta!');
      loadCitations();
    } catch (err) {
      handleApiError(err);
    }
  });

  $('#citations-list').addEventListener('click', async (e) => {
    const cp = e.target.closest('[data-copy-cit]');
    if (cp) {
      const item = state.citations.items.find((x) => String(x.id) === cp.dataset.copyCit);
      if (item) {
        try {
          await navigator.clipboard.writeText(formatCitation(item, state.citations.format));
        } catch {}
        showToast('Referência copiada!');
      }
      return;
    }
    const del = e.target.closest('[data-del-cit]');
    if (del) {
      try {
        await api(`/api/citations/${del.dataset.delCit}`, { method: 'DELETE' });
        loadCitations();
      } catch (err) {
        handleApiError(err);
      }
    }
  });

  $('#btn-copy-all-citations').addEventListener('click', async () => {
    const txt = state.citations.items.map((c) => formatCitation(c, state.citations.format)).join('\n\n');
    try {
      await navigator.clipboard.writeText(txt);
    } catch {}
    showToast(`Bibliografia (${state.citations.format}) copiada!`);
  });
  $('#btn-print-citations').addEventListener('click', () => openPdfDialog('citations'));
}

// ============================================================================
// 10. Conta Pessoal & Área Privada do Curador (Admin Backend)
// ============================================================================

async function loadAccountData() {
  if (!state.user) return;
  $('#account-user-subtitle').textContent = `Conectado como ${state.user.name} (${state.user.email}).`;
  try {
    const [bmData, notesData] = await Promise.all([api('/api/bookmarks'), api('/api/notes')]);

    $('#account-bookmarks-list').innerHTML = bmData.bookmarks.length
      ? bmData.bookmarks
          .map(
            (b) => `
          <div class="verse-result-card">
            <div class="verse-result-head">
              <button type="button" class="xref-jump-btn" data-jump-book="${b.book_id}" data-jump-chapter="${b.chapter}" data-jump-verse="${b.verse}">${escapeHtml(b.name_pt)} ${b.chapter}:${b.verse} →</button>
              <button type="button" class="btn-logout-mini" data-del-bm="${b.id}">Remover</button>
            </div>
            <p class="verse-result-text">${escapeHtml(b.text_plain || '')}</p>
          </div>`
          )
          .join('')
      : '<p class="empty-state">Nenhum favorito salvo ainda.</p>';

    $('#account-notes-list').innerHTML = notesData.notes.length
      ? notesData.notes
          .map(
            (n) => `
          <div class="verse-result-card">
            <div class="verse-result-head">
              <button type="button" class="xref-jump-btn" data-jump-book="${n.book_id}" data-jump-chapter="${n.chapter}" data-jump-verse="${n.verse}">${escapeHtml(n.name_pt)} ${n.chapter}:${n.verse} →</button>
            </div>
            <p class="xref-text">${escapeHtml(n.note_text)}</p>
          </div>`
          )
          .join('')
      : '<p class="empty-state">Nenhuma anotação pessoal registrada ainda.</p>';
  } catch (err) {
    handleApiError(err, 'Não foi possível carregar os dados da sua conta.');
  }
}

async function loadCuratorDashboard() {
  const box = $('#curator-dashboard-content');
  box.innerHTML = '<p class="loading-state">Carregando painel restrito do Curador…</p>';
  try {
    const data = await api('/api/curator/overview');
    const totalVisits = data.telemetry.reduce((acc, t) => acc + t.visits, 0);

    box.innerHTML = `
      <div class="curator-stats-row">
        <div class="stat-card"><span class="eyebrow">Estudantes</span><strong>${data.users_count}</strong></div>
        <div class="stat-card"><span class="eyebrow">Bíblias Ativas</span><strong>${data.bibles.length}</strong></div>
        <div class="stat-card"><span class="eyebrow">Docs RAG / Chunks</span><strong>${(data.documents || []).length} / ${data.rag_chunks_count || 0}</strong></div>
        <div class="stat-card"><span class="eyebrow">Acessos Reais</span><strong>${totalVisits}</strong></div>
      </div>

      <div class="curator-grid">
        <section class="panel-box">
          <p class="eyebrow">Importação Privada de Acervo (Invisível aos Visitantes)</p>
          <h2 style="font-family:var(--font-display);margin:0 0 0.45rem;">Importar Módulos Bíblicos ou Comentários</h2>
          <p class="panel-hint">Envie arquivos <code>.ont</code> (Bíblia) ou <code>.twm</code> (Comentário, Dicionário, Livro) em domínio público ou com autorização. Arquivos protegidos (<code>.ontx/.twmx</code>) são bloqueados.</p>
          <label class="upload-dropzone" for="curator-module-input">
            <input type="file" id="curator-module-input" accept=".ont,.twm" hidden>
            <strong>Selecionar arquivo .ont ou .twm</strong>
            <span class="panel-hint" style="margin:0;">Indexado automaticamente na busca temática</span>
          </label>
          <p id="curator-upload-status" class="status-msg" aria-live="polite"></p>
        </section>

        <section class="panel-box">
          <p class="eyebrow">Motor RAG Privado (Sigilo Absoluto)</p>
          <h2 style="font-family:var(--font-display);margin:0 0 0.45rem;">Indexar Livros &amp; Apostilas (PDF, DOCX, EPUB, TXT, MD)</h2>
          <p class="panel-hint">Os documentos são fragmentados em trechos semânticos no servidor (FTS5 + TF-IDF) para enriquecer a Síntese Exegética — <strong>nomes de arquivo jamais são exibidos aos estudantes</strong>.</p>
          <label class="upload-dropzone" for="curator-rag-input">
            <input type="file" id="curator-rag-input" accept=".pdf,.docx,.epub,.txt,.md" hidden>
            <strong>Selecionar PDF, DOCX, EPUB, TXT ou MD</strong>
            <span class="panel-hint" style="margin:0;">Máximo 25 MB · Processamento 100% no servidor</span>
          </label>
          <p id="curator-rag-status" class="status-msg" aria-live="polite"></p>
        </section>
      </div>

      <section class="panel-box" style="margin-top:1.5rem;">
        <p class="eyebrow">Documentos Indexados no RAG Privado (${(data.documents || []).length})</p>
        <h2 style="font-family:var(--font-display);margin:0 0 0.85rem;">Acervo Semântico do Servidor</h2>
        ${
          (data.documents || []).length
            ? data.documents
                .map(
                  (d) => `
                <div class="verse-result-card">
                  <div class="verse-result-head">
                    <strong>${escapeHtml(d.title)} <span class="count-pill">${escapeHtml(d.doc_type.toUpperCase())} · ${d.chunk_count} trechos</span></strong>
                    <button type="button" class="btn-logout-mini" data-del-rag-doc="${d.id}">Remover</button>
                  </div>
                  <p class="panel-hint" style="margin:0;">Arquivo interno: ${escapeHtml(d.filename)} · ${d.char_count.toLocaleString('pt-BR')} caracteres</p>
                </div>`
                )
                .join('')
            : '<p class="empty-state">Nenhum PDF, DOCX ou EPUB indexado ainda. Envie acima para alimentar o motor RAG privado.</p>'
        }
      </section>

      <div class="curator-grid" style="margin-top:1.5rem;">
        <section class="panel-box">
          <p class="eyebrow">Telemetria Real Anônima (Sem IPs / LGPD)</p>
          <h2 style="font-family:var(--font-display);margin:0 0 0.75rem;">Visitas por Seção</h2>
          ${
            data.telemetry.length
              ? data.telemetry
                  .map(
                    (t) => `<div class="verse-result-head" style="padding:0.45rem 0;border-bottom:1px solid var(--border-hairline);">
                      <span>${escapeHtml(t.page_label)}</span>
                      <strong>${t.visits}</strong>
                    </div>`
                  )
                  .join('')
              : '<p class="empty-state">Nenhuma visita registrada ainda.</p>'
          }
          <p class="panel-hint" style="margin-top:0.85rem;">Motor IA no servidor: <strong>${data.gemini_configured ? 'Gemini API Ativa' : 'Motor Local Híbrido (FTS5 + TF-IDF RAG)'}</strong></p>
        </section>

        <section class="panel-box">
          <p class="eyebrow">Segurança da Conta de Curadoria</p>
          <h2 style="font-family:var(--font-display);margin:0 0 0.85rem;">Alterar Senha do Curador</h2>
          <form id="curator-password-form" class="auth-form">
            <div class="form-field">
              <label for="cp-current">Senha Atual *</label>
              <input type="password" id="cp-current" required autocomplete="current-password">
            </div>
            <div class="form-field">
              <label for="cp-new">Nova Senha (mín. 8 caracteres) *</label>
              <input type="password" id="cp-new" required minlength="8" autocomplete="new-password">
            </div>
            <button type="submit" class="btn-primary-sm">Atualizar Senha</button>
          </form>
          <p id="curator-password-status" class="status-msg" aria-live="polite"></p>
        </section>
      </div>

      <section class="panel-box" style="margin-top:1.5rem;">
        <p class="eyebrow">Banco Privado de Fontes e Diretrizes Internas</p>
        <h2 style="font-family:var(--font-display);margin:0 0 1rem;">Adicionar Fonte Pessoal / Diretriz (Apenas Servidor)</h2>
        <form id="curator-source-form" class="generator-grid-3" style="margin-bottom:1.25rem;">
          <div class="form-field"><label for="cs-title">Título *</label><input id="cs-title" required placeholder="Ex.: Pasta Drive Estudos"></div>
          <div class="form-field"><label for="cs-url">URL Privada</label><input id="cs-url" placeholder="https://..."></div>
          <div class="form-field"><label for="cs-dir">Diretriz Metodológica</label><input id="cs-dir" placeholder="Ex.: Priorizar exegese histórico-gramatical"></div>
          <button type="submit" class="btn-primary-sm" style="align-self:end;">+ Salvar no Banco Privado</button>
        </form>
        <div>
          ${
            data.sources.length
              ? data.sources
                  .map(
                    (s) => `
                  <div class="verse-result-card">
                    <div class="verse-result-head">
                      <strong>${escapeHtml(s.title)}</strong>
                      <button type="button" class="btn-logout-mini" data-del-source="${s.id}">Remover</button>
                    </div>
                    <p class="panel-hint" style="margin:0;">${escapeHtml(s.directive || s.url || '')}</p>
                  </div>`
                  )
                  .join('')
              : '<p class="empty-state">Nenhuma fonte privada cadastrada ainda. Cadastre aqui suas referências pessoais com sigilo total.</p>'
          }
        </div>
      </section>
    `;
  } catch (err) {
    box.innerHTML = `<p class="form-error">${escapeHtml(err.message)}</p>`;
  }
}

function initCuratorEvents() {
  const box = $('#curator-dashboard-content');
  if (!box) return;

  box.addEventListener('change', async (e) => {
    if (e.target.id === 'curator-module-input') {
      const file = e.target.files?.[0];
      if (!file) return;
      const st = $('#curator-upload-status');
      if (st) st.textContent = `Importando "${file.name}"…`;
      try {
        const res = await api('/api/curator/modules/upload', {
          method: 'POST',
          headers: { 'X-Filename': encodeURIComponent(file.name) },
          body: await file.arrayBuffer(),
        });
        if (st) st.textContent = `Importado com sucesso: ${res.imported.title || res.imported.code}`;
        showToast('Módulo importado para o banco!');
        await loadMeta();
        loadCuratorDashboard();
      } catch (err) {
        if (st) st.textContent = `Erro: ${err.message}`;
        handleApiError(err);
      } finally {
        e.target.value = '';
      }
      return;
    }

    if (e.target.id === 'curator-rag-input') {
      const file = e.target.files?.[0];
      if (!file) return;
      const st = $('#curator-rag-status');
      if (st) st.textContent = `Extraindo e indexando "${file.name}" no RAG privado…`;
      try {
        const res = await api('/api/curator/documents/upload', {
          method: 'POST',
          headers: { 'X-Filename': encodeURIComponent(file.name) },
          body: await file.arrayBuffer(),
        });
        if (st) st.textContent = `Indexado com sucesso: ${res.document.title} (${res.document.chunk_count} trechos)`;
        showToast(`Documento "${res.document.title}" indexado no RAG privado!`);
        loadCuratorDashboard();
      } catch (err) {
        if (st) st.textContent = `Erro: ${err.message}`;
        handleApiError(err);
      } finally {
        e.target.value = '';
      }
    }
  });

  box.addEventListener('submit', async (e) => {
    if (e.target.id === 'curator-source-form') {
      e.preventDefault();
      try {
        await api('/api/curator/sources', {
          method: 'POST',
          body: JSON.stringify({
            title: $('#cs-title').value.trim(),
            url: $('#cs-url').value.trim(),
            directive: $('#cs-dir').value.trim(),
          }),
        });
        showToast('Fonte privada arquivada no servidor!');
        loadCuratorDashboard();
      } catch (err) {
        handleApiError(err);
      }
      return;
    }

    if (e.target.id === 'curator-password-form') {
      e.preventDefault();
      const st = $('#curator-password-status');
      try {
        await api('/api/curator/password', {
          method: 'POST',
          body: JSON.stringify({
            current_password: $('#cp-current').value,
            new_password: $('#cp-new').value,
          }),
        });
        e.target.reset();
        if (st) st.textContent = 'Senha do Curador atualizada com sucesso!';
        showToast('Senha do Curador atualizada!');
      } catch (err) {
        if (st) st.textContent = `Erro: ${err.message}`;
        handleApiError(err);
      }
    }
  });

  box.addEventListener('click', async (e) => {
    const del = e.target.closest('[data-del-source]');
    if (del) {
      try {
        await api(`/api/curator/sources/${del.dataset.delSource}`, { method: 'DELETE' });
        showToast('Fonte privada removida.');
        loadCuratorDashboard();
      } catch (err) {
        handleApiError(err);
      }
      return;
    }
    const delDoc = e.target.closest('[data-del-rag-doc]');
    if (delDoc) {
      try {
        await api(`/api/curator/documents/${delDoc.dataset.delRagDoc}`, { method: 'DELETE' });
        showToast('Documento RAG removido.');
        loadCuratorDashboard();
      } catch (err) {
        handleApiError(err);
      }
    }
  });
}

// ============================================================================
// 11. Sistema Universal de Impressão / PDF Editorial A4
// ============================================================================

function openPdfDialog(docType) {
  state.pdfDocType = docType;
  const opts = $('#pdf-options-list');
  opts.innerHTML = `
    ${
      docType === 'sermon'
        ? `<label class="pdf-option-row"><input type="checkbox" id="pdf-inc-exegesis" checked> Incluir Base Exegética (Histórico-Gramatical)</label>`
        : ''
    }
    ${
      docType !== 'citations'
        ? `<label class="pdf-option-row"><input type="checkbox" id="pdf-inc-refs" checked> Incluir Bibliografia (${escapeHtml(state.citations.format)})</label>`
        : ''
    }
    <label class="pdf-option-row"><input type="checkbox" id="pdf-large-font" ${docType === 'sermon' ? 'checked' : ''}> Tipografia ampliada para púlpito / aula</label>
  `;
  const dlg = $('#pdf-dialog');
  if (!dlg.open) dlg.showModal();
}

function buildPrintableHtml(docType) {
  const today = new Date().toLocaleDateString('pt-BR', { day: '2-digit', month: 'long', year: 'numeric' });
  const large = $('#pdf-large-font')?.checked;
  const incExeg = $('#pdf-inc-exegesis')?.checked ?? true;
  const incRefs = $('#pdf-inc-refs')?.checked ?? true;
  const fontSize = large ? '14pt' : '11.5pt';
  const fmt = state.citations.format;

  const refsHtml =
    incRefs && docType !== 'citations' && state.citations.items.length
      ? `<section class="print-avoid-break" style="margin-top:24px;padding-top:12px;border-top:1px solid #d4ccc0;">
          <h3 style="font-size:10.5pt;text-transform:uppercase;color:#855228;margin:0 0 8px;">Referências (${escapeHtml(fmt)})</h3>
          <ul style="margin:0;padding-left:18px;font-size:10pt;">${state.citations.items.map((c) => `<li>${escapeHtml(formatCitation(c, fmt))}</li>`).join('')}</ul>
        </section>`
      : '';

  let body = '';
  if (docType === 'sermon') {
    const sm = getActiveSermon();
    if (sm) {
      collectSermonFromDom(sm);
      body = `
        <header style="border-bottom:2px solid #1e3a5f;padding-bottom:12px;margin-bottom:18px;">
          <div style="font-family:Inter,sans-serif;font-size:9pt;font-weight:700;color:#855228;">SOLA SCRIPTURA · SERMÃO ${escapeHtml(sm.style.toUpperCase())} · ${today}</div>
          <h1 style="font-size:22pt;margin:6px 0;">${escapeHtml(sm.title)}</h1>
          <div style="font-size:10pt;color:#4b5563;"><strong>Passagem:</strong> ${escapeHtml(sm.passage)} · <strong>Público:</strong> ${escapeHtml(sm.audience)}</div>
        </header>
        ${sm.proposition ? `<p style="background:#fef9ec;border-left:4px solid #b45309;padding:10px 14px;font-style:italic;">"${escapeHtml(sm.proposition)}"</p>` : ''}
        ${incExeg && sm.exegetical_basis ? `<section style="background:#f8fafc;border:1px solid #cbd5e1;padding:10px 14px;margin:14px 0;"><strong style="font-size:9pt;color:#1e3a5f;">BASE EXEGÉTICA</strong><div style="white-space:pre-line;margin-top:4px;">${escapeHtml(sm.exegetical_basis)}</div></section>` : ''}
        ${sm.sections.map((s, i) => `<section class="print-avoid-break" style="margin-bottom:16px;"><h2 style="font-size:14pt;color:#1e3a5f;margin:0 0 4px;">${i + 1}. ${escapeHtml(s.heading)}</h2><div style="white-space:pre-line;">${escapeHtml(s.content)}</div></section>`).join('')}
      `;
    }
  } else if (docType === 'manual') {
    const m = EXPOSITORY_MANUAL;
    body = `
      <header style="border-bottom:2px solid #1e3a5f;padding-bottom:12px;margin-bottom:18px;">
        <div style="font-family:Inter,sans-serif;font-size:9pt;font-weight:700;color:#855228;">SOLA SCRIPTURA · GUIA HOMILÉTICO COMPLETO · ${today}</div>
        <h1 style="font-size:22pt;margin:6px 0;">${escapeHtml(m.title)}</h1>
        <div style="font-size:10pt;color:#4b5563;">${escapeHtml(m.subtitle)}</div>
      </header>
      <p>${escapeHtml(m.intro)}</p>
      <h2 style="font-size:15pt;color:#1e3a5f;margin:18px 0 8px;">Os 7 Passos da Preparação Expositiva</h2>
      ${m.steps
        .map(
          (st) => `
        <section class="print-avoid-break" style="margin-bottom:14px;">
          <h3 style="font-size:12.5pt;color:#1e3a5f;margin:0 0 4px;">${escapeHtml(st.num)}. ${escapeHtml(st.title)}</h3>
          <p style="margin:0 0 6px;">${escapeHtml(st.summary)}</p>
          <ul style="margin:0 0 6px;padding-left:18px;">${st.checklist.map((item) => `<li>${escapeHtml(item)}</li>`).join('')}</ul>
          <p style="margin:0;font-size:9.5pt;color:#555;"><em>Dica: ${escapeHtml(st.tip)}</em></p>
        </section>`
        )
        .join('')}
      <h2 style="font-size:15pt;color:#1e3a5f;margin:18px 0 8px;">Os 11 Elementos Essenciais</h2>
      <ol style="padding-left:20px;">
        ${m.elevenElements.map((el) => `<li style="margin-bottom:4px;"><strong>${escapeHtml(el.title)}:</strong> ${escapeHtml(el.desc)}</li>`).join('')}
      </ol>
      <h2 style="font-size:15pt;color:#1e3a5f;margin:18px 0 8px;">Modelos Expositivos Comentados</h2>
      ${m.sampleSermons
        .map(
          (sm) => `
        <section class="print-avoid-break" style="margin-bottom:16px;padding-top:10px;border-top:1px solid #d4ccc0;">
          <h3 style="font-size:13pt;margin:0 0 4px;">${escapeHtml(sm.title)} (${escapeHtml(sm.passage)})</h3>
          <p style="font-style:italic;margin:0 0 8px;">"${escapeHtml(sm.proposition)}"</p>
          ${sm.sections.map((sec) => `<p style="margin:0 0 6px;"><strong>${escapeHtml(sec.heading)}:</strong> ${escapeHtml(sec.content)}</p>`).join('')}
        </section>`
        )
        .join('')}
    `;
  } else if (docType === 'study') {
    const st = getActiveStudy();
    if (st) {
      collectStudyFromDom(st);
      body = `
        <header style="border-bottom:2px solid #1e3a5f;padding-bottom:12px;margin-bottom:18px;">
          <div style="font-family:Inter,sans-serif;font-size:9pt;font-weight:700;color:#855228;">SOLA SCRIPTURA · ESTUDO BÍBLICO · ${today}</div>
          <h1 style="font-size:22pt;margin:6px 0;">${escapeHtml(st.title)}</h1>
          <div style="font-size:10pt;color:#4b5563;"><strong>Passagem:</strong> ${escapeHtml(st.passage)} · <strong>Tema:</strong> ${escapeHtml(st.theme)}</div>
        </header>
        ${st.blocks.map((b, i) => `<section class="print-avoid-break" style="margin-bottom:16px;"><h2 style="font-size:13.5pt;color:#1e3a5f;margin:0 0 4px;">0${i + 1}. ${escapeHtml(b.type)}</h2><div style="white-space:pre-line;">${escapeHtml(b.content)}</div></section>`).join('')}
      `;
    }
  } else if (docType === 'atlas') {
    const loc = getActiveAtlasLocation();
    body = `
      <header style="border-bottom:2px solid #1e3a5f;padding-bottom:12px;margin-bottom:18px;">
        <div style="font-family:Inter,sans-serif;font-size:9pt;font-weight:700;color:#855228;">SOLA SCRIPTURA · ATLAS BÍBLICO · ${today}</div>
        <h1 style="font-size:22pt;margin:6px 0;">${escapeHtml(loc.name)}</h1>
        <div style="font-size:10pt;color:#4b5563;">${escapeHtml(loc.region)} · ${escapeHtml(loc.refs)}</div>
      </header>
      <p><strong>Localização atual:</strong> ${escapeHtml(loc.modernLocation)}</p>
      <p><strong>Relevo:</strong> ${escapeHtml(loc.relief)}</p>
      <p>${escapeHtml(loc.summary)}</p>
    `;
  } else if (docType === 'topics') {
    const detail = state.topics.activeDetail;
    const search = state.topics.lastSearch;
    body = detail
      ? `<header style="border-bottom:2px solid #1e3a5f;padding-bottom:12px;margin-bottom:18px;"><h1>${escapeHtml(detail.topic.title)}</h1></header><p>${escapeHtml(detail.topic.summary)}</p>${detail.key_verses.map((v) => `<p><strong>${escapeHtml(v.reference)}:</strong> ${escapeHtml(v.text_plain)}</p>`).join('')}`
      : `<header style="border-bottom:2px solid #1e3a5f;padding-bottom:12px;margin-bottom:18px;"><h1>Pesquisa Temática${search ? `: ${escapeHtml(search.query)}` : ''}</h1></header>${(search?.verses || []).map((v) => `<p><strong>${escapeHtml(v.reference)}:</strong> ${escapeHtml(v.text_plain)}</p>`).join('')}`;
  } else {
    body = `
      <header style="border-bottom:2px solid #1e3a5f;padding-bottom:12px;margin-bottom:18px;">
        <div style="font-family:Inter,sans-serif;font-size:9pt;font-weight:700;color:#855228;">SOLA SCRIPTURA · BIBLIOGRAFIA (${fmt}) · ${today}</div>
        <h1 style="font-size:20pt;margin:6px 0;">Referências Bibliográficas</h1>
      </header>
      <ul>${state.citations.items.map((c) => `<li style="margin-bottom:10px;">${escapeHtml(formatCitation(c, fmt))}</li>`).join('')}</ul>
    `;
  }

  return `<div style="font-size:${fontSize};line-height:1.65;color:#111827;">${body}${refsHtml}<footer style="margin-top:24px;padding-top:8px;border-top:1px solid #e5e7eb;font-size:8.5pt;color:#6b7280;display:flex;justify-content:space-between;"><span>Sola Scriptura — Estudos Bíblicos, Exegese &amp; Homilética</span><span>Soli Deo Gloria</span></footer></div>`;
}

function initPdfEvents() {
  const dlg = $('#pdf-dialog');
  $('#close-pdf-dialog').addEventListener('click', () => dlg.close());
  dlg.addEventListener('click', (e) => {
    if (e.target === dlg) dlg.close();
  });
  $('#btn-execute-print').addEventListener('click', () => {
    $('#print-document').innerHTML = buildPrintableHtml(state.pdfDocType);
    dlg.close();
    setTimeout(() => window.print(), 120);
  });
  $('#btn-download-printable').addEventListener('click', () => {
    const inner = buildPrintableHtml(state.pdfDocType);
    const full = `<!DOCTYPE html><html lang="pt-BR"><head><meta charset="UTF-8"><title>Sola Scriptura — Documento</title><style>body{font-family:Georgia,serif;max-width:780px;margin:28px auto;padding:0 24px;color:#111827;}@media print{.no-p{display:none;}}</style></head><body><div class="no-p" style="text-align:right;margin-bottom:16px;"><button onclick="window.print()">Imprimir / Salvar PDF</button></div>${inner}</body></html>`;
    const blob = new Blob([full], { type: 'text/html;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `sola-scriptura-${state.pdfDocType}.html`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    dlg.close();
    showToast('Documento imprimível baixado!');
  });
}

// ============================================================================
// 12. Eventos Globais e Inicialização
// ============================================================================

function initGlobalEvents() {
  document.addEventListener('click', (e) => {
    const moreBtn = e.target.closest('#nav-more-btn');
    if (moreBtn) {
      const menu = $('#nav-more-menu');
      const isHidden = menu.hidden;
      menu.hidden = !isHidden;
      moreBtn.setAttribute('aria-expanded', String(isHidden));
      return;
    }
    if (!e.target.closest('.nav-dropdown-wrap') && $('#nav-more-menu')) {
      $('#nav-more-menu').hidden = true;
    }

    const navLink = e.target.closest('[data-nav]');
    if (navLink) {
      e.preventDefault();
      navigateTo(navLink.dataset.nav);
      return;
    }

    const jumpBtn = e.target.closest('[data-jump-book]');
    if (jumpBtn) {
      jumpToVerse(jumpBtn.dataset.jumpBook, jumpBtn.dataset.jumpChapter, jumpBtn.dataset.jumpVerse);
      return;
    }

    const authTrigger = e.target.closest('[data-open-auth]');
    if (authTrigger) {
      openAuthDialog(authTrigger.dataset.openAuth || 'login');
      return;
    }

    const delBm = e.target.closest('[data-del-bm]');
    if (delBm) {
      api(`/api/bookmarks/${delBm.dataset.delBm}`, { method: 'DELETE' })
        .then(() => {
          showToast('Favorito removido.');
          loadAccountData();
        })
        .catch((err) => handleApiError(err));
    }
  });

  $('#hero-read-btn').addEventListener('click', () => jumpToVerse(43, 1));
  $('#hero-topics-btn').addEventListener('click', () => navigateTo('temas'));

  $$('[data-hero-verse]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const item = HERO_VERSES[btn.dataset.heroVerse];
      if (!item) return;
      $$('[data-hero-verse]').forEach((b) => b.classList.toggle('active', b === btn));
      $('#hero-pt-text').textContent = item.pt;
      const origEl = $('#hero-orig-text');
      origEl.innerHTML = item.orig;
      origEl.setAttribute('lang', item.lang);
      origEl.setAttribute('dir', item.dir);
      $('#hero-orig-caption').textContent = item.caption;
    });
  });

  $('#mobile-menu-toggle').addEventListener('click', (e) => {
    const drawer = $('#mobile-drawer');
    const isHidden = drawer.hidden;
    drawer.hidden = !isHidden;
    e.currentTarget.setAttribute('aria-expanded', String(isHidden));
  });

  $('#btn-curator-logout').addEventListener('click', handleLogout);
  $('#btn-curator-export').addEventListener('click', async () => {
    try {
      const data = await api('/api/curator/export');
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'sola-scriptura-curadoria.json';
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      handleApiError(err);
    }
  });

  window.addEventListener('hashchange', () => {
    navigateTo(location.hash.replace('#', '') || 'inicio', { pushHash: false });
  });
}

async function bootstrap() {
  initTheme();
  initGlobalEvents();
  initAuthForms();
  initReaderEvents();
  initTopicsEvents();
  initStudiesEvents();
  initSermonsEvents();
  initManualEvents();
  initConnectionsEvents({ api, readerState: state.reader });
  initRagResearchEvents({ api, readerState: state.reader, handleApiError });
  initSeriesEvents({
    api,
    getUser: () => state.user,
    handleApiError,
    showToast,
    onOpenSermon: (id) => {
      state.sermons.activeId = id;
      navigateTo('sermoes');
    },
    onOpenStudy: (id) => {
      state.studies.activeId = id;
      navigateTo('estudos');
    },
  });
  initAtlasEvents();
  initLexiconEvents();
  initLibraryEvents();
  initCitationsEvents();
  initCuratorEvents();
  initPdfEvents();
  registerPwa(showToast);

  await loadMeta();
  navigateTo(location.hash.replace('#', '') || 'inicio', { pushHash: false });
}

bootstrap();
