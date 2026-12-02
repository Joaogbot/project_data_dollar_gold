select
    data,
    dolar_ptax,
    dolar_yahoo,
    round(dolar_yahoo - dolar_ptax, 4)              as diferenca,
    round((dolar_yahoo / dolar_ptax - 1) * 100, 4)  as diferenca_pct
from {{ ref('fct_cotacoes_diarias') }}
where dolar_yahoo is not null
