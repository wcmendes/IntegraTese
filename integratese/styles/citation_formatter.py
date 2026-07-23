"""Formatador de citações diretas conforme normas FUCAPE/APA.

Aplica formatação diferenciada para citações diretas:
- Citação curta (<40 palavras): inline com aspas duplas, Arial 12, espaçamento duplo
- Citação longa (≥40 palavras): bloco recuado 1.25cm da margem esquerda, sem aspas,
  espaçamento simples entre linhas, Arial 12

Preserva o formato de citação autor-data (sistema APA) nos campos Zotero.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

from integratese.models.config import TemplateConfig
from integratese.styles.engine import StyleChange

logger = logging.getLogger(__name__)

# Threshold de palavras para classificação de citação direta
BLOCK_QUOTE_WORD_THRESHOLD = 40

# Padrão para detectar citação autor-data APA em campos Zotero
# Ex: (Silva, 2020), (Silva & Santos, 2021), (Silva et al., 2022, p. 45)
_APA_CITATION_PATTERN = re.compile(
    r"\([A-Z][a-záàâãéèêíïóôõöúçñ\w&,.\s]+\d{4}[a-z]?(?:,\s*p+\.\s*\d+(?:-\d+)?)?\)"
)


def count_words(text: str) -> int:
    """Conta o número de palavras em um texto.

    Utiliza separação por whitespace, ignorando tokens vazios.

    Args:
        text: Texto a ser contado.

    Returns:
        Número de palavras (tokens não-vazios separados por espaço).
    """
    if not text:
        return 0
    return len(text.split())


def is_short_citation(text: str) -> bool:
    """Verifica se um texto de citação é curto (< 40 palavras).

    Args:
        text: Texto da citação (sem aspas externas).

    Returns:
        True se a citação tem menos de 40 palavras.
    """
    return count_words(text) < BLOCK_QUOTE_WORD_THRESHOLD


def is_long_citation(text: str) -> bool:
    """Verifica se um texto de citação é longo (≥ 40 palavras).

    Args:
        text: Texto da citação (sem aspas externas).

    Returns:
        True se a citação tem 40 ou mais palavras.
    """
    return count_words(text) >= BLOCK_QUOTE_WORD_THRESHOLD


def contains_apa_citation(text: str) -> bool:
    """Verifica se o texto contém uma citação no formato autor-data APA.

    Detecta padrões como (Silva, 2020), (Silva & Santos, 2021),
    (Silva et al., 2022, p. 45).

    Args:
        text: Texto a verificar.

    Returns:
        True se uma citação APA foi detectada.
    """
    return bool(_APA_CITATION_PATTERN.search(text))


class CitationFormatter:
    """Formatador de citações diretas no padrão FUCAPE/APA.

    Aplica formatação diferenciada para citações curtas (inline com aspas)
    e longas (bloco recuado), e preserva o formato autor-data APA nos
    campos Zotero.

    Args:
        template: Configuração de estilos do template. Se None, usa defaults FUCAPE.
    """

    def __init__(self, template: Optional[TemplateConfig] = None) -> None:
        self.template = template or TemplateConfig()

    def format_short_citation(
        self,
        paragraph: Paragraph,
        paragraph_index: int = 0,
    ) -> list[StyleChange]:
        """Formata citação direta curta (<40 palavras): inline com aspas duplas.

        Aplica: Arial 12, espaçamento duplo entre linhas, texto justificado.
        As aspas duplas devem estar presentes no texto do parágrafo.

        Args:
            paragraph: Parágrafo python-docx contendo a citação curta.
            paragraph_index: Índice do parágrafo no documento (para registro).

        Returns:
            Lista de StyleChange com as alterações aplicadas.
        """
        changes: list[StyleChange] = []
        text_preview = paragraph.text[:80] if paragraph.text else ""

        # --- Propriedades do parágrafo ---
        pf = paragraph.paragraph_format

        # Alinhamento justificado (mesmo que texto normal)
        target_alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if pf.alignment != target_alignment:
            original = self._alignment_name(pf.alignment)
            changes.append(StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="alignment",
                original_value=original,
                new_value="justify",
            ))
            pf.alignment = target_alignment

        # Espaçamento duplo entre linhas
        target_line_spacing = self.template.body_line_spacing  # 2.0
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

        # --- Propriedades dos runs (fonte e tamanho) ---
        for run_idx, run in enumerate(paragraph.runs):
            # Fonte Arial
            if run.font.name != self.template.body_font:
                original_font = run.font.name or "None"
                changes.append(StyleChange(
                    paragraph_index=paragraph_index,
                    paragraph_text=text_preview,
                    property_name="font_name",
                    original_value=original_font,
                    new_value=self.template.body_font,
                    run_index=run_idx,
                ))
                run.font.name = self.template.body_font

            # Tamanho 12pt
            target_size = Pt(self.template.body_size)
            if run.font.size != target_size:
                original_size = self._pt_str(run.font.size)
                changes.append(StyleChange(
                    paragraph_index=paragraph_index,
                    paragraph_text=text_preview,
                    property_name="font_size",
                    original_value=original_size,
                    new_value=f"{self.template.body_size}pt",
                    run_index=run_idx,
                ))
                run.font.size = target_size

        for c in changes:
            logger.info("Short citation format change: %s", c)

        return changes

    def format_long_citation(
        self,
        paragraph: Paragraph,
        paragraph_index: int = 0,
    ) -> list[StyleChange]:
        """Formata citação direta longa (≥40 palavras): bloco recuado.

        Aplica: recuo 1.25cm da margem esquerda, sem aspas, espaçamento simples
        entre linhas, Arial 12, justificado.

        Args:
            paragraph: Parágrafo python-docx contendo a citação longa.
            paragraph_index: Índice do parágrafo no documento (para registro).

        Returns:
            Lista de StyleChange com as alterações aplicadas.
        """
        changes: list[StyleChange] = []
        text_preview = paragraph.text[:80] if paragraph.text else ""

        # --- Propriedades do parágrafo ---
        pf = paragraph.paragraph_format

        # Alinhamento justificado
        target_alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if pf.alignment != target_alignment:
            original = self._alignment_name(pf.alignment)
            changes.append(StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="alignment",
                original_value=original,
                new_value="justify",
            ))
            pf.alignment = target_alignment

        # Espaçamento simples entre linhas
        target_line_spacing = self.template.block_quote_line_spacing  # 1.0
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

        # Recuo esquerdo de 1.25cm (recuo de bloco, não first_line_indent)
        target_left_indent = Cm(self.template.block_quote_indent)
        if not self._emu_close(pf.left_indent, target_left_indent):
            original = self._cm_str(pf.left_indent)
            changes.append(StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="left_indent",
                original_value=original,
                new_value=f"{self.template.block_quote_indent}cm",
            ))
            pf.left_indent = target_left_indent

        # Remover recuo de primeira linha (não aplicável a bloco)
        if pf.first_line_indent is not None and int(pf.first_line_indent) != 0:
            original = self._cm_str(pf.first_line_indent)
            changes.append(StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="first_line_indent",
                original_value=original,
                new_value="0cm",
            ))
            pf.first_line_indent = Cm(0)

        # --- Propriedades dos runs (fonte e tamanho) ---
        for run_idx, run in enumerate(paragraph.runs):
            # Fonte Arial
            if run.font.name != self.template.body_font:
                original_font = run.font.name or "None"
                changes.append(StyleChange(
                    paragraph_index=paragraph_index,
                    paragraph_text=text_preview,
                    property_name="font_name",
                    original_value=original_font,
                    new_value=self.template.body_font,
                    run_index=run_idx,
                ))
                run.font.name = self.template.body_font

            # Tamanho 12pt
            target_size = Pt(self.template.body_size)
            if run.font.size != target_size:
                original_size = self._pt_str(run.font.size)
                changes.append(StyleChange(
                    paragraph_index=paragraph_index,
                    paragraph_text=text_preview,
                    property_name="font_size",
                    original_value=original_size,
                    new_value=f"{self.template.body_size}pt",
                    run_index=run_idx,
                ))
                run.font.size = target_size

        for c in changes:
            logger.info("Long citation format change: %s", c)

        return changes

    def format_citation(
        self,
        paragraph: Paragraph,
        citation_text: str,
        paragraph_index: int = 0,
    ) -> list[StyleChange]:
        """Detecta o tipo de citação e aplica a formatação adequada.

        Determina se a citação é curta ou longa baseado na contagem de
        palavras e delega para o método de formatação correspondente.

        Args:
            paragraph: Parágrafo python-docx contendo a citação.
            citation_text: Texto puro da citação (para contagem de palavras).
            paragraph_index: Índice do parágrafo no documento (para registro).

        Returns:
            Lista de StyleChange com as alterações aplicadas.
        """
        if is_short_citation(citation_text):
            logger.debug(
                "Citação curta detectada (%d palavras): '%s'",
                count_words(citation_text),
                citation_text[:50],
            )
            return self.format_short_citation(paragraph, paragraph_index)
        else:
            logger.debug(
                "Citação longa detectada (%d palavras): '%s'",
                count_words(citation_text),
                citation_text[:50],
            )
            return self.format_long_citation(paragraph, paragraph_index)

    def ensure_short_citation_quotes(self, paragraph: Paragraph) -> bool:
        """Verifica e garante que uma citação curta está entre aspas duplas.

        Se o texto do parágrafo contém a citação sem aspas, adiciona-as.
        Não modifica se as aspas já estiverem presentes.

        Args:
            paragraph: Parágrafo contendo a citação curta.

        Returns:
            True se aspas foram adicionadas, False se já estavam presentes.
        """
        text = paragraph.text.strip()

        # Verifica se já tem aspas duplas (tipográficas ou retas)
        if (text.startswith('"') and text.endswith('"')) or \
           (text.startswith('\u201c') and text.endswith('\u201d')):
            return False

        # Adicionar aspas ao primeiro e último run
        if paragraph.runs:
            first_run = paragraph.runs[0]
            last_run = paragraph.runs[-1]

            if not first_run.text.startswith('"') and not first_run.text.startswith('\u201c'):
                first_run.text = '\u201c' + first_run.text

            if not last_run.text.endswith('"') and not last_run.text.endswith('\u201d'):
                last_run.text = last_run.text + '\u201d'

            logger.debug("Aspas duplas adicionadas à citação curta")
            return True

        return False

    def remove_block_citation_quotes(self, paragraph: Paragraph) -> bool:
        """Remove aspas duplas de uma citação longa em bloco.

        Citações em bloco (≥40 palavras) não devem conter aspas.

        Args:
            paragraph: Parágrafo contendo a citação longa.

        Returns:
            True se aspas foram removidas, False se não havia aspas.
        """
        modified = False

        if paragraph.runs:
            first_run = paragraph.runs[0]
            last_run = paragraph.runs[-1]

            # Remover aspas do início
            if first_run.text.startswith('"') or first_run.text.startswith('\u201c'):
                first_run.text = first_run.text.lstrip('"\u201c')
                modified = True

            # Remover aspas do final
            if last_run.text.endswith('"') or last_run.text.endswith('\u201d'):
                last_run.text = last_run.text.rstrip('"\u201d')
                modified = True

        if modified:
            logger.debug("Aspas removidas de citação longa em bloco")

        return modified

    def preserve_apa_author_date(self, paragraph: Paragraph) -> bool:
        """Verifica se o parágrafo contém citação autor-data APA preservada.

        Este método verifica a presença de citações no formato autor-data
        do sistema APA nos campos Zotero. Não modifica o conteúdo — apenas
        confirma que o formato está preservado.

        Args:
            paragraph: Parágrafo a verificar.

        Returns:
            True se uma citação autor-data APA foi encontrada no texto.
        """
        return contains_apa_citation(paragraph.text)

    # --- Helpers privados ---

    @staticmethod
    def _emu_close(value: Optional[object], target: object, tolerance: int = 1000) -> bool:
        """Compara dois valores EMU com tolerância para arredondamento."""
        if value is None and target is not None:
            return False
        if value is None and target is None:
            return True
        try:
            return abs(int(value) - int(target)) <= tolerance
        except (TypeError, ValueError):
            return value == target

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
            return f"{value.pt}pt"
        return str(value)

    @staticmethod
    def _cm_str(value: Optional[object]) -> str:
        """Converte valor em Cm para string legível."""
        if value is None:
            return "None"
        if hasattr(value, "cm"):
            return f"{value.cm}cm"
        return str(value)
