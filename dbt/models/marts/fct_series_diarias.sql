with cotacoes as (
    select * from {{ ref('fct_cotacoes_diarias') }}
),

formato_longo as (
    select data, 'dolar_ptax' as codigo, dolar_ptax as valor from cotacoes
    union all
    select data, 'ouro_usd', ouro_usd from cotacoes
    union all
    select data, 'ouro_brl', ouro_brl from cotacoes
),

metricas as (
    select
        data,
        codigo,
        valor,
        valor / lag(valor) over serie - 1                    as retorno_diario,
        valor / first_value(valor) over serie * 100          as indice_base100,
        valor / max(valor) over (serie rows between unbounded preceding and current row) - 1
                                                             as drawdown
    from formato_longo
    window serie as (partition by codigo order by data)
)

select
    m.data,
    m.codigo,
    s.nome                         as serie,
    s.unidade,
    s.ordem,
    round(m.valor, 4)              as valor,
    round(m.retorno_diario, 6)     as retorno_diario,
    round(m.indice_base100, 4)     as indice_base100,
    round(m.drawdown, 6)           as drawdown
from metricas m
inner join {{ ref('series') }} s using (codigo)
