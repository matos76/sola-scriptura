# Como Publicar o Sola Scriptura no Google Sites

Você tem **2 caminhos simples** para levar o **Sola Scriptura** ao Google Sites:

## Caminho 1 — Instantâneo (Sem precisar contratar servidor)
Ideal para publicar hoje mesmo em qualquer página do Google Sites:
1. Abra o arquivo `sola-scriptura-standalone-embed.html` desta pasta e copie todo o conteúdo.
2. No Google Sites, clique em **Inserir → Incorporar → Incorporar código**.
3. Cole o código, clique em **Próximo → Inserir** e ajuste a altura do bloco na página.
4. O aplicativo abre diretamente na **Bíblia Sagrada (ARC 1911)** e já funciona **100% independente** com:
   - **Bíblia Sagrada (ARC 1911 + comparação Geneva 1587)** com 42 capítulos essenciais do Antigo e Novo Testamento, painel de estudo, referências cruzadas e leitura em voz alta (`🔊 Ouvir`)
   - **Pesquisa por Assuntos e Temas** (com login gratuito por e-mail + 16 estudos temáticos + busca nos versículos)
   - **Estudos & Sermões** com **Modo Púlpito + Cronômetro**
   - **Léxico Hebraico & Grego (24 raízes)** e **Atlas Bíblico** (4 períodos)
   - **Complemento: Manual Expositivo** como aba auxiliar opcional

## Caminho 2 — Plataforma Completa (Todos os 66 livros / 62.204 versículos, RAG e Séries)
Para ter todos os 66 livros completos da ARC 1911 + Geneva, 50.905 referências cruzadas, login persistente, RAG privado e Séries Expositivas rodando dentro do Google Sites:
1. Suba o repositório `matos76/sola-scriptura` no Render via `render.yaml` (já vem com `SOLA_ALLOW_EMBED=1`).
2. Copie `iframe-snippet.html`, troque `https://SEU-DOMINIO-SOLA-SCRIPTURA.onrender.com/` pela sua URL pública e cole em **Google Sites → Inserir → Incorporar → Incorporar código**.
