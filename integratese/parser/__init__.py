"""Parser de documentos Word (.docx) do IntegraTese.

Módulo responsável pela leitura e extração estruturada de arquivos .docx,
incluindo parágrafos, estilos, runs, propriedades, headings, campos Zotero,
imagens, equações e notas de rodapé.
"""

from integratese.parser.document_parser import DocumentParser
from integratese.parser.equation_extractor import EquationExtractor
from integratese.parser.footnote_extractor import FootnoteExtractor
from integratese.parser.image_extractor import ImageExtractor
from integratese.parser.zotero_extractor import (
    extract_zotero_fields,
    extract_zotero_fields_from_paragraph,
)

__all__ = [
    "DocumentParser",
    "EquationExtractor",
    "FootnoteExtractor",
    "ImageExtractor",
    "extract_zotero_fields",
    "extract_zotero_fields_from_paragraph",
]
