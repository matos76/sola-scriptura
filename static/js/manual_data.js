/**
 * Manual de Pregação Expositiva — Conteúdo Editorial Original do Sola Scriptura.
 * Roteiro completo em 7 etapas, quadro de gêneros literários, 11 elementos essenciais
 * e 2 modelos expositivos completos (Jonas 1 e Rute 1) carregáveis na Oficina de Sermões.
 */

export const EXPOSITORY_MANUAL = {
  title: 'Manual de Pregação Expositiva',
  subtitle: 'Da Perícope ao Púlpito: Método Histórico-Gramatical, Ideia Central, Ponte Cristocêntrica e Aplicação Pastoral',
  intro:
    'A pregação expositiva não é apenas um estilo retórico entre outros — é o compromisso teológico de submeter o púlpito ao sentido pretendido pelo autor inspirado em uma unidade bíblica específica. Quando o texto governa o assunto, as divisões e a aplicação da mensagem, a congregação ouve a voz de Deus nas Escrituras, e não apenas opiniões humanas ilustradas por versículos soltos.',

  comparison: [
    {
      type: 'Pregação Expositiva',
      textRole: 'O texto (uma perícope completa) determina o tema, a estrutura das divisões e a aplicação.',
      strength: 'Fidelidade máxima à intenção original; alimenta a igreja com todo o conselho de Deus.',
      caution: 'Exige disciplina exegética prévia para não virar uma aula fria sem aplicação pastoral.',
    },
    {
      type: 'Pregação Textual',
      textRole: 'Um versículo curto (1 a 3 versículos) fornece as divisões a partir de suas cláusulas principais.',
      strength: 'Excelente para versículos-síntese e meditações breves com foco memorável.',
      caution: 'Risco de perder o fluxo argumentativo maior do capítulo se não observar o contexto.',
    },
    {
      type: 'Pregação Temática',
      textRole: 'Um tema doutrinário ou pastoral orienta a escolha de diversos textos bíblicos correlatos.',
      strength: 'Útil para séries sistemáticas ou respostas a crises específicas da comunidade.',
      caution: 'Alto risco de usar versículos fora de contexto (texto-pretexto) se não houver rigor.',
    },
  ],

  steps: [
    {
      num: '01',
      title: 'Escolha da Perícope e Leitura Orante',
      summary: 'Delimite uma unidade completa de pensamento — um parágrafo, um salmo, uma parábola ou uma cena narrativa — e leia o texto repetidamente em oração antes de consultar comentários.',
      checklist: [
        'Leia a passagem em voz alta pelo menos 3 vezes (se possível, compare duas traduções no Leitor Paralelo).',
        'Leia o capítulo anterior e o posterior para perceber onde o argumento começa e termina.',
        'Anote suas primeiras perguntas, palavras repetidas, contrastes e verbos de comando.',
      ],
      tip: 'Regra de ouro: nunca recorte meio argumento. Se Paulo começa uma frase com "Portanto", descubra primeiro o que veio antes.',
    },
    {
      num: '02',
      title: 'Contexto Histórico, Literário e Gênero',
      summary: 'A Bíblia não fala no vácuo: cada livro foi escrito por um autor real, a leitores históricos concretos, usando um gênero literário específico que dita como o texto deve ser lido.',
      checklist: [
        'Identifique autor, destinatários originais, data aproximada e problema pastoral ou histórico tratado.',
        'Reconheça o gênero literário (Narrativa, Poesia, Sabedoria, Profecia, Evangelho, Epístola ou Apocalíptica).',
        'Verifique como a perícope contribui para o propósito geral do livro inteiro.',
      ],
      tip: 'Um provérbio expressa um princípio geral de sabedoria, não uma garantia mecânica; uma epístola argumenta logicamente; uma narrativa ensina mostrando ações e consequências.',
    },
    {
      num: '03',
      title: 'Exegese Histórico-Gramatical e Palavras-Chave',
      summary: 'Investigue a estrutura gramatical e o significado das palavras no seu uso bíblico real, observando conectivos lógicos e referências cruzadas.',
      checklist: [
        'Mapeie conectivos estruturais: "porque" (causa), "portanto" (conclusão), "mas" (contraste), "para que" (finalidade).',
        'Consulte os termos-chave no Léxico Hebraico e Grego para evitar anacronismos semânticos.',
        'Compare Escritura com Escritura usando as referências cruzadas integradas no Leitor.',
      ],
      tip: 'O significado de uma palavra é sempre definido pelo contexto da frase — nunca despeje todos os sentidos do dicionário em um único versículo.',
    },
    {
      num: '04',
      title: 'Formulação da Ideia Central (Proposição)',
      summary: 'Todo sermão expositivo precisa de uma espinha dorsal clara. Se você não consegue resumir a mensagem da perícope em uma única frase direta, o sermão ainda não está pronto.',
      checklist: [
        'Responda à pergunta do Assunto: "Sobre o que exatamente o autor bíblico está falando aqui?"',
        'Responda à pergunta do Complemento: "O que o texto afirma que devemos crer ou fazer a respeito desse assunto?"',
        'Una Assunto + Complemento em uma proposição curta, memorável e em linguagem contemporânea.',
      ],
      tip: 'Exemplo (Efésios 2:1-10): Assunto = como Deus salva pecadores mortos; Complemento = exclusivamente pela graça mediante a fé para andarmos em boas obras.',
    },
    {
      num: '05',
      title: 'A Ponte Cristocêntrica (Teologia Bíblica)',
      summary: 'Em Lucas 24:27, Jesus ensinou que toda a Escritura testemunha dEle. Pregar fielmente exige conectar a perícope ao centro redentor do Evangelho — sem forçar alegorias arbitrárias.',
      checklist: [
        'Verifique como o texto se relaciona com Cristo: promessa e cumprimento, tipologia legítima (ex.: sacrifício, rei, resgatador), contraste ou necessidade humana suprida na cruz.',
        'Evite moralismo vazio ("seja corajoso como Davi"): mostre como Deus age graciosamente em favor de pecadores.',
        'Mantenha o equilíbrio entre o Indicativo da Graça (o que Deus fez em Cristo) e o Imperativo Ético (como vivemos em resposta).',
      ],
      tip: 'Pergunte sempre: "Por que este texto exige a cruz e a ressurreição de Jesus para fazer pleno sentido na história da salvação?"',
    },
    {
      num: '06',
      title: 'Estruturação Orgânica do Esboço Homilético',
      summary: 'As divisões principais do sermão devem nascer dos movimentos naturais da própria perícope, com introdução envolvente, explicação clara, ilustrações sob medida e conclusão incisiva.',
      checklist: [
        'Introdução: desperte a necessidade real do ouvinte, situe a passagem e apresente a Ideia Central.',
        'Corpo (2 a 4 divisões): cada ponto cita os versículos correspondentes, explica o texto, ilustra com sobriedade e aplica à vida real.',
        'Conclusão: recapitule a verdade central, não introduza temas novos e termine com um chamado claro à fé e à obediência.',
      ],
      tip: 'Uma boa ilustração é uma janela que deixa entrar luz no texto — nunca uma pintura que distrai o ouvinte da janela.',
    },
    {
      num: '07',
      title: 'Aplicação Contextual e Entrega no Púlpito',
      summary: 'Explicar o passado sem alcançar o presente é palestra; aplicar o presente sem ancorar no texto é autoajuda. A pregação expositiva une a autoridade do texto antigo à urgência do coração humano hoje.',
      checklist: [
        'Aplique a diferentes perfis da congregação: o crente cansado, o acomodado, o enlutado, famílias e quem ainda não crê em Cristo.',
        'Revise o esboço no Modo Púlpito com cronômetro e leia em voz alta para ajustar o ritmo.',
        'Suba ao púlpito em humildade, calor pastoral e plena dependência da ação convincente do Espírito Santo.',
      ],
      tip: 'Troque aplicações genéricas ("precisamos amar mais") por passos concretos ("perdoe aquela pessoa esta semana e ore por ela pelo nome").',
    },
  ],

  genres: [
    {
      genre: 'Narrativa Histórica (Gn–Et, Atos)',
      focus: 'Deus é o protagonista oculto ou explícito; acompanhe cenário, conflito, clímax e resolução.',
      pitfall: 'Transformar personagens falhos em modelos morais perfeitos ou alegorizar detalhes geográficos.',
    },
    {
      genre: 'Poesia e Salmos (Sl, Lm)',
      focus: 'Observe o paralelismo hebraico (sinonímico, antitético, sintético), metáforas e o movimento emocional da oração.',
      pitfall: 'Interpretar linguagem poética de modo rigidamente literalista ou ignorar o gênero (lamento, louvor, realeza).',
    },
    {
      genre: 'Literatura Sapiencial (Pv, Jó, Ec)',
      focus: 'Princípios de temor do Senhor para viver com discernimento em um mundo caído.',
      pitfall: 'Tratar provérbios gerais como promessas absolutas sem exceção.',
    },
    {
      genre: 'Profecia (Is–Ml)',
      focus: 'Entenda a mensagem ao Israel histórico (chamado à aliança, juízo e restauração) e seu cumprimento messiânico.',
      pitfall: 'Ignorar o contexto histórico imediato do profeta pulando direto para especulações modernas.',
    },
    {
      genre: 'Evangelhos (Mt–Jo)',
      focus: 'Cada evangelista organiza ensinos e milagres com propósito teológico específico para revelar quem Jesus é.',
      pitfall: 'Reduzir milagres e parábolas a meras dicas de autoajuda desconectadas do Reino de Deus.',
    },
    {
      genre: 'Epístolas (Rm–Jd)',
      focus: 'Siga o raciocínio lógico parágrafo por parágrafo: fundamento doutrinário (indicativo) gera prática cristã (imperativo).',
      pitfall: 'Pregar os mandamentos éticos sem fundamentá-los antes na graça do Evangelho.',
    },
  ],

  elevenElements: [
    { id: 1, title: 'Oração e Dependência Espiritual', desc: 'Preparo do coração do pregador antes e durante o estudo da passagem.' },
    { id: 2, title: 'Leitura Pública Clara e Reverente', desc: 'A leitura do texto bíblico já é parte central do ministério da Palavra.' },
    { id: 3, title: 'Delimitação Fiel da Perícope', desc: 'Respeito à unidade literária completa em vez de frases isoladas.' },
    { id: 4, title: 'Contexto Histórico-Literário', desc: 'Situação original do autor e dos leitores iluminando o sentido da passagem.' },
    { id: 5, title: 'Precisão Exegética (Gramática e Léxico)', desc: 'Fidelidade às palavras-chave, tempos verbais e conexões lógicas.' },
    { id: 6, title: 'Ideia Central Única (Proposição)', desc: 'Uma frase clara que sintetiza o coração do texto e guia todo o sermão.' },
    { id: 7, title: 'Divisões Orgânicas Nascidas do Texto', desc: 'Pontos principais que espelham a estrutura real da passagem.' },
    { id: 8, title: 'Ponte Cristocêntrica Legítima', desc: 'Conexão orgânica com a pessoa e a obra redentora de Jesus Cristo.' },
    { id: 9, title: 'Ilustrações Sob Medida', desc: 'Imagens cotidianas ou históricas que esclarecem o texto sem ofuscá-lo.' },
    { id: 10, title: 'Aplicação Prática e Contextual', desc: 'Desdobramentos concretos para mente, afetos, família e igreja hoje.' },
    { id: 11, title: 'Conclusão e Apelo Pastoral', desc: 'Encerramento firme que chama ouvintes ao arrependimento, fé e obediência.' },
  ],

  sampleSermons: [
    {
      key: 'jonas-1',
      badge: 'Exemplo 01 · Narrativa do AT',
      title: 'A Graça Soberana que Persegue o Profeta Fugitivo',
      passage: 'Jonas 1:1-17',
      jump: { book_id: 32, chapter: 1, verse: 1 },
      theme: 'Soberania, Missão e Misericórdia de Deus',
      style: 'Expositivo',
      audience: 'Igreja Local — Culto Dominical',
      proposition: 'Mesmo quando fugimos da vontade de Deus, Sua soberania amorosa intercepta nossa rebeldia com tempestades redentoras para revelar Sua misericórdia às nações e nos conduzir ao arrependimento.',
      exegetical_basis:
        'Narrativa profética estruturada em contraste dramático: (1) vv. 1–3 o chamado soberano ("Levanta-te, vai a Nínive") contrastado com a descida progressiva de Jonas (desceu a Jope, desceu ao navio, desceu ao porão); (2) vv. 4–12 o Senhor lança um grande vento e os marinheiros pagãos temem a Deus mais que o profeta israelita; (3) vv. 13–17 o sacrifício substitutivo no mar acalma a ira e gera adoração gentílica, culminando no grande peixe preparado por Deus. Ponte cristocêntrica direta: em Mateus 12:39–41, Jesus apresenta a si mesmo como o "maior que Jonas", que desceu voluntariamente às profundezas da morte para acalmar a tempestade da ira divina em nosso lugar.',
      sections: [
        {
          id: 's-1',
          heading: 'Introdução — A Ilusão de Fugir da Presença de Deus (vv. 1–3)',
          guidance: 'Apresente o contraste entre a clareza da ordem divina e a tentativa insensata de fugir rumo a Társis.',
          content:
            'Todos nós conhecemos a tentação de obedecer a Deus apenas quando Sua vontade coincide com nossas preferências. Jonas não fugiu por falta de clareza — ele entendeu perfeitamente o chamado para pregar em Nínive, capital da temida Assíria, e decidiu comprar passagem para o extremo oposto. O texto repete o verbo "descer": quem foge de Deus sempre paga a passagem, mas nunca chega ao destino prometido pelo pecado.',
        },
        {
          id: 's-2',
          heading: 'I. A Tempestade como Instrumento de Graça (vv. 4–10)',
          guidance: 'Mostre que o vento não é acaso nem fúria cega, mas disciplina soberana de um Pai que não abandona seus filhos.',
          content:
            'O versículo 4 muda o sujeito da frase: "Mas o Senhor mandou ao mar um grande vento". A mesma mão que chamou Jonas agora bloqueia sua fuga. Observe a ironia teológica: enquanto os marinheiros pagãos oram desesperados, o profeta do Deus vivo dorme no fundo do porão. Muitas tempestades que enfrentamos não são sinal de abandono, mas a misericórdia severa de Deus nos impedindo de destruir a própria vida longe dEle.',
        },
        {
          id: 's-3',
          heading: 'II. O Poder Missionário que Alcança os Distantes (vv. 11–16)',
          guidance: 'Destaque a conversão e os votos dos marinheiros quando o mar se acalma.',
          content:
            'Apesar da resistência do profeta, Deus usa até mesmo a confissão relutante de Jonas para revelar Seu nome aos marinheiros gentios. Quando Jonas é lançado ao mar e a fúria das águas cessa imediatamente, aqueles homens "temeram ao Senhor em extremo", ofereceram sacrifícios e fizeram votos (v. 16). A missão de Deus jamais é frustrada pela fraqueza humana.',
        },
        {
          id: 's-4',
          heading: 'III. Do Peixe Preparado ao Maior que Jonas (v. 17; Mt 12:40)',
          guidance: 'Construa a ponte cristocêntrica legítima ligando o livramento de Jonas à obra redentora de Cristo.',
          content:
            'O grande peixe não foi punição final, mas o resgate inesperado preparado pelo Senhor para preservar Jonas três dias e três noites. Séculos depois, Jesus citou exatamente este episódio: Jonas foi lançado ao mar por causa do próprio pecado; Jesus, o Maior que Jonas, entregou-se voluntariamente às águas da morte por causa dos nossos pecados, para que toda tempestade de condenação fosse acalmada para sempre.',
        },
        {
          id: 's-5',
          heading: 'Conclusão & Aplicação Contextual',
          guidance: 'Chame os ouvintes a abandonar "Társis" e confiar na misericórdia de Cristo.',
          content:
            'Qual tem sido a sua "Társis" hoje — aquela área em que você sabe exatamente o que Deus pediu, mas continua adiando? Não espere a tempestade se intensificar para dobrar os joelhos. Volte-se hoje para Cristo, o Salvador que enfrentou o juízo em seu lugar, e disponibilize sua vida com compaixão para anunciar a graça de Deus até aos que parecem mais distantes.',
        },
      ],
    },
    {
      key: 'rute-1',
      badge: 'Exemplo 02 · Narrativa do AT',
      title: 'Fidelidade na Crise: A Providência Oculta de Deus',
      passage: 'Rute 1:1-22',
      jump: { book_id: 8, chapter: 1, verse: 1 },
      theme: 'Providência Divina, Aliança e Redenção',
      style: 'Expositivo',
      audience: 'Igreja Local — Culto / Estudo Expositivo',
      proposition: 'Nos dias mais sombrios de luto e escassez, Deus tece silenciosamente Sua providência redentora por meio da lealdade pactual, trazendo esperança e pão à casa vazia.',
      exegetical_basis:
        'Abertura dramática situada "nos dias em que julgavam os juízes" (tempo de crise espiritual e fome em Belém, "Casa do Pão"). Estrutura em 3 cenas: (1) vv. 1–5 a partida para Moabe e a tragédia tripla (morte de Elimeleque, Malom e Quiliom); (2) vv. 6–18 a notícia de que o Senhor visitou Seu povo dando-lhe pão e o voto histórico de lealdade (chesed) de Rute a Noemi e ao Deus de Israel; (3) vv. 19–22 o retorno amargo ("Chamem-me Mara") exatamente "no princípio da sega das cevadas" — pista literária da providência divina que culminará no resgatador Boaz e na linhagem do Messias (Mt 1:5).',
      sections: [
        {
          id: 's-1',
          heading: 'Introdução — Quando Falta Pão na Casa do Pão (vv. 1–5)',
          guidance: 'Mostre o peso realista da dor e do luto sem respostas superficiais.',
          content:
            'O livro de Rute começa com ironia dolorosa: há fome em Belém, cujo nome significa literalmente "Casa do Pão". Em busca de sobrevivência, uma família parte para Moabe por um tempo breve, mas dez anos depois restam apenas três sepulturas e três viúvas desamparadas. A Escritura nunca mascara a dureza da dor humana.',
        },
        {
          id: 's-2',
          heading: 'I. A Visita Silenciosa de Deus e o Chamado ao Retorno (vv. 6–14)',
          guidance: 'Destaque como a graça de Deus inicia o retorno ao ouvir que o Senhor visitou Seu povo.',
          content:
            'A primeira centelha de esperança nasce no versículo 6: "o Senhor tinha visitado o seu povo, dando-lhe pão". Mesmo quando Noemi só consegue enxergar a mão pesada da aflição, Deus já está operando restauração em Belém. A fé começa quando ouvimos a notícia da graça divina e decidimos dar o passo de volta para a terra da promessa.',
        },
        {
          id: 's-3',
          heading: 'II. O Amor Leal que Rompe Fronteiras (vv. 15–18)',
          guidance: 'Exponha a beleza da confissão de fé e lealdade (chesed) de Rute.',
          content:
            'Enquanto Orfa retorna aos seus deuses, a moabita Rute pronuncia uma das declarações de aliança mais belas de toda a Bíblia: "O teu povo é o meu povo, o teu Deus é o meu Deus" (v. 16). Aqui vemos a graça soberana vencendo barreiras étnicas e históricas: uma estrangeira abraça o Deus de Israel com amor sacrificial antes mesmo de ver qualquer benefício material.',
        },
        {
          id: 's-4',
          heading: 'III. De Mara à Colheita: A Semente do Redentor (vv. 19–22)',
          guidance: 'Conecte o final do capítulo ("no princípio da sega") ao Redentor Boaz e a Jesus Cristo.',
          content:
            'Noemi chega a Belém dizendo: "Cheia parti, porém vazia o Senhor me fez tornar; chamai-me Mara (Amargura)". Ela não percebia duas provas vivas da graça ao seu lado: a fidelidade de Rute e o detalhe final do versículo 22 — chegaram exatamente no início da colheita! Deus estava conduzindo aquela viúva estrangeira até o resgatador Boaz, preparando a linhagem de Davi e de Jesus Cristo, nosso verdadeiro Redentor que transformou nossa amargura em plenitude.',
        },
        {
          id: 's-5',
          heading: 'Conclusão & Aplicação Contextual',
          guidance: 'Conforte quem atravessa vales de dor e encoraje a lealdade mútua na igreja.',
          content:
            'Se hoje você sente que voltou de mãos vazias, não julgue o fim da história pelo capítulo 1. Deus está tecendo Sua providência mesmo nos detalhes que você ainda não compreende. Confie em Cristo, o Pão Vivo nascido em Belém, e seja nesta semana um instrumento de amor leal (chesed) ao lado de alguém que atravessa o luto ou a solidão.',
        },
      ],
    },
  ],
};
