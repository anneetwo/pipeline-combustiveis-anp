-- Falha se alguma coleta tiver data posterior a hoje.
select *
from {{ ref('stg_anp__precos_revenda') }}
where data_coleta > current_date
