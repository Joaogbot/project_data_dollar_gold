{% set janela = var('janela_correlacao') %}

with retornos as (
    select data, codigo, retorno_diario
    from {{ ref('fct_series_diarias') }}
    where retorno_diario is not null
),

pares as (
    select
        d.data,
        d.retorno_diario as retorno_dolar,
        o.retorno_diario as retorno_ouro
    from retornos d
    inner join retornos o
        on o.data = d.data
       and o.codigo = 'ouro_usd'
    where d.codigo = 'dolar_ptax'
),

movel as (
    select
        data,
        corr(retorno_dolar, retorno_ouro) over janela as correlacao,
        count(*) over janela                          as observacoes
    from pares
    window janela as (order by data rows between {{ janela - 1 }} preceding and current row)
)

select
    data,
    {{ janela }}                       as janela_dias,
    round(correlacao::numeric, 4)      as correlacao_movel
from movel
where observacoes = {{ janela }}
