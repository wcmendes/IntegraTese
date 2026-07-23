"""Módulo de validação de conformidade do documento final.

Contém checkers para verificação de URLs, referências duplicadas,
contagem de palavras, formatação de headings, resolução de imagens
e outras validações de conformidade com as normas FUCAPE.

Requisitos atendidos:
- 14.1: Produzir Relatório de Validação indicando problemas de conformidade
- 14.7: Classificar cada problema por severidade (error, warning)
- 46.1: Relatório HTML com links internos (âncoras) para cada categoria
- 46.2: Seções: resumo executivo, erros críticos, avisos, contagens e estatísticas
- 46.3: Links de navegação no topo para saltar a cada seção
- 46.4: Salvar HTML no mesmo diretório do Documento_Final
"""

from integratese.validator.report import generate_html_report, generate_text_report, save_html_report
from integratese.validator.validator import BaseChecker, Validator

__all__ = [
    "BaseChecker",
    "Validator",
    "generate_html_report",
    "generate_text_report",
    "save_html_report",
]
