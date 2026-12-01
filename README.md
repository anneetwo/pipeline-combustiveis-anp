# ⛽ Pipeline de Preços de Combustíveis (ANP)

[![CI](https://github.com/anneetwo/pipeline-combustiveis-anp/actions/workflows/ci.yml/badge.svg)](https://github.com/anneetwo/pipeline-combustiveis-anp/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-1.10+-FF694B?logo=dbt&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-local-FFF000?logo=duckdb&logoColor=black)
![BigQuery](https://img.shields.io/badge/BigQuery-opcional-4285F4?logo=googlebigquery&logoColor=white)

Pipeline de **analytics engineering** que transforma a série histórica de preços de combustíveis da **ANP** (dados abertos do governo federal) em tabelas confiáveis e prontas para análise, com ingestão automatizada, modelagem em camadas, testes de qualidade e atualização mensal via GitHub Actions.

> **Pergunta de negócio:** como o preço dos combustíveis varia entre estados, municípios e bandeiras de posto ao longo do tempo, e onde o consumidor paga mais caro?

---

## 🏗️ Arquitetura

```mermaid
flowchart LR
    A[ANP<br/>CSVs semestrais] -->|download_anp.py| B[data/raw]
    B -->|load_raw.py| C[(raw.precos_revenda<br/>texto, sem transformação)]
    C -->|dbt| D[staging<br/>tipagem, limpeza, dedup]
    D -->|dbt| E[marts<br/>fato, dimensão e agregados]
    E -->|export_marts.py| F[CSV para o dashboard]
    E -.-> G[BigQuery<br/>opcional]
```

| Camada | O que faz | Onde |
|---|---|---|
| **Ingestão** | Baixa os CSVs semestrais da ANP de forma idempotente (não baixa de novo o que já existe) | `ingestion/download_anp.py` |
| **Raw** | Carrega tudo como texto e padroniza nomes de colunas; guarda arquivo de origem e horário da carga | `ingestion/load_raw.py` |
| **Staging** | Converte datas e decimais no formato brasileiro, padroniza textos, remove duplicatas | `dbt/models/staging/` |
| **Marts** | Fato de coletas, dimensão de postos e tabelas agregadas para análise | `dbt/models/marts/` |

### Modelos dbt

| Modelo | Grão | Uso |
|---|---|---|
| `stg_anp__precos_revenda` | posto × produto × data | Base limpa e tipada |
| `fct_precos_coleta` | posto × produto × data | Fato principal, com mês e margem bruta |
| `dim_revendas` | posto (CNPJ) | Atributos do posto: bandeira, município, período de coleta |
| `mart_preco_medio_mensal_uf` | mês × UF × produto | Preço médio, mín/máx, desvio e **variação mensal** |
| `mart_ranking_municipios` | mês × município × produto | Municípios mais baratos/caros dentro de cada UF |
| `mart_bandeiras` | mês × UF × produto × bandeira | Quanto cada bandeira cobra acima/abaixo da média da UF |

---

## ✅ Qualidade de dados

São **17 testes** executados a cada `dbt build`:

- **Unicidade e não nulos** nas chaves (`id_coleta`, `cnpj_revenda`)
- **Valores aceitos** para UF (27 unidades da federação) e produto
- **Integridade referencial** entre fato e dimensão
- **Testes de negócio** (`dbt/tests/`): preços fora de uma faixa plausível e datas de coleta no futuro

Se qualquer teste falha, o CI fica vermelho e a atualização mensal não publica dados.

---

## 💡 Decisões técnicas

- **Raw como texto:** a ANP já mudou formato e acentuação de colunas entre anos. Guardar o dado bruto sem conversão permite reprocessar tudo no dbt sem baixar de novo.
- **Macros multi-banco (`adapter.dispatch`):** as conversões de data e decimal brasileiros têm uma versão para DuckDB e outra para BigQuery. Os mesmos modelos rodam nos dois bancos sem alteração.
- **DuckDB por padrão:** roda em qualquer computador, de graça e sem configurar nuvem. BigQuery fica como alvo de produção opcional.
- **Amostra sintética para CI:** o CI não depende do site da ANP estar no ar; a amostra tem exatamente o mesmo formato do arquivo oficial.

---

## ▶️ Como executar

```bash
git clone https://github.com/anneetwo/pipeline-combustiveis-anp.git
cd pipeline-combustiveis-anp
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Opção 1: dados reais da ANP (ano anterior + ano atual)
python ingestion/download_anp.py
# Opção 2: amostra sintética, sem internet
python ingestion/download_anp.py --amostra

python ingestion/load_raw.py
cd dbt && dbt build --profiles-dir . && cd ..
python ingestion/export_marts.py        # gera data/marts/*.csv
```

Ou, com `make`: `make instalar tudo`.

Para ver a documentação e o grafo de linhagem do dbt: `make docs`.

### Rodando no BigQuery (opcional)

```bash
pip install dbt-bigquery google-cloud-bigquery
gcloud auth application-default login
export GCP_PROJECT=seu-projeto-gcp
python ingestion/load_raw.py --destino bigquery --projeto $GCP_PROJECT --dataset raw_anp
cd dbt && dbt build --profiles-dir . --target bigquery
```

O [sandbox do BigQuery](https://cloud.google.com/bigquery/docs/sandbox) é gratuito e não exige cartão de crédito.

---

## 📊 Principais achados

Resultado da execução com os dados reais da ANP (jan/2025 a jun/2026, **1.236.149 coletas** de preço; os 23 testes do dbt passaram):

- ⛽ **Gasolina mais cara em jun/2026:** Roraima (R$ 7,68/L), seguida de Acre (R$ 7,46) e Rondônia (R$ 7,36). **Mais barata:** Minas Gerais (R$ 6,36), Rio Grande do Sul (R$ 6,44) e Distrito Federal (R$ 6,46).
- 📈 **Em 12 meses (jun/2025 → jun/2026)** a gasolina subiu **6,9%** na média nacional (R$ 6,23 → R$ 6,66). O diesel S10 subiu bem mais: **16,8%** (R$ 6,09 → R$ 7,12). O etanol ficou praticamente estável (+0,6%) e o GNV caiu 2,4%.
- 🏷️ **Bandeira faz diferença, mas pequena:** em jun/2026, postos de bandeira branca vendiam a gasolina **0,7% abaixo** da média do próprio estado, enquanto Vibra, Ipiranga e Raízen ficavam de 0,4% a 0,6% acima.

Os gráficos estão no [dashboard-combustiveis](https://github.com/anneetwo/dashboard-combustiveis).

---

## 📁 Estrutura

```
├── ingestion/            # extração e carga (Python)
├── dbt/
│   ├── models/staging/   # limpeza e tipagem
│   ├── models/marts/     # fato, dimensão e agregados
│   ├── macros/           # macros multi-banco (DuckDB/BigQuery)
│   └── tests/            # testes de regra de negócio
├── data/                 # gerado pelo pipeline (só os marts em CSV ficam no git)
└── .github/workflows/    # CI e atualização mensal
```

## 📚 Fonte dos dados

[Série Histórica de Preços de Combustíveis – ANP](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis), dados abertos publicados pela Agência Nacional do Petróleo, Gás Natural e Biocombustíveis.

---

Feito por **Anne** · [GitHub](https://github.com/anneetwo)
