.PHONY: instalar amostra dados carga dbt exportar tudo docs

instalar:
	pip install -r requirements.txt

amostra:        ## gera dados sintéticos (sem internet)
	python ingestion/download_anp.py --amostra

dados:          ## baixa os dados reais da ANP (ano anterior + atual)
	python ingestion/download_anp.py

carga:
	python ingestion/load_raw.py

dbt:
	cd dbt && dbt build --profiles-dir .

exportar:
	python ingestion/export_marts.py

docs:
	cd dbt && dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .

tudo: dados carga dbt exportar
