from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from datetime import datetime
import os
import requests


DATA_DIR = "/opt/airflow/dags/data"
RML_MAPPER_JAR = f"{DATA_DIR}/rmlmapper.jar"


GRAPHDB_URL = "http://graphdb:7200/repositories/ontriscal/statements"

def log_start():
    print(f"Iniciando o Pipeline de ETL Semântico.")
    if os.path.exists(f"{DATA_DIR}/Dados_Sinteticos.csv"):
        print(" Arquivo CSV encontrado com sucesso!")
    else:
        raise FileNotFoundError(" ERRO: Arquivo CSV não encontrado!")

def log_validation():
    if os.path.exists(f"{DATA_DIR}/grafo_saida.ttl"):
        tamanho = os.path.getsize(f"{DATA_DIR}/grafo_saida.ttl")
        print(f" Grafo RDF validado! Tamanho: {tamanho} bytes.")
    else:
        raise FileNotFoundError(" ERRO: O arquivo RDF não foi gerado.")

def load_to_graphdb():
    print("Iniciando a carga do RDF no GraphDB...")
    file_path = f"{DATA_DIR}/grafo_saida.ttl"
    
    
    headers = {'Content-Type': 'application/x-turtle'}
    
    with open(file_path, 'rb') as f:
        data = f.read()
        
    response = requests.post(GRAPHDB_URL, headers=headers, data=data)
    
    if response.status_code in [200, 204]:
        print(" Dados carregados com sucesso no GraphDB (Load)!")
    else:
        raise Exception(f" Falha ao carregar dados: {response.status_code} - {response.text}")

with DAG(
    dag_id="semantic_etl_pipeline",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    tags=["TCC", "ETL Semântico", "Ontologia"]
) as dag:

    # Task 1: Extract (Validação do CSV)
    extract_and_validate = PythonOperator(
        task_id="extract_and_validate",
        python_callable=log_start
    )

    # Task 2: Transform (Execução do Mapeamento RML)
    execute_transform = BashOperator(
        task_id="execute_transform",
        bash_command=f"cd {DATA_DIR} && java -jar {RML_MAPPER_JAR} -m mapping.rml.ttl -o grafo_saida.ttl -s turtle"
    )

    # Task 3: Validação da Transformação
    validate_rdf = PythonOperator(
        task_id="validate_rdf",
        python_callable=log_validation
    )

    # Task 4: Load (Carga no GraphDB)
    load_graph = PythonOperator(
        task_id="load_graph",
        python_callable=load_to_graphdb
    )

    # Orquestração do Pipeline Completo: Extract -> Transform -> Load
    extract_and_validate >> execute_transform >> validate_rdf >> load_graph
