# Engenharia de Dados: Como mapear dados heterogêneos utilizando o ETL semântico para gerar grafos de conhecimento

**Trabalho de Conclusão de Curso em Sistemas de Informação — Centro Universitário UniAcademia.**  
Autor: Mateus Ramos Vieira. Orientador: Evaldo de Oliveira da Silva.

O protótipo transforma dados tabulares de atendimentos psicoterápicos em um grafo RDF. O Apache Airflow coordena as tarefas, o RMLMapper aplica as regras de mapeamento e o GraphDB armazena as triplas. A ontologia ONTRISCAL fornece o vocabulário de referência.

## Dados do experimento

A entrada é um único CSV com **26 registros de um mesmo caso** (`id_case = 1`), sete campos de identificação e metadados e 38 atributos clínicos e terapêuticos. A diversidade estudada está no conteúdo das colunas, que incluem pensamentos automáticos, emoções e técnicas terapêuticas. A integração de fontes com esquemas distintos permanece como trabalho futuro.

O arquivo de origem, indicado pelo orientador como fonte de dados sintéticos, chama-se `da_quali_1.csv`. No protótipo, ele recebe o nome `Dados_Sinteticos.csv`. [CSV no projeto HOMOGENiSE](https://github.com/evaldo/homogenise/blob/master/sddquali/input/Data/da_quali_1.csv) · [ONTRISCAL no BioPortal](https://bioportal.bioontology.org/ontologies/ONTRISCAL)

## Arquivos e papéis

| Caminho a partir da raiz | Papel no experimento |
| --- | --- |
| [.env.example](.env.example) | Modelo das variáveis de ambiente. Copie-o para `.env` na configuração inicial. |
| [Dockerfile](Dockerfile) | Prepara a imagem do Airflow com Java para executar o RMLMapper. |
| [docker-compose.yaml](docker-compose.yaml) | Configura os serviços e a rede usada pelo Airflow e pelo GraphDB. |
| [dags/semantic_etl_pipeline.py](dags/semantic_etl_pipeline.py) | Define a DAG, suas quatro tarefas e o endereço de carga no GraphDB. |
| `dags/data/Dados_Sinteticos.csv` | Entrada tabular do experimento. O link para a fonte consta na seção anterior. |
| [dags/data/gerar_rml.py](dags/data/gerar_rml.py) | Gera uma regra para o paciente e uma para cada um dos 38 atributos. |
| [dags/data/mapping.rml.ttl](dags/data/mapping.rml.ttl) | Contém as regras declarativas aplicadas ao CSV. |
| `dags/data/ontriscal_gufo_owl.owl` | Documenta o vocabulário usado como referência para o mapeamento. |
| `dags/data/rmlmapper.jar` | Executável Java acionado pela tarefa de transformação. |
| `dags/data/grafo_saida.ttl` (gerado durante a execução) | Saída Turtle que a DAG envia ao GraphDB. O arquivo é ignorado pelo Git conforme o `.gitignore`. |

## Execução no ambiente do TCC

O ambiente descrito no TCC usa Docker sobre WSL2, OpenJDK 17 na imagem do Airflow e GraphDB 10.1.5. A DAG tem acionamento manual.

1. Na primeira configuração, a partir da raiz do projeto no WSL2, execute `cp .env.example .env` e revise os valores em `.env` antes de iniciar os contêineres.
2. Confira se `dags/data/` contém `Dados_Sinteticos.csv`, `mapping.rml.ttl` e `rmlmapper.jar`. Esse diretório deve estar disponível no contêiner em `/opt/airflow/dags/data`, com permissão de escrita. Para regenerar as regras, execute `(cd dags/data && python gerar_rml.py)` na raiz do projeto. O script sobrescreve o mapeamento nesse diretório.
3. Inicie o Airflow e o GraphDB na mesma rede do Docker Compose. Crie ou selecione o repositório `ontriscal` no GraphDB. A DAG usa o endereço interno `http://graphdb:7200/repositories/ontriscal/statements`. O serviço deve estar acessível a partir do contêiner que executa as tarefas.
4. Na interface do Airflow, acione a DAG `semantic_etl_pipeline` e acompanhe os registros de cada tarefa.

| Tarefa | O que faz |
| --- | --- |
| `extract_and_validate` | Verifica a presença do CSV de entrada. |
| `execute_transform` | Executa o RMLMapper com as regras de `mapping.rml.ttl` e grava `grafo_saida.ttl`. |
| `validate_rdf` | Verifica a existência do arquivo Turtle e registra seu tamanho em bytes. |
| `load_graph` | Envia o Turtle ao GraphDB por HTTP e verifica o código de resposta. |

## Resultado e conferência

Na execução relatada no TCC, o GraphDB indicou **233 triplas** após a carga. A inspeção foi manual: para os recursos examinados, compararam-se os literais do Turtle com os valores do CSV e conferiu-se sua representação na interface do GraphDB.

O trecho abaixo mostra como o RDF associa o paciente do caso 1 a um recurso que reúne seus relatos de pensamentos automáticos.

```turtle
@prefix ontriscal: <http://ontriscal#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

<http://ontriscal#Patient/1> a ontriscal:Patient ;
    ontriscal:patientHasClinicalData <http://ontriscal#AutomaticThinking/1> .

<http://ontriscal#AutomaticThinking/1> a ontriscal:AutomaticThinking ;
    rdfs:label "Penso que não vou dar conta" .
```

### Consulta SPARQL ilustrativa

A consulta permite conferir a tipagem e a ligação do exemplo em um repositório que contenha o grafo.

```sparql
PREFIX ontriscal: <http://ontriscal#>

ASK {
  <http://ontriscal#Patient/1> a ontriscal:Patient ;
      ontriscal:patientHasClinicalData <http://ontriscal#AutomaticThinking/1> .
  <http://ontriscal#AutomaticThinking/1> a ontriscal:AutomaticThinking .
}
```

**Resultado esperado:** `true`, conforme as triplas do arquivo Turtle. A consulta é um exemplo de uso posterior. A avaliação original se limitou à execução do pipeline, à conferência da carga e à inspeção dos exemplos selecionados. A reprodução completa em outra máquina permanece por avaliar.
