# Como Publicar o Sola Scriptura no Google Sites

Você tem **2 caminhos simples** para levar o **Sola Scriptura** ao Google Sites:

## Caminho 1 — Instantâneo (Sem precisar contratar servidor)
Ideal para publicar hoje mesmo em qualquer página do Google Sites:
1. Abra o arquivo `sola-scriptura-standalone-embed.html` desta pasta e copie todo o conteúdo.
2. No Google Sites, clique em **Inserir → Incorporar → Incorporar código**.
3. Cole o código, clique em **Próximo → Inserir** e ajuste a altura do bloco na página.
4. O widget já funciona **100% independente** com:
   - Ambientes **Claro / Sépia / Noturno**
   - **Manual de Pregação Expositiva** completo (7 Passos, Gêneros Literários, Checklist Interativo dos 11 Elementos e 2 Modelos Completos: Jonas 1 e Rute 1)
   - **Atlas Bíblico** interativo (4 períodos históricos com mapa vetorial clicável)
   - **Citações ABNT / SBL** com cópia rápida
   - **Oficina Rápida de Esboço Expositivo + Modo Púlpito com Cronômetro**

## Caminho 2 — Plataforma Completa (62.204 versículos, Login, RAG e Séries)
Para ter toda a Bíblia ARC 1911 + Geneva, 50.905 referências cruzadas, login por e-mail e RAG privado rodando dentro do Google Sites:
1. Suba o projeto (via `render.yaml` / `Dockerfile`) no Render, Railway ou Cloud Run com `SOLA_ALLOW_EMBED=1`.
2. Copie `iframe-snippet.html`, troque `https://SEU-DOMINIO-SOLA-SCRIPTURA.onrender.com/` pela sua URL pública e cole em **Google Sites → Inserir → Incorporar → Incorporar código**.
