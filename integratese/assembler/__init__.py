"""Módulo assembler do IntegraTese.

Contém os componentes responsáveis pela montagem do documento final
a partir do template e dos conteúdos mapeados — tanto em modo tese
completa quanto em modo artigo isolado.
"""

from __future__ import annotations

from integratese.assembler.list_generator import ListEntry, ListGenerator
from integratese.assembler.template_loader import (
    TemplateValidationError,
    load_custom_template,
    validate_custom_template,
)
from integratese.assembler.thesis_assembler import ThesisAssembler
from integratese.assembler.toc_generator import (
    generate_toc,
    ensure_heading_styles,
    apply_heading_style_to_paragraph,
)

__all__ = [
    "ListEntry",
    "ListGenerator",
    "TemplateValidationError",
    "ThesisAssembler",
    "apply_heading_style_to_paragraph",
    "ensure_heading_styles",
    "generate_toc",
    "load_custom_template",
    "validate_custom_template",
]
