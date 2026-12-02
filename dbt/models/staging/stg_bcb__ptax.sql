select
    data,
    cotacao_compra::numeric(18, 4) as cotacao_compra,
    cotacao_venda::numeric(18, 4)  as cotacao_venda
from {{ source('raw', 'ptax_bcb') }}
