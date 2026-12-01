CREATE DATABASE IF NOT EXISTS monitor_economico
    DEFAULT CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE monitor_economico;

CREATE TABLE IF NOT EXISTS ativos (
    id       INT AUTO_INCREMENT PRIMARY KEY,
    ticker   VARCHAR(20) NOT NULL,
    nome     VARCHAR(50) NOT NULL,
    unidade  VARCHAR(20) NOT NULL,
    CONSTRAINT uq_ativos_ticker UNIQUE (ticker)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

CREATE TABLE IF NOT EXISTS historico_precos (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    ativo_id          INT NOT NULL,
    data_preco        DATE NOT NULL,
    valor_fechamento  DECIMAL(18, 4) NOT NULL,
    atualizado_em     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                      ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_historico_ativo FOREIGN KEY (ativo_id) REFERENCES ativos (id),
    CONSTRAINT uq_historico_ativo_data UNIQUE (ativo_id, data_preco)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

INSERT INTO ativos (ticker, nome, unidade) VALUES
    ('USDBRL=X', 'Dólar Americano', 'BRL'),
    ('GC=F',     'Ouro (contrato futuro, onça troy)', 'USD')
ON DUPLICATE KEY UPDATE
    nome    = VALUES(nome),
    unidade = VALUES(unidade);

CREATE OR REPLACE VIEW vw_comparativo_mercado AS
SELECT
    d.data_preco,
    d.valor_fechamento                                AS preco_dolar,
    o.valor_fechamento                                AS preco_ouro_usd,
    ROUND(d.valor_fechamento * o.valor_fechamento, 2) AS preco_ouro_brl
FROM historico_precos d
JOIN ativos ad
    ON ad.id = d.ativo_id
   AND ad.ticker = 'USDBRL=X'
JOIN historico_precos o
    ON o.data_preco = d.data_preco
JOIN ativos ao
    ON ao.id = o.ativo_id
   AND ao.ticker = 'GC=F';
