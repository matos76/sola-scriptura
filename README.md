# Sola Scriptura — Bíblia, Exegese, Estudos & Homilética

Plataforma web gratuita de leitura bíblica, pesquisa por assuntos e temas, cadernos exegéticos, oficina de sermões com **Modo Púlpito**, **Atlas Bíblico**, **Léxico Hebraico e Grego**, **Citações (ABNT / SBL)** e exportação editorial em **PDF A4**.

## Arquitetura e Privacidade

- **Acesso Público (Visitantes):** Leitor Bíblico completo (**ARC 1911** + comparação paralela **Geneva 1587**, 50.905 referências cruzadas e 1.492 notas marginais), Atlas Bíblico, Léxico Hebraico/Grego e Biblioteca editorial limpa (sem exposição de fontes pessoais ou ferramentas externas).
- **Acesso Gratuito com Conta de E-mail:** Desbloqueia a **Pesquisa por Assuntos e Temas** (SQLite FTS5 insensível a acentos), **Cadernos de Estudos Bíblicos**, **Sermões & Modo Púlpito**, **Favoritos**, **Anotações** e **Bibliografia ABNT/SBL** persistidos no SQLite.
- **Área Privada do Curador (`role='admin'`):** Totalmente invisível aos visitantes e protegida no backend (`403 Forbidden` para não-administradores). Acessível discretamente por 3 cliques rápidos em `Sola Scriptura • v2.0` no rodapé ou pelo atalho `Ctrl+Shift+L`.
  - Credenciais iniciais (configure via variáveis de ambiente `SOLA_ADMIN_EMAIL` e `SOLA_ADMIN_PASSWORD` em produção):
    - E-mail: `curador@solascriptura.local`
    - Senha inicial: `Sola1517!`
- **IA Opcional no Servidor:** Defina `GEMINI_API_KEY` no ambiente do servidor para ativar geração avançada com Gemini nas rotas `/api/ai/*`. Sem chave configurada, o motor local exegético/homilético utiliza o próprio banco SQLite FTS5 + ARC 1911 automaticamente.

## Executar Localmente

```bash
cd /home/antigravity/projeto-escrituras
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Importação em Lote (Uso Privado do Curador)

```bash
python3 scripts/import_theword.py /caminho/para/sua/pasta \
  --index data/index.zip \
  --default-code ARC1911
```

## Testes Automatizados

```bash
pytest -v
```
