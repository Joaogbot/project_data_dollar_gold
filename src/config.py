import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ_PROJETO / ".env")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "monitor_economico"),
}

DB_URL = URL.create(
    "mysql+mysqlconnector",
    username=DB_CONFIG["user"],
    password=DB_CONFIG["password"],
    host=DB_CONFIG["host"],
    port=DB_CONFIG["port"],
    database=DB_CONFIG["database"],
)

TICKERS = ["USDBRL=X", "GC=F"]
PERIODO_HISTORICO = os.getenv("PERIODO_HISTORICO", "5y")
JANELA_CORRELACAO = int(os.getenv("JANELA_CORRELACAO", "60"))

PASTA_RESULTADOS = RAIZ_PROJETO / "resultados"
