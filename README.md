# Engenharia de Dados: Como mapear dados heterogêneos utilizando o ETL semântico para gerar grafos de conhecimento

**Trabalho de Conclusão de Curso em Sistemas de Informação — Centro Universitário UniAcademia.**  
Autor: Mateus Ramos Vieira. Orientador: Evaldo de Oliveira da Silva.

O protótipo transforma dados tabulares de atendimentos psicoterápicos em um grafo RDF. O Apache Airflow coordena as tarefas, o RMLMapper aplica as regras de mapeamento e o GraphDB armazena as triplas. A ontologia ONTRISCAL fornece o vocabulário de referência.

## Dados do experimento

O experimento principal utilizou `Dados_Sinteticos.csv`, com 26 registros qualitativos de um mesmo caso (`id_case = 1`), sete campos de identificação e metadados e 38 atributos clínicos e terapêuticos. Na execução complementar, a DAG processou esse arquivo junto com `observacoes_quantitativas_sinteticas.csv`, que contém quatro observações semanais simuladas. As colunas `id_case` e `caso_ref` vinculam os dois arquivos ao mesmo caso.

O CSV quantitativo contém o número da semana, os dias com registro de pensamentos automáticos e os dias com registro de esquiva. As contagens variam de zero a sete e foram definidas para testar o mapeamento de valores inteiros, inclusive zero. O vínculo entre as fontes ocorre no nível do caso. O CSV qualitativo não informa em qual semana ocorreu cada relato.

O arquivo de origem, indicado pelo orientador como fonte de dados sintéticos, chama-se `da_quali_1.csv`. No protótipo, ele recebe o nome `Dados_Sinteticos.csv`. [CSV no projeto HOMOGENiSE](https://github.com/evaldo/homogenise/blob/master/sddquali/input/Data/da_quali_1.csv) · [ONTRISCAL no BioPortal](https://bioportal.bioontology.org/ontologies/ONTRISCAL)

## Arquivos e papéis

| Caminho a partir da raiz | Papel no experimento |
| --- | --- |
| [.env.example](.env.example) | Modelo das variáveis de ambiente. Copie-o para `.env` na configuração inicial. |
| [Dockerfile](Dockerfile) | Prepara a imagem do Airflow com Java para executar o RMLMapper. |
| [docker-compose.yaml](docker-compose.yaml) | Configura os serviços e a rede usada pelo Airflow e pelo GraphDB. |
| [dags/semantic_etl_pipeline.py](dags/semantic_etl_pipeline.py) | Define as quatro tarefas da DAG, a carga em um grafo nomeado e a conferência do conteúdo recuperado do GraphDB. |
| `dags/data/Dados_Sinteticos.csv` | Entrada qualitativa utilizada nas duas execuções. A fonte está indicada na seção anterior. |
| [dags/data/gerar_rml.py](dags/data/gerar_rml.py) | Sem argumentos, gera o mapeamento qualitativo. Com `--quali-quanti`, confere os dois CSVs e gera o mapeamento conjunto. |
| [dags/data/mapping.rml.ttl](dags/data/mapping.rml.ttl) | Mapeamento do experimento principal, que utilizou apenas o CSV qualitativo. |
| `dags/data/ontriscal_gufo_owl.owl` | Documenta o vocabulário usado como referência para o mapeamento. |
| `dags/data/rmlmapper.jar` | Executável Java acionado pela tarefa de transformação. |
| `dags/data/grafo_saida.ttl` (gerado durante a execução) | Saída Turtle que a DAG envia ao GraphDB. O arquivo é ignorado pelo Git conforme o `.gitignore`. |
| [dags/data/observacoes_quantitativas_sinteticas.csv](dags/data/observacoes_quantitativas_sinteticas.csv) | Entrada quantitativa com quatro observações semanais simuladas do caso 1. |
| [dags/data/mapping_quali_quanti.rml.ttl](dags/data/mapping_quali_quanti.rml.ttl) | Cópia de referência do mapeamento conjunto. A DAG gera as regras na pasta de cada execução. |
| `dags/data/execucoes_quali_quanti/` | Contém uma subpasta por execução com as entradas, o mapeamento, o Turtle gerado, o Turtle recuperado e o relatório JSON. |
| [evidencias/quali_quanti/](evidencias/quali_quanti/) | Reúne o relatório, as capturas do Airflow, a figura e a consulta de visualização da execução documentada. |


## Execução no ambiente do TCC

O ambiente descrito no TCC usa Docker sobre WSL2, OpenJDK 17 na imagem do Airflow e GraphDB 10.1.5. A DAG tem acionamento manual.

1. Na primeira configuração, a partir da raiz do projeto no WSL2, execute `cp .env.example .env` e revise os valores em `.env` antes de iniciar os contêineres.
2. Confira se `dags/data/` contém `Dados_Sinteticos.csv`, `observacoes_quantitativas_sinteticas.csv`, `gerar_rml.py` e `rmlmapper.jar`. Esse diretório deve estar montado em `/opt/airflow/dags/data` com permissão de escrita. Ao iniciar uma execução, a DAG copia os dois CSVs para uma pasta própria e chama `gerar_rml.py --quali-quanti` para gerar o mapeamento utilizado pelo RMLMapper.
3. Inicie o Airflow e o GraphDB na mesma rede do Docker Compose. Crie ou selecione o repositório `ontriscal` no GraphDB. A DAG usa o endereço interno `http://graphdb:7200/repositories/ontriscal/statements`. O serviço deve estar acessível a partir do contêiner que executa as tarefas.
4. Na interface do Airflow, acione a DAG `semantic_etl_pipeline` e acompanhe os registros de cada tarefa.

| Tarefa | O que faz |
| --- | --- |
| `extract_and_validate` | Prepara os dois CSVs, confere os campos, o vínculo entre os casos e os valores quantitativos e gera `mapping_quali_quanti.rml.ttl`. |
| `execute_transform` | Executa o RMLMapper com o mapeamento conjunto e grava `grafo_quali_quanti.ttl` na pasta da execução. |
| `validate_rdf` | Lê o Turtle, conta as triplas distintas e verifica os vínculos e valores esperados para cada observação semanal. |
| `load_graph` | Envia o Turtle a um grafo nomeado no GraphDB, recupera suas triplas explícitas por HTTP, compara os conjuntos e grava `resultado_graphdb.json`. |

## Resultado e conferência

Na execução complementar de 13 de dezembro de 2026, o processamento dos dois CSVs produziu **253 triplas distintas**. As quatro observações semanais acrescentaram 20 triplas às 233 do mapeamento qualitativo. O GraphDB respondeu à carga com HTTP 204. A DAG recuperou as **253 triplas explícitas do grafo nomeado** e verificou que o conjunto coincidia com o conteúdo do Turtle enviado. O [relatório da execução](evidencias/quali_quanti/resultado_graphdb.json) registra o identificador do grafo e o resultado da comparação.

A [Figura 7](evidencias/quali_quanti/figura_7.png) mostra como um relato qualitativo e as contagens da primeira semana simulada se ligam ao mesmo caso. A [consulta de visualização](evidencias/quali_quanti/visualizar_figura_7.rq) permite recuperar esse recorte no GraphDB. As [instruções e capturas do Airflow](evidencias/quali_quanti/) acompanham o exemplo.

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
