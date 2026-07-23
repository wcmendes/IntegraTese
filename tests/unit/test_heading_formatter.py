"""Testes unitários para o HeadingFormatter.

Testa a aplicação de formatação de headings por nível hierárquico
conforme normas FUCAPE, incluindo transformação de caso, negrito,
espaçamento e page break.
"""

from __future__ import annotations

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from integratese.models.config import TemplateConfig
from integratese.styles.engine import StyleChange
from integratese.styles.heading_formatter import HeadingFormatter, _to_sentence_case


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def formatter() -> HeadingFormatter:
    """HeadingFormatter com configuração padrão FUCAPE."""
    return HeadingFormatter()


def _create_heading_paragraph(
    text: str = "Introdução geral",
    font_name: str = "Calibri",
    font_size_pt: float = 11.0,
    bold: bool = False,
    alignment: int = WD_ALIGN_PARAGRAPH.CENTER,
    space_before_pt: float = 0.0,
    space_after_pt: float = 0.0,
    line_spacing: float = 1.5,
):
    """Cria um parágrafo de heading para testes."""
    doc = Document()
    paragraph = doc.add_paragraph(text)

    pf = paragraph.paragraph_format
    pf.alignment = alignment
    pf.space_before = Pt(space_before_pt)
    pf.space_after = Pt(space_after_pt)
    pf.line_spacing = line_spacing

    for run in paragraph.runs:
        run.font.name = font_name
        run.font.size = Pt(font_size_pt)
        run.font.bold = bold

    return paragraph


# ---------------------------------------------------------------------------
# Testes: _to_sentence_case helper
# ---------------------------------------------------------------------------


class TestToSentenceCase:
    """Testes para a função auxiliar _to_sentence_case."""

    def test_all_uppercase(self):
        assert _to_sentence_case("INTRODUÇÃO GERAL") == "Introdução geral"

    def test_all_lowercase(self):
        assert _to_sentence_case("introdução geral") == "Introdução geral"

    def test_mixed_case(self):
        assert _to_sentence_case("Introdução Geral") == "Introdução geral"

    def test_single_char(self):
        assert _to_sentence_case("a") == "A"
        assert _to_sentence_case("A") == "A"

    def test_empty_string(self):
        assert _to_sentence_case("") == ""

    def test_preserves_spaces(self):
        assert _to_sentence_case("  TEXTO  ") == "  texto  "


# ---------------------------------------------------------------------------
# Testes: Level 1 - Seção Primária
# ---------------------------------------------------------------------------


class TestLevel1Formatting:
    """Testes para formatação de nível 1 (Seção_Primária)."""

    def test_text_converted_to_uppercase(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(text="introdução geral")
        formatter.format_heading(paragraph, level=1)

        assert paragraph.text == "INTRODUÇÃO GERAL"

    def test_bold_applied(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(text="Metodologia", bold=False)
        formatter.format_heading(paragraph, level=1)

        for run in paragraph.runs:
            assert run.font.bold is True

    def test_font_arial_12(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(font_name="Times New Roman", font_size_pt=14.0)
        formatter.format_heading(paragraph, level=1)

        for run in paragraph.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(12)

    def test_alignment_left(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(alignment=WD_ALIGN_PARAGRAPH.CENTER)
        formatter.format_heading(paragraph, level=1)

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.LEFT

    def test_spacing_24pt_before_after(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(space_before_pt=0.0, space_after_pt=0.0)
        formatter.format_heading(paragraph, level=1)

        assert paragraph.paragraph_format.space_before == Pt(24)
        assert paragraph.paragraph_format.space_after == Pt(24)

    def test_single_line_spacing(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(line_spacing=2.0)
        formatter.format_heading(paragraph, level=1)

        assert paragraph.paragraph_format.line_spacing == 1.0

    def test_page_break_before(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph()
        formatter.format_heading(paragraph, level=1)

        assert paragraph.paragraph_format.page_break_before is True


# ---------------------------------------------------------------------------
# Testes: Level 2 - Seção Secundária
# ---------------------------------------------------------------------------


class TestLevel2Formatting:
    """Testes para formatação de nível 2 (Seção_Secundária)."""

    def test_text_converted_to_uppercase(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(text="referencial teórico")
        formatter.format_heading(paragraph, level=2)

        assert paragraph.text == "REFERENCIAL TEÓRICO"

    def test_no_bold(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(text="Resultados", bold=True)
        formatter.format_heading(paragraph, level=2)

        for run in paragraph.runs:
            assert run.font.bold is False

    def test_font_arial_12(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(font_name="Calibri", font_size_pt=11.0)
        formatter.format_heading(paragraph, level=2)

        for run in paragraph.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(12)

    def test_alignment_left(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(alignment=WD_ALIGN_PARAGRAPH.JUSTIFY)
        formatter.format_heading(paragraph, level=2)

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.LEFT

    def test_spacing_24pt(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph()
        formatter.format_heading(paragraph, level=2)

        assert paragraph.paragraph_format.space_before == Pt(24)
        assert paragraph.paragraph_format.space_after == Pt(24)

    def test_single_line_spacing(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(line_spacing=2.0)
        formatter.format_heading(paragraph, level=2)

        assert paragraph.paragraph_format.line_spacing == 1.0

    def test_no_page_break(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph()
        # Force page_break_before to True to ensure it gets removed
        paragraph.paragraph_format.page_break_before = True
        formatter.format_heading(paragraph, level=2)

        assert paragraph.paragraph_format.page_break_before is False


# ---------------------------------------------------------------------------
# Testes: Level 3 - Seção Terciária
# ---------------------------------------------------------------------------


class TestLevel3Formatting:
    """Testes para formatação de nível 3 (Seção_Terciária)."""

    def test_text_converted_to_sentence_case(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(text="ANÁLISE DE DADOS")
        formatter.format_heading(paragraph, level=3)

        assert paragraph.text == "Análise de dados"

    def test_bold_applied(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(text="Coleta de dados", bold=False)
        formatter.format_heading(paragraph, level=3)

        for run in paragraph.runs:
            assert run.font.bold is True

    def test_font_arial_12(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(font_name="Times New Roman", font_size_pt=10.0)
        formatter.format_heading(paragraph, level=3)

        for run in paragraph.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(12)

    def test_alignment_left(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(alignment=WD_ALIGN_PARAGRAPH.RIGHT)
        formatter.format_heading(paragraph, level=3)

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.LEFT

    def test_spacing_24pt(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph()
        formatter.format_heading(paragraph, level=3)

        assert paragraph.paragraph_format.space_before == Pt(24)
        assert paragraph.paragraph_format.space_after == Pt(24)

    def test_single_line_spacing(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(line_spacing=1.5)
        formatter.format_heading(paragraph, level=3)

        assert paragraph.paragraph_format.line_spacing == 1.0

    def test_no_page_break(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph()
        paragraph.paragraph_format.page_break_before = True
        formatter.format_heading(paragraph, level=3)

        assert paragraph.paragraph_format.page_break_before is False


# ---------------------------------------------------------------------------
# Testes: Level 4 - Seção Quaternária
# ---------------------------------------------------------------------------


class TestLevel4Formatting:
    """Testes para formatação de nível 4 (Seção_Quaternária)."""

    def test_text_converted_to_sentence_case(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(text="VARIÁVEIS DE CONTROLE")
        formatter.format_heading(paragraph, level=4)

        assert paragraph.text == "Variáveis de controle"

    def test_no_bold(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(text="Amostra", bold=True)
        formatter.format_heading(paragraph, level=4)

        for run in paragraph.runs:
            assert run.font.bold is False

    def test_font_arial_12(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(font_name="Calibri", font_size_pt=14.0)
        formatter.format_heading(paragraph, level=4)

        for run in paragraph.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(12)

    def test_alignment_left(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(alignment=WD_ALIGN_PARAGRAPH.CENTER)
        formatter.format_heading(paragraph, level=4)

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.LEFT

    def test_spacing_24pt(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph()
        formatter.format_heading(paragraph, level=4)

        assert paragraph.paragraph_format.space_before == Pt(24)
        assert paragraph.paragraph_format.space_after == Pt(24)

    def test_single_line_spacing(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(line_spacing=2.0)
        formatter.format_heading(paragraph, level=4)

        assert paragraph.paragraph_format.line_spacing == 1.0

    def test_no_page_break(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph()
        paragraph.paragraph_format.page_break_before = True
        formatter.format_heading(paragraph, level=4)

        assert paragraph.paragraph_format.page_break_before is False


# ---------------------------------------------------------------------------
# Testes: Page break behavior
# ---------------------------------------------------------------------------


class TestPageBreakBehavior:
    """Testes específicos para o comportamento de page break."""

    def test_page_break_only_level_1(self, formatter: HeadingFormatter):
        """Verifica que somente nível 1 recebe page break."""
        for level in range(1, 5):
            paragraph = _create_heading_paragraph(text="Teste")
            formatter.format_heading(paragraph, level=level)

            if level == 1:
                assert paragraph.paragraph_format.page_break_before is True
            else:
                # None or False means no page break (None = inherit = no break)
                assert paragraph.paragraph_format.page_break_before in (None, False)

    def test_page_break_removed_from_non_level_1(self, formatter: HeadingFormatter):
        """Verifica que page break é removido de níveis != 1."""
        for level in (2, 3, 4):
            paragraph = _create_heading_paragraph(text="Teste")
            paragraph.paragraph_format.page_break_before = True
            formatter.format_heading(paragraph, level=level)

            assert paragraph.paragraph_format.page_break_before is False


# ---------------------------------------------------------------------------
# Testes: Comportamento geral
# ---------------------------------------------------------------------------


class TestGeneralBehavior:
    """Testes de comportamento geral do HeadingFormatter."""

    def test_invalid_level_raises_error(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph()
        with pytest.raises(ValueError, match="Nível de heading deve ser 1-4"):
            formatter.format_heading(paragraph, level=0)

        with pytest.raises(ValueError, match="Nível de heading deve ser 1-4"):
            formatter.format_heading(paragraph, level=5)

    def test_returns_style_changes(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(
            text="teste",
            font_name="Calibri",
            font_size_pt=11.0,
            bold=False,
            alignment=WD_ALIGN_PARAGRAPH.CENTER,
        )
        changes = formatter.format_heading(paragraph, level=1)

        assert len(changes) > 0
        assert all(isinstance(c, StyleChange) for c in changes)

    def test_no_changes_when_already_correct_level_1(self, formatter: HeadingFormatter):
        """Heading nível 1 já formatado corretamente não gera changes."""
        doc = Document()
        paragraph = doc.add_paragraph()
        run = paragraph.add_run("INTRODUÇÃO")
        run.font.name = "Arial"
        run.font.size = Pt(12)
        run.font.bold = True

        pf = paragraph.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf.space_before = Pt(24)
        pf.space_after = Pt(24)
        pf.line_spacing = 1.0
        pf.page_break_before = True

        changes = formatter.format_heading(paragraph, level=1)

        assert len(changes) == 0

    def test_paragraph_index_recorded(self, formatter: HeadingFormatter):
        paragraph = _create_heading_paragraph(text="Teste")
        changes = formatter.format_heading(paragraph, level=1, paragraph_index=7)

        for change in changes:
            assert change.paragraph_index == 7

    def test_multiple_runs_all_formatted(self, formatter: HeadingFormatter):
        """Verifica que todos os runs recebem formatação correta."""
        doc = Document()
        paragraph = doc.add_paragraph()
        run1 = paragraph.add_run("Primeira ")
        run1.font.name = "Times New Roman"
        run1.font.size = Pt(14)
        run1.font.bold = False
        run2 = paragraph.add_run("parte")
        run2.font.name = "Calibri"
        run2.font.size = Pt(10)
        run2.font.bold = True

        formatter.format_heading(paragraph, level=1)

        # Ambos devem estar com Arial 12 bold e uppercase
        assert run1.font.name == "Arial"
        assert run1.font.size == Pt(12)
        assert run1.font.bold is True
        assert run1.text == "PRIMEIRA "
        assert run2.font.name == "Arial"
        assert run2.font.size == Pt(12)
        assert run2.font.bold is True
        assert run2.text == "PARTE"

    def test_custom_template_config(self):
        """Verifica que HeadingFormatter respeita configuração customizada."""
        config = TemplateConfig(
            heading_font="Times New Roman",
            heading_size=14.0,
            heading_spacing_before=12.0,
            heading_spacing_after=12.0,
            heading_line_spacing=1.5,
        )
        formatter = HeadingFormatter(template=config)
        paragraph = _create_heading_paragraph(text="teste")
        formatter.format_heading(paragraph, level=1)

        for run in paragraph.runs:
            assert run.font.name == "Times New Roman"
            assert run.font.size == Pt(14)

        assert paragraph.paragraph_format.space_before == Pt(12)
        assert paragraph.paragraph_format.space_after == Pt(12)
        assert paragraph.paragraph_format.line_spacing == 1.5
