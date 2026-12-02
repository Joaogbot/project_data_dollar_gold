select *
from {{ ref('fct_cotacoes_diarias') }}
where abs(ouro_brl - ouro_usd * dolar_ptax) > 0.01
