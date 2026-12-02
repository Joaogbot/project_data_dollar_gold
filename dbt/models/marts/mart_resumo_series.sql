with series as (
    select * from {{ ref('fct_series_diarias') }}
),

periodo as (
    select codigo, min(data) as data_inicio, max(data) as data_fim
    from series
    group by codigo
),

extremos as (
    select
        p.codigo,
        p.data_inicio,
        p.data_fim,
        ini.valor as valor_inicial,
        fim.valor as valor_final
    from periodo p
    inner join series ini on ini.codigo = p.codigo and ini.data = p.data_inicio
    inner join series fim on fim.codigo = p.codigo and fim.data = p.data_fim
),

risco as (
    select
        codigo,
        serie,
        unidade,
        ordem,
        stddev_samp(retorno_diario) as desvio_diario,
        min(drawdown)               as drawdown_maximo
    from series
    group by codigo, serie, unidade, ordem
),

correlacao as (
    select
        s.codigo,
        corr(s.retorno_diario, d.retorno_diario) as correlacao_com_dolar
    from series s
    inner join series d
        on d.data = s.data
       and d.codigo = 'dolar_ptax'
    group by s.codigo
)

select
    r.serie,
    r.codigo,
    r.unidade,
    r.ordem,
    e.data_inicio,
    e.data_fim,
    e.valor_inicial,
    e.valor_final,
    round((e.valor_final / e.valor_inicial - 1) * 100, 2) as variacao_total_pct,
    round(
        (power(e.valor_final / e.valor_inicial, 365.25 / (e.data_fim - e.data_inicio)) - 1) * 100, 2
    )                                                     as retorno_anualizado_pct,
    round((r.desvio_diario * sqrt({{ var('dias_uteis_ano') }}) * 100)::numeric, 2)
                                                          as volatilidade_anual_pct,
    round(r.drawdown_maximo * 100, 2)                     as drawdown_maximo_pct,
    round(c.correlacao_com_dolar::numeric, 4)             as correlacao_com_dolar
from risco r
inner join extremos e using (codigo)
inner join correlacao c using (codigo)
