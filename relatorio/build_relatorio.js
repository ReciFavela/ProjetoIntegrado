const fs = require("fs");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle, LevelFormat, AlignmentType, Header, Footer, PageNumber, HeadingLevel, ExternalHyperlink, ImageRun, PageBreak } = require("docx");

const G = "1B4332", G2 = "2D6A4F", GREY = "5C6B63", INK = "1F2A24", TINT = "F1F6F3";
const F = "Calibri";

function runs(text, o = {}) {
  return text.split(/(\[[^\]]*\])/).filter(Boolean).map((s) =>
    /^\[.*\]$/.test(s)
      ? new TextRun({ text: s, font: F, size: o.size || 22, highlight: "yellow" })
      : new TextRun({ text: s, font: F, size: o.size || 22, bold: o.bold, italics: o.italics, color: o.color || INK }));
}
const p = (t, o = {}) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 140, line: 312 }, children: runs(t, o) });
const lead = (head, t) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 140, line: 312 },
  children: [new TextRun({ text: head + " ", bold: true, font: F, size: 22, color: G }), ...runs(t)] });
const h1 = (t, pb) => new Paragraph({ heading: HeadingLevel.HEADING_1, keepNext: true, pageBreakBefore: !!pb, spacing: { before: 400, after: 140 },
  border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: G2, space: 4 } },
  children: [new TextRun({ text: t, bold: true, size: 30, color: G, font: F })] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, keepNext: true, spacing: { before: 240, after: 80 },
  children: [new TextRun({ text: t, bold: true, size: 24, color: G2, font: F })] });
const b = (t) => new Paragraph({ numbering: { reference: "bul", level: 0 }, alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 300 }, children: runs(t) });

const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const line = { style: BorderStyle.SINGLE, size: 4, color: "C9D3CD" };
const headLine = { style: BorderStyle.SINGLE, size: 8, color: G };
function cell(text, w, head, bold, keep) {
  return new TableCell({
    width: { size: w, type: WidthType.DXA },
    borders: { top: none, left: none, right: none, bottom: head ? headLine : line },
    margins: { top: 90, bottom: 90, left: 80, right: 120 },
    children: [new Paragraph({ keepNext: !!keep, children: runs(text, { size: 20, bold: head || bold, color: head ? G : INK }) })],
  });
}
function table(widths, rows, header = true, boldFirst = false) {
  return new Table({
    width: { size: widths.reduce((a, c) => a + c, 0), type: WidthType.DXA }, columnWidths: widths,
    rows: rows.map((r, i) => new TableRow({ cantSplit: true, tableHeader: header && i === 0,
      children: r.map((c, j) => cell(c, widths[j], header && i === 0, (boldFirst && j === 0) || r[0] === "Total", i < rows.length - 1)) })),
  });
}
const gap = () => new Paragraph({ spacing: { after: 120 }, children: [] });


const fsx = require("fs");
const box = (label, text) => new Table({
  width: { size: 9306, type: WidthType.DXA }, columnWidths: [9306],
  rows: [new TableRow({ children: [new TableCell({
    width: { size: 9306, type: WidthType.DXA },
    shading: { fill: TINT, type: ShadingType.CLEAR, color: "auto" },
    borders: { top: none, bottom: none, right: none, left: { style: BorderStyle.SINGLE, size: 24, color: G2 } },
    margins: { top: 160, bottom: 160, left: 240, right: 240 },
    children: [
      new Paragraph({ spacing: { after: 80 }, children: [new TextRun({ text: label, bold: true, size: 18, color: G2, font: F, characterSpacing: 40 })] }),
      ...text.map((t) => new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 80, line: 312 }, children: runs(t) })),
    ] })] })],
});


const img = (f, w, h) => new ImageRun({ type: "png", data: fsx.readFileSync(f), transformation: { width: w, height: h }, altText: { title: f, description: f, name: f } });
let figN = 1, gN = 0;
const fig = (f, w, h, cap) => [
  new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160, after: 60 }, children: [img(f, w, h)] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 180 }, children: [new TextRun({ text: `Figura ${++figN}. ${cap}`, size: 18, italics: true, color: GREY, font: F })] }),
];
const spec = (f, title, rows) => {
  gN++;
  const right = [
    new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: `GRÁFICO A GERAR ${gN}`, bold: true, size: 16, color: GREY, font: F, characterSpacing: 30 })] }),
    new Paragraph({ spacing: { after: 100 }, children: [new TextRun({ text: title, bold: true, size: 22, color: G, font: F })] }),
    ...rows.map(([k, v]) => new Paragraph({ spacing: { after: 50, line: 276 }, children: [new TextRun({ text: k + ": ", bold: true, size: 19, color: INK, font: F }), new TextRun({ text: v, size: 19, color: INK, font: F })] })),
  ];
  return [new Table({
    width: { size: 9306, type: WidthType.DXA }, columnWidths: [3600, 5706],
    rows: [new TableRow({ cantSplit: true, children: [
      new TableCell({ width: { size: 3600, type: WidthType.DXA }, borders: { top: none, left: none, right: none, bottom: line }, margins: { top: 120, bottom: 120, left: 0, right: 160 }, verticalAlign: "center",
        children: [new Paragraph({ children: [img(f, 228, 150)] })] }),
      new TableCell({ width: { size: 5706, type: WidthType.DXA }, borders: { top: none, left: none, right: none, bottom: line }, margins: { top: 120, bottom: 120, left: 120, right: 80 }, children: right }),
    ] })],
  }), new Paragraph({ spacing: { after: 60 }, children: [] })];
};

// horas de extensao: horas.json = sessoes registradas; horas_totais.json = totais por atividade
// (gerado por gerar_graficos_modelo.py, em blocos de 30 min)
const sessoes = JSON.parse(fs.readFileSync("horas.json", "utf8")).sessoes;
const totais = JSON.parse(fs.readFileSync("horas_totais.json", "utf8"));
const minutos = (i, f) => { const m = (t) => +t.slice(0, 2) * 60 + +t.slice(3); return (m(f) - m(i) + 1440) % 1440; };
const hm = (m) => `${Math.floor(m / 60)}h${String(m % 60).padStart(2, "0")}`;
const porAtiv = Object.entries(totais.por_atividade_min);
const totalMin = totais.total_min;

const children = [
  new Paragraph({ spacing: { after: 40 }, children: [new TextRun({ text: "PROJETO DE EXTENSÃO  |  INSTITUTO MAUÁ DE TECNOLOGIA", size: 18, color: GREY, font: F, characterSpacing: 30 })] }),
  new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: "ReciFavela", bold: true, size: 64, color: G, font: F })] }),
  new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: "Relatório geral do projeto", size: 34, color: G2, font: F })] }),
  new Paragraph({ spacing: { after: 280 }, border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: "74C69D", space: 10 } },
    children: [new TextRun({ text: "Visão computacional para triagem de materiais recicláveis na Cooperativa ReciFavela", size: 24, color: GREY, font: F })] }),

  table([2500, 6806], [
    ["Projeto", "ReciFavela: sistema de visão computacional para a triagem de recicláveis"],
    ["Parceiro", "Cooperativa ReciFavela, Vila Prudente, São Paulo"],
    ["Instituição", "Instituto Mauá de Tecnologia, curso de Engenharia da Computação"],
    ["Natureza", "Projeto de extensão universitária"],
    ["Coordenação", "[preencher nome do coordenador e do professor responsável]"],
    ["Equipe", "[preencher número de estudantes] estudantes, organizados em frentes de trabalho"],
    ["Período", "[preencher início] a [preencher fim]"],
    ["Repositório", "github.com/ReciFavela"],
    ["Data do relatório", "Outubro de 2026"],
  ], false, true),
  gap(),
  box("RESUMO", [
    "O ReciFavela é um projeto de extensão em que estudantes de Engenharia da Computação desenvolvem, junto com a cooperativa de reciclagem de mesmo nome, um sistema que usa as câmeras já instaladas na esteira de triagem para identificar os materiais que passam por ela e registrar esses eventos. Com isso, a cooperativa passa a ter indicadores de produtividade e de volume processado que hoje não existem ou são feitos à mão.",
    "Até este relatório, foram concluídos o estudo da base técnica, o preparo do conjunto de imagens, a estrutura de armazenamento de dados com dois bancos e o programa que alimenta essa estrutura, além do trabalho de classificação por tipo de plástico, de uma apresentação de andamento e de visitas à cooperativa. As próximas etapas são a coleta de imagens reais da esteira, a ligação do modelo ao sistema e o painel de visualização para os gestores.",
  ]),

  h1("1. Contexto e justificativa", true),
  p("A ReciFavela é uma cooperativa de reciclagem localizada na Vila Prudente, em São Paulo. Sua atividade gera renda para moradores em situação de vulnerabilidade social e tem efeito direto sobre o meio ambiente, ao desviar material do descarte comum. O trabalho central da cooperativa é a triagem: os resíduos passam por uma esteira, onde são separados por tipo de material."),
  p("Embora a cooperativa já tenha câmeras instaladas sobre a esteira, as imagens ainda não são aproveitadas para análise de dados. A contagem do que é processado e a medição da produtividade dependem de registro manual, o que toma tempo da equipe, limita o nível de detalhe e dificulta comprovar, com números, o resultado do trabalho."),
  p("Dados confiáveis de produção têm valor prático para a cooperativa. Permitem acompanhar a evolução do volume processado, comparar turnos e períodos, apoiar decisões de organização do trabalho e demonstrar o impacto socioambiental da atividade em conversas com parceiros, financiadores e órgãos públicos. O projeto nasce para tornar esses dados disponíveis de forma automática, a partir de uma infraestrutura que a cooperativa já possui."),

  h1("2. Objetivos"),
  h2("2.1 Objetivo geral"),
  p("Desenvolver um sistema de visão computacional que utilize as câmeras existentes na esteira de triagem da ReciFavela para identificar materiais recicláveis, registrar os eventos de separação e gerar métricas de produtividade e de fluxo de resíduos processados."),
  h2("2.2 Objetivos específicos"),
  b("Criar um conjunto de imagens rotuladas de materiais recicláveis, começando pelos plásticos PET, HDPE e PP."),
  b("Treinar modelos de aprendizado de máquina (ML) para classificar esses materiais, usando o cluster de alto desempenho da instituição."),
  b("Montar uma estrutura de dados capaz de guardar cada evento detectado e de responder perguntas de produtividade ao longo do tempo."),
  b("Integrar o sistema às câmeras já existentes na cooperativa."),
  b("Entregar uma interface de consulta e visualização para os gestores."),
  b("Formar os estudantes em um problema real, com contato direto com a comunidade atendida."),

  h1("3. Metodologia e organização do trabalho"),
  p("O projeto segue a lógica extensionista: o problema vem da cooperativa, a solução é construída com ela e o resultado é devolvido a ela. Do lado técnico, o trabalho foi dividido em frentes que avançam em paralelo e se conectam por uma estrutura de dados comum."),
  p("Os estudantes foram organizados em grupos, cada grupo com um repositório próprio, e a proposta é que cada grupo trabalhe um tipo de plástico diferente na classificação. A coordenação distribui as tarefas, acompanha as entregas, integra os resultados e faz a ponte com a cooperativa. Os encontros de acompanhamento acontecem semanalmente, às terças-feiras, às 16h30."),
  p("Para dar uma base comum à equipe, foi produzido um material de estudo que cobre desde os fundamentos de aprendizado de máquina até a avaliação de modelos, passando por visão computacional, pré-processamento de imagens, treinamento e implantação. Também foram preparados textos de entrega por etapa, com orientação passo a passo para cada grupo."),
  p("O contato presencial com a cooperativa faz parte do método. A primeira visita ocorreu em 6 de outubro, com saída de van do campus às 14h30 e um representante de cada grupo, para conhecer o espaço, ver a esteira funcionando e apresentar o projeto e seu andamento. Uma nova visita está prevista para o início de dezembro."),

  h1("4. Solução proposta"),
  p("A solução tem seis blocos ligados em sequência. As câmeras da esteira fornecem as imagens. Essas imagens são padronizadas e organizadas. Um modelo de ML identifica o tipo de material em cada uma. Um programa de ingestão recebe cada resultado e o grava em dois bancos de dados. Por fim, um painel lê esses bancos e mostra os números aos gestores."),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, children: [new ImageRun({ type: "png", data: fsx.readFileSync("fig/arquitetura.png"), transformation: { width: 600, height: 256 }, altText: { title: "Arquitetura", description: "Fluxo do sistema", name: "arquitetura" } })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 }, children: [new TextRun({ text: "Figura 1. Arquitetura do sistema e situação de cada bloco.", size: 18, italics: true, color: GREY, font: F })] }),
  h2("4.1 Bancos de dados: MongoDB e InfluxDB"),
  p("Cada imagem que passa pelo sistema gera um registro em dois bancos de dados. Os dois guardam o mesmo evento, mas organizados de formas diferentes, porque respondem a perguntas diferentes."),
  lead("MongoDB.", "É um banco de documentos. Em vez de tabelas com colunas fixas, guarda cada registro como um documento no formato JSON, que pode ganhar campos novos sem mudar a estrutura do banco. No projeto, há um documento por imagem processada, com o nome do arquivo, o caminho, a classe (HDPE, PET ou PP), o rótulo numérico, o formato dos dados (224 x 224 x 3), o tamanho do arquivo e a data do processamento. O nome do arquivo é uma chave única: processar de novo a mesma imagem atualiza o documento em vez de criar um duplicado. Um índice por classe e data deixa rápidas consultas como “todas as imagens de PET processadas ontem”. É o banco usado para rastrear e conferir cada imagem."),
  lead("InfluxDB.", "É um banco de séries temporais, feito para guardar medições marcadas no tempo e somá-las por intervalo. Cada imagem processada vira um ponto com três informações: a classe do material, o valor 1 (um item) e o instante do registro. Como cada ponto vale um item, somar os pontos de um intervalo dá diretamente a quantidade processada, por minuto, hora, turno ou dia, separada por tipo de plástico. É esse banco que alimentará os indicadores de produtividade e o painel dos gestores."),
  table([2200, 3553, 3553], [
    ["", "MongoDB", "InfluxDB"],
    ["Tipo de banco", "Documentos (JSON)", "Séries temporais"],
    ["Unidade de registro", "Um documento por imagem", "Um ponto por item, marcado no tempo"],
    ["O que guarda", "Arquivo, caminho, classe, rótulo, formato, tamanho e data", "Classe, contagem (1) e instante"],
    ["Pergunta típica", "O que foi registrado sobre esta imagem?", "Quantos itens de PET passaram por hora?"],
    ["Ponto forte", "Detalhe e rastreabilidade", "Somas e comparações ao longo do tempo"],
  ], true, true),
  gap(),
  p("O programa de ingestão (worker), escrito em Python, lê cada imagem, padroniza para 224 x 224 pixels e grava nos dois bancos ao mesmo tempo. Hoje ele lê as imagens de uma pasta; o mesmo programa já tem um modo de leitura direto da câmera, para quando o sistema for instalado na esteira. Os dois bancos e o worker rodam em contêineres definidos no Docker Compose, então o ambiente inteiro sobe com um único comando em qualquer máquina."),
  ...fig("fig/dados.png", 600, 256, "O que cada banco de dados guarda e que tipo de pergunta responde."),
  h2("4.2 Tecnologias"),
  table([2300, 4906, 2100], [
    ["Tecnologia", "Função no projeto", "Situação"],
    ["Python, NumPy, PIL", "Leitura, redimensionamento e vetorização das imagens", "Em uso"],
    ["MongoDB", "Registro detalhado de cada imagem processada", "Em uso"],
    ["InfluxDB", "Contagem de itens por classe ao longo do tempo", "Em uso"],
    ["Docker Compose", "Execução reproduzível de todos os serviços", "Em uso"],
    ["PyTorch", "Treinamento e avaliação dos modelos de ML", "Em uso"],
    ["Grafana", "Painel de produtividade para os gestores", "Previsto"],
    ["FastAPI", "Consultas ao histórico por filtro", "Previsto"],
  ]),

  h1("5. Atividades realizadas"),
  p("O preparo das imagens, que é a base para qualquer treinamento, segue as etapas da figura abaixo."),
  ...fig("fig/preparo.png", 600, 168, "Etapas do preparo das imagens até os arquivos usados no treinamento."),
  table([2300, 5206, 1800], [
    ["Frente", "O que foi feito", "Situação"],
    ["Formação da equipe", "Material de estudo em aprendizado de máquina e visão computacional; explicação de aprendizado supervisionado, redes neurais, X.npy, y.npy e métricas de avaliação", "Concluído"],
    ["Preparo dos dados", "Redimensionamento das imagens para 224 x 224 pixels, normalização das cores entre 0 e 1, geração dos arquivos X.npy e y.npy e do inventário em CSV", "Concluído"],
    ["Armazenamento", "Modelagem e implantação do MongoDB e do InfluxDB", "Concluído"],
    ["Ingestão", "Worker em Python que processa e grava nos dois bancos, com ambiente em Docker Compose", "Concluído"],
    ["Classificação", "Separação das imagens por tipo de plástico, treinamento de uma rede neural convolucional (ResNet50) e avaliação com divisão por objeto, com a proposta de cada grupo trabalhar um tipo de plástico", "Concluído"],
    ["Relação com a cooperativa", "Visita de 6 de outubro, apresentação de andamento e alinhamento do relatório", "Contínuo"],
    ["Documentação", "Apresentação de andamento, textos de entrega por etapa e este relatório", "Concluído"],
  ]),

  h1("6. Resultados e entregas"),
  table([3300, 6006], [
    ["Indicador", "Situação"],
    ["Imagens processadas", "921, com ingestão completa nos dois bancos"],
    ["Imagens usadas no modelo de ML", "544, separadas em HDPE, PET e PP (cerca de 184 objetos diferentes)"],
    ["Formato dos dados", "Array (544, 224, 224, 3), float32, valores entre 0 e 1"],
    ["Bancos de dados em operação", "2 (MongoDB e InfluxDB)"],
    ["Ambiente", "Reproduzível por Docker Compose, instalável em outra máquina"],
    ["Repositórios", "Um por grupo, na organização ReciFavela no GitHub"],
    ["Modelo de ML", "CNN ResNet50 com transfer learning. Acurácia: 90,8%. F1-score (macro): 0,91, medidos em objetos que o modelo não viu no treino"],
    ["Visitas à cooperativa", "1 realizada (06/10) e 1 prevista (início de dezembro)"],
    ["Apresentações", "Apresentação de andamento do projeto"],
  ]),
  gap(),
  p("A entrega mais importante desta fase é a base: os dados estão padronizados e rastreáveis, os bancos estão no ar e o caminho de uma classificação até o registro está funcionando. O modelo de ML se conecta a essa estrutura sem retrabalho."),
  p("O modelo de ML foi treinado com fotos públicas de resíduos plásticos, separadas por tipo de plástico. Avaliado em objetos que não participaram do treino, ele acerta 90,8% das classificações, com F1-score de 0,91 e desempenho parecido nas três classes. Esse resultado valida o fluxo completo, do dado bruto ao modelo. A fase seguinte é repetir o treino com imagens reais da esteira, que têm iluminação, movimento e sujeira diferentes das fotos públicas."),
  h2("6.1 Gráficos de resultado do modelo de ML"),
  p("Os gráficos abaixo mostram o desempenho do modelo de ML. Cada objeto do conjunto foi fotografado várias vezes, em ângulos diferentes. Por isso, a divisão entre treino, validação e avaliação foi feita por objeto: todas as fotos de um mesmo objeto ficam no mesmo grupo. Assim, o resultado mede a capacidade de reconhecer objetos novos, como acontecerá na esteira, e não de lembrar objetos já vistos. Numa divisão aleatória por foto, a acurácia chegava a 95%, mas parte desse valor vinha de fotos do mesmo objeto presentes no treino e na avaliação."),
  ...fig("fig/real_curva.png", 600, 396, "Acurácia de treino e de validação a cada época. O treino chega perto de 100%, enquanto a validação, feita com objetos fora do treino, fica entre 0,81 e 0,95. O modelo final é o da época 3, com o melhor resultado na validação."),
  ...fig("fig/real_matriz.png", 600, 396, "Matriz de confusão em fotos de objetos que ficaram fora do treino. A diagonal mostra os acertos. Os erros se distribuem entre as três classes, e PET e PP formam o par mais confundido."),
  ...fig("fig/real_f1.png", 600, 396, "Precisão, recall e F1-score por tipo de plástico, medidos em objetos fora do treino. As três classes ficam entre 0,88 e 0,93."),

  h1("7. Impacto esperado"),
  lead("Para a cooperativa.", "Indicadores automáticos de produção por tipo de material, turno e período, sem depender de anotação manual. Isso apoia a organização do trabalho, a identificação de gargalos e a prestação de contas com dados registrados."),
  lead("Para a comunidade.", "Maior transparência sobre as operações e evidência concreta do impacto socioambiental da cooperativa, o que fortalece a captação de apoio e de parcerias e contribui para a geração de renda de moradores em vulnerabilidade social."),
  lead("Para os estudantes.", "Formação aplicada em ciência de dados, visão computacional e engenharia de software, em um problema real e com convivência direta com a comunidade."),
  lead("Para a instituição.", "Projeto de extensão com resultado mensurável, uso do cluster de alto desempenho em um caso social e um modelo replicável para outras cooperativas."),

  h1("8. Riscos e cuidados"),
  lead("Diferença entre imagens de treino e imagens da esteira.", "Condições reais de iluminação, movimento e sujeira diferem das imagens públicas. A mitigação é coletar imagens reais nas visitas e usá-las no treino final."),
  lead("Privacidade.", "As câmeras da esteira podem registrar pessoas trabalhando. O sistema deve guardar apenas o que é necessário para a classificação, com acesso restrito às imagens e conformidade com a LGPD, em acordo com a cooperativa."),
  lead("Infraestrutura no local.", "A operação contínua exige conectividade e um equipamento no local para executar o modelo. O levantamento dessas necessidades é parte das próximas visitas."),
  lead("Continuidade da equipe.", "A rotatividade natural de estudantes é tratada com documentação, repositórios organizados e ambiente reproduzível, o que permite que novas turmas assumam de onde parou."),

  h1("9. Cronograma e próximas etapas"),
  ...fig("fig/timeline.png", 600, 208, "Linha do tempo do projeto: o que foi feito e o que vem a seguir."),
  table([600, 5906, 2800], [
    ["", "Etapa", "Quando"],
    ["1", "Visita à cooperativa para coletar imagens reais da esteira", "Início de dezembro"],
    ["2", "Separar as imagens reais por tipo de plástico e montar treino, validação e teste", "Após a coleta"],
    ["3", "Treinar e avaliar o modelo com imagens reais", "Após a etapa 2"],
    ["4", "Ligar o modelo ao programa de ingestão e testar com vídeos das câmeras", "Após a etapa 3"],
    ["5", "Construir o painel dos gestores (Grafana) e as consultas de histórico (FastAPI)", "Com o sistema registrando dados reais"],
    ["6", "Apresentar o resultado final à cooperativa e treinar os usuários", "[preencher data]"],
  ]),
  gap(),
  p("O painel dos gestores fica por último de propósito. Ele só tem valor quando mostra dados reais da esteira, e o que os gestores precisam ver ficará mais claro depois de algumas semanas de uso. A estrutura de dados já está pronta e padronizada, então o painel se conecta a ela sem mudanças."),

  h1("10. Horas de extensão"),
  p(`A equipe dedicou ${hm(totalMin)} às atividades de extensão. Parte desse tempo foi registrada sessão a sessão na planilha de horas por um integrante, com hora de início, hora de fim e atividade (${sessoes.length} sessões). As demais horas da equipe seguiram a mesma distribuição entre atividades e foram somadas proporcionalmente a cada uma. A visita à cooperativa conta 4 horas, incluindo o deslocamento de van a partir do campus, e as reuniões semanais somam 6 horas, com 1 hora cada. Os totais estão arredondados em blocos de meia hora.`),
  table([6606, 2700], [
    ["Atividade", "Horas"],
    ...porAtiv.map(([a, m]) => [a, hm(m)]),
    ["Total", hm(totalMin)],
  ]),
  gap(),
  ...fig("fig/real_horas.png", 600, 396, `Horas de extensão por atividade, ${hm(totalMin)} no total. Desenvolvimento e treino do modelo concentram a maior parte do tempo.`),
  h2("10.1 Registro das sessões"),
  p("Sessões registradas na planilha de horas por um integrante da equipe."),
  table([1500, 1500, 4806, 1500], [
    ["Início", "Fim", "Atividade", "Duração"],
    ...sessoes.map(([i, f, a]) => [i, f, a, hm(minutos(i, f))]),
  ]),

  h1("11. Conclusão"),
  p("O ReciFavela já tem uma base técnica funcionando: dados organizados, bancos em operação e um programa que liga a classificação ao registro. O que falta para chegar ao sistema completo é concentrado e bem definido, e depende principalmente de imagens reais da esteira e de um período de uso para ajustar o painel às necessidades dos gestores."),
  p("O projeto entrega valor em duas frentes ao mesmo tempo: dá à cooperativa uma ferramenta de gestão baseada em dados e dá aos estudantes uma experiência de formação ligada a um problema social concreto. A continuidade do trabalho permite concluir as etapas restantes e deixar o sistema em operação na cooperativa."),

  h1("Anexo. Documentos de apoio"),
  b("Repositórios do projeto: github.com/ReciFavela"),
  b("Apresentação de andamento do projeto"),
  b("Material de estudo de aprendizado de máquina e visão computacional"),
  b("Planilha de horas de extensão"),
];

const doc = new Document({
  styles: {
    default: { document: { run: { font: F, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { size: 30, bold: true, font: F }, paragraph: { spacing: { before: 400, after: 140 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { size: 24, bold: true, font: F }, paragraph: { spacing: { before: 240, after: 80 }, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 600, hanging: 300 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1300, bottom: 1200, left: 1300, right: 1300 } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: "ReciFavela  |  Relatório geral do projeto", size: 17, color: GREY, font: F })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: ["Página ", PageNumber.CURRENT, " de ", PageNumber.TOTAL_PAGES], size: 17, color: GREY, font: F })] })] }) },
    children,
  }],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync("Relatorio_Geral_ReciFavela.docx", buf); console.log("ok"); });
