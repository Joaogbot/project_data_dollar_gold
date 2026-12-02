CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.cotacoes_yahoo (
    ticker        VARCHAR(20)    NOT NULL,
    data          DATE           NOT NULL,
    fechamento    NUMERIC(18, 4) NOT NULL,
    carregado_em  TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    PRIMARY KEY (ticker, data)
);

CREATE TABLE IF NOT EXISTS raw.ptax_bcb (
    data            DATE           NOT NULL PRIMARY KEY,
    cotacao_compra  NUMERIC(18, 4),
    cotacao_venda   NUMERIC(18, 4) NOT NULL,
    carregado_em    TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);
