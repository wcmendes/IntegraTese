"""Modelos de dados do IntegraTese.

Contém as dataclasses que representam a estrutura interna dos documentos,
metadados, mapeamentos, validação e configuração de template.
"""

from __future__ import annotations

from integratese.models.config import TemplateConfig
from integratese.models.document import (
    ArticleContent,
    EmbeddedImage,
    Equation,
    Footnote,
    Heading,
    Paragraph,
    ParagraphProperties,
    ParsedDocument,
    Run,
    Section,
    Style,
    ZoteroField,
)
from integratese.models.mapping import ArticleMapping, DocumentRef, ThesisMapping
from integratese.models.metadata import BancaMember, Metadata
from integratese.models.validation import (
    DocumentStatistics,
    ValidationIssue,
    ValidationReport,
)

__all__ = [
    # document.py
    "ArticleContent",
    "EmbeddedImage",
    "Equation",
    "Footnote",
    "Heading",
    "Paragraph",
    "ParagraphProperties",
    "ParsedDocument",
    "Run",
    "Section",
    "Style",
    "ZoteroField",
    # metadata.py
    "BancaMember",
    "Metadata",
    # mapping.py
    "ArticleMapping",
    "DocumentRef",
    "ThesisMapping",
    # validation.py
    "DocumentStatistics",
    "ValidationIssue",
    "ValidationReport",
    # config.py
    "TemplateConfig",
]
