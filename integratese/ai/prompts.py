"""Prompts para o módulo de IA do IntegraTese.

Contém os templates de prompt utilizados pelos clientes de IA
para análise de estrutura de documentos e classificação de citações.
"""

from __future__ import annotations

# Prompt para análise de estrutura de documentos acadêmicos
STRUCTURE_ANALYSIS_PROMPT = """Analise o seguinte texto acadêmico e identifique a estrutura de seções.

Para cada seção detectada, forneça:
- title: Nome/título da seção
- level: Nível hierárquico (1 = seção principal, 2 = subseção, 3 = sub-subseção)
- section_type: Tipo semântico (introduction, theoretical_framework, methodology, results, discussion, conclusion, references, abstract, unknown)
- start_position: Posição aproximada em caracteres onde a seção inicia

Responda APENAS em formato JSON com a seguinte estrutura:
{{
  "sections": [
    {{
      "title": "Nome da Seção",
      "level": 1,
      "section_type": "introduction",
      "start_position": 0,
      "confidence": 0.9
    }}
  ],
  "overall_confidence": 0.85
}}

Texto para análise:
---
{text}
---
"""

# Prompt para classificação de citações
CITATION_CLASSIFICATION_PROMPT = """Classifique o seguinte trecho de texto acadêmico quanto ao tipo de citação.

Tipos possíveis:
- "direta_curta": Citação direta (reprodução literal) com menos de 40 palavras
- "direta_longa": Citação direta (reprodução literal) com 40 ou mais palavras
- "indireta": Paráfrase ou menção indireta ao autor (não reproduz literalmente)

Considere:
- Citações diretas reproduzem fielmente as palavras do autor original
- Citações diretas frequentemente estão entre aspas ou em bloco recuado
- Citações indiretas reformulam a ideia com palavras próprias
- A contagem de palavras da citação é: {word_count} palavras

Responda APENAS em formato JSON:
{{
  "citation_type": "direta_curta|direta_longa|indireta",
  "confidence": 0.9,
  "reasoning": "Breve justificativa da classificação"
}}

Trecho:
---
{text}
---
"""

# Prompt para sugestão de mapeamento de documento para seção do template
MAPPING_SUGGESTION_PROMPT = """Analise o resumo do documento abaixo e sugira qual seção do template de tese FUCAPE é a mais adequada para alocá-lo.

Seções disponíveis no template:
{available_sections}

Considere:
- "introducao_geral": Texto introdutório da tese como um todo
- "artigo_1", "artigo_2", "artigo_3": Artigos acadêmicos individuais
- "conclusao_geral": Conclusão/considerações finais da tese
- "agradecimentos": Agradecimentos do autor
- "resumo": Resumo geral da tese
- "abstract": Abstract geral da tese
- "epigrafe": Citação inspiradora

Responda APENAS em formato JSON:
{{
  "suggested_section": "nome_da_secao",
  "confidence": 0.9,
  "reasoning": "Breve justificativa"
}}

Resumo do documento:
---
{doc_summary}
---
"""
