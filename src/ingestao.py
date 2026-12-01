import logging
import sys

import mysql.connector
import pandas as pd
import yfinance as yf

from config import DB_CONFIG, PERIODO_HISTORICO, TICKERS

log = logging.getLogger("ingestao")

SQL_UPSERT = """
    INSERT INTO historico_precos (ativo_id, data_preco, valor_fechamento)
    VALUES (%s, %s, %s)
    ON DUPLICATE KEY UPDATE valor_fechamento = VALUES(valor_fechamento)
"""


def baixar_precos(ticker: str, periodo: str) -> pd.DataFrame:
    log.info("Baixando %s (período: %s)...", ticker, periodo)
    return yf.download(
        ticker,
        period=periodo,
        interval="1d",
        auto_adjust=True,
        progress=False,
    )


def preparar_registros(df: pd.DataFrame, ativo_id: int) -> list[tuple]:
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
        (ativo_id, pd.Timestamp(data).date(), round(float(valor), 4))
        for data, valor in fechamentos.items()
    ]


def buscar_ids_ativos(conexao) -> dict[str, int]:
    with conexao.cursor() as cursor:
        cursor.execute("SELECT ticker, id FROM ativos")
        return dict(cursor.fetchall())


def gravar_registros(conexao, registros: list[tuple]) -> int:
    try:
        with conexao.cursor() as cursor:
            cursor.executemany(SQL_UPSERT, registros)
        conexao.commit()
        return len(registros)
    except mysql.connector.Error:
        conexao.rollback()
        raise


def executar() -> int:
    falhas = 0
    conexao = mysql.connector.connect(**DB_CONFIG)
    try:
        ids = buscar_ids_ativos(conexao)

        for ticker in TICKERS:
            if ticker not in ids:
                log.error("%s não está cadastrado na tabela ativos. Rode sql/schema.sql.", ticker)
                falhas += 1
                continue

            try:
                df = baixar_precos(ticker, PERIODO_HISTORICO)
                registros = preparar_registros(df, ids[ticker])
                if not registros:
                    log.warning("Nenhum dado retornado para %s.", ticker)
                    falhas += 1
                    continue

                total = gravar_registros(conexao, registros)
                log.info("%s: %d registros gravados (%s a %s).",
                         ticker, total, registros[0][1], registros[-1][1])
            except Exception:
                log.exception("Falha ao processar %s.", ticker)
                falhas += 1
    finally:
        conexao.close()

    return falhas


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    sys.exit(1 if executar() else 0)
