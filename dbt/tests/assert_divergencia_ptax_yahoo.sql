{{ config(severity='warn') }}

select *
from {{ ref('fct_comparacao_fontes') }}
where abs(diferenca_pct) > {{ var('divergencia_maxima_pct') }}
