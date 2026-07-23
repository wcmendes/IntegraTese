"""Configuração de template para formatação do documento.

Contém a dataclass TemplateConfig com todos os valores padrão
de formatação exigidos pelo template FUCAPE, podendo ser
sobrescritos por templates customizados.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TemplateConfig:
    """Configuração de estilos extraída do template .docx ou definida por padrão (FUCAPE).

    Todos os valores padrão correspondem às normas de formatação
    exigidas pela FUCAPE para teses de doutorado.
    """

    # Margens (cm)
    margin_top: float = 3.0
    margin_bottom: float = 2.0
    margin_left: float = 3.0
    margin_right: float = 2.0

    # Corpo do texto
    body_font: str = "Arial"
    body_size: float = 12.0
    body_line_spacing: float = 2.0  # duplo
    body_paragraph_indent: float = 1.25  # cm
    body_spacing_before: float = 6.0  # pt
    body_spacing_after: float = 6.0  # pt
    body_alignment: str = "justify"

    # Títulos por nível
    heading_font: str = "Arial"
    heading_size: float = 12.0
    heading_spacing_before: float = 24.0  # pt
    heading_spacing_after: float = 24.0  # pt
    heading_line_spacing: float = 1.0  # simples

    # Elementos gráficos (legendas)
    caption_font: str = "Arial"
    caption_size: float = 10.0

    # Citação em bloco
    block_quote_indent: float = 1.25  # cm
    block_quote_line_spacing: float = 1.0  # simples

    # Notas de rodapé
    footnote_font: str = "Arial"
    footnote_size: float = 10.0
    footnote_line_spacing: float = 1.0

    # Referências
    reference_line_spacing: float = 1.0
    reference_hanging_indent: float = 1.25  # cm
