"""Formatador de headings por nível hierárquico conforme normas FUCAPE.

Aplica formatação diferenciada para cada nível de título (1-4):
- Nível 1 (Seção_Primária): maiúsculas, negrito, page break antes
- Nível 2 (Seção_Secundária): maiúsculas, sem negrito
- Nível 3 (Seção_Terciária): sentence case, negrito
- Nível 4 (Seção_Quaternária): sentence case, sem negrito

Todos compartilham: Arial 12pt, alinhado à esquerda, 24pt antes/depois, entrelinhas simples.
"""

from __future__ import annotations

import logging
from typing import Optional

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph

from integratese.models.config import TemplateConfig
from integratese.styles.engine import StyleChange

logger = logging.getLogger(__name__)


def _to_sentence_case(text: str) -> str:
    """Converte texto para sentence case (inicial maiúscula, restante minúsculo).

    Preserva espaços e pontuação. Se o texto estiver vazio, retorna vazio.
    """
    if not text:
        return text
    return text[0].upper() + text[1:].lower() if len(text) > 1 else text.upper()


class HeadingFormatter:
    """Formatador de títulos por nível hierárquico conforme normas FUCAPE.

    Aplica formatação específica para cada nível de heading (1-4),
    registrando todas as alterações feitas para log/auditoria.

    Args:
        template: Configuração de estilos do template. Se None, usa defaults FUCAPE.
    """

    def __init__(self, template: Optional[TemplateConfig] = None) -> None:
        self.template = template or TemplateConfig()

    def format_heading(
        self,
        paragraph: Paragraph,
        level: int,
        paragraph_index: int = 0,
    ) -> list[StyleChange]:
        """Aplica formatação FUCAPE ao heading conforme seu nível.

        Args:
            paragraph: Parágrafo python-docx contendo o título.
            level: Nível hierárquico (1-4).
            paragraph_index: Índice do parágrafo no documento (para registro).

        Returns:
            Lista de StyleChange com as alterações aplicadas.

        Raises:
            ValueError: Se level não estiver entre 1 e 4.
        """
        if level < 1 or level > 4:
            raise ValueError(f"Nível de heading deve ser 1-4, recebido: {level}")

        changes: list[StyleChange] = []
        text_preview = paragraph.text[:80] if paragraph.text else ""

        # --- Transformação de texto ---
        changes.extend(self._apply_text_case(paragraph, level, paragraph_index, text_preview))

        # --- Propriedades do parágrafo ---
        changes.extend(self._apply_paragraph_format(paragraph, level, paragraph_index, text_preview))

        # --- Propriedades dos runs (fonte, tamanho, negrito) ---
        changes.extend(self._apply_run_format(paragraph, level, paragraph_index, text_preview))

        # --- Page break antes (somente nível 1) ---
        changes.extend(self._apply_page_break(paragraph, level, paragraph_index, text_preview))

        for c in changes:
            logger.info("Heading format change: %s", c)

        return changes

    def _apply_text_case(
        self,
        paragraph: Paragraph,
        level: int,
        paragraph_index: int,
        text_preview: str,
    ) -> list[StyleChange]:
        """Aplica transformação de caso ao texto do heading."""
        changes: list[StyleChange] = []

        if level in (1, 2):
            # Maiúsculas
            for run_idx, run in enumerate(paragraph.runs):
                if run.text != run.text.upper():
                    original = run.text
                    run.text = run.text.upper()
                    changes.append(StyleChange(
                        paragraph_index=paragraph_index,
                        paragraph_text=text_preview,
                        property_name="text_case",
                        original_value=original,
                        new_value=run.text,
                        run_index=run_idx,
                    ))
        elif level in (3, 4):
            # Sentence case: aplicamos ao texto completo do parágrafo
            # Precisamos reconstruir considerando múltiplos runs
            full_text = paragraph.text
            target_text = _to_sentence_case(full_text)

            if full_text != target_text:
                # Aplicar sentence case distribuindo entre runs
                position = 0
                for run_idx, run in enumerate(paragraph.runs):
                    run_len = len(run.text)
                    new_run_text = target_text[position:position + run_len]
                    if run.text != new_run_text:
                        original = run.text
                        run.text = new_run_text
                        changes.append(StyleChange(
                            paragraph_index=paragraph_index,
                            paragraph_text=text_preview,
                            property_name="text_case",
                            original_value=original,
                            new_value=new_run_text,
                            run_index=run_idx,
                        ))
                    position += run_len

        return changes

    def _apply_paragraph_format(
        self,
        paragraph: Paragraph,
        level: int,
        paragraph_index: int,
        text_preview: str,
    ) -> list[StyleChange]:
        """Aplica formatação de parágrafo (alinhamento, espaçamento, entrelinhas)."""
        changes: list[StyleChange] = []
        pf = paragraph.paragraph_format

        # Alinhamento à esquerda
        if pf.alignment != WD_ALIGN_PARAGRAPH.LEFT:
            original = self._alignment_name(pf.alignment)
            changes.append(StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="alignment",
                original_value=original,
                new_value="left",
            ))
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT

        # Espaçamento antes (24pt)
        target_before = Pt(self.template.heading_spacing_before)
        if pf.space_before != target_before:
            original = self._pt_str(pf.space_before)
            changes.append(StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="spacing_before",
                original_value=original,
                new_value=f"{self.template.heading_spacing_before}pt",
            ))
            pf.space_before = target_before

        # Espaçamento depois (24pt)
        target_after = Pt(self.template.heading_spacing_after)
        if pf.space_after != target_after:
            original = self._pt_str(pf.space_after)
            changes.append(StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="spacing_after",
                original_value=original,
                new_value=f"{self.template.heading_spacing_after}pt",
            ))
            pf.space_after = target_after

        # Entrelinhas simples (1.0)
        target_line_spacing = self.template.heading_line_spacing
        if pf.line_spacing != target_line_spacing:
            original = str(pf.line_spacing) if pf.line_spacing is not None else "None"
            changes.append(StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="line_spacing",
                original_value=original,
                new_value=str(target_line_spacing),
            ))
            pf.line_spacing = target_line_spacing

        return changes

    def _apply_run_format(
        self,
        paragraph: Paragraph,
        level: int,
        paragraph_index: int,
        text_preview: str,
    ) -> list[StyleChange]:
        """Aplica formatação de run (fonte, tamanho, negrito)."""
        changes: list[StyleChange] = []
        target_bold = level in (1, 3)

        for run_idx, run in enumerate(paragraph.runs):
            # Fonte Arial
            if run.font.name != self.template.heading_font:
                original = run.font.name or "None"
                changes.append(StyleChange(
                    paragraph_index=paragraph_index,
                    paragraph_text=text_preview,
                    property_name="font_name",
                    original_value=original,
                    new_value=self.template.heading_font,
                    run_index=run_idx,
                ))
                run.font.name = self.template.heading_font

            # Tamanho 12pt
            target_size = Pt(self.template.heading_size)
            if run.font.size != target_size:
                original = self._pt_str(run.font.size)
                changes.append(StyleChange(
                    paragraph_index=paragraph_index,
                    paragraph_text=text_preview,
                    property_name="font_size",
                    original_value=original,
                    new_value=f"{self.template.heading_size}pt",
                    run_index=run_idx,
                ))
                run.font.size = target_size

            # Negrito
            if run.font.bold != target_bold:
                original = str(run.font.bold)
                changes.append(StyleChange(
                    paragraph_index=paragraph_index,
                    paragraph_text=text_preview,
                    property_name="bold",
                    original_value=original,
                    new_value=str(target_bold),
                    run_index=run_idx,
                ))
                run.font.bold = target_bold

        return changes

    def _apply_page_break(
        self,
        paragraph: Paragraph,
        level: int,
        paragraph_index: int,
        text_preview: str,
    ) -> list[StyleChange]:
        """Aplica page break antes do heading (somente nível 1)."""
        changes: list[StyleChange] = []
        pf = paragraph.paragraph_format

        if level == 1:
            # Ativar page break antes
            if not pf.page_break_before:
                changes.append(StyleChange(
                    paragraph_index=paragraph_index,
                    paragraph_text=text_preview,
                    property_name="page_break_before",
                    original_value=str(pf.page_break_before),
                    new_value="True",
                ))
                pf.page_break_before = True
        else:
            # Desativar page break para outros níveis
            if pf.page_break_before:
                changes.append(StyleChange(
                    paragraph_index=paragraph_index,
                    paragraph_text=text_preview,
                    property_name="page_break_before",
                    original_value=str(pf.page_break_before),
                    new_value="False",
                ))
                pf.page_break_before = False

        return changes

    # --- Helpers privados ---

    @staticmethod
    def _alignment_name(alignment: Optional[int]) -> str:
        """Converte enum de alinhamento para nome legível."""
        if alignment is None:
            return "None"
        names = {
            WD_ALIGN_PARAGRAPH.LEFT: "left",
            WD_ALIGN_PARAGRAPH.CENTER: "center",
            WD_ALIGN_PARAGRAPH.RIGHT: "right",
            WD_ALIGN_PARAGRAPH.JUSTIFY: "justify",
        }
        return names.get(alignment, str(alignment))

    @staticmethod
    def _pt_str(value: Optional[object]) -> str:
        """Converte valor em Pt para string legível."""
        if value is None:
            return "None"
        if hasattr(value, "pt"):
            return f"{value.pt}pt"  # type: ignore[union-attr]
        return str(value)
