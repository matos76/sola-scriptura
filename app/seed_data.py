"""Dados de referência livres (66 livros em PT-BR, temas teológicos, léxico Hebraico/Grego e módulos iniciais)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.database import db_session, init_db

BIBLE_BOOKS: list[dict[str, Any]] = [
    {"id": 1, "name_pt": "Gênesis", "abbrev_pt": "Gn", "name_en": "Genesis", "testament": "AT", "category_pt": "Pentateuco", "chapters": 50},
    {"id": 2, "name_pt": "Êxodo", "abbrev_pt": "Êx", "name_en": "Exodus", "testament": "AT", "category_pt": "Pentateuco", "chapters": 40},
    {"id": 3, "name_pt": "Levítico", "abbrev_pt": "Lv", "name_en": "Leviticus", "testament": "AT", "category_pt": "Pentateuco", "chapters": 27},
    {"id": 4, "name_pt": "Números", "abbrev_pt": "Nm", "name_en": "Numbers", "testament": "AT", "category_pt": "Pentateuco", "chapters": 36},
    {"id": 5, "name_pt": "Deuteronômio", "abbrev_pt": "Dt", "name_en": "Deuteronomy", "testament": "AT", "category_pt": "Pentateuco", "chapters": 34},
    {"id": 6, "name_pt": "Josué", "abbrev_pt": "Js", "name_en": "Joshua", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 24},
    {"id": 7, "name_pt": "Juízes", "abbrev_pt": "Jz", "name_en": "Judges", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 21},
    {"id": 8, "name_pt": "Rute", "abbrev_pt": "Rt", "name_en": "Ruth", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 4},
    {"id": 9, "name_pt": "1 Samuel", "abbrev_pt": "1Sm", "name_en": "1 Samuel", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 31},
    {"id": 10, "name_pt": "2 Samuel", "abbrev_pt": "2Sm", "name_en": "2 Samuel", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 24},
    {"id": 11, "name_pt": "1 Reis", "abbrev_pt": "1Rs", "name_en": "1 Kings", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 22},
    {"id": 12, "name_pt": "2 Reis", "abbrev_pt": "2Rs", "name_en": "2 Kings", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 25},
    {"id": 13, "name_pt": "1 Crônicas", "abbrev_pt": "1Cr", "name_en": "1 Chronicles", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 29},
    {"id": 14, "name_pt": "2 Crônicas", "abbrev_pt": "2Cr", "name_en": "2 Chronicles", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 36},
    {"id": 15, "name_pt": "Esdras", "abbrev_pt": "Ed", "name_en": "Ezra", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 10},
    {"id": 16, "name_pt": "Neemias", "abbrev_pt": "Ne", "name_en": "Nehemiah", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 13},
    {"id": 17, "name_pt": "Ester", "abbrev_pt": "Et", "name_en": "Esther", "testament": "AT", "category_pt": "Livros Históricos", "chapters": 10},
    {"id": 18, "name_pt": "Jó", "abbrev_pt": "Jó", "name_en": "Job", "testament": "AT", "category_pt": "Poéticos e Sapienciais", "chapters": 42},
    {"id": 19, "name_pt": "Salmos", "abbrev_pt": "Sl", "name_en": "Psalms", "testament": "AT", "category_pt": "Poéticos e Sapienciais", "chapters": 150},
    {"id": 20, "name_pt": "Provérbios", "abbrev_pt": "Pv", "name_en": "Proverbs", "testament": "AT", "category_pt": "Poéticos e Sapienciais", "chapters": 31},
    {"id": 21, "name_pt": "Eclesiastes", "abbrev_pt": "Ec", "name_en": "Ecclesiastes", "testament": "AT", "category_pt": "Poéticos e Sapienciais", "chapters": 12},
    {"id": 22, "name_pt": "Cânticos", "abbrev_pt": "Ct", "name_en": "Song of Solomon", "testament": "AT", "category_pt": "Poéticos e Sapienciais", "chapters": 8},
    {"id": 23, "name_pt": "Isaías", "abbrev_pt": "Is", "name_en": "Isaiah", "testament": "AT", "category_pt": "Profetas Maiores", "chapters": 66},
    {"id": 24, "name_pt": "Jeremias", "abbrev_pt": "Jr", "name_en": "Jeremiah", "testament": "AT", "category_pt": "Profetas Maiores", "chapters": 52},
    {"id": 25, "name_pt": "Lamentações", "abbrev_pt": "Lm", "name_en": "Lamentations", "testament": "AT", "category_pt": "Profetas Maiores", "chapters": 5},
    {"id": 26, "name_pt": "Ezequiel", "abbrev_pt": "Ez", "name_en": "Ezekiel", "testament": "AT", "category_pt": "Profetas Maiores", "chapters": 48},
    {"id": 27, "name_pt": "Daniel", "abbrev_pt": "Dn", "name_en": "Daniel", "testament": "AT", "category_pt": "Profetas Maiores", "chapters": 12},
    {"id": 28, "name_pt": "Oséias", "abbrev_pt": "Os", "name_en": "Hosea", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 14},
    {"id": 29, "name_pt": "Joel", "abbrev_pt": "Jl", "name_en": "Joel", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 3},
    {"id": 30, "name_pt": "Amós", "abbrev_pt": "Am", "name_en": "Amos", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 9},
    {"id": 31, "name_pt": "Obadias", "abbrev_pt": "Ob", "name_en": "Obadiah", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 1},
    {"id": 32, "name_pt": "Jonas", "abbrev_pt": "Jn", "name_en": "Jonah", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 4},
    {"id": 33, "name_pt": "Miquéias", "abbrev_pt": "Mq", "name_en": "Micah", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 7},
    {"id": 34, "name_pt": "Naum", "abbrev_pt": "Na", "name_en": "Nahum", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 3},
    {"id": 35, "name_pt": "Habacuque", "abbrev_pt": "Hc", "name_en": "Habakkuk", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 3},
    {"id": 36, "name_pt": "Sofonias", "abbrev_pt": "Sf", "name_en": "Zephaniah", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 3},
    {"id": 37, "name_pt": "Ageu", "abbrev_pt": "Ag", "name_en": "Haggai", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 2},
    {"id": 38, "name_pt": "Zacarias", "abbrev_pt": "Zc", "name_en": "Zechariah", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 14},
    {"id": 39, "name_pt": "Malaquias", "abbrev_pt": "Ml", "name_en": "Malachi", "testament": "AT", "category_pt": "Profetas Menores", "chapters": 4},
    {"id": 40, "name_pt": "Mateus", "abbrev_pt": "Mt", "name_en": "Matthew", "testament": "NT", "category_pt": "Evangelhos", "chapters": 28},
    {"id": 41, "name_pt": "Marcos", "abbrev_pt": "Mc", "name_en": "Mark", "testament": "NT", "category_pt": "Evangelhos", "chapters": 16},
    {"id": 42, "name_pt": "Lucas", "abbrev_pt": "Lc", "name_en": "Luke", "testament": "NT", "category_pt": "Evangelhos", "chapters": 24},
    {"id": 43, "name_pt": "João", "abbrev_pt": "Jo", "name_en": "John", "testament": "NT", "category_pt": "Evangelhos", "chapters": 21},
    {"id": 44, "name_pt": "Atos", "abbrev_pt": "At", "name_en": "Acts", "testament": "NT", "category_pt": "História da Igreja", "chapters": 28},
    {"id": 45, "name_pt": "Romanos", "abbrev_pt": "Rm", "name_en": "Romans", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 16},
    {"id": 46, "name_pt": "1 Coríntios", "abbrev_pt": "1Co", "name_en": "1 Corinthians", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 16},
    {"id": 47, "name_pt": "2 Coríntios", "abbrev_pt": "2Co", "name_en": "2 Corinthians", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 13},
    {"id": 48, "name_pt": "Gálatas", "abbrev_pt": "Gl", "name_en": "Galatians", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 6},
    {"id": 49, "name_pt": "Efésios", "abbrev_pt": "Ef", "name_en": "Ephesians", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 6},
    {"id": 50, "name_pt": "Filipenses", "abbrev_pt": "Fp", "name_en": "Philippians", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 4},
    {"id": 51, "name_pt": "Colossenses", "abbrev_pt": "Cl", "name_en": "Colossians", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 4},
    {"id": 52, "name_pt": "1 Tessalonicenses", "abbrev_pt": "1Ts", "name_en": "1 Thessalonians", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 5},
    {"id": 53, "name_pt": "2 Tessalonicenses", "abbrev_pt": "2Ts", "name_en": "2 Thessalonians", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 3},
    {"id": 54, "name_pt": "1 Timóteo", "abbrev_pt": "1Tm", "name_en": "1 Timothy", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 6},
    {"id": 55, "name_pt": "2 Timóteo", "abbrev_pt": "2Tm", "name_en": "2 Timothy", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 4},
    {"id": 56, "name_pt": "Tito", "abbrev_pt": "Tt", "name_en": "Titus", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 3},
    {"id": 57, "name_pt": "Filemom", "abbrev_pt": "Fm", "name_en": "Philemon", "testament": "NT", "category_pt": "Epístolas Paulinas", "chapters": 1},
    {"id": 58, "name_pt": "Hebreus", "abbrev_pt": "Hb", "name_en": "Hebrews", "testament": "NT", "category_pt": "Epístolas Gerais", "chapters": 13},
    {"id": 59, "name_pt": "Tiago", "abbrev_pt": "Tg", "name_en": "James", "testament": "NT", "category_pt": "Epístolas Gerais", "chapters": 5},
    {"id": 60, "name_pt": "1 Pedro", "abbrev_pt": "1Pe", "name_en": "1 Peter", "testament": "NT", "category_pt": "Epístolas Gerais", "chapters": 5},
    {"id": 61, "name_pt": "2 Pedro", "abbrev_pt": "2Pe", "name_en": "2 Peter", "testament": "NT", "category_pt": "Epístolas Gerais", "chapters": 3},
    {"id": 62, "name_pt": "1 João", "abbrev_pt": "1Jo", "name_en": "1 John", "testament": "NT", "category_pt": "Epístolas Gerais", "chapters": 5},
    {"id": 63, "name_pt": "2 João", "abbrev_pt": "2Jo", "name_en": "2 John", "testament": "NT", "category_pt": "Epístolas Gerais", "chapters": 1},
    {"id": 64, "name_pt": "3 João", "abbrev_pt": "3Jo", "name_en": "3 John", "testament": "NT", "category_pt": "Epístolas Gerais", "chapters": 1},
    {"id": 65, "name_pt": "Judas", "abbrev_pt": "Jd", "name_en": "Jude", "testament": "NT", "category_pt": "Epístolas Gerais", "chapters": 1},
    {"id": 66, "name_pt": "Apocalipse", "abbrev_pt": "Ap", "name_en": "Revelation", "testament": "NT", "category_pt": "Profecia", "chapters": 22},
]

CURATED_TOPICS: list[dict[str, Any]] = [
    {
        "slug": "graca-e-salvacao",
        "title": "Graça e Salvação",
        "category": "Doutrina e Teologia",
        "summary": "A iniciativa soberana de Deus em redimir a humanidade caída não por méritos humanos, mas pelo favor imerecido revelado em Cristo Jesus.",
        "keywords": "graça salvação redenção justificação perdão misericórdia evangelho cristo cruz sangue dom gratuito fé",
        "key_verses": [
            {"book_id": 49, "chapter": 2, "verse": 8},
            {"book_id": 49, "chapter": 2, "verse": 9},
            {"book_id": 43, "chapter": 3, "verse": 16},
            {"book_id": 45, "chapter": 3, "verse": 24},
            {"book_id": 45, "chapter": 5, "verse": 8},
            {"book_id": 56, "chapter": 2, "verse": 11},
            {"book_id": 44, "chapter": 4, "verse": 12},
        ],
        "study_notes_html": "<p>No Novo Testamento, o termo grego <strong>χάρις (cháris)</strong> designa o favor imerecido e transformador de Deus. A salvação une três dimensões temporais: fomos salvos da pena do pecado (justificação), estamos sendo salvos do poder do pecado (santificação) e seremos salvos da presença do pecado (glorificação).</p>",
    },
    {
        "slug": "criacao-e-soberania",
        "title": "Criação e Soberania de Deus",
        "category": "Doutrina e Teologia",
        "summary": "Deus como Criador eterno de todas as coisas visíveis e invisíveis, sustentando o universo pela palavra do seu poder.",
        "keywords": "criação gênesis princípio soberania criador universo luz terra céus imagem semelhança providência",
        "key_verses": [
            {"book_id": 1, "chapter": 1, "verse": 1},
            {"book_id": 1, "chapter": 1, "verse": 3},
            {"book_id": 1, "chapter": 1, "verse": 27},
            {"book_id": 19, "chapter": 19, "verse": 1},
            {"book_id": 43, "chapter": 1, "verse": 3},
            {"book_id": 51, "chapter": 1, "verse": 16},
            {"book_id": 58, "chapter": 11, "verse": 3},
        ],
        "study_notes_html": "<p>O verbo hebraico <strong>בָּרָא (bará)</strong> em Gênesis 1:1 tem sempre Deus como sujeito na Bíblia Hebraica, apontando para a ação criadora soberana e originária. O prólogo de João (Jo 1:1-3) ecoa intencionalmente Gênesis 1, apresentando o Verbo (<em>Logos</em>) como agente da criação.</p>",
    },
    {
        "slug": "o-verbo-e-cristologia",
        "title": "O Verbo (Logos) e a Pessoa de Cristo",
        "category": "Doutrina e Teologia",
        "summary": "A eternidade, divindade, encarnação e obra mediadora de Jesus Cristo como revelação plena do Pai.",
        "keywords": "verbo logos cristo jesus encarnação messias filho de deus divindade mediador cordeiro ressurreição",
        "key_verses": [
            {"book_id": 43, "chapter": 1, "verse": 1},
            {"book_id": 43, "chapter": 1, "verse": 14},
            {"book_id": 50, "chapter": 2, "verse": 6},
            {"book_id": 51, "chapter": 1, "verse": 15},
            {"book_id": 58, "chapter": 1, "verse": 3},
            {"book_id": 43, "chapter": 14, "verse": 6},
        ],
        "study_notes_html": "<p>Em João 1:1, <em>ἐν ἀρχῇ ἦν ὁ λόγος</em> afirma simultaneamente a preexistência eterna do Verbo, sua distinção pessoal junto ao Pai (<em>πρὸς τὸν θεόν</em>) e sua plena identidade divina (<em>θεὸς ἦν ὁ λόγος</em>).</p>",
    },
    {
        "slug": "alianca-e-lei",
        "title": "Aliança, Lei e Promessa",
        "category": "Doutrina e Teologia",
        "summary": "A estrutura pactuai das Escrituras: das alianças com Noé, Abraão, Moisés e Davi até a Nova Aliança selada em Cristo.",
        "keywords": "aliança pacto concerto lei torá moisés abraão davi nova aliança promessa mandamentos",
        "key_verses": [
            {"book_id": 1, "chapter": 12, "verse": 2},
            {"book_id": 2, "chapter": 19, "verse": 5},
            {"book_id": 24, "chapter": 31, "verse": 31},
            {"book_id": 24, "chapter": 31, "verse": 33},
            {"book_id": 42, "chapter": 22, "verse": 20},
            {"book_id": 58, "chapter": 8, "verse": 6},
        ],
        "study_notes_html": "<p>A palavra hebraica <strong>בְּרִית (berit)</strong> estrutura toda a narrativa redentiva. Em Jeremias 31:31-34, Deus promete escrever sua lei no coração do povo — promessa cumprida e celebrada por Jesus na Ceia (Lc 22:20).</p>",
    },
    {
        "slug": "espirito-santo",
        "title": "O Espírito Santo e Seus Frutos",
        "category": "Doutrina e Teologia",
        "summary": "A presença vivificadora do Espírito desde a criação até o Pentecostes, regenerando, consolando e capacitando a Igreja.",
        "keywords": "espírito santo consolador paracleto pentecostes dons fruto do espírito ruach pneuma unção regeneração",
        "key_verses": [
            {"book_id": 1, "chapter": 1, "verse": 2},
            {"book_id": 43, "chapter": 14, "verse": 26},
            {"book_id": 44, "chapter": 1, "verse": 8},
            {"book_id": 45, "chapter": 8, "verse": 14},
            {"book_id": 48, "chapter": 5, "verse": 22},
            {"book_id": 48, "chapter": 5, "verse": 23},
        ],
        "study_notes_html": "<p>Tanto o hebraico <strong>רוּחַ (ruach)</strong> quanto o grego <strong>πνεῦμα (pneuma)</strong> evocam sopro, vento e vida. O fruto do Espírito em Gálatas 5:22-23 está no singular, indicando um caráter integrado produzido pela habitação do Espírito.</p>",
    },
    {
        "slug": "fe-e-confianca",
        "title": "Fé, Confiança e Perseverança",
        "category": "Vida Cristã e Devoção",
        "summary": "A firme convicção nas promessas de Deus que sustenta o crente em meio às provas e orienta cada passo de obediência.",
        "keywords": "fé confiança crer fidelidade perseverança certeza esperança abraão firmeza obediência",
        "key_verses": [
            {"book_id": 58, "chapter": 11, "verse": 1},
            {"book_id": 58, "chapter": 11, "verse": 6},
            {"book_id": 45, "chapter": 10, "verse": 17},
            {"book_id": 20, "chapter": 3, "verse": 5},
            {"book_id": 35, "chapter": 2, "verse": 4},
            {"book_id": 47, "chapter": 5, "verse": 7},
        ],
        "study_notes_html": "<p>Na Bíblia, fé (<strong>πίστις</strong> / <strong>אֱמוּנָה</strong>) nunca é credulidade cega, mas confiança relacional fundamentada no caráter fiel de Deus e em sua Palavra revelada (Rm 10:17).</p>",
    },
    {
        "slug": "oracao-e-adoracao",
        "title": "Oração, Súplica e Adoração",
        "category": "Vida Cristã e Devoção",
        "summary": "A comunhão íntima com Deus por meio da oração, louvor, ações de graças e intercessão confiante.",
        "keywords": "oração orar súplica louvor adoração pai nosso intercessão jejum clamor gratidão salmos",
        "key_verses": [
            {"book_id": 40, "chapter": 6, "verse": 9},
            {"book_id": 50, "chapter": 4, "verse": 6},
            {"book_id": 50, "chapter": 4, "verse": 7},
            {"book_id": 52, "chapter": 5, "verse": 17},
            {"book_id": 24, "chapter": 33, "verse": 3},
            {"book_id": 59, "chapter": 5, "verse": 16},
            {"book_id": 43, "chapter": 4, "verse": 24},
        ],
        "study_notes_html": "<p>A oração bíblica une reverência (<em>santificado seja o teu nome</em>) e dependência cotidiana (<em>o pão nosso de cada dia</em>). Em Filipenses 4:6-7, a oração com ações de graças é o antídoto direto contra a ansiedade.</p>",
    },
    {
        "slug": "amor-e-comunhao",
        "title": "Amor, Caridade e Comunhão",
        "category": "Vida Cristã e Devoção",
        "summary": "O mandamento supremo que resume a Lei e os Profetas: amar a Deus sobre todas as coisas e ao próximo como a si mesmo.",
        "keywords": "amor caridade ágape próximo comunhão igreja irmandade unidade serviço bondade compaixão",
        "key_verses": [
            {"book_id": 46, "chapter": 13, "verse": 4},
            {"book_id": 46, "chapter": 13, "verse": 13},
            {"book_id": 40, "chapter": 22, "verse": 37},
            {"book_id": 43, "chapter": 13, "verse": 34},
            {"book_id": 62, "chapter": 4, "verse": 8},
            {"book_id": 62, "chapter": 4, "verse": 19},
        ],
        "study_notes_html": "<p>Note que na edição clássica ARC 1911, o termo grego <strong>ἀγάπη</strong> em 1 Coríntios 13 é frequentemente traduzido por <em>caridade</em> (do latim <em>caritas</em>), preservando o sentido de amor sacrificial, ativo e abnegado.</p>",
    },
    {
        "slug": "sabedoria-e-discernimento",
        "title": "Sabedoria, Temor do Senhor e Discernimento",
        "category": "Vida Cristã e Devoção",
        "summary": "A arte bíblica de viver com retidão diante de Deus, buscando discernimento nas decisões e palavras.",
        "keywords": "sabedoria provérbios temor do senhor discernimento conhecimento prudência conselho entendimento",
        "key_verses": [
            {"book_id": 20, "chapter": 1, "verse": 7},
            {"book_id": 20, "chapter": 4, "verse": 7},
            {"book_id": 59, "chapter": 1, "verse": 5},
            {"book_id": 19, "chapter": 111, "verse": 10},
            {"book_id": 20, "chapter": 16, "verse": 3},
            {"book_id": 51, "chapter": 2, "verse": 3},
        ],
        "study_notes_html": "<p>Na literatura sapiencial (Jó, Provérbios, Eclesiastes), a sabedoria (<em>chokmah</em>) não é mera erudição intelectual, mas habilidade espiritual e ética enraizada no temor reverente ao Senhor.</p>",
    },
    {
        "slug": "perdao-e-reconciliacao",
        "title": "Perdão, Arrependimento e Reconciliação",
        "category": "Vida Cristã e Devoção",
        "summary": "A restauração do pecador diante de Deus e o chamado a perdoar o próximo à medida da misericórdia recebida.",
        "keywords": "perdão arrependimento confissão reconciliação pecado culpa misericórdia restauração paz",
        "key_verses": [
            {"book_id": 62, "chapter": 1, "verse": 9},
            {"book_id": 19, "chapter": 51, "verse": 10},
            {"book_id": 49, "chapter": 4, "verse": 32},
            {"book_id": 40, "chapter": 6, "verse": 14},
            {"book_id": 51, "chapter": 3, "verse": 13},
            {"book_id": 23, "chapter": 1, "verse": 18},
        ],
        "study_notes_html": "<p>O perdão bíblico envolve tanto a remissão judicial da culpa diante de Deus quanto a restauração relacional. A confissão sincera (1Jo 1:9) encontra sempre a fidelidade e a justiça divina.</p>",
    },
    {
        "slug": "familia-e-matrimonio",
        "title": "Família, Casamento e Criação de Filhos",
        "category": "Família e Vocação",
        "summary": "O propósito divino para o lar como espaço de aliança, honra mútua, discipulado entre gerações e hospitalidade.",
        "keywords": "família casamento matrimônio marido mulher filhos pais honra lar educação gerações",
        "key_verses": [
            {"book_id": 1, "chapter": 2, "verse": 24},
            {"book_id": 5, "chapter": 6, "verse": 6},
            {"book_id": 5, "chapter": 6, "verse": 7},
            {"book_id": 6, "chapter": 24, "verse": 15},
            {"book_id": 20, "chapter": 22, "verse": 6},
            {"book_id": 49, "chapter": 5, "verse": 25},
            {"book_id": 49, "chapter": 6, "verse": 1},
        ],
        "study_notes_html": "<p>Deuteronômio 6:6-7 (o <em>Shemá</em>) coloca a transmissão cotidiana da fé no coração da vida doméstica, enquanto Efésios 5 espelha a aliança conjugal no amor abnegado de Cristo pela Igreja.</p>",
    },
    {
        "slug": "trabalho-e-mordomia",
        "title": "Trabalho, Vocação e Mordomia",
        "category": "Família e Vocação",
        "summary": "O trabalho humano como vocação digna estabelecida antes da Queda e exercida para a glória de Deus e o bem do próximo.",
        "keywords": "trabalho vocação mordomia finanças generosidade dízimo oferta serviço diligência descanso sábado",
        "key_verses": [
            {"book_id": 1, "chapter": 2, "verse": 15},
            {"book_id": 51, "chapter": 3, "verse": 23},
            {"book_id": 20, "chapter": 16, "verse": 3},
            {"book_id": 47, "chapter": 9, "verse": 7},
            {"book_id": 40, "chapter": 6, "verse": 33},
            {"book_id": 21, "chapter": 9, "verse": 10},
        ],
        "study_notes_html": "<p>Em Gênesis 2:15, cultivar e guardar a criação precede a entrada do pecado. O trabalho não é maldição, mas vocação — e em Colossenses 3:23 toda tarefa honesta torna-se serviço prestado ao Senhor.</p>",
    },
    {
        "slug": "consolo-na-aflicao",
        "title": "Consolo, Refúgio e Esperança na Aflição",
        "category": "Esperança e Profecia",
        "summary": "A presença fiel do Bom Pastor nos vales de sombra, trazendo paz, descanso e sentido em meio ao sofrimento.",
        "keywords": "consolo aflição sofrimento tristeza ansiedade paz refúgio pastor descanso lágrima esperança cura",
        "key_verses": [
            {"book_id": 19, "chapter": 23, "verse": 1},
            {"book_id": 19, "chapter": 23, "verse": 4},
            {"book_id": 19, "chapter": 46, "verse": 1},
            {"book_id": 23, "chapter": 41, "verse": 10},
            {"book_id": 40, "chapter": 11, "verse": 28},
            {"book_id": 45, "chapter": 8, "verse": 28},
            {"book_id": 47, "chapter": 1, "verse": 3},
        ],
        "study_notes_html": "<p>Os Salmos de lamento e confiança ensinam a trazer a dor honestamente diante de Deus. A promessa de Romanos 8:28 não nega a realidade da aflição, mas assegura que Deus tece todas as coisas para o bem redentivo dos que o amam.</p>",
    },
    {
        "slug": "profecias-messianicas",
        "title": "Profecias Messiânicas nas Escrituras",
        "category": "Esperança e Profecia",
        "summary": "As promessas do Antigo Testamento sobre o Ungido de Deus — sua linhagem, nascimento, ministério, sofrimento vicário e reinado eterno.",
        "keywords": "profecia messias isaías servo sofredor belém davi nascimento cruz ressurreição cumprimento",
        "key_verses": [
            {"book_id": 1, "chapter": 3, "verse": 15},
            {"book_id": 23, "chapter": 7, "verse": 14},
            {"book_id": 23, "chapter": 9, "verse": 6},
            {"book_id": 23, "chapter": 53, "verse": 5},
            {"book_id": 33, "chapter": 5, "verse": 2},
            {"book_id": 19, "chapter": 22, "verse": 16},
            {"book_id": 42, "chapter": 24, "verse": 27},
        ],
        "study_notes_html": "<p>No caminho de Emaús (Lucas 24:27), Jesus mostrou como <em>começando por Moisés e por todos os profetas</em>, toda a Escritura converge para o sofrimento e a glória do Messias.</p>",
    },
    {
        "slug": "reino-de-deus-e-escatologia",
        "title": "Reino de Deus, Volta de Cristo e Nova Criação",
        "category": "Esperança e Profecia",
        "summary": "A esperança cristã na consumação do Reino, na ressurreição dos mortos e nos novos céus e nova terra onde habita a justiça.",
        "keywords": "reino de deus escatologia apocalipse volta de cristo eternidade céu nova jerusalém ressurreição juízo",
        "key_verses": [
            {"book_id": 66, "chapter": 21, "verse": 1},
            {"book_id": 66, "chapter": 21, "verse": 4},
            {"book_id": 43, "chapter": 14, "verse": 2},
            {"book_id": 52, "chapter": 4, "verse": 16},
            {"book_id": 46, "chapter": 15, "verse": 54},
            {"book_id": 27, "chapter": 7, "verse": 14},
        ],
        "study_notes_html": "<p>A escatologia bíblica não termina com fuga da criação, mas com sua redenção plena: em Apocalipse 21, a Nova Jerusalém desce do céu e o tabernáculo de Deus passa a habitar definitivamente com a humanidade.</p>",
    },
    {
        "slug": "escritura-e-revelacao",
        "title": "A Palavra de Deus e a Inspiração das Escrituras",
        "category": "Doutrina e Teologia",
        "summary": "A natureza, autoridade, suficiência e poder transformador das Sagradas Escrituras para ensino, correção e edificação.",
        "keywords": "bíblia escritura palavra de deus inspiração verdade lâmpada luz meditação lei testemunho",
        "key_verses": [
            {"book_id": 55, "chapter": 3, "verse": 16},
            {"book_id": 19, "chapter": 119, "verse": 105},
            {"book_id": 58, "chapter": 4, "verse": 12},
            {"book_id": 23, "chapter": 40, "verse": 8},
            {"book_id": 61, "chapter": 1, "verse": 21},
            {"book_id": 6, "chapter": 1, "verse": 8},
        ],
        "study_notes_html": "<p>Em 2 Timóteo 3:16, Paulo emprega o adjetivo <strong>θεόπνευστος (theópneustos)</strong> — literalmente <em>soprada por Deus</em> — destacando a origem divina e a utilidade prática de toda a Escritura.</p>",
    },
]

LEXICON_ENTRIES: list[dict[str, Any]] = [
    {"strong_code": "H430", "lemma": "אֱלֹהִים", "transliteration": "ʾĕlōhîm", "language": "hebrew", "pos": "Substantivo Masculino (Plural de Majestade)", "gloss_pt": "Deus, Criador, Supremo", "definition_pt": "Nome divino usado em Gênesis 1:1 que destaca a transcendência, majestade e poder criador de Deus sobre todo o cosmos.", "occurrences": 2600, "sample_verses": [{"book_id": 1, "chapter": 1, "verse": 1}, {"book_id": 19, "chapter": 46, "verse": 1}]},
    {"strong_code": "H3068", "lemma": "יְהֹוָה", "transliteration": "YHWH (Yahweh)", "language": "hebrew", "pos": "Nome Próprio Divino", "gloss_pt": "SENHOR (o Eterno que É)", "definition_pt": "O Tetragrama sagrado, nome pessoal e pactual de Deus revelado a Moisés em Êxodo 3:14 ('Eu Sou o que Sou'). Na ARC 1911 aparece frequentemente grafado como SENHOR ou JEHOVAH.", "occurrences": 6519, "sample_verses": [{"book_id": 2, "chapter": 3, "verse": 14}, {"book_id": 19, "chapter": 23, "verse": 1}]},
    {"strong_code": "H1254", "lemma": "בָּרָא", "transliteration": "bārāʾ", "language": "hebrew", "pos": "Verbo", "gloss_pt": "criar, trazer à existência", "definition_pt": "Verbo exclusivo da ação criadora de Deus no Antigo Testamento, empregado tanto na criação do universo (Gn 1:1) quanto na renovação do coração humano (Sl 51:10).", "occurrences": 54, "sample_verses": [{"book_id": 1, "chapter": 1, "verse": 1}, {"book_id": 19, "chapter": 51, "verse": 10}]},
    {"strong_code": "H7307", "lemma": "רוּחַ", "transliteration": "rûaḥ", "language": "hebrew", "pos": "Substantivo Feminino", "gloss_pt": "Espírito, sopro, vento", "definition_pt": "Designa o Espírito de Deus que pairava sobre as águas na criação, o sopro de vida e a ação profética e capacitadora de Deus.", "occurrences": 378, "sample_verses": [{"book_id": 1, "chapter": 1, "verse": 2}, {"book_id": 29, "chapter": 2, "verse": 28}]},
    {"strong_code": "H2617", "lemma": "חֶסֶד", "transliteration": "ḥesed", "language": "hebrew", "pos": "Substantivo Masculino", "gloss_pt": "misericórdia, amor leal, benignidade", "definition_pt": "Amor fiel, constante e pactual de Deus para com o seu povo — combina graça, lealdade e compaixão prática.", "occurrences": 248, "sample_verses": [{"book_id": 19, "chapter": 23, "verse": 6}, {"book_id": 25, "chapter": 3, "verse": 22}]},
    {"strong_code": "H7965", "lemma": "שָׁלוֹם", "transliteration": "šālôm", "language": "hebrew", "pos": "Substantivo Masculino", "gloss_pt": "paz, plenitude, integridade", "definition_pt": "Mais do que ausência de guerra, expressa harmonia total, bem-estar, integridade e reconciliação com Deus e com o próximo.", "occurrences": 237, "sample_verses": [{"book_id": 4, "chapter": 6, "verse": 26}, {"book_id": 23, "chapter": 9, "verse": 6}]},
    {"strong_code": "H1285", "lemma": "בְּרִית", "transliteration": "bĕrît", "language": "hebrew", "pos": "Substantivo Feminino", "gloss_pt": "aliança, pacto, concerto", "definition_pt": "Compromisso solene firmado por Deus com Noé, Abraão, Israel e Davi, culminando na Nova Aliança anunciada em Jeremias 31.", "occurrences": 286, "sample_verses": [{"book_id": 1, "chapter": 9, "verse": 13}, {"book_id": 24, "chapter": 31, "verse": 31}]},
    {"strong_code": "H8451", "lemma": "תּוֹרָה", "transliteration": "tôrâ", "language": "hebrew", "pos": "Substantivo Feminino", "gloss_pt": "lei, instrução, ensino", "definition_pt": "Instrução amorosa e direção divina para a vida pactual; também designa os cinco livros de Moisés (Pentateuco).", "occurrences": 220, "sample_verses": [{"book_id": 19, "chapter": 1, "verse": 2}, {"book_id": 19, "chapter": 119, "verse": 105}]},
    {"strong_code": "H530", "lemma": "אֱמוּנָה", "transliteration": "ʾĕmûnâ", "language": "hebrew", "pos": "Substantivo Feminino", "gloss_pt": "fidelidade, firmeza, fé", "definition_pt": "Estabilidade, confiabilidade e constância moral; em Habacuque 2:4 expressa a fé perseverante pela qual o justo vive.", "occurrences": 49, "sample_verses": [{"book_id": 35, "chapter": 2, "verse": 4}, {"book_id": 25, "chapter": 3, "verse": 23}]},
    {"strong_code": "H1697", "lemma": "דָּבָר", "transliteration": "dābār", "language": "hebrew", "pos": "Substantivo Masculino", "gloss_pt": "palavra, assunto, acontecimento", "definition_pt": "A palavra falada eficaz e criadora; na visão hebraica, a palavra de Deus não é som vazio, mas ato histórico que se cumpre.", "occurrences": 1441, "sample_verses": [{"book_id": 19, "chapter": 33, "verse": 6}, {"book_id": 23, "chapter": 40, "verse": 8}]},
    {"strong_code": "H5315", "lemma": "נֶפֶשׁ", "transliteration": "nepeš", "language": "hebrew", "pos": "Substantivo Feminino", "gloss_pt": "alma, ser vivente, vida", "definition_pt": "A pessoa inteira enquanto ser vivo e desejante; expressa o âmago da existência humana em comunhão com Deus.", "occurrences": 754, "sample_verses": [{"book_id": 1, "chapter": 2, "verse": 7}, {"book_id": 19, "chapter": 42, "verse": 1}]},
    {"strong_code": "H6666", "lemma": "צְדָקָה", "transliteration": "ṣĕdāqâ", "language": "hebrew", "pos": "Substantivo Feminino", "gloss_pt": "justiça, retidão", "definition_pt": "Conformidade fiel com o caráter santo de Deus e com os compromissos da aliança; frequentemente ligada à salvação e misericórdia.", "occurrences": 157, "sample_verses": [{"book_id": 1, "chapter": 15, "verse": 6}, {"book_id": 23, "chapter": 61, "verse": 10}]},
    {"strong_code": "G3056", "lemma": "λόγος", "transliteration": "lógos", "language": "greek", "pos": "Substantivo Masculino", "gloss_pt": "Verbo, Palavra, Razão Divina", "definition_pt": "Em João 1:1, designa a segunda pessoa da Trindade — o Verbo eterno que estava com Deus, era Deus e se fez carne para habitar entre nós.", "occurrences": 330, "sample_verses": [{"book_id": 43, "chapter": 1, "verse": 1}, {"book_id": 43, "chapter": 1, "verse": 14}]},
    {"strong_code": "G2316", "lemma": "θεός", "transliteration": "theós", "language": "greek", "pos": "Substantivo Masculino", "gloss_pt": "Deus", "definition_pt": "Termo padrão do Novo Testamento e da Septuaginta para o único Deus vivo e verdadeiro, Pai de nosso Senhor Jesus Cristo.", "occurrences": 1317, "sample_verses": [{"book_id": 43, "chapter": 1, "verse": 1}, {"book_id": 43, "chapter": 3, "verse": 16}]},
    {"strong_code": "G26", "lemma": "ἀγάπη", "transliteration": "agápē", "language": "greek", "pos": "Substantivo Feminino", "gloss_pt": "amor, caridade", "definition_pt": "Amor deliberado, sacrificial e incondicional, cuja definição suprema é a entrega de Cristo na cruz e o caráter essencial de Deus (1Jo 4:8).", "occurrences": 116, "sample_verses": [{"book_id": 46, "chapter": 13, "verse": 4}, {"book_id": 62, "chapter": 4, "verse": 8}]},
    {"strong_code": "G5485", "lemma": "χάρις", "transliteration": "cháris", "language": "greek", "pos": "Substantivo Feminino", "gloss_pt": "graça, favor imerecido", "definition_pt": "Dádiva gratuita e soberana de Deus ao pecador, fundamento da justificação e força capacitadora da vida cristã.", "occurrences": 155, "sample_verses": [{"book_id": 49, "chapter": 2, "verse": 8}, {"book_id": 43, "chapter": 1, "verse": 17}]},
    {"strong_code": "G4102", "lemma": "πίστις", "transliteration": "pístis", "language": "greek", "pos": "Substantivo Feminino", "gloss_pt": "fé, confiança, fidelidade", "definition_pt": "Confiança plena e entrega pessoal a Cristo e às suas promessas; meio pelo qual o crente recebe a justiça de Deus.", "occurrences": 243, "sample_verses": [{"book_id": 45, "chapter": 5, "verse": 1}, {"book_id": 58, "chapter": 11, "verse": 1}]},
    {"strong_code": "G4151", "lemma": "πνεῦμα", "transliteration": "pneûma", "language": "greek", "pos": "Substantivo Neutro", "gloss_pt": "Espírito, sopro, vida", "definition_pt": "Refere-se primariamente ao Espírito Santo, Consolador e penhor da nossa herança, e também ao espírito humano.", "occurrences": 379, "sample_verses": [{"book_id": 43, "chapter": 4, "verse": 24}, {"book_id": 45, "chapter": 8, "verse": 14}]},
    {"strong_code": "G2098", "lemma": "εὐαγγέλιον", "transliteration": "euangélion", "language": "greek", "pos": "Substantivo Neutro", "gloss_pt": "evangelho, boas novas", "definition_pt": "Anúncio alegre da vitória salvífica de Deus na morte e ressurreição de Jesus Cristo, poder de Deus para salvação de todo aquele que crê.", "occurrences": 76, "sample_verses": [{"book_id": 45, "chapter": 1, "verse": 16}, {"book_id": 41, "chapter": 1, "verse": 1}]},
    {"strong_code": "G4991", "lemma": "σωτηρία", "transliteration": "sōtēría", "language": "greek", "pos": "Substantivo Feminino", "gloss_pt": "salvação, livramento, redenção", "definition_pt": "Livramento definitivo do pecado, da condenação e da morte, trazendo restauração plena à comunhão com Deus.", "occurrences": 46, "sample_verses": [{"book_id": 44, "chapter": 4, "verse": 12}, {"book_id": 45, "chapter": 1, "verse": 16}]},
    {"strong_code": "G932", "lemma": "βασιλεία", "transliteration": "basileía", "language": "greek", "pos": "Substantivo Feminino", "gloss_pt": "reino, soberania real", "definition_pt": "O governo soberano e redentor de Deus inaugurado no ministério de Jesus e aguardado em sua plenitude eterna.", "occurrences": 162, "sample_verses": [{"book_id": 40, "chapter": 6, "verse": 33}, {"book_id": 42, "chapter": 17, "verse": 21}]},
    {"strong_code": "G1343", "lemma": "δικαιοσύνη", "transliteration": "dikaiosýnē", "language": "greek", "pos": "Substantivo Feminino", "gloss_pt": "justiça, retidão", "definition_pt": "A retidão de Deus revelada no Evangelho e imputada pela fé ao crente em Cristo Jesus.", "occurrences": 92, "sample_verses": [{"book_id": 45, "chapter": 1, "verse": 17}, {"book_id": 40, "chapter": 5, "verse": 6}]},
    {"strong_code": "G1515", "lemma": "εἰρήνη", "transliteration": "eirḗnē", "language": "greek", "pos": "Substantivo Feminino", "gloss_pt": "paz, reconciliação", "definition_pt": "Correspondente grego de shalom: a paz objetiva com Deus obtida por Cristo e a serenidade interior que guarda coração e mente.", "occurrences": 92, "sample_verses": [{"book_id": 45, "chapter": 5, "verse": 1}, {"book_id": 50, "chapter": 4, "verse": 7}]},
    {"strong_code": "G1577", "lemma": "ἐκκλησία", "transliteration": "ekklēsía", "language": "greek", "pos": "Substantivo Feminino", "gloss_pt": "igreja, assembleia convocada", "definition_pt": "A comunidade dos chamados para fora pelo Evangelho — o corpo vivo de Cristo reunido em adoração e missão.", "occurrences": 114, "sample_verses": [{"book_id": 40, "chapter": 16, "verse": 18}, {"book_id": 49, "chapter": 5, "verse": 25}]},
]

STARTER_MODULES: list[dict[str, Any]] = [
    {
        "code": "COMENTARIO_EXPOSITIVO",
        "title": "Comentário Expositivo Clássico (Base Livre)",
        "module_type": "commentary",
        "lang": "por",
        "author": "Compilação Editorial de Domínio Público",
        "description": "Notas expositivas, contexto histórico-gramatical e conexões teológicas para passagens centrais das Escrituras.",
        "license": "CC0 / Livre",
        "entries": [
            {
                "title": "Gênesis 1:1 — O Princípio Soberano",
                "book_id": 1, "chapter": 1, "verse_start": 1, "verse_end": 2,
                "content_html": "<p><strong>No princípio criou Deus:</strong> A primeira frase das Escrituras estabelece de imediato a eternidade de Deus e a dependência absoluta de todo o universo criado. O verbo <em>bará</em> indica criação originária, sem matéria preexistente eterna. O Espírito de Deus (<em>Ruach Elohim</em>) movendo-se sobre as águas prepara a ordem e a vida que virão pela Palavra falada.</p>",
                "tags": "criação,gênesis,princípio,soberania,espírito santo",
            },
            {
                "title": "Gênesis 1:3 — A Luz pela Palavra",
                "book_id": 1, "chapter": 1, "verse_start": 3, "verse_end": 5,
                "content_html": "<p><strong>Haja luz:</strong> Deus cria por decreto verbal — <em>disse Deus</em>. Em 2 Coríntios 4:6, o apóstolo Paulo aplica esta mesma luz criadora à iluminação espiritual do coração humano no conhecimento da glória de Deus na face de Cristo.</p>",
                "tags": "luz,criação,palavra,iluminação",
            },
            {
                "title": "Gênesis 1:26-27 — A Imagem de Deus (Imago Dei)",
                "book_id": 1, "chapter": 1, "verse_start": 26, "verse_end": 28,
                "content_html": "<p><strong>Façamos o homem à nossa imagem:</strong> Diferente de todas as criaturas anteriores, a humanidade — homem e mulher igualmente — recebe a dignidade de portar a imagem e semelhança de Deus, capacitada para comunhão moral, vocação criativa e mordomia responsável da criação.</p>",
                "tags": "imagem de deus,humanidade,criação,vocação,família",
            },
            {
                "title": "Salmos 23:1-6 — O Senhor é o Meu Pastor",
                "book_id": 19, "chapter": 23, "verse_start": 1, "verse_end": 6,
                "content_html": "<p><strong>Nada me faltará:</strong> Davi, que conhecia na pele o cuidado vigilante de um pastor pelas ovelhas, celebra a provisão, a direção pelas veredas da justiça e a presença consoladora no vale da sombra da morte. Observe a mudança de pronome no v. 4: de <em>Ele</em> para <em>Tu estás comigo</em> — na hora mais escura, a fé se torna diálogo íntimo.</p>",
                "tags": "pastor,consolo,aflição,provisão,confiança,salmos",
            },
            {
                "title": "Isaías 53:4-6 — O Servo Sofredor",
                "book_id": 23, "chapter": 53, "verse_start": 4, "verse_end": 6,
                "content_html": "<p><strong>Verdadeiramente ele tomou sobre si as nossas enfermidades:</strong> O quarto cântico do Servo anuncia com clareza impressionante a substituição vicária do Messias. O castigo que nos traz a paz (<em>shalom</em>) caiu sobre ele, antecipando a obra redentora da cruz citada em 1 Pedro 2:24.</p>",
                "tags": "messias,profecia,expiação,cruz,salvação,graça",
            },
            {
                "title": "Mateus 5:3-10 — As Bem-Aventuranças do Reino",
                "book_id": 40, "chapter": 5, "verse_start": 3, "verse_end": 10,
                "content_html": "<p><strong>Bem-aventurados os pobres de espírito:</strong> No Sermão do Monte, Jesus inverte os valores do mundo. A pobreza de espírito não é baixa autoestima, mas o reconhecimento humilde de nossa total dependência da graça divina — porta de entrada para o Reino dos céus.</p>",
                "tags": "reino de deus,humildade,sermão do monte,caráter,justiça",
            },
            {
                "title": "João 1:1-5 — O Prólogo do Verbo Eterno",
                "book_id": 43, "chapter": 1, "verse_start": 1, "verse_end": 5,
                "content_html": "<p><strong>No princípio era o Verbo (ὁ λόγος):</strong> João abre seu Evangelho ecoando Gênesis 1:1. Três verdades são afirmadas em sequência cristalina: (1) <em>era</em> — preexistência eterna antes da criação; (2) <em>estava com Deus</em> — comunhão pessoal distinta com o Pai; (3) <em>era Deus</em> — plena divindade compartilhada. A luz que brilha nas trevas jamais é vencida por elas.</p>",
                "tags": "logos,verbo,cristologia,trindade,luz,criação",
            },
            {
                "title": "João 1:14 — O Verbo se Fez Carne",
                "book_id": 43, "chapter": 1, "verse_start": 14, "verse_end": 18,
                "content_html": "<p><strong>Habitou entre nós:</strong> O verbo grego <em>eskēnōsen</em> significa literalmente <em>armou sua tenda / tabernaculou entre nós</em>, evocando a presença gloriosa de Deus no Tabernáculo do deserto (Êx 40:34). Em Cristo, a glória divina se faz próxima, cheia de graça e de verdade.</p>",
                "tags": "encarnação,tabernáculo,graça,verdade,cristo",
            },
            {
                "title": "João 3:16 — O Coração do Evangelho",
                "book_id": 43, "chapter": 3, "verse_start": 16, "verse_end": 17,
                "content_html": "<p><strong>Porque Deus amou o mundo de tal maneira:</strong> A salvação nasce do amor (<em>agápē</em>) do Pai e se concretiza na entrega do Filho Unigênito. Crer não é mera concordância intelectual, mas entrega confiante que transfere o ser humano da morte para a vida eterna.</p>",
                "tags": "amor,salvação,graça,evangelho,fé,vida eterna",
            },
            {
                "title": "Romanos 3:23-24 — Justificação Gratuita",
                "book_id": 45, "chapter": 3, "verse_start": 23, "verse_end": 25,
                "content_html": "<p><strong>Sendo justificados gratuitamente pela sua graça:</strong> Após demonstrar a universalidade do pecado humano (v. 23), Paulo apresenta o eixo da teologia da Reforma e do Evangelho: a declaração de justiça concedida como dom gratuito mediante a redenção em Cristo Jesus.</p>",
                "tags": "justificação,graça,pecado,redenção,salvação",
            },
            {
                "title": "Romanos 8:1 e 8:28 — Nenhuma Condenação e Providência",
                "book_id": 45, "chapter": 8, "verse_start": 1, "verse_end": 28,
                "content_html": "<p><strong>Nenhuma condenação há para os que estão em Cristo:</strong> Romanos 8 é o cume da segurança cristã. Guiados pelo Espírito Santo (v. 14) e sustentados pela soberana providência (v. 28), nada pode separar os filhos de Deus do amor revelado em Cristo.</p>",
                "tags": "espírito santo,segurança,consolo,providência,salvação",
            },
            {
                "title": "1 Coríntios 13:4-13 — A Excelência do Amor",
                "book_id": 46, "chapter": 13, "verse_start": 4, "verse_end": 13,
                "content_html": "<p><strong>A caridade é sofredora, é benigna:</strong> Paulo define o amor não por sentimentos passageiros, mas por quinze verbos concretos de paciência, serviço e verdade. Enquanto dons transitórios cessarão na eternidade, o amor permanece para sempre como reflexo do próprio Deus.</p>",
                "tags": "amor,caridade,comunhão,igreja,ética cristã",
            },
            {
                "title": "Efésios 2:8-10 — Salvos pela Graça para Boas Obras",
                "book_id": 49, "chapter": 2, "verse_start": 8, "verse_end": 10,
                "content_html": "<p><strong>Pela graça sois salvos, por meio da fé:</strong> As boas obras nunca são a raiz da salvação (para que ninguém se glorie), mas são o fruto necessário dela — somos feitura (<em>poiēma</em>, obra de arte) de Deus criados em Cristo Jesus para praticá-las.</p>",
                "tags": "graça,fé,salvação,obras,vocação",
            },
            {
                "title": "Filipenses 4:6-7 — Paz que Excede Todo Entendimento",
                "book_id": 50, "chapter": 4, "verse_start": 6, "verse_end": 7,
                "content_html": "<p><strong>Não estejais inquietos por coisa alguma:</strong> O termo <em>guardará</em> (v. 7) pertence ao vocabulário militar de uma guarnição que protege uma cidadela. Quando entregamos nossas ansiedades em oração com gratidão, a paz de Deus monta guarda sobre mente e coração.</p>",
                "tags": "oração,paz,ansiedade,consolo,gratidão",
            },
            {
                "title": "Hebreus 11:1 — A Substância da Fé",
                "book_id": 58, "chapter": 11, "verse_start": 1, "verse_end": 3,
                "content_html": "<p><strong>O firme fundamento das coisas que se esperam:</strong> A palavra grega <em>hypóstasis</em> era usada em papiros antigos para documentos de escritura e garantia legal. A fé é a certeza presente de realidades futuras ancoradas na fidelidade de Deus.</p>",
                "tags": "fé,esperança,confiança,perseverança",
            },
            {
                "title": "Apocalipse 21:1-4 — Novos Céus e Nova Terra",
                "book_id": 66, "chapter": 21, "verse_start": 1, "verse_end": 4,
                "content_html": "<p><strong>E Deus limpará de seus olhos toda a lágrima:</strong> A Bíblia fecha o arco iniciado em Gênesis 1-2. A comunhão perdida no Éden é plenamente restaurada numa cidade-jardim eterna, onde morte, pranto e dor deixam de existir para sempre.</p>",
                "tags": "escatologia,nova criação,esperança,consolo,reino de deus",
            },
        ],
    },
    {
        "code": "DICIONARIO_TEOLOGICO",
        "title": "Dicionário Bíblico-Teológico Essencial",
        "module_type": "dictionary",
        "lang": "por",
        "author": "Projeto Escrituras (Domínio Público)",
        "description": "Verbetes objetivos de teologia bíblica, história e hermenêutica para consulta rápida durante a leitura.",
        "license": "CC0 / Livre",
        "entries": [
            {"title": "Aliança (Pacto / Concerto)", "content_html": "<p>Acordo solene estabelecido por iniciativa de Deus com seres humanos, definindo promessas, responsabilidades e sinais visíveis (arco-íris com Noé, circuncisão com Abraão, sábado no Sinai, cálice da Nova Aliança em Cristo).</p>", "tags": "aliança,pacto,concerto,teologia"},
            {"title": "Cânon Bíblico", "content_html": "<p>Do grego <em>kanōn</em> (régua ou padrão de medida). Designa o conjunto dos 66 livros reconhecidos como divinamente inspirados e normativos para a fé e prática cristã: 39 no Antigo Testamento e 27 no Novo Testamento.</p>", "tags": "cânon,escritura,bíblia,inspiração"},
            {"title": "Encarnação", "content_html": "<p>Doutrina central do Cristianismo segundo a qual o Filho eterno de Deus assumiu plenamente a natureza humana sem deixar de ser Deus (Jo 1:14; Fp 2:6-8), a fim de revelar o Pai e consumar a redenção.</p>", "tags": "encarnação,cristologia,logos,verbo"},
            {"title": "Escatologia", "content_html": "<p>Estudo das últimas coisas segundo as Escrituras: a consumação do Reino de Deus, o retorno de Cristo, a ressurreição, o juízo final e a renovação de toda a criação (Ap 21-22).</p>", "tags": "escatologia,profecia,apocalipse,reino de deus"},
            {"title": "Exegese e Hermenêutica", "content_html": "<p><strong>Hermenêutica</strong> é a ciência e a arte dos princípios de interpretação bíblica; <strong>Exegese</strong> é a aplicação prática desses princípios para extrair o significado pretendido pelo autor bíblico em seu contexto histórico, literário e teológico.</p>", "tags": "exegese,hermenêutica,estudo bíblico,interpretação"},
            {"title": "Expiação", "content_html": "<p>Obra redentora pela qual o pecado é coberto, perdoado e reconciliado com Deus. Prefigurada nos sacrifícios do Levítico (especialmente o Dia da Expiação, Lv 16) e cumprida definitivamente uma vez por todas na cruz de Cristo (Hb 9:12).</p>", "tags": "expiação,salvação,cruz,sacrifício,perdão"},
            {"title": "Justificação pela Fé", "content_html": "<p>Ato gracioso e forense pelo qual Deus declara justo o pecador que confia em Jesus Cristo, imputando-lhe a justiça de Cristo e perdoando seus pecados (Rm 3:24-28; Gl 2:16).</p>", "tags": "justificação,fé,graça,salvação"},
            {"title": "Pentateuco (Torá)", "content_html": "<p>Os cinco primeiros livros da Bíblia — Gênesis, Êxodo, Levítico, Números e Deuteronômio — que narram a criação, os patriarcas, a libertação do Egito e a aliança do Sinai.</p>", "tags": "pentateuco,torá,moisês,antigo testamento"},
            {"title": "Santificação", "content_html": "<p>Processo contínuo operado pelo Espírito Santo pelo qual o crente é separado para Deus e progressivamente conformado ao caráter de Cristo em pensamentos, afetos e ações (1Ts 4:3; Gl 5:22).</p>", "tags": "santificação,espírito santo,vida cristã,caráter"},
            {"title": "Tabernáculo", "content_html": "<p>Santuário portátil construído conforme o modelo mostrado a Moisés no monte Sinai (Êx 25-40), simbolizando a habitação de Deus no meio do seu povo e apontando tipologicamente para Cristo (Jo 1:14).</p>", "tags": "tabernáculo,adoração,êxodo,presença de deus"},
        ],
    },
    {
        "code": "GUIA_ESTUDO_BIBLICO",
        "title": "Manual Prático de Estudo e Hermenêutica Bíblica",
        "module_type": "book",
        "lang": "por",
        "author": "Sola Scriptura (Material Aberto)",
        "description": "Guia passo a passo para aprofundar a leitura bíblica usando referências cruzadas, contexto literário e pesquisa temática.",
        "license": "Domínio Público / Livre",
        "entries": [
            {
                "title": "Capítulo 1 — Observação, Interpretação e Aplicação",
                "content_html": "<p>Todo estudo bíblico sólido caminha em três etapas inseparáveis:</p><ol><li><strong>Observação (O que o texto diz?):</strong> Leia o capítulo inteiro, identifique palavras repetidas, conectivos lógicos (<em>portanto, porque, mas</em>) e note quem fala a quem.</li><li><strong>Interpretação (O que o texto significava?):</strong> Considere o contexto histórico, o gênero literário e compare Escritura com Escritura usando as referências cruzadas.</li><li><strong>Aplicação (Como isso transforma minha vida hoje?):</strong> Identifique princípios teológicos permanentes que geram fé, arrependimento, adoração e obediência prática.</li></ol>",
                "tags": "estudo bíblico,hermenêutica,método indutivo,leitura",
            },
            {
                "title": "Capítulo 2 — A Escritura Interpreta a Própria Escritura",
                "content_html": "<p>Um dos princípios mais fecundos da tradição cristã (<em>analogia fidei</em>) é permitir que passagens claras iluminem passagens mais densas. Na edição <strong>Almeida Revista e Corrigida 1911</strong> incluída nesta plataforma, você dispõe de mais de <strong>50 mil referências cruzadas</strong> integradas versículo a versículo para traçar essa teia de conexões entre Antigo e Novo Testamentos.</p>",
                "tags": "referências cruzadas,interpretação,arc1911,teologia bíblica",
            },
            {
                "title": "Capítulo 3 — Da Exegese à Pregação Expositiva",
                "content_html": "<p>Na tradição da pregação expositiva histórico-gramatical, o pregador submete sua estrutura à própria forma literária e intenção original da perícope bíblica:</p><ul><li><strong>Unidade da Perícope:</strong> Respeite os limites naturais do parágrafo ou narrativa escolhida.</li><li><strong>Ideia Central:</strong> Sintetize o argumento do autor inspirado em uma única frase clara e memorável.</li><li><strong>Foco Cristocêntrico e Aplicação:</strong> Conecte organicamente o texto à obra redentora de Cristo e traduza a doutrina em obediência concreta no cotidiano da igreja.</li></ul>",
                "tags": "homilética,pregação expositiva,exegese,sermão,cristocêntrico",
            },
        ],
    },
    {
        "code": "MANUAL_PREGACAO_EXPOSITIVA",
        "title": "Manual de Pregação Expositiva",
        "module_type": "book",
        "lang": "por",
        "author": "Sola Scriptura — Formação Ministerial",
        "description": "Roteiro prático em 7 etapas, gêneros literários, 11 elementos essenciais e modelos expositivos completos (Jonas 1 e Rute 1).",
        "license": "Domínio Público / Livre",
        "entries": [
            {
                "title": "Parte 1 — O que é Pregação Expositiva e os 7 Passos da Preparação",
                "content_html": "<p>A <strong>pregação expositiva</strong> submete o assunto, as divisões principais e a aplicação da mensagem ao sentido original de uma unidade bíblica (perícope). O preparo caminha em 7 passos: (1) Delimitação da perícope e leitura orante; (2) Contexto histórico-literário e gênero; (3) Exegese histórico-gramatical e palavras-chave; (4) Formulação da Ideia Central (Assunto + Complemento); (5) Ponte cristocêntrica legítima; (6) Estruturação orgânica do esboço; (7) Aplicação contextual e entrega pastoral no púlpito.</p>",
                "tags": "manual,pregação expositiva,homilética,ideia central,exegese,perícope",
            },
            {
                "title": "Parte 2 — Os 11 Elementos Essenciais do Sermão Expositivo",
                "content_html": "<p>Todo sermão expositivo sólido integra onze pilares práticos: 1. Oração e dependência espiritual; 2. Leitura pública clara; 3. Delimitação fiel da perícope; 4. Contexto histórico-literário; 5. Precisão gramatical e lexical; 6. Ideia central única; 7. Divisões orgânicas nascidas do texto; 8. Ponte cristocêntrica; 9. Ilustrações pertinentes; 10. Aplicação concreta; 11. Conclusão e apelo pastoral.</p>",
                "tags": "11 elementos,sermão expositivo,homilética,púlpito,checklist",
            },
            {
                "title": "Parte 3 — Modelo Expositivo Comentado: Jonas 1:1-17",
                "book_id": 32, "chapter": 1, "verse_start": 1, "verse_end": 17,
                "content_html": "<p><strong>Ideia Central:</strong> Mesmo quando fugimos da vontade de Deus, Sua soberania amorosa intercepta nossa rebeldia com tempestades redentoras para revelar Sua misericórdia às nações e nos conduzir ao arrependimento. <strong>Divisões:</strong> I. A tempestade como instrumento de graça (vv. 4-10); II. O poder missionário que alcança os distantes (vv. 11-16); III. Do peixe preparado ao Maior que Jonas (v. 17; Mt 12:40).</p>",
                "tags": "jonas,modelo expositivo,narrativa,soberania,missão,graça",
            },
            {
                "title": "Parte 4 — Modelo Expositivo Comentado: Rute 1:1-22",
                "book_id": 8, "chapter": 1, "verse_start": 1, "verse_end": 22,
                "content_html": "<p><strong>Ideia Central:</strong> Nos dias mais sombrios de luto e escassez, Deus tece silenciosamente Sua providência redentora por meio da lealdade pactual (<em>chesed</em>), trazendo esperança e pão à casa vazia. <strong>Divisões:</strong> I. A visita silenciosa de Deus (vv. 6-14); II. O amor leal que rompe fronteiras (vv. 15-18); III. De Mara à colheita: a semente do Redentor (vv. 19-22).</p>",
                "tags": "rute,modelo expositivo,providência,redentor,chesed,narrativa",
            },
        ],
    },
]


def seed_books(db_path: Path | None = None) -> int:
    init_db(db_path)
    with db_session(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO books (id, name_pt, abbrev_pt, name_en, testament, category_pt, chapters)
            VALUES (:id, :name_pt, :abbrev_pt, :name_en, :testament, :category_pt, :chapters)
            ON CONFLICT(id) DO UPDATE SET
                name_pt=excluded.name_pt,
                abbrev_pt=excluded.abbrev_pt,
                name_en=excluded.name_en,
                testament=excluded.testament,
                category_pt=excluded.category_pt,
                chapters=excluded.chapters
            """,
            BIBLE_BOOKS,
        )
    return len(BIBLE_BOOKS)


def seed_topics(db_path: Path | None = None) -> int:
    init_db(db_path)
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM topics")
        conn.execute("DELETE FROM topics_fts")
        for topic in CURATED_TOPICS:
            cur = conn.execute(
                """
                INSERT INTO topics (slug, title, category, summary, keywords, key_verses_json, study_notes_html)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    topic["slug"],
                    topic["title"],
                    topic["category"],
                    topic["summary"],
                    topic["keywords"],
                    json.dumps(topic["key_verses"], ensure_ascii=False),
                    topic["study_notes_html"],
                ),
            )
            conn.execute(
                """
                INSERT INTO topics_fts (title, category, summary, keywords, topic_id)
                VALUES (?, ?, ?, ?, ?)
                """,
                (topic["title"], topic["category"], topic["summary"], topic["keywords"], cur.lastrowid),
            )
    return len(CURATED_TOPICS)


def seed_lexicon(db_path: Path | None = None) -> int:
    init_db(db_path)
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM lexicon")
        conn.execute("DELETE FROM lexicon_fts")
        for item in LEXICON_ENTRIES:
            cur = conn.execute(
                """
                INSERT INTO lexicon
                    (strong_code, lemma, transliteration, language, pos, gloss_pt, definition_pt, occurrences, sample_verses_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["strong_code"],
                    item["lemma"],
                    item["transliteration"],
                    item["language"],
                    item["pos"],
                    item["gloss_pt"],
                    item["definition_pt"],
                    item["occurrences"],
                    json.dumps(item["sample_verses"], ensure_ascii=False),
                ),
            )
            conn.execute(
                """
                INSERT INTO lexicon_fts (strong_code, lemma, transliteration, gloss_pt, definition_pt, lexicon_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    item["strong_code"],
                    item["lemma"],
                    item["transliteration"],
                    item["gloss_pt"],
                    item["definition_pt"],
                    cur.lastrowid,
                ),
            )
    return len(LEXICON_ENTRIES)


def seed_starter_modules(db_path: Path | None = None) -> int:
    import re
    import html as html_lib

    init_db(db_path)
    with db_session(db_path) as conn:
        for mod in STARTER_MODULES:
            conn.execute(
                """
                INSERT INTO modules (code, title, module_type, lang, author, description, license, source_file, entry_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(code) DO UPDATE SET
                    title=excluded.title,
                    module_type=excluded.module_type,
                    author=excluded.author,
                    description=excluded.description,
                    license=excluded.license,
                    entry_count=excluded.entry_count
                """,
                (
                    mod["code"],
                    mod["title"],
                    mod["module_type"],
                    mod["lang"],
                    mod["author"],
                    mod["description"],
                    mod["license"],
                    "seed_data.py",
                    len(mod["entries"]),
                ),
            )
            conn.execute("DELETE FROM module_entries WHERE module_code = ?", (mod["code"],))
            conn.execute("DELETE FROM module_entries_fts WHERE module_code = ?", (mod["code"],))
            for entry in mod["entries"]:
                plain = html_lib.unescape(re.sub(r"<[^>]+>", " ", entry["content_html"]))
                plain = re.sub(r"\s+", " ", plain).strip()
                cur = conn.execute(
                    """
                    INSERT INTO module_entries
                        (module_code, title, book_id, chapter, verse_start, verse_end, content_html, content_plain, tags)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        mod["code"],
                        entry["title"],
                        entry.get("book_id"),
                        entry.get("chapter"),
                        entry.get("verse_start"),
                        entry.get("verse_end"),
                        entry["content_html"],
                        plain,
                        entry.get("tags", ""),
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO module_entries_fts (title, content_plain, tags, entry_id, module_code)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (entry["title"], plain, entry.get("tags", ""), cur.lastrowid, mod["code"]),
                )
    return len(STARTER_MODULES)


def seed_all_reference_data(db_path: Path | None = None) -> dict[str, int]:
    return {
        "books": seed_books(db_path),
        "topics": seed_topics(db_path),
        "lexicon": seed_lexicon(db_path),
        "modules": seed_starter_modules(db_path),
    }
