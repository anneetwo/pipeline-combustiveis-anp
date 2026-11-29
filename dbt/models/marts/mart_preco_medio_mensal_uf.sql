-- Preço médio mensal por UF e produto, com variação em relação ao mês anterior.
with mensal as (
    select
        mes,
        regiao,
        uf,
        produto,
        round(avg(preco_venda), 3)        as preco_medio,
        min(preco_venda)                  as preco_minimo,
        max(preco_venda)                  as preco_maximo,
        round(stddev(preco_venda), 3)     as desvio_padrao,
        count(*)                          as qtd_coletas,
        count(distinct cnpj_revenda)      as qtd_revendas
    from {{ ref('fct_precos_coleta') }}
    group by mes, regiao, uf, produto
)

select
    *,
    lag(preco_medio) over (partition by uf, produto order by mes) as preco_medio_mes_anterior,
    round(
        100.0 * (preco_medio / nullif(lag(preco_medio) over (partition by uf, produto order by mes), 0) - 1),
        2
    ) as variacao_pct_mes
from mensal
