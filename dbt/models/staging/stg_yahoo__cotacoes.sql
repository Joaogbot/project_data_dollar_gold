select
    case ticker
        when 'USDBRL=X' then 'dolar_yahoo'
        when 'GC=F' then 'ouro_usd'
    end                            as codigo,
    ticker,
    data,
    fechamento::numeric(18, 4)     as valor
from {{ source('raw', 'cotacoes_yahoo') }}
