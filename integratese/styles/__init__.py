"""Motor de estilos FUCAPE para formatação de documentos Word.

Contém o StyleEngine para aplicação e correção de estilos conforme
as normas do template FUCAPE, além de formatadores específicos para
headings por nível, tabelas (IBGE), ilustrações (figuras, quadros, gráficos),
citações diretas (curtas e longas) e detecção/formatação de palavras estrangeiras.
"""

from integratese.styles.citation_formatter import CitationFormatter
from integratese.styles.engine import StyleChange, StyleEngine
from integratese.styles.figure_formatter import FigureFormatter
from integratese.styles.foreign_words import (
    ForeignWordDetector,
    ForeignWordDictionary,
    ForeignWordMatch,
)
from integratese.styles.heading_formatter import HeadingFormatter
from integratese.styles.table_formatter import TableFormatter

__all__ = [
    "StyleEngine",
    "StyleChange",
    "HeadingFormatter",
    "TableFormatter",
    "FigureFormatter",
    "CitationFormatter",
    "ForeignWordDetector",
    "ForeignWordDictionary",
    "ForeignWordMatch",
]
