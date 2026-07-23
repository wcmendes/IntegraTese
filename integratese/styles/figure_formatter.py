"""Formatador de ilustrações (Figuras, Quadros, Gráficos) conforme normas FUCAPE.

Aplica formatação de ilustrações para tese de doutorado:
- Título: acima, "Tipo N — Título", Arial 10, sem negrito
- Fonte: abaixo, "Fonte: ...", Arial 10
- Legendas/notas: abaixo da fonte, Arial 10
"""

from __future__ import annotations

import logging
from typing import Literal, Optional

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from docx.text.paragraph import Paragraph

from integratese.models.config import TemplateConfig

logger = logging.getLogger(__name__)

# Tipos de ilustração válidos
IllustrationType = Literal["Figura", "Quadro", "Gráfico"]

_VALID_TYPES: set[str] = {"Figura", "Quadro", "Gráfico"}


class FigureFormatter:
    """Formatador de ilustrações no padrão FUCAPE.

    Suporta figuras, quadros e gráficos com formatação uniforme:
    título superior, fonte inferior, e legendas/notas abaixo da fonte.

    Args:
        template: Configuração de estilos do template. Se None, usa defaults FUCAPE.
    """

    def __init__(self, template: Optional[TemplateConfig] = None) -> None:
        self.template = template or TemplateConfig()

    @property
    def caption_font(self) -> str:
        """Fonte para legendas de ilustrações."""
        return self.template.caption_font

    @property
    def caption_size(self) -> float:
        """Tamanho da fonte para legendas de ilustrações (pt)."""
        return self.template.caption_size

    def format_title(
        self,
        paragraph: Paragraph,
        illustration_type: IllustrationType,
        number: int,
        title: str,
    ) -> None:
        """Formata o título de uma ilustração: 'Tipo N — Título'.

        O título é posicionado acima da ilustração, centralizado, em Arial 10, sem negrito.

        Args:
            paragraph: Parágrafo python-docx onde inserir o título.
            illustration_type: Tipo da ilustração ('Figura', 'Quadro', 'Gráfico').
            number: Número de ordem da ilustração.
            title: Texto do título (sem 'Tipo N —').

        Raises:
            ValueError: Se o tipo de ilustração não for válido.
        """
        if illustration_type not in _VALID_TYPES:
            raise ValueError(
                f"Tipo de ilustração inválido: '{illustration_type}'. "
                f"Tipos válidos: {sorted(_VALID_TYPES)}"
            )

        # Limpar conteúdo existente
        paragraph.clear()

        # Montar texto: "Tipo N — Título"
        full_text = f"{illustration_type} {number} \u2014 {title}"
        run = paragraph.add_run(full_text)
        run.font.name = self.caption_font
        run.font.size = Pt(self.caption_size)
        run.bold = False

        # Alinhamento centralizado
        paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

        logger.debug("Título de ilustração formatado: '%s'", full_text)

    def format_source(self, paragraph: Paragraph, source_text: str) -> None:
        """Formata a indicação de fonte abaixo da ilustração: 'Fonte: ...', Arial 10.

        Args:
            paragraph: Parágrafo python-docx onde inserir a fonte.
            source_text: Texto da fonte (sem 'Fonte: ').
        """
        paragraph.clear()

        full_text = f"Fonte: {source_text}"
        run = paragraph.add_run(full_text)
        run.font.name = self.caption_font
        run.font.size = Pt(self.caption_size)
        run.bold = False

        paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        logger.debug("Fonte de ilustração formatada: '%s'", full_text)

    def format_legend(self, paragraph: Paragraph, legend_text: str) -> None:
        """Formata legenda/nota abaixo da fonte da ilustração: Arial 10.

        Args:
            paragraph: Parágrafo python-docx onde inserir a legenda.
            legend_text: Texto da legenda/nota.
        """
        paragraph.clear()

        run = paragraph.add_run(legend_text)
        run.font.name = self.caption_font
        run.font.size = Pt(self.caption_size)
        run.bold = False

        paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        logger.debug("Legenda de ilustração formatada: '%s'", legend_text[:50])

    def format_illustration_complete(
        self,
        title_paragraph: Paragraph,
        source_paragraph: Paragraph,
        illustration_type: IllustrationType,
        number: int,
        title: str,
        source_text: str,
        legend_paragraph: Optional[Paragraph] = None,
        legend_text: Optional[str] = None,
    ) -> None:
        """Aplica formatação completa a uma ilustração (título + fonte + legenda).

        Método de conveniência que aplica todas as regras de formatação FUCAPE.

        Args:
            title_paragraph: Parágrafo para o título (acima da ilustração).
            source_paragraph: Parágrafo para a fonte (abaixo da ilustração).
            illustration_type: Tipo da ilustração ('Figura', 'Quadro', 'Gráfico').
            number: Número de ordem da ilustração.
            title: Texto do título.
            source_text: Texto da fonte.
            legend_paragraph: Parágrafo para legenda (opcional, abaixo da fonte).
            legend_text: Texto da legenda (opcional).
        """
        self.format_title(title_paragraph, illustration_type, number, title)
        self.format_source(source_paragraph, source_text)

        if legend_paragraph is not None and legend_text is not None:
            self.format_legend(legend_paragraph, legend_text)

        logger.info(
            "%s %d formatada completamente: '%s'",
            illustration_type,
            number,
            title[:50],
        )
