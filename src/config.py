import os
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ_PROJETO / ".env")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
    "dbname": os.getenv("DB_NAME", "monitor_economico"),
}

DB_URL = URL.create(
    "postgresql+psycopg",
    username=DB_CONFIG["user"],
    password=DB_CONFIG["password"],
    host=DB_CONFIG["host"],
    port=DB_CONFIG["port"],
    database=DB_CONFIG["dbname"],
)

SCHEMA_MARTS = os.getenv("DBT_SCHEMA", "analytics") + "_marts"

TICKERS_YAHOO = ["USDBRL=X", "GC=F"]

SGS_PTAX_VENDA = 1
SGS_PTAX_COMPRA = 10813

ANOS_HISTORICO = int(os.getenv("ANOS_HISTORICO", "5"))
_hoje = date.today()
DATA_INICIO = _hoje.replace(year=_hoje.year - ANOS_HISTORICO, day=1)

PASTA_RESULTADOS = RAIZ_PROJETO / "resultados"
PASTA_DADOS = RAIZ_PROJETO / "dados"
