# Kit de Publicação no Base44 — Sola Scriptura

Esta pasta segue a estrutura oficial do **Base44 CLI** (`base44/config.jsonc`, `base44/entities/*.jsonc` e `base44/functions/sola-api-proxy/entry.ts`) para levar o **Sola Scriptura** rapidamente para a plataforma Base44.

## Duas Formas de Publicar no Base44

### Opção A — Mais Rápida (Frontend Base44 conectado ao Backend Sola Scriptura)
1. Suba a pasta raiz do projeto (com o `Dockerfile` e `data/escrituras.db`) em um host gratuito como **Render**, **Railway** ou **Cloud Run** para ter a API com os 62.204 versículos, 50.905 referências cruzadas, FTS5 e RAG privado.
2. No seu projeto Base44:
   ```bash
   yarn add --dev base44
   npx base44 login
   npx base44 link
   npx base44 entities push
   npx base44 functions deploy sola-api-proxy
   npx base44 secrets set SOLA_API_URL https://SEU-SERVIDOR.onrender.com
   npx base44 deploy
   ```
3. As 6 entidades (`Study`, `Sermon`, `SermonSeries`, `Citation`, `Bookmark`, `SharedLink`) ficam prontas no banco gerenciado do Base44 com autenticação nativa de usuários.

### Opção B — Prompt Direto no Editor Visual do Base44
Você também pode colar os arquivos `.jsonc` de `base44/entities/` e o conteúdo editorial de `static/js/manual_data.js` e `static/js/atlas_data.js` diretamente no criador visual do Base44 para regenerar telas React com o mesmo modelo de dados.
