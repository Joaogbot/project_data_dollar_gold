import argparse
import logging

import matplotlib
import pandas as pd

from config import DB_URL, PASTA_RESULTADOS, SCHEMA_MARTS

log = logging.getLogger("analise")
matplotlib.rcParams["text.parse_math"] = False

CORES = {
    "dolar_ptax": "#257de0",
    "ouro_usd": "#f47230",
    "ouro_brl": "#00b894",
}
COR_TEXTO = "#1f1f1f"
COR_TEXTO_SECUNDARIO = "#6b6b6b"
COR_GRADE = "#e6e6e6"
COR_POSITIVO = "#257de0"
COR_NEUTRO = "#efefef"
COR_NEGATIVO = "#e0453a"
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def carregar_marts() -> dict[str, pd.DataFrame]:
    from sqlalchemy import create_engine

    engine = create_engine(DB_URL)
    tabelas = {
        "series": ("fct_series_diarias", "data, ordem"),
        "correlacao": ("fct_correlacao_movel", "data"),
        "mensal": ("fct_retornos_mensais", "mes, ordem"),
        "fontes": ("fct_comparacao_fontes", "data"),
        "resumo": ("mart_resumo_series", "ordem"),
    }
    dados = {}
    with engine.connect() as conexao:
        for chave, (tabela, ordem) in tabelas.items():
            df = pd.read_sql(f"SELECT * FROM {SCHEMA_MARTS}.{tabela} ORDER BY {ordem}", conexao)
            for coluna in df.columns:
                if coluna in ("data", "mes", "data_inicio", "data_fim"):
                    df[coluna] = pd.to_datetime(df[coluna])
                elif df[coluna].dtype == object and coluna not in ("codigo", "serie", "unidade"):
                    df[coluna] = pd.to_numeric(df[coluna])
            dados[chave] = df
    engine.dispose()
    return dados


def posicionar_rotulos(valores: dict, distancia_minima: float) -> dict:
    posicoes, anterior = {}, None
    for chave, y in sorted(valores.items(), key=lambda item: item[1]):
        if anterior is not None and y - anterior < distancia_minima:
            y = anterior + distancia_minima
        posicoes[chave] = anterior = y
    return posicoes


def _estilizar_eixo(ax):
    ax.grid(axis="y", color=COR_GRADE, linewidth=0.8)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(COR_GRADE)
    ax.tick_params(colors=COR_TEXTO_SECUNDARIO, labelsize=9)


def _titulo(fig, titulo: str, subtitulo: str):
    altura = fig.get_figheight()
    fig.suptitle(titulo, x=0.08, y=1 - 0.3 / altura, ha="left", va="top",
                 fontsize=15, fontweight="bold", color=COR_TEXTO)
    fig.text(0.08, 1 - 0.68 / altura, subtitulo, va="top", fontsize=10, color=COR_TEXTO_SECUNDARIO)


def _margens(fig, direita: float, topo_pol: float = 1.2, base_pol: float = 0.55):
    altura = fig.get_figheight()
    fig.subplots_adjust(left=0.08, right=direita, top=1 - topo_pol / altura, bottom=base_pol / altura)


def _rotulos_finais(ax, df_largo: pd.DataFrame, nomes: dict, formato: str):
    finais = {codigo: df_largo[codigo].dropna().iloc[-1] for codigo in df_largo.columns}
    y_min, y_max = ax.get_ylim()
    posicoes = posicionar_rotulos(finais, distancia_minima=(y_max - y_min) * 0.045)
    x = df_largo.index[-1] + (df_largo.index[-1] - df_largo.index[0]) * 0.008
    for codigo, valor in finais.items():
        ax.text(x, posicoes[codigo], f"{nomes[codigo]}  {valor:{formato}}",
                va="center", fontsize=9, color=COR_TEXTO, clip_on=False)


def _periodo(series: pd.DataFrame) -> str:
    return f"{series['data'].min():%d/%m/%Y} a {series['data'].max():%d/%m/%Y}"


def grafico_evolucao(series, correlacao, resumo):
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    nomes = dict(zip(series["codigo"], series["serie"]))
    indice = series.pivot(index="data", columns="codigo", values="indice_base100")[list(CORES)]
    corr_total = resumo.set_index("codigo").loc["ouro_usd", "correlacao_com_dolar"]
    janela = int(correlacao["janela_dias"].iloc[0])

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(12, 8), sharex=True,
        gridspec_kw={"height_ratios": [3, 1.4], "hspace": 0.12},
    )
    _titulo(fig, "Dólar x Ouro: o ouro protege o investidor brasileiro?",
            f"{_periodo(series)} · dólar PTAX (Banco Central) · ouro: Yahoo Finance")

    for codigo, cor in CORES.items():
        ax1.plot(indice.index, indice[codigo], color=cor, linewidth=2, label=nomes[codigo])
    _rotulos_finais(ax1, indice, nomes, ".0f")
    ax1.axhline(100, color=COR_TEXTO_SECUNDARIO, linewidth=0.8, linestyle="--")
    ax1.set_ylabel("Índice (início = 100)", color=COR_TEXTO_SECUNDARIO, fontsize=10)
    ax1.legend(loc="upper left", frameon=False, fontsize=9)
    _estilizar_eixo(ax1)

    ax2.plot(correlacao["data"], correlacao["correlacao_movel"], color=CORES["dolar_ptax"], linewidth=2)
    ax2.axhline(0, color=COR_TEXTO_SECUNDARIO, linewidth=0.8)
    ax2.set_ylim(-1, 1)
    ax2.set_ylabel(f"Correlação\nmóvel {janela}d", color=COR_TEXTO_SECUNDARIO, fontsize=10)
    ax2.set_title(
        f"Correlação entre os retornos diários do dólar e do ouro em US$ "
        f"(período inteiro: {corr_total:+.2f})",
        loc="left", fontsize=10, color=COR_TEXTO,
    )
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
    _estilizar_eixo(ax2)

    _margens(fig, direita=0.88)
    return fig


def grafico_drawdown(series, resumo):
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    nomes = dict(zip(series["codigo"], series["serie"]))
    drawdown = series.pivot(index="data", columns="codigo", values="drawdown")[list(CORES)] * 100

    fig, ax = plt.subplots(figsize=(12, 6))
    piores = resumo.set_index("codigo")["drawdown_maximo_pct"]
    _titulo(fig, "Drawdown: quanto cada ativo caiu a partir do seu pico",
            f"{_periodo(series)} · maior queda — "
            + " · ".join(f"{nomes[c]}: {piores[c]:.1f}%" for c in CORES))

    for codigo, cor in CORES.items():
        ax.plot(drawdown.index, drawdown[codigo], color=cor, linewidth=2, label=nomes[codigo])
    _rotulos_finais(ax, drawdown, nomes, ".1f")
    ax.axhline(0, color=COR_TEXTO_SECUNDARIO, linewidth=0.8)
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=0))
    ax.set_ylabel("Distância do pico anterior", color=COR_TEXTO_SECUNDARIO, fontsize=10)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
    ax.legend(loc="lower left", frameon=False, fontsize=9)
    _estilizar_eixo(ax)

    _margens(fig, direita=0.88)
    return fig


def grafico_retornos_mensais(mensal, codigo="ouro_brl"):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

    dados = mensal[mensal["codigo"] == codigo]
    tabela = dados.pivot(index="ano", columns="mes_numero", values="retorno_mensal") * 100
    tabela = tabela.reindex(columns=range(1, 13))
    anual = (dados.assign(fator=1 + dados["retorno_mensal"])
             .groupby("ano")["fator"].prod() - 1) * 100

    limite = max(abs(tabela.min().min()), abs(tabela.max().max()))
    cmap = LinearSegmentedColormap.from_list("divergente", [COR_NEGATIVO, COR_NEUTRO, COR_POSITIVO])
    norma = TwoSlopeNorm(vmin=-limite, vcenter=0, vmax=limite)

    fig, ax = plt.subplots(figsize=(12, 1.6 + 0.62 * len(tabela)))
    _titulo(fig, f"Retorno mensal: {dados['serie'].iloc[0]}",
            "Variação do último fechamento de cada mês · coluna Ano = retorno acumulado no ano")

    ax.imshow(tabela.values, cmap=cmap, norm=norma, aspect="auto")
    for i, ano in enumerate(tabela.index):
        for j in range(12):
            valor = tabela.iloc[i, j]
            if pd.notna(valor):
                ax.text(j, i, f"{valor:+.1f}%", ha="center", va="center", fontsize=9, color=COR_TEXTO)
        ax.text(12.15, i, f"{anual[ano]:+.1f}%", ha="left", va="center",
                fontsize=9, fontweight="bold", color=COR_TEXTO)

    ax.set_xticks(range(12), MESES)
    ax.set_yticks(range(len(tabela)), tabela.index)
    ax.text(12.15, -0.75, "Ano", ha="left", va="center", fontsize=9, color=COR_TEXTO_SECUNDARIO)
    ax.tick_params(colors=COR_TEXTO_SECUNDARIO, labelsize=9, length=0)
    ax.xaxis.tick_top()
    for lado in ax.spines.values():
        lado.set_visible(False)
    ax.set_xticks([x - 0.5 for x in range(1, 12)], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(tabela))], minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", length=0)

    _margens(fig, direita=0.9, topo_pol=1.55, base_pol=0.15)
    return fig


def grafico_fontes(fontes, limite_pct=3.0):
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    media_abs = fontes["diferenca_pct"].abs().mean()
    acima = (fontes["diferenca_pct"].abs() > limite_pct).sum()

    fig, ax = plt.subplots(figsize=(12, 5))
    _titulo(fig, "Qualidade dos dados: dólar do Yahoo Finance x PTAX oficial",
            f"{_periodo(fontes)} · diferença média absoluta: {media_abs:.2f}% · "
            f"dias acima de {limite_pct:.0f}%: {acima}")

    ax.plot(fontes["data"], fontes["diferenca_pct"], color=CORES["dolar_ptax"], linewidth=1.5)
    ax.axhline(0, color=COR_TEXTO_SECUNDARIO, linewidth=0.8)
    for sinal in (1, -1):
        ax.axhline(sinal * limite_pct, color=COR_NEGATIVO, linewidth=1, linestyle="--")
    ax.text(fontes["data"].iloc[0], limite_pct, f"  limite do teste (±{limite_pct:.0f}%)",
            va="bottom", fontsize=9, color=COR_TEXTO_SECUNDARIO)
    ax.yaxis.set_major_formatter(PercentFormatter(decimals=1))
    ax.set_ylabel("Yahoo em relação à PTAX", color=COR_TEXTO_SECUNDARIO, fontsize=10)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
    _estilizar_eixo(ax)

    _margens(fig, direita=0.95)
    return fig


def executar(mostrar: bool = False) -> None:
    if not mostrar:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    dados = carregar_marts()
    if dados["series"].empty or dados["correlacao"].empty:
        raise SystemExit("Marts vazios. Rode a ingestão e o dbt antes da análise.")

    PASTA_RESULTADOS.mkdir(exist_ok=True)
    log.info("Resumo:\n%s", dados["resumo"].drop(columns=["codigo", "ordem"]).to_string(index=False))

    graficos = {
        "resultado_mercado.png": grafico_evolucao(dados["series"], dados["correlacao"], dados["resumo"]),
        "drawdown.png": grafico_drawdown(dados["series"], dados["resumo"]),
        "retornos_mensais_ouro_brl.png": grafico_retornos_mensais(dados["mensal"]),
        "qualidade_ptax_yahoo.png": grafico_fontes(dados["fontes"]),
    }
    for nome, fig in graficos.items():
        fig.savefig(PASTA_RESULTADOS / nome, dpi=150)
        log.info("Gráfico salvo: %s", nome)

    if mostrar:
        plt.show()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    parser = argparse.ArgumentParser(description="Análise Dólar x Ouro")
    parser.add_argument("--mostrar", action="store_true", help="abre os gráficos na tela")
    executar(mostrar=parser.parse_args().mostrar)
