# Monitor Econômico: Dólar x Ouro

[![Pipeline](https://github.com/Joaogbot/project_data_dollar_gold/actions/workflows/pipeline.yml/badge.svg)](https://github.com/Joaogbot/project_data_dollar_gold/actions/workflows/pipeline.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?logo=mysql&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)

> **Pergunta:** para o investidor brasileiro, o ouro protege contra a alta do dólar?

Pipeline de dados que coleta diariamente as cotações do dólar e do ouro, grava em um banco MySQL e gera uma análise comparativa de retorno, risco e correlação entre os ativos.

![Resultado da análise](resultados/resultado_mercado.png)

## O que o projeto faz

1. **Coleta** os fechamentos diários do dólar (`USDBRL=X`) e do ouro (`GC=F`) no Yahoo Finance.
2. **Carrega** os dados no MySQL de forma idempotente: rodar a carga de novo atualiza os valores, sem duplicar.
3. **Modela** uma view analítica que junta os dois ativos por data e calcula o **ouro em reais**, que é o preço que o investidor brasileiro realmente paga.
4. **Analisa** as três séries:
   - evolução em base 100, para comparar ativos com escalas diferentes;
   - retorno total e anualizado;
   - volatilidade anualizada;
   - drawdown máximo, a maior queda a partir de um pico;
   - correlação móvel entre os retornos diários do dólar e do ouro.
5. **Atualiza sozinho:** um workflow do GitHub Actions sobe um MySQL temporário, roda os testes e o pipeline completo toda segunda-feira e publica o gráfico e as métricas atualizados neste repositório.

## Arquitetura

```mermaid
flowchart LR
    A[Yahoo Finance<br/>yfinance] -->|ingestao.py| B[(MySQL<br/>historico_precos)]
    B --> C[View<br/>vw_comparativo_mercado]
    C -->|analise.py| D[Gráfico PNG]
    C -->|analise.py| E[Resumo CSV]
    F[GitHub Actions<br/>toda segunda] -.->|executa| A
```

### Modelo de dados

| Tabela / View | Conteúdo |
|---|---|
| `ativos` | cadastro dos ativos (ticker, nome, unidade) |
| `historico_precos` | um fechamento por ativo por dia, com chave única `(ativo_id, data_preco)` |
| `vw_comparativo_mercado` | dólar, ouro em US$ e ouro em R$ lado a lado, por data |

## Estrutura

```
├── .github/workflows/
│   └── pipeline.yml      # testes + pipeline completo agendado
├── sql/
│   ├── schema.sql        # tabelas, ativos iniciais e view analítica
│   └── reset.sql         # apaga o banco (uso manual)
├── src/
│   ├── config.py         # configuração lida do .env
│   ├── ingestao.py       # coleta + carga (UPSERT)
│   └── analise.py        # métricas + gráfico
├── tests/
│   └── test_pipeline.py  # testes das transformações, sem rede e sem banco
├── resultados/           # gráfico e CSV gerados
├── .env.example
└── requirements.txt
```

## Decisões técnicas

- **Carga idempotente:** a chave única `(ativo_id, data_preco)` com `ON DUPLICATE KEY UPDATE` permite reprocessar qualquer período sem duplicar linhas.
- **Correlação de retornos, não de preços:** duas séries com tendência parecem correlacionadas mesmo sem relação real (correlação espúria). Por isso a correlação é calculada sobre os retornos diários.
- **Base 100 em vez de eixo duplo:** gráficos com dois eixos Y induzem a conclusões falsas, porque a escala de cada eixo é arbitrária. Na base 100 todas as séries partem do mesmo ponto.
- **`DECIMAL(18,4)` para preços:** evita os erros de arredondamento do `FLOAT`.
- **Credenciais fora do código:** lidas de um `.env` que não é versionado.
- **Pipeline reprodutível:** o GitHub Actions recria o banco do zero a cada execução, o que garante que o projeto roda em qualquer máquina só com o que está no repositório.

## Autor

**João Gabriel Botelho** · [LinkedIn](https://www.linkedin.com/in/assessorjoaobotelho) · [GitHub](https://github.com/Joaogbot)
