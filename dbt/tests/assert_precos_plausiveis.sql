-- Falha se houver preços fora de uma faixa plausível.
-- Combustíveis líquidos: R$/litro. GNV: R$/m³.
select *
from {{ ref('stg_anp__precos_revenda') }}
where (produto <> 'GNV' and (preco_venda < 1 or preco_venda > 15))
   or (produto = 'GNV' and (preco_venda < 1 or preco_venda > 15))
