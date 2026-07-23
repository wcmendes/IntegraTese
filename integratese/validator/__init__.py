"""Módulo de validação de conformidade do documento final.

Contém checkers para verificação de URLs, referências duplicadas,
contagem de palavras, formatação de headings, resolução de imagens
e outras validações de conformidade com as normas FUCAPE.

Requisitos atendidos:
- 14.1: Produzir Relatório de Validação indicando problemas de conformidade
- 14.7: Classificar cada problema por severidade (error, warning)
"""

from integratese.validator.validator import BaseChecker, Validator

__all__ = ["BaseChecker", "Validator"]
