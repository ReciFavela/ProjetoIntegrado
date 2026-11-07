# Guia do servidor

Para quem instala o programa no servidor onde ficam as gravações.

## Requisitos

- Windows 10+/Server 2016+ **ou** Linux x86-64 (glibc recente, ex.: Ubuntu 22.04+)
- ~1 GB de disco livre para o programa e resultados
- Acesso de **leitura** à pasta das gravações. O programa **nunca altera nem apaga** os vídeos.
- Não precisa de Python, internet, Docker nem placa de vídeo.

## Instalação

1. Baixe o `.zip` do seu sistema em *Releases*, descompacte, ex.: `C:\recifavela\`.
2. Teste: `recifavela-analisar --versao` e depois `recifavela-analisar --pasta <gravacoes> --dias 1`.

## Quanto demora?

Depende do computador. Medido numa máquina de desenvolvimento (CPU): ~20 frames/s, mais ~8 s para o programa abrir. Com `--intervalo 2`, 1 hora de vídeo = 1800 frames ≈ 1,5 min. Meça no seu servidor com `--dias 1` antes de agendar.
Para uma semana de gravação contínua, use `--intervalo 5` ou mais para ficar rápido.

## Agendar toda semana

**Windows** (Agendador de Tarefas), em um terminal de administrador — domingo às 02:00:

```
schtasks /Create /SC WEEKLY /D SUN /ST 02:00 /TN "ReciFavela" /TR "C:\recifavela\recifavela-analisar.exe --pasta D:\gravacoes --saida C:\recifavela\relatorios\semana"
```

**Linux** (`crontab -e`):

```
0 2 * * 0  /opt/recifavela/recifavela-analisar --pasta /dados/gravacoes --saida /opt/recifavela/relatorios/$(date +\%F)
```

## Como o programa escolhe os vídeos

Usa a **data de modificação** do arquivo (quando a gravação terminou). Busca também nas subpastas.
Extensões aceitas: `.mp4 .avi .mov .mkv .wmv .m4v`.

## Atualizar o modelo

O modelo vai dentro do executável. Para usar um modelo novo sem baixar outro programa, crie uma pasta com
`classificador.onnx` + `classes.json` e use `--modelo <pasta>` (ou coloque em `modelos/` ao lado do programa).

## Problemas comuns

| Sintoma | Causa provável |
|---|---|
| Janela fecha sozinha ao dar duplo clique | Normal: ele é um programa de terminal. Abra pelo `cmd`. |
| Antivírus bloqueia o .exe | Falso positivo comum em executáveis PyInstaller; libere a pasta. |
| Muita lentidão | Aumente `--intervalo`. |
| Quase tudo "INDEFINIDO" | Imagem muito diferente do treino (câmera/iluminação). Baixe `--confianca-minima` e valide por amostragem em `frames.csv`. |

## Fluxo opcional com bancos de dados

A pasta `infra/` tem MongoDB, InfluxDB e MinIO via Docker para ingestão contínua. É separado do programa acima e não é necessário
para os relatórios semanais. Ver [`PIPELINE_ML.md`](PIPELINE_ML.md#parte-5--ingestao-com-docker).
