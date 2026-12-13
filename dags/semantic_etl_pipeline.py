"""ETL quali-quanti. As quatro tarefas usam a mesma pasta de execução no volume dags/data."""
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

DATA_DIR = Path("/opt/airflow/dags/data")
JAR = DATA_DIR / "rmlmapper.jar"
CSV_QUALI = "Dados_Sinteticos.csv"
CSV_QUANTI = "observacoes_quantitativas_sinteticas.csv"
GRAPHDB_URL = "http://graphdb:7200/repositories/ontriscal/statements"


def preparar_entradas(run_id):
    if not JAR.is_file():
        raise FileNotFoundError(JAR)
    # O mesmo run_id volta aos mesmos dados em uma tentativa de reexecução.
    chave = hashlib.sha256(run_id.encode("utf-8")).hexdigest()
    raiz = DATA_DIR / "execucoes_quali_quanti"
    raiz.mkdir(exist_ok=True)
    destino = raiz / chave
    if not destino.is_dir():
        with tempfile.TemporaryDirectory(dir=raiz) as tmp:
            pasta = Path(tmp) / "entrada"
            pasta.mkdir()
            for nome in (CSV_QUALI, CSV_QUANTI):
                shutil.copyfile(DATA_DIR / nome, pasta / nome)
            subprocess.run(
                [sys.executable, str(DATA_DIR / "gerar_rml.py"), "--quali-quanti"],
                cwd=pasta, check=True,
            )
            pasta.rename(destino)
    print(f"Arquivos desta execução: {destino}")
    return str(destino)


def triplas_do_turtle(arquivo):
    # RIOT vem no JAR 6.2.2 usado na defesa. Os mapeamentos geram IRIs e literais.
    processo = subprocess.run(
        ["java", "-cp", str(JAR), "riotcmd.riot", "--output=NTRIPLES", str(arquivo)],
        stdout=subprocess.PIPE, check=True,
    )
    return set(processo.stdout.splitlines())


def validar_rdf(ti):
    pasta = Path(ti.xcom_pull(task_ids="extract_and_validate"))
    triplas = triplas_do_turtle(pasta / "grafo_quali_quanti.ttl")
    # Confira as semanas do CSV de origem, inclusive literais de valor zero.
    sim = "https://example.org/tcc/simulacao#"
    inteiro = "<http://www.w3.org/2001/XMLSchema#integer>"
    tipo = "<http://www.w3.org/1999/02/22-rdf-syntax-ns#type>"
    with (pasta / CSV_QUANTI).open(encoding="utf-8-sig", newline="") as entrada:
        for linha in csv.DictReader(entrada):
            caso = quote(linha["caso_ref"], safe="")
            semana = quote(linha["semana"], safe="")
            paciente = f"<http://ontriscal#Patient/{caso}>"
            obs = f"<https://example.org/tcc/simulacao/caso/{caso}/semana/{semana}>"
            esperadas = [
                f"{paciente} {tipo} <http://ontriscal#Patient> .",
                f"{paciente} <http://ontriscal#patientHasClinicalData> <http://ontriscal#AutomaticThinking/{caso}> .",
                f"{paciente} <{sim}temObservacaoSemanal> {obs} .",
                f"{obs} {tipo} <{sim}ObservacaoSemanalSintetica> .",
            ]
            for coluna, prop in [("semana", "semana"),
                                 ("dias_com_pensamento_registrado", "diasComPensamentoRegistrado"),
                                 ("dias_com_esquiva_registrada", "diasComEsquivaRegistrada")]:
                esperadas.append(f'{obs} <{sim}{prop}> "{linha[coluna]}"^^{inteiro} .')
            if any(tripla.encode("utf-8") not in triplas for tripla in esperadas):
                raise ValueError(f"Vínculo ou valor ausente no RDF do caso {caso}, semana {semana}.")
    print(f"Turtle lido: {len(triplas)} triplas distintas.")
    return len(triplas)


def carregar_e_conferir(ti, run_id):
    pasta = Path(ti.xcom_pull(task_ids="extract_and_validate"))
    arquivo = pasta / "grafo_quali_quanti.ttl"
    grafo = "urn:tcc:ontriscal:quali-quanti:" + pasta.name
    contexto = {"context": f"<{grafo}>"}
    url_carga = GRAPHDB_URL + "?" + urlencode(contexto)
    requisicao = Request(url_carga, data=arquivo.read_bytes(), method="POST",
                         headers={"Content-Type": "text/turtle"})
    with urlopen(requisicao, timeout=120) as resposta:
        status_carga = resposta.status
    url_leitura = GRAPHDB_URL + "?" + urlencode({**contexto, "infer": "false"})
    with urlopen(Request(url_leitura, headers={"Accept": "text/turtle"}), timeout=120) as resposta:
        exportado = pasta / "retorno_graphdb.ttl"
        exportado.write_bytes(resposta.read())
    enviadas = triplas_do_turtle(arquivo)
    recebidas = triplas_do_turtle(exportado)
    if not enviadas or enviadas != recebidas:
        raise ValueError(f"Conferência do GraphDB: {len(enviadas - recebidas)} triplas ausentes, "
                         f"{len(recebidas - enviadas)} adicionais.")
    relatorio = {
        "run_id": run_id, "conferido_em_utc": datetime.now(timezone.utc).isoformat(),
        "repositorio": "ontriscal", "grafo": grafo, "http_carga": status_carga,
        "triplas_no_turtle": len(enviadas), "triplas_explicitas_no_grafo": len(recebidas),
        "conjuntos_iguais": True,
    }
    texto = json.dumps(relatorio, indent=2, ensure_ascii=False)
    (pasta / "resultado_graphdb.json").write_text(texto + "\n", encoding="utf-8")
    print(texto)


with DAG(
    dag_id="semantic_etl_pipeline",
    start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    tags=["TCC", "ETL Semântico", "Ontologia"],
) as dag:
    extract_and_validate = PythonOperator(
        task_id="extract_and_validate", python_callable=preparar_entradas,
    )
    execute_transform = BashOperator(
        task_id="execute_transform",
        env={
            "PASTA_EXECUCAO": "{{ ti.xcom_pull(task_ids='extract_and_validate') }}",
            "RML_JAR": str(JAR),
        },
        append_env=True,
        bash_command="""
set -eu
cd "$PASTA_EXECUCAO"
tmp=$(mktemp -d .rml-XXXXXXXX)
trap 'rm -f "$tmp/novo.ttl"; rmdir "$tmp"' EXIT
java -jar "$RML_JAR" -m mapping_quali_quanti.rml.ttl -o "$tmp/novo.ttl" -s turtle
test -s "$tmp/novo.ttl"
mv "$tmp/novo.ttl" grafo_quali_quanti.ttl
""",
    )
    validate_rdf = PythonOperator(task_id="validate_rdf", python_callable=validar_rdf)
    load_graph = PythonOperator(task_id="load_graph", python_callable=carregar_e_conferir)
    extract_and_validate >> execute_transform >> validate_rdf >> load_graph
