"""Suíte de testes automatizados para o Sola Scriptura (privacidade, segurança, CRUD, FTS5 e importador)."""

from __future__ import annotations

import http.cookiejar
import json
import shutil
import socket
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import uvicorn

from app.auth import DEFAULT_CURATOR_EMAIL, DEFAULT_CURATOR_PASSWORD, ensure_curator_account
from app.database import BASE_DIR, DEFAULT_DB_PATH, db_session, init_db
from app.importer import import_twm_file, parse_ont_verse, rtf_to_plain_and_html
from app.main import app


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _make_sample_twm(target: Path) -> Path:
    conn = sqlite3.connect(str(target))
    conn.executescript(
        """
        CREATE TABLE config (name TEXT, value TEXT);
        CREATE TABLE topics (id INTEGER PRIMARY KEY, subject TEXT);
        CREATE TABLE content (topic_id INTEGER, data TEXT);
        CREATE TABLE bible_refs (topic_id INTEGER, bi INTEGER, ci INTEGER, fvi INTEGER, tvi INTEGER);

        INSERT INTO config VALUES ('abbrev', 'TESTCMT');
        INSERT INTO config VALUES ('title', 'Comentário de Teste Livre');
        INSERT INTO config VALUES ('author', 'Autor Clássico');
        INSERT INTO config VALUES ('type', '2');

        INSERT INTO topics VALUES (1, 'João 1:1 — Estudo do Verbo');
        INSERT INTO bible_refs VALUES (1, 43, 1, 1, 1);

        INSERT INTO topics VALUES (2, 'Nota com HTML Seguro');
        INSERT INTO bible_refs VALUES (2, 43, 1, 2, 2);
        """
    )
    conn.execute(
        "INSERT INTO content VALUES (?, ?)",
        (1, r"{\rtf1\ansi{\fonttbl{\f0 Times;}}No princ\'edpio era o Verbo (Logos).\par Gra\'e7a e verdade.}"),
    )
    conn.execute(
        "INSERT INTO content VALUES (?, ?)",
        (2, '<p onclick="alert(1)">Texto <b>seguro</b><script>evil()</script> sobre esperança.</p>'),
    )
    conn.commit()
    conn.close()
    return target


# ============================================================================
# 1. Testes Unitários do Parser, Sanitização e Integridade do Banco
# ============================================================================


def test_parse_ont_verse_extracts_all_tags_cleanly():
    raw = (
        '<TS>A creação.<Ts><TS2>Jo 1.1<Ts>'
        'No princípio <RX 43.1.1 q=1><RX 19.33.6-9>creou Deus '
        'J<font size=-1>EHOVAH</font> <RF q=a>ou, os céus.<Rf>'
        'os <FI>céus<Fi> e a terra.'
    )
    parsed = parse_ont_verse(raw)
    assert parsed["heading"] == "A creação."
    assert parsed["subheading"] == "Jo 1.1"
    assert len(parsed["footnotes"]) == 1
    assert len(parsed["crossrefs"]) == 2
    assert '<span class="small-caps">EHOVAH</span>' in parsed["text_html"]
    assert "<em>céus</em>" in parsed["text_html"]
    assert "<RX" not in parsed["text_plain"]


def test_rtf_and_html_sanitization():
    plain, safe_html = rtf_to_plain_and_html(
        r"{\rtf1\ansi{\fonttbl{\f0 Georgia;}}Gra\'e7a e paz.\par Am\'e9m.}"
    )
    assert "Graça e paz." in plain
    assert "<p>Graça e paz.</p>" in safe_html

    plain2, safe_html2 = rtf_to_plain_and_html('<p onclick="evil()">Fé viva<script>alert(1)</script></p>')
    assert "Fé viva" in plain2
    assert "<script" not in safe_html2.lower()
    assert "onclick" not in safe_html2.lower()


def test_imported_database_integrity():
    assert DEFAULT_DB_PATH.exists()
    with db_session(DEFAULT_DB_PATH) as conn:
        arc_count = conn.execute("SELECT COUNT(*) FROM verses WHERE version_code = 'ARC1911'").fetchone()[0]
        gen_count = conn.execute("SELECT COUNT(*) FROM verses WHERE version_code = 'Geneva'").fetchone()[0]
        xref_count = conn.execute("SELECT COUNT(*) FROM cross_references").fetchone()[0]
        topic_count = conn.execute("SELECT COUNT(*) FROM topics").fetchone()[0]
    assert arc_count == 31102
    assert gen_count == 31102
    assert xref_count > 50000
    assert topic_count >= 16


def test_import_twm_sqlite_module(tmp_path: Path):
    test_db = tmp_path / "twm_test.db"
    init_db(test_db)
    twm_file = _make_sample_twm(tmp_path / "sample.cmt.twm")
    res = import_twm_file(twm_file, db_path=test_db)
    assert res["code"] == "TESTCMT"
    assert res["module_type"] == "commentary"
    assert res["entries"] == 2


def test_safe_snippet_escapes_html_and_preserves_mark():
    from app.main import MARK_END_TOKEN, MARK_START_TOKEN, _safe_snippet

    raw = f'<img src=x onerror=alert(1)> Texto com {MARK_START_TOKEN}graça{MARK_END_TOKEN} & <script>x</script>'
    cleaned = _safe_snippet(raw)
    assert "<script>" not in cleaned
    assert "<img" not in cleaned
    assert "<mark>graça</mark>" in cleaned
    assert "&lt;script&gt;" in cleaned


def test_no_private_sources_or_theword_leaked_in_public_assets():
    """Garante que nenhum link do Drive, PIN ou menção ao theword.net vaza nos arquivos públicos."""
    assets = [
        "static/index.html",
        "static/js/app.js",
        "static/js/atlas_data.js",
        "static/js/manual_data.js",
        "static/js/studio_features.js",
        "dist/google-sites/sola-scriptura-standalone-embed.html",
    ]
    for rel in assets:
        content = (BASE_DIR / rel).read_text(encoding="utf-8").lower()
        assert "theword.net" not in content, f"Menção a theword.net encontrada em {rel}"
        assert "drive.google.com" not in content, f"Link do Drive encontrado em {rel}"
        assert "sola1517" not in content, f"Senha padrão encontrada em {rel}"
        assert "1517" not in content, f"PIN legado encontrado em {rel}"


# ============================================================================
# 2. Testes End-to-End da API (Público, Estudante, Estudos/Sermões, IA, Curador)
# ============================================================================


@pytest.fixture(scope="module")
def live_server(tmp_path_factory: pytest.TempPathFactory):
    tmp_dir = tmp_path_factory.mktemp("api_test")
    db_copy = tmp_dir / "test_escrituras.db"
    shutil.copy2(DEFAULT_DB_PATH, db_copy)
    init_db(db_copy)
    ensure_curator_account(db_copy)

    prev_db = getattr(app.state, "db_path", None)
    app.state.db_path = db_copy

    port = _free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    base_url = f"http://127.0.0.1:{port}"
    for _ in range(50):
        try:
            with urllib.request.urlopen(f"{base_url}/api/meta", timeout=1) as resp:
                if resp.status == 200:
                    break
        except Exception:
            time.sleep(0.1)

    yield base_url, tmp_dir

    server.should_exit = True
    thread.join(timeout=5)
    if prev_db is None:
        delattr(app.state, "db_path")
    else:
        app.state.db_path = prev_db


def _req(opener: urllib.request.OpenerDirector, url: str, method: str = "GET", payload=None, headers=None):
    hdrs = dict(headers or {})
    data = None
    if payload is not None:
        if isinstance(payload, (bytes, bytearray)):
            data = payload
        else:
            data = json.dumps(payload).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
    request = urllib.request.Request(url, data=data, method=method, headers=hdrs)
    try:
        with opener.open(request, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body)
        except Exception:
            parsed = {"raw": body}
        return err.code, parsed


def test_full_student_and_curator_flows(live_server):
    base_url, tmp_dir = live_server

    # Sessão A: Visitante -> Estudante (role='user')
    user_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    # 1. Biblioteca pública NÃO expõe source_file nem dados privados e inclui o Manual Expositivo
    with urllib.request.urlopen(f"{base_url}/api/meta", timeout=5) as resp:
        assert resp.headers.get("X-Content-Type-Options") == "nosniff"
        assert resp.headers.get("X-Frame-Options") == "SAMEORIGIN"
        assert resp.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

    status, lib = _req(user_opener, f"{base_url}/api/library")
    assert status == 200
    assert all("source_file" not in m for m in lib["modules"])
    assert any(m["code"] == "MANUAL_PREGACAO_EXPOSITIVA" for m in lib["modules"])

    # 2. Leitura bíblica pública paralela (ARC1911 + Geneva)
    status, chapter = _req(user_opener, f"{base_url}/api/bible/ARC1911/43/1?compare=Geneva")
    assert status == 200
    assert "Verbo" in chapter["verses"][0]["text_plain"]
    assert "Word" in chapter["verses"][0]["compare"]["text_plain"]

    # 3. Temas e Curador bloqueados para visitante anônimo
    assert _req(user_opener, f"{base_url}/api/topics/search?q=graca")[0] == 401
    assert _req(user_opener, f"{base_url}/api/curator/overview")[0] == 403

    # 4. Cadastro gratuito de estudante por e-mail
    status, reg = _req(
        user_opener,
        f"{base_url}/api/auth/register",
        method="POST",
        payload={"email": "aluno@exemplo.com", "password": "senha123", "name": "Lucas Aluno"},
    )
    assert status == 200
    assert reg["user"]["role"] == "user"

    # 5. Estudante comum NÃO pode acessar a Área Privada do Curador (403)
    assert _req(user_opener, f"{base_url}/api/curator/overview")[0] == 403
    assert _req(
        user_opener,
        f"{base_url}/api/curator/modules/upload",
        method="POST",
        payload=b"x",
        headers={"X-Filename": "teste.twm"},
    )[0] == 403

    # 6. Pesquisa temática liberada (insensível a acentos: "graca" -> "graça") + Manual indexado no FTS5
    status, search = _req(user_opener, f"{base_url}/api/topics/search?q=graca&version=ARC1911")
    assert status == 200
    assert search["totals"]["topics"] >= 1
    assert search["totals"]["verses"] >= 5

    status, manual_search = _req(user_opener, f"{base_url}/api/topics/search?q=expositiva&source=modules")
    assert status == 200
    assert manual_search["totals"]["modules"] >= 1
    assert any("Manual de Pregação Expositiva" in m["module_title"] for m in manual_search["modules"])

    # 7. Estudos, Sermões e Citações persistidos + Geradores server-side (local FTS5)
    status, studies = _req(user_opener, f"{base_url}/api/studies")
    assert status == 200 and len(studies["studies"]) >= 1

    status, gen_study = _req(
        user_opener,
        f"{base_url}/api/ai/study",
        method="POST",
        payload={"passage": "João 1:1-5", "theme": "O Verbo Eterno"},
    )
    assert status == 200 and len(gen_study["blocks"]) == 4
    assert "Verbo" in gen_study["blocks"][0]["content"]

    status, created_st = _req(
        user_opener,
        f"{base_url}/api/studies",
        method="POST",
        payload={
            "title": gen_study["title"],
            "passage": gen_study["passage"],
            "theme": gen_study["theme"],
            "blocks": gen_study["blocks"],
        },
    )
    assert status == 200 and created_st["study"]["id"] > 0

    status, gen_sermon = _req(
        user_opener,
        f"{base_url}/api/ai/sermon",
        method="POST",
        payload={"passage": "Efésios 2:1-10", "theme": "Graça Soberana", "style": "Expositivo"},
    )
    assert status == 200 and len(gen_sermon["sections"]) >= 5

    status, cit = _req(
        user_opener,
        f"{base_url}/api/citations",
        method="POST",
        payload={"author": "CALVINO, João", "title": "As Institutas", "publisher": "Cultura Cristã", "city": "São Paulo", "year": "2006"},
    )
    assert status == 200 and cit["citation"]["author"] == "CALVINO, João"

    # Sessão B: Curador (role='admin')
    admin_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    status, adm = _req(
        admin_opener,
        f"{base_url}/api/auth/login",
        method="POST",
        payload={"email": DEFAULT_CURATOR_EMAIL, "password": DEFAULT_CURATOR_PASSWORD},
    )
    assert status == 200 and adm["user"]["role"] == "admin"

    # 8. Curador acessa overview, cadastra fonte privada e importa módulo .twm (rejeitando .twmx)
    status, ov = _req(admin_opener, f"{base_url}/api/curator/overview")
    assert status == 200 and ov["users_count"] >= 1

    status, src = _req(
        admin_opener,
        f"{base_url}/api/curator/sources",
        method="POST",
        payload={"title": "Pasta Pessoal Drive", "url": "https://drive.google.com/privado", "directive": "Rigor exegético"},
    )
    assert status == 200 and src["source"]["id"] > 0

    assert _req(
        admin_opener,
        f"{base_url}/api/curator/modules/upload",
        method="POST",
        payload=b"dummy",
        headers={"X-Filename": "protegido.twmx"},
    )[0] == 400

    twm_path = _make_sample_twm(tmp_dir / "curator_upload.cmt.twm")
    status, up = _req(
        admin_opener,
        f"{base_url}/api/curator/modules/upload",
        method="POST",
        payload=twm_path.read_bytes(),
        headers={"X-Filename": "curator_upload.cmt.twm"},
    )
    assert status == 200 and up["imported"]["code"] == "TESTCMT"

    # 9. Ideia 1: Mapa Visual de Conexões (50.905+ refs) + Teia do Capítulo + Estúdio Interlinear
    anon_opener = urllib.request.build_opener()
    status, arc = _req(anon_opener, f"{base_url}/api/graph/arc?scope=OT_NT&min_links=10")
    assert status == 200
    assert arc["total_cross_references"] > 50000
    assert len(arc["books"]) == 66
    assert len(arc["edges"]) >= 10

    status, web = _req(anon_opener, f"{base_url}/api/graph/chapter/43/1?version=ARC1911")
    assert status == 200 and web["total_links"] >= 1

    status, il = _req(anon_opener, f"{base_url}/api/interlinear/ARC1911/43/1/1")
    assert status == 200
    strong_codes = {r["strong_code"] for r in il["matched_roots"]}
    assert "G3056" in strong_codes  # Logos (Verbo)
    assert "G2316" in strong_codes  # Theos (Deus)

    # 10. Ideia 2: RAG Privado (Curador envia documento privado; aluno recebe síntese SEM vazamento do nome do arquivo)
    assert _req(
        user_opener,
        f"{base_url}/api/curator/documents/upload",
        method="POST",
        payload=b"Conteudo teologico secreto suficiente para chunking.",
        headers={"X-Filename": "bloqueado.txt"},
    )[0] == 403

    secret_doc = (
        "Soberania divina e responsabilidade humana em Romanos 9: "
        "O apóstolo Paulo ensina que a misericórdia de Deus é livre e soberana, "
        "enquanto a proclamação do Evangelho chama todos os homens à fé e ao arrependimento genuíno."
    ).encode("utf-8")
    status, rag_up = _req(
        admin_opener,
        f"{base_url}/api/curator/documents/upload",
        method="POST",
        payload=secret_doc,
        headers={"X-Filename": "PASTA_SECRETA_DRIVE_ROMANOS9.md"},
    )
    assert status == 200 and rag_up["document"]["chunk_count"] >= 1

    status, research = _req(
        user_opener,
        f"{base_url}/api/ai/research",
        method="POST",
        payload={"question": "Como entender soberania divina e responsabilidade humana em Romanos 9?"},
    )
    assert status == 200
    assert research["rag_enriched"] is True
    serialized = json.dumps(research, ensure_ascii=False).lower()
    assert "pasta_secreta_drive" not in serialized
    assert "soberania" in serialized

    # 11. Ideia 3: Séries Expositivas + Trio Semanal + Links Compartilháveis Públicos + PWA
    status, created_series = _req(
        user_opener,
        f"{base_url}/api/series",
        method="POST",
        payload={"book_id": 49, "weeks_count": 6, "start_date": "2026-12-27", "title": "Graça em Efésios"},
    )
    assert status == 200
    series_obj = created_series["series"]
    assert len(series_obj["weeks"]) == 6

    wk1_id = series_obj["weeks"][0]["id"]
    status, pack = _req(
        user_opener,
        f"{base_url}/api/series/{series_obj['id']}/weeks/{wk1_id}/generate",
        method="POST",
    )
    assert status == 200
    assert pack["sermon_id"] > 0 and pack["study_id"] > 0
    assert "Devocional" in pack["week"]["devotional_text"]

    status, shared = _req(
        user_opener,
        f"{base_url}/api/share",
        method="POST",
        payload={"resource_type": "series", "resource_id": series_obj["id"]},
    )
    assert status == 200 and shared["token"]

    # Visitante anônimo lê o link compartilhado sem precisar de login
    status, pub_share = _req(anon_opener, f"{base_url}/api/share/{shared['token']}")
    assert status == 200
    assert pub_share["content"]["title"] == "Graça em Efésios"
    assert len(pub_share["content"]["weeks"]) == 6

    # PWA Manifest e Service Worker servidos na raiz
    with urllib.request.urlopen(f"{base_url}/manifest.webmanifest", timeout=5) as resp:
        assert resp.status == 200
        assert "Sola Scriptura" in resp.read().decode("utf-8")
    with urllib.request.urlopen(f"{base_url}/sw.js", timeout=5) as resp:
        assert resp.status == 200
        assert "CACHE_NAME" in resp.read().decode("utf-8")


def test_rag_extractors_for_pdf_docx_epub_and_md():
    """Valida extratores pure-Python de PDF (FlateDecode), DOCX, EPUB e Markdown."""
    import io
    import zipfile
    import zlib
    from app.rag_service import extract_document_text

    # 1. DOCX sintético
    docx_buf = io.BytesIO()
    with zipfile.ZipFile(docx_buf, "w") as zf:
        zf.writestr(
            "word/document.xml",
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>Hermenêutica histórico-gramatical e pregação expositiva fiel.</w:t></w:r></w:p></w:body></w:document>",
        )
    dtype, dtext = extract_document_text("estudo.docx", docx_buf.getvalue())
    assert dtype == "docx" and "pregação expositiva" in dtext

    # 2. EPUB sintético
    epub_buf = io.BytesIO()
    with zipfile.ZipFile(epub_buf, "w") as zf:
        zf.writestr("OEBPS/cap1.xhtml", "<html><body><h1>Aliança</h1><p>A graça de Deus em Cristo Jesus.</p></body></html>")
    etype, etext = extract_document_text("livro.epub", epub_buf.getvalue())
    assert etype == "epub" and "graça de Deus" in etext

    # 3. PDF sintético com stream FlateDecode + operador Tj
    pdf_stream = zlib.compress(b"BT /F1 12 Tf (Exegese fiel das Escrituras Sagradas) Tj ET")
    fake_pdf = b"%PDF-1.4\n1 0 obj\n<< /Length " + str(len(pdf_stream)).encode() + b" /Filter /FlateDecode >>\nstream\n" + pdf_stream + b"\nendstream\nendobj\n%%EOF"
    ptype, ptext = extract_document_text("apostila.pdf", fake_pdf)
    assert ptype == "pdf" and "Exegese fiel das Escrituras Sagradas" in ptext

