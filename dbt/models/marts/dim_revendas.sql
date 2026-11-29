-- Dimensão de postos (revendas). Atributos vêm da coleta mais recente.
with ordenado as (
    select *,
        row_number() over (partition by cnpj_revenda order by data_coleta desc) as ordem
    from {{ ref('stg_anp__precos_revenda') }}
),

periodo as (
    select
        cnpj_revenda,
        min(data_coleta) as primeira_coleta,
        max(data_coleta) as ultima_coleta,
        count(*)         as total_coletas
    from {{ ref('stg_anp__precos_revenda') }}
    group by cnpj_revenda
)

select
    o.cnpj_revenda,
    o.revenda,
    o.uf,
    o.regiao,
    o.municipio,
    o.bairro,
    o.bandeira,
    p.primeira_coleta,
    p.ultima_coleta,
    p.total_coletas
from ordenado o
join periodo p using (cnpj_revenda)
where o.ordem = 1
