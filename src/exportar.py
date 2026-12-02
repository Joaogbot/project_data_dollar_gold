import logging

import pandas as pd
from sqlalchemy import create_engine

from config import DB_URL, PASTA_DADOS, SCHEMA_MARTS

log = logging.getLogger("exportar")

TABELAS = {
    "fct_series_diarias": "data, ordem",
    "fct_correlacao_movel": "data",
    "fct_retornos_mensais": "mes, ordem",
    "fct_comparacao_fontes": "data",
    "mart_resumo_series": "ordem",
}


def executar() -> None:
    PASTA_DADOS.mkdir(exist_ok=True)
    engine = create_engine(DB_URL)
    with engine.connect() as conexao:
        for tabela, ordem in TABELAS.items():
            df = pd.read_sql(f"SELECT * FROM {SCHEMA_MARTS}.{tabela} ORDER BY {ordem}", conexao)
            caminho = PASTA_DADOS / f"{tabela}.csv"
            df.to_csv(caminho, index=False, encoding="utf-8")
            log.info("%s: %d linhas exportadas.", caminho.name, len(df))
    engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    executar()
