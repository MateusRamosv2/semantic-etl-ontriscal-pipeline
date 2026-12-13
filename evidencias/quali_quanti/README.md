# Execução complementar do ETL semântico com a ONTRISCAL

Em 13 de dezembro de 2026, a DAG `semantic_etl_pipeline` processou dois CSVs sintéticos com esquemas distintos. O arquivo qualitativo contém 26 registros do mesmo caso. O segundo arquivo contém quatro observações semanais fictícias. Os identificadores `id_case` e `caso_ref` vinculam os dados ao mesmo paciente para o teste.

## Resultado da execução

| Verificação | Resultado observado |
| --- | --- |
| Triplas distintas no Turtle | 253 |
| Resposta HTTP à carga no repositório `ontriscal` | 204 |
| Triplas explícitas recuperadas do grafo nomeado | 253 |
| Comparação do conteúdo com o arquivo enviado | Conjuntos iguais |

O [relatório da DAG](resultado_graphdb.json) identifica a execução e o grafo. Os logs de [validação do Turtle](airflow_validate_rdf.webp) e de [carga e releitura](airflow_load_graph.webp) documentam as duas etapas. A contagem refere-se ao grafo nomeado dessa execução. As 233 triplas do mapeamento qualitativo estão incluídas no total. As quatro semanas acrescentam 20 triplas.

## Como ver o grafo

![Recorte do caso 1 com um relato qualitativo e duas medidas simuladas](figura_7.png)

O recurso do paciente se liga ao recurso de pensamentos automáticos e à observação da semana 1. Na observação, os valores simulados são três dias com pensamentos automáticos registrados e um dia com esquiva registrada. O arquivo qualitativo não identifica em que semana cada relato ocorreu.

Para recuperar as cinco triplas da figura, selecione o repositório `ontriscal` no GraphDB, abra o editor SPARQL e execute a [consulta de visualização](visualizar_figura_7.rq). A consulta já contém o identificador do grafo registrado no JSON. Trata-se de uma consulta de exploração posterior à carga. A conferência registrada pela DAG usou a API HTTP e a comparação dos conjuntos de triplas.
