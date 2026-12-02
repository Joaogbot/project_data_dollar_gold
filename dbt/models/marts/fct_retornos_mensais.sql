with fechamento_mes as (
    select distinct on (codigo, date_trunc('month', data))
        codigo,
        serie,
        ordem,
        date_trunc('month', data)::date as mes,
        valor
    from {{ ref('fct_series_diarias') }}
    order by codigo, date_trunc('month', data), data desc
),

retornos as (
    select
        codigo,
        serie,
        ordem,
        mes,
        valor / lag(valor) over (partition by codigo order by mes) - 1 as retorno_mensal
    from fechamento_mes
)

select
    codigo,
    serie,
    ordem,
    mes,
    extract(year from mes)::int     as ano,
    extract(month from mes)::int    as mes_numero,
    round(retorno_mensal, 6)        as retorno_mensal
from retornos
where retorno_mensal is not null
