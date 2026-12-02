{{ config(severity='warn') }}

select max(data) as ultima_data
from {{ ref('fct_cotacoes_diarias') }}
having max(data) < current_date - {{ var('defasagem_maxima_dias') }}
