import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from analise import (
    base_100,
    calcular_resumo,
    correlacao_movel,
    drawdown_maximo,
    posicionar_rotulos,
    preparar_dados,
)
from ingestao import preparar_registros


def _df_yfinance(valores, multiindex=True):
    datas = pd.date_range("2025-01-02", periods=len(valores), freq="B")
    df = pd.DataFrame({"Close": valores, "Open": valores}, index=datas)
    if multiindex:
        df.columns = pd.MultiIndex.from_product([df.columns, ["USDBRL=X"]])
    return df


def test_achata_multiindex_do_yfinance():
    registros = preparar_registros(_df_yfinance([5.1, 5.2]), ativo_id=1)
    assert registros == [
        (1, pd.Timestamp("2025-01-02").date(), 5.1),
        (1, pd.Timestamp("2025-01-03").date(), 5.2),
    ]


def test_aceita_colunas_simples():
    assert len(preparar_registros(_df_yfinance([5.1, 5.2], multiindex=False), 1)) == 2


def test_descarta_nan_e_valores_invalidos():
    registros = preparar_registros(_df_yfinance([5.1, np.nan, 0.0, 5.3]), ativo_id=1)
    assert [r[2] for r in registros] == [5.1, 5.3]


def test_dataframe_vazio_retorna_lista_vazia():
    assert preparar_registros(pd.DataFrame(), ativo_id=1) == []


def test_arredonda_para_quatro_casas():
    registros = preparar_registros(_df_yfinance([5.123456789]), ativo_id=1)
    assert registros[0][2] == 5.1235


@pytest.fixture
def df_mercado():
    datas = pd.date_range("2024-01-01", periods=5, freq="B")
    return pd.DataFrame({
        "preco_dolar": [5.0, 5.5, 5.0, 4.5, 5.5],
        "preco_ouro_usd": [2000, 2100, 2200, 2100, 2400],
        "preco_ouro_brl": [10000, 11550, 11000, 9450, 13200],
    }, index=datas)


def test_base_100_comeca_em_100(df_mercado):
    indice = base_100(df_mercado)
    assert (indice.iloc[0] == 100).all()
    assert indice["preco_dolar"].iloc[-1] == pytest.approx(110)


def test_drawdown_maximo():
    serie = pd.Series([5.0, 5.5, 5.0, 4.5, 5.5])
    assert drawdown_maximo(serie) == pytest.approx(4.5 / 5.5 - 1)


def test_drawdown_zero_em_serie_so_de_alta():
    assert drawdown_maximo(pd.Series([1, 2, 3])) == 0


def test_resumo_variacao_total(df_mercado):
    resumo = calcular_resumo(df_mercado).set_index("serie")
    assert resumo.loc["Dólar (R$)", "variacao_total_pct"] == pytest.approx(10.0)
    assert resumo.loc["Ouro em US$", "variacao_total_pct"] == pytest.approx(20.0)
    assert resumo.loc["Ouro em R$", "variacao_total_pct"] == pytest.approx(32.0)


def test_correlacao_movel_fica_entre_menos1_e_1(df_mercado):
    corr = correlacao_movel(df_mercado, janela=3)
    assert len(corr) == 2
    assert corr.between(-1, 1).all()


def test_rotulos_proximos_sao_afastados():
    posicoes = posicionar_rotulos({"a": 205, "b": 203, "c": 99}, distancia_minima=10)
    assert posicoes["c"] == 99
    assert posicoes["b"] == 203
    assert posicoes["a"] == 213
    assert posicoes["a"] - posicoes["b"] >= 10


def test_preparar_dados_converte_decimal_em_numero():
    from decimal import Decimal
    bruto = pd.DataFrame({
        "data_preco": ["2024-01-02", "2024-01-01"],
        "preco_dolar": [Decimal("5.1"), Decimal("5.0")],
        "preco_ouro_usd": [Decimal("2000"), Decimal("1990")],
        "preco_ouro_brl": [Decimal("10200"), Decimal("9950")],
    })
    df = preparar_dados(bruto)
    assert df.index.is_monotonic_increasing
    assert df.dtypes.eq(float).all()
