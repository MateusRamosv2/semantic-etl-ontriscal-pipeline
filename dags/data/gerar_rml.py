"""Gera as regras usadas pelo RMLMapper. Execute a partir da pasta dos dados."""
import argparse
import csv
from pathlib import Path

QUALITATIVO = "Dados_Sinteticos.csv"
QUANTITATIVO = "observacoes_quantitativas_sinteticas.csv"
CAMPOS_QUANTITATIVOS = (
    "caso_ref", "semana", "dias_com_pensamento_registrado", "dias_com_esquiva_registrada",
)
colunas_clinicas = [
    'Acceptance', 'Anxiety', 'AutomaticThinking', 'AvoidanceOfThreateningSignsOrSituations', 
    'BehaviorAspects', 'CognitiveDistortion', 'CognitiveRestructuring', 'ContextualAspect', 
    'CopingStrategies', 'CoreBelief', 'DecisionMaking', 'Devaluation', 'DiaphragmaticBreathing', 
    'EmotionalAspects', 'EmotionRegulation', 'EvidenceAnalysis', 'Excited', 'ExposureTechniques', 
    'Generalization', 'Helplessness', 'IntermediateBelief', 'MaximizationOfTheNegative', 'MindReading', 
    'Perfectionism', 'PredictionOfTheFuture', 'ProblemSolving', 'Psychoeducation', 'RecordingDysfunctionalThoughts', 
    'Rules', 'Sadness', 'SituationalAspects', 'Sleep', 'SocialSkillsTechniques', 'SocialVulnerability', 
    'SocraticQuestioning', 'SwitchingRoles', 'TherapeuticAction', 'Validation'
]

def ler_csv(nome, obrigatorias):
    with Path(nome).open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        cabecalho = leitor.fieldnames or []
        ausentes = sorted(set(obrigatorias) - set(cabecalho))
        if ausentes or len(set(cabecalho)) != len(cabecalho):
            raise ValueError(f"{nome}: cabeçalho inválido. Colunas ausentes: {ausentes}.")
        linhas = list(leitor)
    if not linhas or any(None in linha or None in linha.values() for linha in linhas):
        raise ValueError(f"{nome}: arquivo vazio ou linha com número incorreto de campos.")
    return linhas


def conferir_csvs():
    quali = ler_csv(QUALITATIVO, ["id_case", "User", *colunas_clinicas])
    quanti = ler_csv(QUANTITATIVO, CAMPOS_QUANTITATIVOS)
    casos = {linha["id_case"] for linha in quali}
    if any(not caso.strip() for caso in casos):
        raise ValueError(f"{QUALITATIVO}: id_case vazio.")
    chaves = set()
    for numero, linha in enumerate(quanti, start=2):
        caso = linha["caso_ref"]
        semana = int(linha["semana"])
        chave = (caso, semana)
        if caso not in casos or semana < 1 or chave in chaves:
            raise ValueError(f"{QUANTITATIVO}, linha {numero}: caso ausente ou semana inválida/repetida.")
        for campo in CAMPOS_QUANTITATIVOS[2:]:
            if not 0 <= int(linha[campo]) <= 7:
                raise ValueError(f"{QUANTITATIVO}, linha {numero}: {campo} fora do intervalo 0 a 7.")
        chaves.add(chave)
    print(f"Entradas conferidas: {len(quali)} linhas qualitativas, {len(quanti)} observações quantitativas.")


def regras_qualitativas():
    rml_content = """@prefix rr: <http://www.w3.org/ns/r2rml#> .
@prefix rml: <http://semweb.mmlab.be/ns/rml#> .
@prefix ql: <http://semweb.mmlab.be/ns/ql#> .
@prefix ontriscal: <http://ontriscal#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@base <http://ontriscal#> .

# ==========================================
# 1. MAPEAMENTO DO PACIENTE (SUJEITO PRINCIPAL)
# ==========================================
<#PatientMap> a rr:TriplesMap ;
    rml:logicalSource [ rml:source "Dados_Sinteticos.csv" ; rml:referenceFormulation ql:CSV ] ;
    rr:subjectMap [
        rr:template "http://ontriscal#Patient/{id_case}" ;
        rr:class ontriscal:Patient
    ] ;
    rr:predicateObjectMap [
        rr:predicate rdfs:label ;
        rr:objectMap [ rml:reference "User" ]
    ] ;
"""

    # Gerando os relacionamentos dinamicamente (garantindo URI única por coluna)
    for col in colunas_clinicas:
        rml_content += f"""    rr:predicateObjectMap [
            rr:predicate ontriscal:patientHasClinicalData ;
            rr:objectMap [ rr:template "http://ontriscal#{col}/{{id_case}}" ; rr:termType rr:IRI ]
        ] ;\n"""

    # Troca o último ponto e vírgula por ponto final
    rml_content = rml_content.rsplit(';', 1)[0] + '.\n\n# ==========================================\n# 2. MAPEAMENTO DAS VARIÁVEIS CLÍNICAS\n# ==========================================\n\n'

    # Gerando as instâncias dinamicamente para cada coluna (Garantindo que o nome do Map seja único)
    for col in colunas_clinicas:
        class_name = col.replace("Aspects", "Aspect") # Ajusta o plural para bater com a ontologia
        if col == 'SituationalAspects':
            class_name = 'ContextualAspect'
        
        rml_content += f"""<#{col}Map> a rr:TriplesMap ;
        rml:logicalSource [ rml:source "Dados_Sinteticos.csv" ; rml:referenceFormulation ql:CSV ] ;
        rr:subjectMap [
            rr:template "http://ontriscal#{col}/{{id_case}}" ;
            rr:class ontriscal:{class_name}
        ] ;
        rr:predicateObjectMap [
            rr:predicate rdfs:label ;
            rr:objectMap [ rml:reference "{col}" ]
        ] .\n\n"""
    return rml_content


REGRAS_QUANTITATIVAS = """
@prefix sim: <https://example.org/tcc/simulacao#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

# Acrescenta observações semanais totalmente fictícias ao caso de demonstração.
<#ObservacaoSemanalMap> a rr:TriplesMap ;
    rml:logicalSource [ rml:source "observacoes_quantitativas_sinteticas.csv" ; rml:referenceFormulation ql:CSV ] ;
    rr:subjectMap [
        rr:template "https://example.org/tcc/simulacao/caso/{caso_ref}/semana/{semana}" ;
        rr:class sim:ObservacaoSemanalSintetica
    ] ;
    rr:predicateObjectMap [
        rr:predicate sim:semana ;
        rr:objectMap [ rml:reference "semana" ; rr:datatype xsd:integer ]
    ] ;
    rr:predicateObjectMap [
        rr:predicate sim:diasComPensamentoRegistrado ;
        rr:objectMap [ rml:reference "dias_com_pensamento_registrado" ; rr:datatype xsd:integer ]
    ] ;
    rr:predicateObjectMap [
        rr:predicate sim:diasComEsquivaRegistrada ;
        rr:objectMap [ rml:reference "dias_com_esquiva_registrada" ; rr:datatype xsd:integer ]
    ] .

<#VinculoComCasoMap> a rr:TriplesMap ;
    rml:logicalSource [ rml:source "observacoes_quantitativas_sinteticas.csv" ; rml:referenceFormulation ql:CSV ] ;
    rr:subjectMap [ rr:template "http://ontriscal#Patient/{caso_ref}" ] ;
    rr:predicateObjectMap [
        rr:predicate sim:temObservacaoSemanal ;
        rr:objectMap [
            rr:template "https://example.org/tcc/simulacao/caso/{caso_ref}/semana/{semana}" ;
            rr:termType rr:IRI
        ]
    ] .
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quali-quanti", action="store_true", help="Verifica e mapeia os dois CSVs.")
    args = parser.parse_args()
    conteudo = regras_qualitativas()
    destino = Path("mapping.rml.ttl")
    if args.quali_quanti:
        conferir_csvs()
        conteudo += REGRAS_QUANTITATIVAS
        destino = Path("mapping_quali_quanti.rml.ttl")
    destino.write_text(conteudo, encoding="utf-8")
    print(f"Mapeamento gerado: {destino.resolve()}")


if __name__ == "__main__":
    main()
