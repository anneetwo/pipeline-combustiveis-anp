-- Municípios mais baratos e mais caros de cada UF, por mês e produto.
-- Só entram municípios com pelo menos 5 coletas no mês (evita médias instáveis).
with por_municipio as (
    select
        mes,
        uf,
        municipio,
        produto,
        round(avg(preco_venda), 3) as preco_medio,
        count(*)                   as qtd_coletas
    from {{ ref('fct_precos_coleta') }}
    group by mes, uf, municipio, produto
    having count(*) >= 5
)

select
    *,
    rank() over (partition by mes, uf, produto order by preco_medio asc) as posicao_mais_barato,
    count(*) over (partition by mes, uf, produto)                       as municipios_na_uf
from por_municipio
