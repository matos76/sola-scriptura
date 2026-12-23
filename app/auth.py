"""Autenticação segura por e-mail/senha (scrypt + cookies HttpOnly HMAC-SHA256) e perfil de Curador."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from pathlib import Path
from typing import Any

from fastapi import HTTPException, Request, Response

from app.database import DEFAULT_DB_PATH, db_session, init_db

SESSION_COOKIE = "sola_scriptura_session"
SESSION_TTL_SECONDS = 60 * 60 * 24 * 14  # 14 dias
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

DEFAULT_CURATOR_EMAIL = os.environ.get("SOLA_ADMIN_EMAIL", "curador@solascriptura.local").strip().lower()
DEFAULT_CURATOR_PASSWORD = os.environ.get("SOLA_ADMIN_PASSWORD", "Sola1517!")


def _get_secret_key() -> bytes:
    env_key = os.environ.get("ESCRITURAS_SECRET_KEY")
    if env_key:
        return env_key.encode("utf-8")
    key_file = DEFAULT_DB_PATH.parent / ".session_secret"
    key_file.parent.mkdir(parents=True, exist_ok=True)
    if key_file.exists():
        return key_file.read_bytes().strip()
    generated = secrets.token_hex(32).encode("utf-8")
    key_file.write_bytes(generated)
    try:
        os.chmod(key_file, 0o600)
    except OSError:
        pass
    return generated


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${base64.urlsafe_b64encode(salt).decode()}${base64.urlsafe_b64encode(dk).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, salt_b64, dk_b64 = stored_hash.split("$")
        if algo != "scrypt":
            return False
        salt = base64.urlsafe_b64decode(salt_b64.encode())
        expected = base64.urlsafe_b64decode(dk_b64.encode())
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=len(expected))
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def ensure_curator_account(db_path: Path | None = None) -> None:
    """Garante a existência da conta privada do Curador (role='admin') no backend."""
    init_db(db_path)
    with db_session(db_path) as conn:
        existing = conn.execute("SELECT id, role FROM users WHERE role = 'admin' LIMIT 1").fetchone()
        if existing:
            return
        by_email = conn.execute("SELECT id FROM users WHERE email = ?", (DEFAULT_CURATOR_EMAIL,)).fetchone()
        if by_email:
            conn.execute("UPDATE users SET role = 'admin' WHERE id = ?", (by_email["id"],))
            return
        conn.execute(
            "INSERT INTO users (email, name, password_hash, role) VALUES (?, ?, ?, 'admin')",
            (DEFAULT_CURATOR_EMAIL, "Curador", hash_password(DEFAULT_CURATOR_PASSWORD)),
        )


def create_session_token(user_id: int, email: str, name: str, role: str = "user") -> str:
    payload = {
        "uid": user_id,
        "email": email,
        "name": name,
        "role": role,
        "exp": int(time.time()) + SESSION_TTL_SECONDS,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii")
    sig = hmac.new(_get_secret_key(), b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def decode_session_token(token: str) -> dict[str, Any] | None:
    if not token or "." not in token:
        return None
    try:
        b64, sig = token.rsplit(".", 1)
        expected = hmac.new(_get_secret_key(), b64.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        data = json.loads(base64.urlsafe_b64decode(b64.encode("ascii")).decode("utf-8"))
        if int(data.get("exp", 0)) < int(time.time()):
            return None
        return data
    except Exception:
        return None


def set_session_cookie(response: Response, token: str, request: Request | None = None) -> None:
    is_https = False
    if request is not None:
        proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "").lower()
        is_https = proto == "https"
    allow_embed = os.environ.get("SOLA_ALLOW_EMBED", "0").strip() == "1"
    samesite = "none" if (allow_embed and is_https) else "lax"
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=is_https,
        samesite=samesite,
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=SESSION_COOKIE, path="/")


def get_optional_user(request: Request, db_path: Path | None = None) -> dict[str, Any] | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    payload = decode_session_token(token)
    if not payload:
        return None
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT id, email, name, role, created_at FROM users WHERE id = ?",
            (payload["uid"],),
        ).fetchone()
        return dict(row) if row else None


def require_user(request: Request, db_path: Path | None = None) -> dict[str, Any]:
    user = get_optional_user(request, db_path=db_path)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Faça login gratuito com sua conta de e-mail para acessar este recurso.",
        )
    return user


def require_admin(request: Request, db_path: Path | None = None) -> dict[str, Any]:
    user = get_optional_user(request, db_path=db_path)
    if not user or user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Acesso restrito ao Curador da plataforma.",
        )
    return user


def _seed_initial_user_workspace(conn: Any, user_id: int) -> None:
    """Cria um estudo e um sermão expositivo modelo + 2 citações iniciais para o novo estudante."""
    study_blocks = [
        {
            "id": "b-1",
            "type": "Contexto Histórico-Literário",
            "content": (
                "A carta aos Efésios foi escrita pelo apóstolo Paulo durante sua prisão em Roma (c. 60–62 d.C.). "
                "Nos capítulos 1 a 3, Paulo estabelece os fundamentos doutrinários da redenção em Cristo (indicativo da graça), "
                "antes das exortações éticas nos capítulos 4 a 6."
            ),
        },
        {
            "id": "b-2",
            "type": "Análise Lexical (Hebraico / Grego)",
            "content": (
                "• χάρις (cháris — graça, v. 8): Favor imerecido e iniciativa soberana de Deus em salvar.\n"
                "• πίστις (pístis — fé, v. 8): Confiança instrumental que recebe o dom; não é mérito humano.\n"
                "• ποίημα (poíēma — feitura/obra-prima, v. 10): Nova criação moldada em Cristo para boas obras."
            ),
        },
        {
            "id": "b-3",
            "type": "Teologia Bíblica & Conexões",
            "content": (
                "Este texto sintetiza os pilares da Reforma: salvos somente pela graça (Sola Gratia), mediante a fé (Sola Fide), "
                "em Cristo (Solus Christus), para a glória de Deus (Soli Deo Gloria). Paralelos: Rm 3:21–26; Tt 3:4–7."
            ),
        },
        {
            "id": "b-4",
            "type": "Aplicação Prática & Perguntas para Debate",
            "content": (
                "1. Como a distinção entre ser salvo 'por obras' e 'para boas obras' (v. 10) protege tanto do legalismo quanto da apatia?\n"
                "2. Como a consciência da graça molda nossa humildade na vida da igreja?"
            ),
        },
    ]
    conn.execute(
        "INSERT INTO studies (user_id, title, passage, theme, blocks_json) VALUES (?, ?, ?, ?, ?)",
        (
            user_id,
            "A Graça Soberana em Cristo",
            "Efésios 2:1–10",
            "Soteriologia & Teologia Bíblica",
            json.dumps(study_blocks, ensure_ascii=False),
        ),
    )

    sermon_sections = [
        {
            "id": "s-1",
            "heading": "Introdução (Contexto, Tensão & Ideia Central)",
            "guidance": "Desperte interesse, situe a perícope e apresente a ideia central em uma frase.",
            "content": (
                "Muitas pessoas enxergam o Evangelho como uma ajuda moral para quem já está tentando melhorar. "
                "Contudo, Paulo abre Efésios 2 afirmando que nossa necessidade não era de um conselho, mas de ressurreição."
            ),
        },
        {
            "id": "s-2",
            "heading": "I. O Diagnóstico da Nossa Condição sem Cristo (vv. 1–3)",
            "guidance": "Explique o sentido histórico-gramatical, ilustre e aplique o primeiro movimento.",
            "content": (
                "Paulo usa nekroús ('mortos') para descrever a incapacidade espiritual humana sem Deus. "
                "Somente compreendendo a profundidade da nossa ruína valorizamos a grandeza da graça."
            ),
        },
        {
            "id": "s-3",
            "heading": "II. A Intervenção Soberana da Graça de Deus (vv. 4–7)",
            "guidance": "Desenvolva o argumento central e conecte à obra redentora de Cristo.",
            "content": (
                "A virada da história da redenção resume-se em duas palavras: 'Mas Deus'. Movido por Sua rica misericórdia, "
                "Ele nos vivificou e fez assentar juntamente com Cristo nos lugares celestiais."
            ),
        },
        {
            "id": "s-4",
            "heading": "III. Graça Recebida, Vida Transformada (vv. 8–10)",
            "guidance": "Exponha o clímax da perícope e suas implicações éticas.",
            "content": (
                "A salvação é dom gratuito de Deus, eliminando toda vanglória. Somos feitura (poíēma) Sua, "
                "criados em Cristo Jesus para andar nas boas obras que Deus de antemão preparou."
            ),
        },
        {
            "id": "s-5",
            "heading": "Conclusão & Aplicação Contextual",
            "guidance": "Recapitule a ideia central e conclua com apelo prático concreto.",
            "content": (
                "Descanse hoje exclusivamente na obra consumada de Cristo e viva esta semana servindo ao próximo "
                "com humildade e gratidão."
            ),
        },
    ]
    conn.execute(
        """
        INSERT INTO sermons
            (user_id, title, theme, style, passage, audience, proposition, exegetical_basis, sections_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            "Salvos pela Graça para Glória de Deus",
            "Soteriologia & Graça Soberana",
            "Expositivo",
            "Efésios 2:1–10",
            "Igreja Local — Culto Dominical",
            "Porque estávamos espiritualmente mortos no pecado, Deus nos deu vida juntamente com Cristo unicamente pela Sua graça mediante a fé, a fim de andarmos em boas obras para a Sua glória.",
            "Perícope unitária (Ef 2:1–10) em três movimentos: (1) vv. 1–3 condição de morte espiritual; (2) vv. 4–7 intervenção soberana ('Mas Deus'); (3) vv. 8–10 finalidade soteriológica (cháris, pístis) e ética (poíēma).",
            json.dumps(sermon_sections, ensure_ascii=False),
        ),
    )

    conn.executemany(
        "INSERT INTO citations (user_id, author, title, publisher, city, year) VALUES (?, ?, ?, ?, ?, ?)",
        [
            (user_id, "BERKHOF, Louis", "Teologia Sistemática", "Cultura Cristã", "São Paulo", "2012"),
            (user_id, "CARDOSO, Dario", "A Forma da Pregação Expositiva", "Fides Reformata, v. 23, n. 2", "São Paulo", "2018"),
        ],
    )


def register_user(email: str, password: str, name: str, db_path: Path | None = None) -> dict[str, Any]:
    clean_email = (email or "").strip().lower()
    clean_name = (name or "").strip() or clean_email.split("@")[0]
    if not EMAIL_RE.match(clean_email):
        raise HTTPException(status_code=400, detail="Informe um endereço de e-mail válido.")
    if len(password or "") < 6:
        raise HTTPException(status_code=400, detail="A senha deve ter pelo menos 6 caracteres.")

    pw_hash = hash_password(password)
    with db_session(db_path) as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (clean_email,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Já existe uma conta cadastrada com este e-mail.")
        cur = conn.execute(
            "INSERT INTO users (email, name, password_hash, role) VALUES (?, ?, ?, 'user')",
            (clean_email, clean_name[:80], pw_hash),
        )
        new_uid = cur.lastrowid
        _seed_initial_user_workspace(conn, new_uid)
        row = conn.execute(
            "SELECT id, email, name, role, created_at FROM users WHERE id = ?",
            (new_uid,),
        ).fetchone()
        return dict(row)


def authenticate_user(email: str, password: str, db_path: Path | None = None) -> dict[str, Any]:
    clean_email = (email or "").strip().lower()
    with db_session(db_path) as conn:
        row = conn.execute(
            "SELECT id, email, name, role, password_hash, created_at FROM users WHERE email = ?",
            (clean_email,),
        ).fetchone()
        if not row or not verify_password(password or "", row["password_hash"]):
            raise HTTPException(status_code=401, detail="E-mail ou senha incorretos.")
        return {
            "id": row["id"],
            "email": row["email"],
            "name": row["name"],
            "role": row["role"],
            "created_at": row["created_at"],
        }


def update_curator_password(user_id: int, new_password: str, db_path: Path | None = None) -> None:
    if len(new_password or "") < 6:
        raise HTTPException(status_code=400, detail="A nova senha deve ter pelo menos 6 caracteres.")
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ? AND role = 'admin'",
            (hash_password(new_password), user_id),
        )
