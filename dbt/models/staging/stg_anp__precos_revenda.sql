-- Camada staging: tipagem, padronização e limpeza básica, sem regra de negócio.
with fonte as (
    select * from {{ source('raw_anp', 'precos_revenda') }}
),

tipado as (
    select
        upper(trim(regiao_sigla))                          as regiao,
        upper(trim(estado_sigla))                          as uf,
        upper(trim(municipio))                             as municipio,
        upper(trim(revenda))                               as revenda,
        regexp_replace(cnpj_revenda, '[^0-9]', '')         as cnpj_revenda,
        upper(trim(bairro))                                as bairro,
        regexp_replace(cep, '[^0-9]', '')                  as cep,
        upper(trim(produto))                               as produto,
        {{ parse_data_br('data_coleta') }}                 as data_coleta,
        {{ parse_decimal_br('valor_venda') }}              as preco_venda,
        {{ parse_decimal_br('valor_compra') }}             as preco_compra,
        trim(unidade_medida)                               as unidade_medida,
        coalesce(nullif(upper(trim(bandeira)), ''), 'BRANCA') as bandeira,
        arquivo_origem
    from fonte
),

deduplicado as (
    -- A mesma coleta pode aparecer repetida; mantemos uma linha por chave.
    select *,
        row_number() over (
            partition by cnpj_revenda, produto, data_coleta
            order by arquivo_origem desc
        ) as ordem
    from tipado
    where preco_venda is not null
      and data_coleta is not null
)

select
    {{ dbt.concat(["cnpj_revenda", "'|'", "produto", "'|'", "cast(data_coleta as " ~ dbt.type_string() ~ ")"]) }} as id_coleta,
    regiao, uf, municipio, revenda, cnpj_revenda, bairro, cep,
    produto, data_coleta, preco_venda, preco_compra, unidade_medida, bandeira, arquivo_origem
from deduplicado
where ordem = 1
