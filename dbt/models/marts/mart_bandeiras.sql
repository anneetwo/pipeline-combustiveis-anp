-- Quanto cada bandeira cobra acima (ou abaixo) da média da UF no mês.
with por_bandeira as (
    select
        mes,
        uf,
        produto,
        bandeira,
        avg(preco_venda) as preco_medio,
        count(*)         as qtd_coletas
    from {{ ref('fct_precos_coleta') }}
    group by mes, uf, produto, bandeira
),

media_uf as (
    select mes, uf, produto, avg(preco_venda) as preco_medio_uf
    from {{ ref('fct_precos_coleta') }}
    group by mes, uf, produto
)

select
    b.mes,
    b.uf,
    b.produto,
    b.bandeira,
    round(b.preco_medio, 3)    as preco_medio,
    round(m.preco_medio_uf, 3) as preco_medio_uf,
    round(100.0 * (b.preco_medio / m.preco_medio_uf - 1), 2) as diferenca_pct_vs_uf,
    b.qtd_coletas
from por_bandeira b
join media_uf m using (mes, uf, produto)
