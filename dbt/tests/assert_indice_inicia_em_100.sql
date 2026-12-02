with primeiro_dia as (
    select distinct on (codigo) codigo, data, indice_base100
    from {{ ref('fct_series_diarias') }}
    order by codigo, data
)

select *
from primeiro_dia
where indice_base100 <> 100
