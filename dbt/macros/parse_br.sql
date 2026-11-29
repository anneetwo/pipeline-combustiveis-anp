{#
  Macros multi-banco para converter o formato brasileiro da ANP.
  adapter.dispatch escolhe a implementação certa para DuckDB ou BigQuery,
  então os modelos não precisam saber em qual banco estão rodando.
#}

{% macro parse_data_br(coluna) -%}
  {{ return(adapter.dispatch('parse_data_br')(coluna)) }}
{%- endmacro %}

{% macro default__parse_data_br(coluna) -%}
  cast(strptime(nullif(trim({{ coluna }}), ''), '%d/%m/%Y') as date)
{%- endmacro %}

{% macro bigquery__parse_data_br(coluna) -%}
  safe.parse_date('%d/%m/%Y', nullif(trim({{ coluna }}), ''))
{%- endmacro %}


{% macro parse_decimal_br(coluna) -%}
  {{ return(adapter.dispatch('parse_decimal_br')(coluna)) }}
{%- endmacro %}

{% macro default__parse_decimal_br(coluna) -%}
  try_cast(replace(nullif(trim({{ coluna }}), ''), ',', '.') as decimal(10, 3))
{%- endmacro %}

{% macro bigquery__parse_decimal_br(coluna) -%}
  safe_cast(replace(nullif(trim({{ coluna }}), ''), ',', '.') as numeric)
{%- endmacro %}


{% macro mes_de(coluna) -%}
  {{ return(adapter.dispatch('mes_de')(coluna)) }}
{%- endmacro %}

{% macro default__mes_de(coluna) -%}
  cast(date_trunc('month', {{ coluna }}) as date)
{%- endmacro %}

{% macro bigquery__mes_de(coluna) -%}
  date_trunc({{ coluna }}, month)
{%- endmacro %}
