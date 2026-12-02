import argparse
import logging
import sys

from dbt.cli.main import dbtRunner

import analise
import exportar
import ingestao
from config import RAIZ_PROJETO

log = logging.getLogger("pipeline")

PASTA_DBT = str(RAIZ_PROJETO / "dbt")


def rodar_dbt(*comando: str) -> bool:
    resultado = dbtRunner().invoke([*comando, "--project-dir", PASTA_DBT, "--profiles-dir", PASTA_DBT])
    return resultado.success


def executar(pular_ingestao: bool = False) -> int:
    if not pular_ingestao and ingestao.executar():
        log.error("A ingestão teve falhas; interrompendo o pipeline.")
        return 1

    if not rodar_dbt("source", "freshness"):
        log.error("Fontes desatualizadas.")
        return 1

    if not rodar_dbt("build"):
        log.error("O dbt build falhou (modelo ou teste de qualidade).")
        return 1

    analise.executar()
    exportar.executar()
    log.info("Pipeline concluído.")
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    parser = argparse.ArgumentParser(description="Pipeline completo Dólar x Ouro")
    parser.add_argument("--pular-ingestao", action="store_true", help="usa os dados já carregados")
    sys.exit(executar(pular_ingestao=parser.parse_args().pular_ingestao))
