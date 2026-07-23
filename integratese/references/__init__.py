"""Módulo de referências cruzadas e numeração independente por artigo.

Responsável pela renumeração de elementos gráficos (figuras, tabelas,
quadros, equações), notas de rodapé e apêndices/anexos dentro de cada
artigo, além da atualização de referências cruzadas no texto e
verificação de consistência entre citações e lista de referências.
"""

from integratese.references.citation_checker import (
    CitationChecker,
    CitationCheckResult,
    CitationEntry,
    ReferenceEntry,
    check_citation_reference_consistency,
    extract_citations_from_text,
    extract_references_from_list,
    generate_validation_issues,
)
from integratese.references.numbering import (
    NumberingMap,
    renumber_figures,
    renumber_tables,
    renumber_charts,
    renumber_equations,
    renumber_footnotes,
    rename_appendices,
    rename_annexes,
    renumber_article_elements,
)

__all__ = [
    "CitationChecker",
    "CitationCheckResult",
    "CitationEntry",
    "ReferenceEntry",
    "check_citation_reference_consistency",
    "extract_citations_from_text",
    "extract_references_from_list",
    "generate_validation_issues",
    "NumberingMap",
    "renumber_figures",
    "renumber_tables",
    "renumber_charts",
    "renumber_equations",
    "renumber_footnotes",
    "rename_appendices",
    "rename_annexes",
    "renumber_article_elements",
]
