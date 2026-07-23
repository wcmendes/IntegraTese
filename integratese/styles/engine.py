"""Engine principal de estilos FUCAPE.

Aplica e corrige formatação de parágrafos conforme as normas do template,
registrando todas as alterações realizadas.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Optional

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

from integratese.models.config import TemplateConfig

logger = logging.getLogger(__name__)

# Mapeamento de string de alinhamento para enum python-docx
_ALIGNMENT_MAP: dict[str, int] = {
    "left": WD_ALIGN_PARAGRAPH.LEFT,
    "center": WD_ALIGN_PARAGRAPH.CENTER,
    "right": WD_ALIGN_PARAGRAPH.RIGHT,
    "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
}


@dataclass
class StyleChange:
    """Registro de uma alteração de estilo aplicada a um parágrafo.

    Attributes:
        paragraph_index: Índice do parágrafo no documento (0-based).
        paragraph_text: Trecho inicial do texto do parágrafo (para identificação).
        property_name: Nome da propriedade alterada (ex: 'font_name', 'font_size').
        original_value: Valor original antes da correção.
        new_value: Valor aplicado após a correção.
        run_index: Índice do run dentro do parágrafo (None se alteração no nível do parágrafo).
    """

    paragraph_index: int
    paragraph_text: str
    property_name: str
    original_value: Optional[str]
    new_value: str
    run_index: Optional[int] = None

    def __str__(self) -> str:
        text_preview = self.paragraph_text[:50]
        location = f"par[{self.paragraph_index}]"
        if self.run_index is not None:
            location += f".run[{self.run_index}]"
        return (
            f"{location} '{text_preview}': "
            f"{self.property_name} '{self.original_value}' → '{self.new_value}'"
        )


class StyleEngine:
    """Motor de estilos para aplicação e correção de formatação FUCAPE.

    Aplica estilos ao texto corporal de parágrafos python-docx e detecta/corrige
    estilos conflitantes em documentos fonte, registrando todas as mudanças.

    Args:
        template: Configuração de estilos do template FUCAPE.
    """

    def __init__(self, template: Optional[TemplateConfig] = None) -> None:
        self.template = template or TemplateConfig()
        self._changes: list[StyleChange] = field(default_factory=list) if False else []

    @property
    def changes(self) -> list[StyleChange]:
        """Retorna a lista de alterações registradas."""
        return list(self._changes)

    def clear_changes(self) -> None:
        """Limpa o registro de alterações."""
        self._changes.clear()

    def apply_body_text(self, paragraph: Paragraph, paragraph_index: int = 0) -> list[StyleChange]:
        """Aplica formatação de texto corporal FUCAPE a um parágrafo.

        Configura: fonte Arial 12, espaçamento duplo, recuo primeira linha 1.25cm,
        justificado, 6pt antes/depois.

        Args:
            paragraph: Parágrafo python-docx a formatar.
            paragraph_index: Índice do parágrafo no documento (para registro).

        Returns:
            Lista de StyleChange com as alterações aplicadas.
        """
        changes: list[StyleChange] = []
        text_preview = paragraph.text[:80] if paragraph.text else ""

        # --- Propriedades do parágrafo ---
        pf = paragraph.paragraph_format

        # Alinhamento
        target_alignment = _ALIGNMENT_MAP.get(self.template.body_alignment, WD_ALIGN_PARAGRAPH.JUSTIFY)
        if pf.alignment != target_alignment:
            original = self._alignment_name(pf.alignment)
            change = StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="alignment",
                original_value=original,
                new_value=self.template.body_alignment,
            )
            changes.append(change)
            pf.alignment = target_alignment

        # Espaçamento antes
        target_before = Pt(self.template.body_spacing_before)
        if pf.space_before != target_before:
            original = self._pt_str(pf.space_before)
            change = StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="spacing_before",
                original_value=original,
                new_value=f"{self.template.body_spacing_before}pt",
            )
            changes.append(change)
            pf.space_before = target_before

        # Espaçamento depois
        target_after = Pt(self.template.body_spacing_after)
        if pf.space_after != target_after:
            original = self._pt_str(pf.space_after)
            change = StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="spacing_after",
                original_value=original,
                new_value=f"{self.template.body_spacing_after}pt",
            )
            changes.append(change)
            pf.space_after = target_after

        # Espaçamento entre linhas (duplo = 2.0)
        target_line_spacing = self.template.body_line_spacing
        if pf.line_spacing != target_line_spacing:
            original = str(pf.line_spacing) if pf.line_spacing is not None else "None"
            change = StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="line_spacing",
                original_value=original,
                new_value=str(target_line_spacing),
            )
            changes.append(change)
            pf.line_spacing = target_line_spacing

        # Recuo da primeira linha (tolerância de 1000 EMU ≈ 0.001cm para arredondamento)
        target_indent = Cm(self.template.body_paragraph_indent)
        if not self._emu_close(pf.first_line_indent, target_indent):
            original = self._cm_str(pf.first_line_indent)
            change = StyleChange(
                paragraph_index=paragraph_index,
                paragraph_text=text_preview,
                property_name="first_line_indent",
                original_value=original,
                new_value=f"{self.template.body_paragraph_indent}cm",
            )
            changes.append(change)
            pf.first_line_indent = target_indent

        # --- Propriedades dos runs (fonte e tamanho) ---
        for run_idx, run in enumerate(paragraph.runs):
            # Fonte
            if run.font.name != self.template.body_font:
                original_font = run.font.name or "None"
                change = StyleChange(
                    paragraph_index=paragraph_index,
                    paragraph_text=text_preview,
                    property_name="font_name",
                    original_value=original_font,
                    new_value=self.template.body_font,
                    run_index=run_idx,
                )
                changes.append(change)
                run.font.name = self.template.body_font

            # Tamanho da fonte
            target_size = Pt(self.template.body_size)
            if run.font.size != target_size:
                original_size = self._pt_str(run.font.size)
                change = StyleChange(
                    paragraph_index=paragraph_index,
                    paragraph_text=text_preview,
                    property_name="font_size",
                    original_value=original_size,
                    new_value=f"{self.template.body_size}pt",
                    run_index=run_idx,
                )
                changes.append(change)
                run.font.size = target_size

        # Registrar no log interno
        self._changes.extend(changes)
        for c in changes:
            logger.info("Style change: %s", c)

        return changes

    def correct_conflicting_styles(
        self, paragraphs: list[Paragraph]
    ) -> list[StyleChange]:
        """Detecta e corrige estilos conflitantes em uma lista de parágrafos.

        Percorre todos os parágrafos aplicando a formatação de texto corporal
        FUCAPE e registrando alterações para fonts/espaçamentos divergentes.

        Args:
            paragraphs: Lista de parágrafos python-docx a verificar/corrigir.

        Returns:
            Lista consolidada de todas as StyleChange aplicadas.
        """
        all_changes: list[StyleChange] = []

        for idx, paragraph in enumerate(paragraphs):
            changes = self.apply_body_text(paragraph, paragraph_index=idx)
            all_changes.extend(changes)

        if all_changes:
            logger.warning(
                "Corrigidos %d estilos conflitantes em %d parágrafos",
                len(all_changes),
                len(paragraphs),
            )

        return all_changes

    # --- Helpers privados ---

    @staticmethod
    def _emu_close(value: Optional[object], target: object, tolerance: int = 1000) -> bool:
        """Compara dois valores EMU com tolerância para arredondamento.

        python-docx usa EMU internamente, e conversões cm→twip→EMU podem
        introduzir pequenas diferenças (ex: Cm(1.25) = 450000, mas via twip = 450215).

        Args:
            value: Valor atual (Length ou None).
            target: Valor alvo (Length).
            tolerance: Tolerância em EMU (padrão 1000 ≈ 0.001cm).
        """
        if value is None and target is not None:
            return False
        if value is None and target is None:
            return True
        try:
            return abs(int(value) - int(target)) <= tolerance  # type: ignore[arg-type]
        except (TypeError, ValueError):
            return value == target

    @staticmethod
    def _alignment_name(alignment: Optional[int]) -> str:
        """Converte enum de alinhamento para nome legível."""
        if alignment is None:
            return "None"
        reverse_map = {v: k for k, v in _ALIGNMENT_MAP.items()}
        return reverse_map.get(alignment, str(alignment))

    @staticmethod
    def _pt_str(value: Optional[object]) -> str:
        """Converte valor em Pt para string legível."""
        if value is None:
            return "None"
        # python-docx Length objects have .pt property
        if hasattr(value, "pt"):
            return f"{value.pt}pt"  # type: ignore[union-attr]
        return str(value)

    @staticmethod
    def _cm_str(value: Optional[object]) -> str:
        """Converte valor em Cm para string legível."""
        if value is None:
            return "None"
        if hasattr(value, "cm"):
            return f"{value.cm}cm"  # type: ignore[union-attr]
        return str(value)
