# Monitor Econômico: Dólar x Ouro

[![Pipeline](https://github.com/Joaogbot/project_data_dollar_gold/actions/workflows/pipeline.yml/badge.svg)](https://github.com/Joaogbot/project_data_dollar_gold/actions/workflows/pipeline.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-1.10+-FF694B?logo=dbt&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)

> **Pergunta:** para o investidor brasileiro, o ouro protege contra a alta do dólar?

Pipeline de dados que coleta a cotação oficial do dólar (PTAX, Banco Central) e o preço do ouro, transforma os dados com dbt em um PostgreSQL, valida a qualidade com testes automatizados e gera uma análise de retorno, risco e correlação entre os ativos. O pipeline roda sozinho toda semana e publica os resultados neste repositório.

![Evolução dólar x ouro](resultados/resultado_mercado.png)

## O que o projeto faz

1. **Coleta** os fechamentos diários de duas fontes:
   - **Banco Central (API SGS):** PTAX de compra e venda, o câmbio oficial;
   - **Yahoo Finance:** ouro (`GC=F`) e dólar (`USDBRL=X`), usado para comparar com a PTAX.
2. **Carrega** os dados brutos no PostgreSQL de forma idempotente (`ON CONFLICT DO UPDATE`).
3. **Transforma** com dbt, em camadas: staging padroniza as fontes e os marts calculam as métricas em SQL, com funções de janela.
4. **Valida** a qualidade dos dados com 53 testes do dbt, além do teste de atualização das fontes.
5. **Analisa** as três séries (dólar PTAX, ouro em US$ e ouro em R$):
   - evolução em base 100;
   - retorno total e anualizado, volatilidade anualizada e drawdown máximo;
   - correlação móvel de 60 dias entre os retornos diários;
   - retornos mensais.
6. **Publica** quatro gráficos e exporta os marts em CSV para consumo em ferramentas de BI.

## Resultados

| Drawdown | Retornos mensais do ouro em R$ |
|---|---|
| ![Drawdown](resultados/drawdown.png) | ![Retornos mensais](resultados/retornos_mensais_ouro_brl.png) |

**Qualidade dos dados:** diferença diária entre o dólar do Yahoo Finance e a PTAX oficial.

![PTAX x Yahoo](resultados/qualidade_ptax_yahoo.png)

## Arquitetura

```mermaid
flowchart LR
    subgraph Fontes
        A[Banco Central<br/>API SGS · PTAX]
        B[Yahoo Finance<br/>ouro e dólar]
    end
    subgraph PostgreSQL
        C[(raw)]
        D[staging<br/>views]
        E[marts<br/>tabelas]
    end
    A -->|ingestao.py| C
    B -->|ingestao.py| C
    C -->|dbt| D -->|dbt| E
    E -->|analise.py| F[Gráficos PNG]
    E -->|exportar.py| G[CSV para BI]
    H[GitHub Actions<br/>toda segunda] -.->|executa| A
```

### Modelos dbt

| Camada | Modelo | Conteúdo |
|---|---|---|
| staging | `stg_bcb__ptax` | PTAX de compra e venda |
| staging | `stg_yahoo__cotacoes` | cotações do Yahoo com código padronizado |
| seed | `series` | cadastro das séries (nome, unidade, ordem) |
| marts | `fct_cotacoes_diarias` | uma linha por dia: PTAX, dólar Yahoo, ouro em US$ e ouro em R$ |
| marts | `fct_series_diarias` | formato longo com retorno diário, índice base 100 e drawdown |
| marts | `fct_correlacao_movel` | correlação móvel dos retornos do dólar e do ouro |
| marts | `fct_retornos_mensais` | retorno mensal de cada série |
| marts | `fct_comparacao_fontes` | diferença diária entre o dólar do Yahoo e a PTAX |
| marts | `mart_resumo_series` | retorno, volatilidade, drawdown máximo e correlação com o dólar |

### Testes de qualidade de dados

| Tipo | O que verifica |
|---|---|
| Unicidade | uma cotação por data e por série, em todas as camadas |
| Nulos | nenhum preço, data ou código faltando |
| Faixa de valores | PTAX entre R$ 1 e R$ 20, ouro entre US$ 200 e US$ 20.000, correlação entre −1 e 1, drawdown entre −100% e 0% |
| Integridade referencial | toda série dos marts existe no cadastro |
| Valores aceitos | apenas os tickers e códigos esperados |
| Atualização | fontes carregadas há no máximo 3 dias (alerta) ou 8 dias (erro) e último dado com no máximo 10 dias |
| Continuidade | nenhuma lacuna maior que 10 dias na série |
| Consistência entre fontes | dólar do Yahoo a no máximo 3% da PTAX oficial |
| Regras de negócio | ouro em R$ = ouro em US$ × PTAX; todo índice começa em 100 |

Os testes genéricos `positivo`, `entre` e `combinacao_unica` foram escritos no próprio projeto, sem pacotes externos.

## Estrutura

```
├── .github/workflows/
│   └── pipeline.yml          # testes + pipeline completo agendado
├── dbt/
│   ├── models/staging/       # padronização das fontes
│   ├── models/marts/         # métricas e tabelas de análise
│   ├── seeds/                # cadastro das séries
│   └── tests/                # testes genéricos e regras de negócio
├── sql/
│   └── schema.sql            # camada raw
├── src/
│   ├── ingestao.py           # coleta Banco Central e Yahoo Finance
│   ├── analise.py            # gráficos
│   ├── exportar.py           # CSVs para BI
│   └── pipeline.py           # orquestra todas as etapas
├── tests/                    # testes unitários (pytest)
├── resultados/               # gráficos gerados
└── dados/                    # marts exportados em CSV
```

## Decisões técnicas

- **PTAX como dólar oficial:** a análise usa a taxa do Banco Central, a referência de mercado no Brasil. O Yahoo Finance fica como segunda fonte, e a comparação entre as duas vira um teste de qualidade.
- **Métricas em SQL, no dbt:** retorno, drawdown, correlação móvel e volatilidade são calculados com funções de janela no PostgreSQL. Assim as regras ficam versionadas, testadas e documentadas em um só lugar, e o Python só desenha.
- **Formato longo no mart principal:** `fct_series_diarias` tem uma linha por data e série, o que facilita filtros e legendas em ferramentas de BI.
- **Carga idempotente:** reprocessar qualquer período atualiza os valores sem duplicar linhas.
- **Correlação de retornos, não de preços:** duas séries com tendência parecem correlacionadas mesmo sem relação real (correlação espúria).
- **Base 100 em vez de eixo duplo:** com dois eixos Y a escala de cada um é arbitrária e induz a conclusões falsas.
- **`NUMERIC` para preços:** evita os erros de arredondamento de ponto flutuante.
- **Pipeline reprodutível:** o GitHub Actions recria o banco do zero a cada execução e falha se qualquer teste de qualidade falhar.

## Autor

**João Gabriel Botelho** · [LinkedIn](https://www.linkedin.com/in/assessorjoaobotelho) · [GitHub](https://github.com/Joaogbot)
