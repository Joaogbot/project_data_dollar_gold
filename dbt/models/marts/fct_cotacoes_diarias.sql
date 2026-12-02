with ptax as (
    select data, cotacao_venda as dolar_ptax
    from {{ ref('stg_bcb__ptax') }}
),

ouro as (
    select data, valor as ouro_usd
    from {{ ref('stg_yahoo__cotacoes') }}
    where codigo = 'ouro_usd'
),

dolar_yahoo as (
    select data, valor as dolar_yahoo
    from {{ ref('stg_yahoo__cotacoes') }}
    where codigo = 'dolar_yahoo'
)

select
    p.data,
    p.dolar_ptax,
    y.dolar_yahoo,
    o.ouro_usd,
    round(o.ouro_usd * p.dolar_ptax, 2) as ouro_brl
from ptax p
inner join ouro o using (data)
left join dolar_yahoo y using (data)
