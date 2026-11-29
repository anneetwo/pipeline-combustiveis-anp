"""Configurações centrais do pipeline."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
MARTS_DIR = ROOT / "data" / "marts"
DUCKDB_PATH = Path(os.getenv("DUCKDB_PATH", ROOT / "data" / "combustiveis.duckdb"))

# Série histórica de preços de combustíveis (Levantamento de Preços da ANP).
# A ANP publica um arquivo por semestre: ca-AAAA-01.csv e ca-AAAA-02.csv.
# Se a ANP mudar o endereço, basta ajustar a variável de ambiente ANP_BASE_URL.
ANP_BASE_URL = os.getenv(
    "ANP_BASE_URL",
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/shpc/dsas/ca",
)

# Nome padronizado (snake_case, sem acento) de cada coluna do arquivo da ANP.
COLUNAS = {
    "regiao - sigla": "regiao_sigla",
    "estado - sigla": "estado_sigla",
    "municipio": "municipio",
    "revenda": "revenda",
    "cnpj da revenda": "cnpj_revenda",
    "nome da rua": "nome_rua",
    "numero rua": "numero_rua",
    "complemento": "complemento",
    "bairro": "bairro",
    "cep": "cep",
    "produto": "produto",
    "data da coleta": "data_coleta",
    "valor de venda": "valor_venda",
    "valor de compra": "valor_compra",
    "unidade de medida": "unidade_medida",
    "bandeira": "bandeira",
}
