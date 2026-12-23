# Guia de Publicação — Sola Scriptura v3.0

O **Sola Scriptura** está pronto para publicação imediata em **3 modalidades**, sem dependências pagas obrigatórias:

---

## 1. Publicação Completa na Nuvem (Render, Railway, Fly.io, Cloud Run ou Docker)
Inclui **todos os recursos completos**: 62.204 versículos (ARC 1911 + Geneva 1587), 50.905 referências cruzadas, Mapa Visual de Conexões, Estúdio Interlinear, Login gratuito por e-mail, Motor RAG Privado do Curador (PDF/DOCX/EPUB/TXT/MD + `.ont`/`.twm`), Séries Expositivas, Links Compartilháveis e PWA Offline.

### Render (1 clique via `render.yaml`)
1. Suba a pasta `projeto-escrituras` para um repositório GitHub (privado ou público).
2. No painel do Render, clique em **New → Blueprint** e aponte para o repositório (o arquivo `render.yaml` + `Dockerfile` já configuram tudo automaticamente).
3. Defina as variáveis de ambiente recomendadas:
   - `SOLA_ALLOW_EMBED=1` (libera incorporação em **Google Sites**)
   - `SOLA_CORS_ORIGINS=*` (ou o domínio do seu **Base44** / site)
   - `SOLA_ADMIN_EMAIL` e `SOLA_ADMIN_PASSWORD` (suas credenciais privadas do Curador)
   - `GEMINI_API_KEY` *(opcional — sem ela o sistema usa o motor local híbrido FTS5 + TF-IDF RAG)*

### Docker / VPS
```bash
docker compose up -d --build
```

---

## 2. Google Sites (`dist/google-sites/`)
Veja o passo a passo completo em [`dist/google-sites/README-GOOGLE-SITES.md`](dist/google-sites/README-GOOGLE-SITES.md):
- **Modo Instantâneo (Sem servidor):** copie o código de `dist/google-sites/sola-scriptura-standalone-embed.html` e cole em **Google Sites → Inserir → Incorporar → Incorporar código**. Funciona na hora com o Manual de Pregação Expositiva, Atlas Bíblico, Mapa de Conexões, Citações ABNT/SBL e Leitor Bíblico de demonstração.
- **Modo Completo (Com servidor publicado):** cole o código de `dist/google-sites/iframe-snippet.html` substituindo a URL pelo endereço publicado na nuvem (Render/Railway/Cloud Run).

---

## 3. Base44 (`dist/base44/`)
Veja [`dist/base44/README-BASE44.md`](dist/base44/README-BASE44.md) com:
- `base44/config.jsonc`
- 6 entidades oficiais em `base44/entities/` (`Study`, `Sermon`, `SermonSeries`, `Citation`, `Bookmark`, `SharedLink`)
- Função backend pronta em `base44/functions/sola-api-proxy/entry.ts` para integrar a API bíblica completa ao seu app Base44.

---

## Pacote Único para Upload
O arquivo compactado pronto para levar a qualquer plataforma fica em:
`dist/sola-scriptura-publicacao.zip`
