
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


for col in colunas_clinicas:
    rml_content += f"""    rr:predicateObjectMap [
        rr:predicate ontriscal:patientHasClinicalData ;
        rr:objectMap [ rr:template "http://ontriscal#{col}/{{id_case}}" ; rr:termType rr:IRI ]
    ] ;\n"""


rml_content = rml_content.rsplit(';', 1)[0] + '.\n\n# ==========================================\n# 2. MAPEAMENTO DAS VARIÁVEIS CLÍNICAS\n# ==========================================\n\n'


for col in colunas_clinicas:
    class_name = col.replace("Aspects", "Aspect") 
    if col == 'SituationalAspects': class_name = 'ContextualAspect'
    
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


with open('mapping.rml.ttl', 'w', encoding='utf-8') as f:
    f.write(rml_content)

print(" Arquivo 'mapping.rml.ttl' gerado com sucesso com TODAS as colunas mapeadas!")