with datas as (
    select data, lead(data) over (order by data) as proxima_data
    from {{ ref('fct_cotacoes_diarias') }}
)

select data, proxima_data, proxima_data - data as dias_sem_dados
from datas
where proxima_data - data > {{ var('lacuna_maxima_dias') }}
