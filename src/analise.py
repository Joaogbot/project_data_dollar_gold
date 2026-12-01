import argparse
import logging

import matplotlib
import numpy as np
import pandas as pd

from config import DB_URL, JANELA_CORRELACAO, PASTA_RESULTADOS

log = logging.getLogger("analise")

DIAS_UTEIS_ANO = 252

SERIES = {
    "preco_dolar": ("Dólar (R$)", "#257de0"),
    "preco_ouro_usd": ("Ouro em US$", "#f47230"),
    "preco_ouro_brl": ("Ouro em R$", "#00b894"),
}
COR_TEXTO = "#1f1f1f"
COR_TEXTO_SECUNDARIO = "#6b6b6b"
COR_GRADE = "#e6e6e6"


def carregar_dados() -> pd.DataFrame:
    from sqlalchemy import create_engine

    engine = create_engine(DB_URL)
    query = "SELECT * FROM vw_comparativo_mercado ORDER BY data_preco"
    with engine.connect() as conexao:
        df = pd.read_sql(query, conexao, parse_dates=["data_preco"])
    engine.dispose()
    return preparar_dados(df)


def preparar_dados(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["data_preco"] = pd.to_datetime(df["data_preco"])
    df = df.set_index("data_preco").sort_index()
    return df[list(SERIES)].apply(pd.to_numeric, errors="coerce").dropna()


def base_100(df: pd.DataFrame) -> pd.DataFrame:
    return df / df.iloc[0] * 100


def retornos_diarios(df: pd.DataFrame) -> pd.DataFrame:
    return df.pct_change().dropna()


def drawdown_maximo(serie: pd.Series) -> float:
    return float((serie / serie.cummax() - 1).min())


def calcular_resumo(df: pd.DataFrame) -> pd.DataFrame:
    retornos = retornos_diarios(df)
    anos = (df.index[-1] - df.index[0]).days / 365.25

    linhas = []
    for coluna, (nome, _) in SERIES.items():
        serie = df[coluna]
        variacao = serie.iloc[-1] / serie.iloc[0] - 1
        linhas.append({
            "serie": nome,
            "valor_inicial": round(serie.iloc[0], 2),
            "valor_final": round(serie.iloc[-1], 2),
            "variacao_total_pct": round(variacao * 100, 2),
            "retorno_anualizado_pct": round(((1 + variacao) ** (1 / anos) - 1) * 100, 2)
            if anos > 0 else np.nan,
            "volatilidade_anual_pct": round(retornos[coluna].std() * np.sqrt(DIAS_UTEIS_ANO) * 100, 2),
            "drawdown_maximo_pct": round(drawdown_maximo(serie) * 100, 2),
        })
    return pd.DataFrame(linhas)


def correlacao_movel(df: pd.DataFrame, janela: int) -> pd.Series:
    # Correlação dos retornos, não dos preços, para evitar correlação espúria
    retornos = retornos_diarios(df)
    return retornos["preco_dolar"].rolling(janela).corr(retornos["preco_ouro_usd"]).dropna()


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


def gerar_grafico(df: pd.DataFrame, janela: int):
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    indice = base_100(df)
    corr = correlacao_movel(df, janela)
    corr_total = retornos_diarios(df)[["preco_dolar", "preco_ouro_usd"]].corr().iloc[0, 1]

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(12, 8), sharex=True,
        gridspec_kw={"height_ratios": [3, 1.4], "hspace": 0.12},
    )
    inicio, fim = df.index[0], df.index[-1]
    fig.suptitle(
        "Dólar x Ouro: o ouro protege o investidor brasileiro?",
        x=0.08, ha="left", fontsize=15, fontweight="bold", color=COR_TEXTO,
    )
    fig.text(
        0.08, 0.915,
        f"{inicio:%d/%m/%Y} a {fim:%d/%m/%Y} · fechamentos diários · fonte: Yahoo Finance",
        fontsize=10, color=COR_TEXTO_SECUNDARIO,
    )

    for coluna, (nome, cor) in SERIES.items():
        ax1.plot(indice.index, indice[coluna], color=cor, linewidth=2, label=nome)

    finais = {coluna: indice[coluna].iloc[-1] for coluna in SERIES}
    y_min, y_max = ax1.get_ylim()
    posicoes = posicionar_rotulos(finais, distancia_minima=(y_max - y_min) * 0.045)
    x_rotulo = indice.index[-1] + (indice.index[-1] - indice.index[0]) * 0.008
    for coluna, (nome, _) in SERIES.items():
        ax1.text(
            x_rotulo, posicoes[coluna], f"{nome}  {finais[coluna]:.0f}",
            va="center", fontsize=9, color=COR_TEXTO, clip_on=False,
        )

    ax1.axhline(100, color=COR_TEXTO_SECUNDARIO, linewidth=0.8, linestyle="--")
    ax1.set_ylabel("Índice (início = 100)", color=COR_TEXTO_SECUNDARIO, fontsize=10)
    ax1.legend(loc="upper left", frameon=False, fontsize=9)
    _estilizar_eixo(ax1)

    ax2.plot(corr.index, corr, color=SERIES["preco_dolar"][1], linewidth=2)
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

    fig.subplots_adjust(left=0.08, right=0.88, top=0.88, bottom=0.07)
    return fig


def executar(mostrar: bool = False) -> None:
    if not mostrar:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    df = carregar_dados()
    if len(df) <= JANELA_CORRELACAO:
        raise SystemExit(
            f"Só há {len(df)} dias em comum na base; são necessários mais de "
            f"{JANELA_CORRELACAO}. Aumente PERIODO_HISTORICO e rode a ingestão."
        )

    PASTA_RESULTADOS.mkdir(exist_ok=True)

    resumo = calcular_resumo(df)
    resumo.to_csv(PASTA_RESULTADOS / "resumo_metricas.csv", index=False)
    log.info("Resumo das métricas:\n%s", resumo.to_string(index=False))

    fig = gerar_grafico(df, JANELA_CORRELACAO)
    caminho = PASTA_RESULTADOS / "resultado_mercado.png"
    fig.savefig(caminho, dpi=150)
    log.info("Gráfico salvo em %s", caminho)

    if mostrar:
        plt.show()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    parser = argparse.ArgumentParser(description="Análise Dólar x Ouro")
    parser.add_argument("--mostrar", action="store_true", help="abre o gráfico na tela")
    executar(mostrar=parser.parse_args().mostrar)
