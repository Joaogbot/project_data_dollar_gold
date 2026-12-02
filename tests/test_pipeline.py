import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from analise import posicionar_rotulos
from ingestao import preparar_ptax, preparar_yahoo


def _df_yfinance(valores, multiindex=True):
    datas = pd.date_range("2025-01-02", periods=len(valores), freq="B")
    df = pd.DataFrame({"Close": valores, "Open": valores}, index=datas)
    if multiindex:
        df.columns = pd.MultiIndex.from_product([df.columns, ["GC=F"]])
    return df


def test_yahoo_achata_multiindex():
    assert preparar_yahoo(_df_yfinance([2000.0, 2010.5]), "GC=F") == [
        ("GC=F", date(2025, 1, 2), 2000.0),
        ("GC=F", date(2025, 1, 3), 2010.5),
    ]


def test_yahoo_aceita_colunas_simples():
    assert len(preparar_yahoo(_df_yfinance([1.0, 2.0], multiindex=False), "GC=F")) == 2


def test_yahoo_descarta_nan_e_valores_invalidos():
    registros = preparar_yahoo(_df_yfinance([5.1, np.nan, 0.0, 5.3]), "USDBRL=X")
    assert [r[2] for r in registros] == [5.1, 5.3]


def test_yahoo_vazio():
    assert preparar_yahoo(pd.DataFrame(), "GC=F") == []


def test_yahoo_arredonda_para_quatro_casas():
    assert preparar_yahoo(_df_yfinance([5.123456789]), "USDBRL=X")[0][2] == 5.1235


def test_ptax_converte_data_e_junta_compra_e_venda():
    venda = [{"data": "02/01/2025", "valor": "6.1923"}, {"data": "03/01/2025", "valor": "6.1500"}]
    compra = [{"data": "02/01/2025", "valor": "6.1917"}]
    assert preparar_ptax(venda, compra) == [
        (date(2025, 1, 2), 6.1917, 6.1923),
        (date(2025, 1, 3), None, 6.15),
    ]


def test_ptax_descarta_valores_invalidos():
    venda = [
        {"data": "02/01/2025", "valor": ""},
        {"data": "03/01/2025", "valor": "0"},
        {"data": "06/01/2025", "valor": "6.10"},
    ]
    assert [r[0] for r in preparar_ptax(venda, [])] == [date(2025, 1, 6)]


def test_ptax_vazia():
    assert preparar_ptax([], []) == []


def test_rotulos_proximos_sao_afastados():
    posicoes = posicionar_rotulos({"a": 205, "b": 203, "c": 99}, distancia_minima=10)
    assert posicoes["c"] == 99
    assert posicoes["b"] == 203
    assert posicoes["a"] == 213
