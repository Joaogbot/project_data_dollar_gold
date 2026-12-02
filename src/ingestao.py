import logging
import sys
import time
from datetime import date

import pandas as pd
import psycopg
import requests
import yfinance as yf

from config import DATA_INICIO, DB_CONFIG, SGS_PTAX_COMPRA, SGS_PTAX_VENDA, TICKERS_YAHOO

log = logging.getLogger("ingestao")

URL_SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"

SQL_YAHOO = """
    INSERT INTO raw.cotacoes_yahoo (ticker, data, fechamento)
    VALUES (%s, %s, %s)
    ON CONFLICT (ticker, data) DO UPDATE
    SET fechamento = EXCLUDED.fechamento, carregado_em = NOW()
"""

SQL_PTAX = """
    INSERT INTO raw.ptax_bcb (data, cotacao_compra, cotacao_venda)
    VALUES (%s, %s, %s)
    ON CONFLICT (data) DO UPDATE
    SET cotacao_compra = EXCLUDED.cotacao_compra,
        cotacao_venda = EXCLUDED.cotacao_venda,
        carregado_em = NOW()
"""


def baixar_yahoo(ticker: str, inicio: date) -> pd.DataFrame:
    log.info("Yahoo Finance: baixando %s desde %s...", ticker, inicio)
    return yf.download(ticker, start=inicio, interval="1d", auto_adjust=True, progress=False)


def preparar_yahoo(df: pd.DataFrame, ticker: str) -> list[tuple]:
    if df.empty:
        return []

    df = df.copy()
    # O yfinance retorna colunas MultiIndex, ex.: ('Close', 'GC=F')
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    if "Close" not in df.columns:
        raise ValueError(f"Coluna 'Close' ausente. Colunas recebidas: {list(df.columns)}")

    fechamentos = df["Close"].dropna()
    fechamentos = fechamentos[fechamentos > 0]
    return [
        (ticker, pd.Timestamp(data).date(), round(float(valor), 4))
        for data, valor in fechamentos.items()
    ]


def baixar_sgs(codigo: int, inicio: date, tentativas: int = 3) -> list[dict]:
    params = {
        "formato": "json",
        "dataInicial": inicio.strftime("%d/%m/%Y"),
        "dataFinal": date.today().strftime("%d/%m/%Y"),
    }
    for tentativa in range(1, tentativas + 1):
        try:
            resposta = requests.get(URL_SGS.format(codigo=codigo), params=params, timeout=60)
            resposta.raise_for_status()
            return resposta.json()
        except (requests.RequestException, ValueError):
            if tentativa == tentativas:
                raise
            log.warning("SGS %s: tentativa %d falhou, tentando de novo...", codigo, tentativa)
            time.sleep(5 * tentativa)
    return []


def preparar_ptax(venda: list[dict], compra: list[dict]) -> list[tuple]:
    def para_serie(registros):
        if not registros:
            return pd.Series(dtype=float)
        df = pd.DataFrame(registros)
        df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y").dt.date
        df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
        return df.dropna().set_index("data")["valor"]

    s_venda = para_serie(venda)
    s_compra = para_serie(compra)
    s_venda = s_venda[s_venda > 0]

    return [
        (
            data,
            round(float(s_compra[data]), 4) if data in s_compra.index else None,
            round(float(valor), 4),
        )
        for data, valor in s_venda.sort_index().items()
    ]


def gravar(conexao, sql: str, registros: list[tuple]) -> int:
    try:
        with conexao.cursor() as cursor:
            cursor.executemany(sql, registros)
        conexao.commit()
        return len(registros)
    except psycopg.Error:
        conexao.rollback()
        raise


def executar() -> int:
    falhas = 0
    with psycopg.connect(**DB_CONFIG) as conexao:
        for ticker in TICKERS_YAHOO:
            try:
                registros = preparar_yahoo(baixar_yahoo(ticker, DATA_INICIO), ticker)
                if not registros:
                    log.warning("Yahoo Finance: nenhum dado para %s.", ticker)
                    falhas += 1
                    continue
                total = gravar(conexao, SQL_YAHOO, registros)
                log.info("%s: %d registros (%s a %s).", ticker, total, registros[0][1], registros[-1][1])
            except Exception:
                log.exception("Falha ao processar %s.", ticker)
                falhas += 1

        try:
            log.info("Banco Central (SGS): baixando PTAX desde %s...", DATA_INICIO)
            registros = preparar_ptax(
                baixar_sgs(SGS_PTAX_VENDA, DATA_INICIO),
                baixar_sgs(SGS_PTAX_COMPRA, DATA_INICIO),
            )
            if not registros:
                log.warning("Banco Central: nenhum dado de PTAX.")
                falhas += 1
            else:
                total = gravar(conexao, SQL_PTAX, registros)
                log.info("PTAX: %d registros (%s a %s).", total, registros[0][0], registros[-1][0])
        except Exception:
            log.exception("Falha ao processar a PTAX.")
            falhas += 1

    return falhas


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    sys.exit(1 if executar() else 0)
