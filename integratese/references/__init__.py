"""Módulo de referências cruzadas e numeração independente por artigo.

Responsável pela renumeração de elementos gráficos (figuras, tabelas,
quadros, equações), notas de rodapé e apêndices/anexos dentro de cada
artigo, além da atualização de referências cruzadas no texto.
"""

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
