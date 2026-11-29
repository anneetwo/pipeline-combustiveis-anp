-- Fato: uma linha por coleta de preço, pronta para análise.
select
    id_coleta,
    cnpj_revenda,
    uf,
    regiao,
    municipio,
    produto,
    bandeira,
    data_coleta,
    {{ mes_de('data_coleta') }} as mes,
    preco_venda,
    preco_compra,
    case when preco_compra is not null then preco_venda - preco_compra end as margem_bruta
from {{ ref('stg_anp__precos_revenda') }}
