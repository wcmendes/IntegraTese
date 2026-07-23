"""Testes unitários para o CitationFormatter.

Testa formatação de citações diretas curtas (<40 palavras) e longas (≥40 palavras)
conforme normas FUCAPE/APA, incluindo detecção de tipo, aplicação de estilos
e preservação do formato autor-data.
"""

from __future__ import annotations

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from integratese.models.config import TemplateConfig
from integratese.styles.citation_formatter import (
    BLOCK_QUOTE_WORD_THRESHOLD,
    CitationFormatter,
    contains_apa_citation,
    count_words,
    is_long_citation,
    is_short_citation,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def formatter() -> CitationFormatter:
    """CitationFormatter com configuração padrão FUCAPE."""
    return CitationFormatter()


@pytest.fixture
def custom_formatter() -> CitationFormatter:
    """CitationFormatter com configuração customizada."""
    config = TemplateConfig(
        body_font="Times New Roman",
        body_size=14.0,
        body_line_spacing=1.5,
        block_quote_indent=2.0,
        block_quote_line_spacing=1.0,
    )
    return CitationFormatter(config)


def _short_text() -> str:
    """Texto de citação curta (< 40 palavras)."""
    return "A pesquisa demonstrou resultados significativos na área de contabilidade."


def _long_text() -> str:
    """Texto de citação longa (≥ 40 palavras)."""
    return (
        "A pesquisa demonstrou que os resultados obtidos na área de contabilidade "
        "foram extremamente significativos para o desenvolvimento das práticas "
        "corporativas de governança no Brasil, indicando que as empresas que adotam "
        "melhores práticas contábeis apresentam um desempenho financeiro superior "
        "ao longo do tempo, conforme evidenciado pela análise longitudinal de "
        "dados em painel cobrindo o período de 2010 a 2023."
    )


def _create_paragraph(
    text: str = "Texto de exemplo.",
    font_name: str = "Calibri",
    font_size_pt: float = 11.0,
    alignment: int = WD_ALIGN_PARAGRAPH.LEFT,
    line_spacing: float = 1.15,
    left_indent_cm: float | None = None,
    first_line_indent_cm: float | None = None,
):
    """Cria um parágrafo python-docx com formatação específica para teste."""
    doc = Document()
    paragraph = doc.add_paragraph(text)

    pf = paragraph.paragraph_format
    pf.alignment = alignment
    pf.line_spacing = line_spacing
    if left_indent_cm is not None:
        pf.left_indent = Cm(left_indent_cm)
    if first_line_indent_cm is not None:
        pf.first_line_indent = Cm(first_line_indent_cm)

    for run in paragraph.runs:
        run.font.name = font_name
        run.font.size = Pt(font_size_pt)

    return paragraph


# ---------------------------------------------------------------------------
# Testes: count_words
# ---------------------------------------------------------------------------


class TestCountWords:
    """Testes para a função count_words."""

    def test_empty_string(self):
        assert count_words("") == 0

    def test_single_word(self):
        assert count_words("palavra") == 1

    def test_multiple_words(self):
        assert count_words("uma frase com cinco palavras") == 5

    def test_multiple_spaces(self):
        assert count_words("palavras   com   espaços   extras") == 4

    def test_newlines_count_as_separators(self):
        assert count_words("linha um\nlinha dois") == 4

    def test_tabs_count_as_separators(self):
        assert count_words("coluna\tum\tdois") == 3

    def test_exactly_39_words(self):
        text = " ".join(["palavra"] * 39)
        assert count_words(text) == 39

    def test_exactly_40_words(self):
        text = " ".join(["palavra"] * 40)
        assert count_words(text) == 40


# ---------------------------------------------------------------------------
# Testes: is_short_citation / is_long_citation
# ---------------------------------------------------------------------------


class TestCitationClassification:
    """Testes para is_short_citation e is_long_citation."""

    def test_short_citation_below_threshold(self):
        text = " ".join(["word"] * 39)
        assert is_short_citation(text) is True
        assert is_long_citation(text) is False

    def test_long_citation_at_threshold(self):
        text = " ".join(["word"] * 40)
        assert is_short_citation(text) is False
        assert is_long_citation(text) is True

    def test_long_citation_above_threshold(self):
        text = " ".join(["word"] * 100)
        assert is_short_citation(text) is False
        assert is_long_citation(text) is True

    def test_empty_is_short(self):
        assert is_short_citation("") is True
        assert is_long_citation("") is False

    def test_threshold_value(self):
        assert BLOCK_QUOTE_WORD_THRESHOLD == 40

    def test_real_short_citation(self):
        text = _short_text()
        assert is_short_citation(text) is True

    def test_real_long_citation(self):
        text = _long_text()
        assert is_long_citation(text) is True


# ---------------------------------------------------------------------------
# Testes: contains_apa_citation
# ---------------------------------------------------------------------------


class TestContainsApaCitation:
    """Testes para detecção de citação autor-data APA."""

    def test_simple_author_year(self):
        assert contains_apa_citation("Conforme Silva (2020), os resultados...") is False
        # Formato com parênteses completo
        assert contains_apa_citation("Os resultados foram significativos (Silva, 2020).") is True

    def test_two_authors(self):
        assert contains_apa_citation("(Silva & Santos, 2021)") is True

    def test_et_al(self):
        assert contains_apa_citation("(Silva et al., 2022)") is True

    def test_with_page_number(self):
        assert contains_apa_citation("(Silva, 2020, p. 45)") is True

    def test_with_page_range(self):
        assert contains_apa_citation("(Silva, 2020, pp. 45-50)") is True

    def test_no_citation(self):
        assert contains_apa_citation("Texto sem nenhuma citação aqui.") is False

    def test_empty_text(self):
        assert contains_apa_citation("") is False


# ---------------------------------------------------------------------------
# Testes: format_short_citation
# ---------------------------------------------------------------------------


class TestFormatShortCitation:
    """Testes para CitationFormatter.format_short_citation."""

    def test_applies_arial_font(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_short_text(), font_name="Times New Roman")
        changes = formatter.format_short_citation(paragraph)

        for run in paragraph.runs:
            assert run.font.name == "Arial"
        font_changes = [c for c in changes if c.property_name == "font_name"]
        assert len(font_changes) > 0

    def test_applies_12pt_size(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_short_text(), font_size_pt=10.0)
        changes = formatter.format_short_citation(paragraph)

        for run in paragraph.runs:
            assert run.font.size == Pt(12)
        size_changes = [c for c in changes if c.property_name == "font_size"]
        assert len(size_changes) > 0

    def test_applies_double_line_spacing(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_short_text(), line_spacing=1.0)
        changes = formatter.format_short_citation(paragraph)

        assert paragraph.paragraph_format.line_spacing == 2.0
        spacing_changes = [c for c in changes if c.property_name == "line_spacing"]
        assert len(spacing_changes) == 1

    def test_applies_justify_alignment(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_short_text(), alignment=WD_ALIGN_PARAGRAPH.LEFT)
        changes = formatter.format_short_citation(paragraph)

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY
        align_changes = [c for c in changes if c.property_name == "alignment"]
        assert len(align_changes) == 1

    def test_no_changes_when_already_correct(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(
            text=_short_text(),
            font_name="Arial",
            font_size_pt=12.0,
            alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
            line_spacing=2.0,
        )
        changes = formatter.format_short_citation(paragraph)
        assert len(changes) == 0

    def test_preserves_text_content(self, formatter: CitationFormatter):
        text = _short_text()
        paragraph = _create_paragraph(text=text)
        formatter.format_short_citation(paragraph)
        assert paragraph.text == text

    def test_records_paragraph_index(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_short_text(), font_name="Calibri")
        changes = formatter.format_short_citation(paragraph, paragraph_index=7)
        for change in changes:
            assert change.paragraph_index == 7


# ---------------------------------------------------------------------------
# Testes: format_long_citation
# ---------------------------------------------------------------------------


class TestFormatLongCitation:
    """Testes para CitationFormatter.format_long_citation."""

    def test_applies_arial_font(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_long_text(), font_name="Times New Roman")
        changes = formatter.format_long_citation(paragraph)

        for run in paragraph.runs:
            assert run.font.name == "Arial"

    def test_applies_12pt_size(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_long_text(), font_size_pt=10.0)
        changes = formatter.format_long_citation(paragraph)

        for run in paragraph.runs:
            assert run.font.size == Pt(12)

    def test_applies_single_line_spacing(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_long_text(), line_spacing=2.0)
        changes = formatter.format_long_citation(paragraph)

        assert paragraph.paragraph_format.line_spacing == 1.0
        spacing_changes = [c for c in changes if c.property_name == "line_spacing"]
        assert len(spacing_changes) == 1

    def test_applies_left_indent_125cm(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_long_text(), left_indent_cm=None)
        changes = formatter.format_long_citation(paragraph)

        pf = paragraph.paragraph_format
        assert abs(int(pf.left_indent) - int(Cm(1.25))) <= 1000
        indent_changes = [c for c in changes if c.property_name == "left_indent"]
        assert len(indent_changes) == 1
        assert indent_changes[0].new_value == "1.25cm"

    def test_removes_first_line_indent(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_long_text(), first_line_indent_cm=1.25)
        changes = formatter.format_long_citation(paragraph)

        pf = paragraph.paragraph_format
        assert pf.first_line_indent == Cm(0)
        indent_changes = [c for c in changes if c.property_name == "first_line_indent"]
        assert len(indent_changes) == 1
        assert indent_changes[0].new_value == "0cm"

    def test_applies_justify_alignment(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_long_text(), alignment=WD_ALIGN_PARAGRAPH.LEFT)
        changes = formatter.format_long_citation(paragraph)

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY

    def test_no_changes_when_already_correct(self, formatter: CitationFormatter):
        doc = Document()
        paragraph = doc.add_paragraph(_long_text())
        pf = paragraph.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.line_spacing = 1.0
        pf.left_indent = Cm(1.25)
        pf.first_line_indent = Cm(0)
        for run in paragraph.runs:
            run.font.name = "Arial"
            run.font.size = Pt(12)

        changes = formatter.format_long_citation(paragraph)
        assert len(changes) == 0

    def test_preserves_text_content(self, formatter: CitationFormatter):
        text = _long_text()
        paragraph = _create_paragraph(text=text)
        formatter.format_long_citation(paragraph)
        assert paragraph.text == text

    def test_records_paragraph_index(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_long_text(), font_name="Calibri")
        changes = formatter.format_long_citation(paragraph, paragraph_index=12)
        for change in changes:
            assert change.paragraph_index == 12


# ---------------------------------------------------------------------------
# Testes: format_citation (detecção automática)
# ---------------------------------------------------------------------------


class TestFormatCitation:
    """Testes para CitationFormatter.format_citation (dispatch automático)."""

    def test_detects_short_citation_and_applies_double_spacing(self, formatter: CitationFormatter):
        text = _short_text()
        paragraph = _create_paragraph(text=text, line_spacing=1.0)
        formatter.format_citation(paragraph, text)

        # Short: espaçamento duplo
        assert paragraph.paragraph_format.line_spacing == 2.0

    def test_detects_long_citation_and_applies_single_spacing(self, formatter: CitationFormatter):
        text = _long_text()
        paragraph = _create_paragraph(text=text, line_spacing=2.0)
        formatter.format_citation(paragraph, text)

        # Long: espaçamento simples
        assert paragraph.paragraph_format.line_spacing == 1.0

    def test_detects_long_citation_and_applies_left_indent(self, formatter: CitationFormatter):
        text = _long_text()
        paragraph = _create_paragraph(text=text)
        formatter.format_citation(paragraph, text)

        pf = paragraph.paragraph_format
        assert abs(int(pf.left_indent) - int(Cm(1.25))) <= 1000

    def test_short_citation_has_no_extra_left_indent(self, formatter: CitationFormatter):
        text = _short_text()
        paragraph = _create_paragraph(text=text)
        formatter.format_citation(paragraph, text)

        # Short citation não altera left_indent
        pf = paragraph.paragraph_format
        # Não deve ter recuo de bloco (left_indent não é alterado pelo format_short)
        assert pf.left_indent is None or int(pf.left_indent) == 0


# ---------------------------------------------------------------------------
# Testes: ensure_short_citation_quotes
# ---------------------------------------------------------------------------


class TestEnsureShortCitationQuotes:
    """Testes para adição de aspas em citações curtas."""

    def test_adds_quotes_when_missing(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text="texto sem aspas")
        result = formatter.ensure_short_citation_quotes(paragraph)

        assert result is True
        assert paragraph.text.startswith('\u201c')
        assert paragraph.text.endswith('\u201d')

    def test_no_change_when_quotes_present(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text='\u201ctexto com aspas\u201d')
        result = formatter.ensure_short_citation_quotes(paragraph)

        assert result is False

    def test_no_change_when_straight_quotes_present(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text='"texto com aspas retas"')
        result = formatter.ensure_short_citation_quotes(paragraph)

        assert result is False


# ---------------------------------------------------------------------------
# Testes: remove_block_citation_quotes
# ---------------------------------------------------------------------------


class TestRemoveBlockCitationQuotes:
    """Testes para remoção de aspas em citações longas."""

    def test_removes_typographic_quotes(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text='\u201ctexto com aspas\u201d')
        result = formatter.remove_block_citation_quotes(paragraph)

        assert result is True
        assert '\u201c' not in paragraph.text
        assert '\u201d' not in paragraph.text

    def test_removes_straight_quotes(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text='"texto com aspas retas"')
        result = formatter.remove_block_citation_quotes(paragraph)

        assert result is True
        assert not paragraph.text.startswith('"')
        assert not paragraph.text.endswith('"')

    def test_no_change_when_no_quotes(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text="texto sem aspas")
        result = formatter.remove_block_citation_quotes(paragraph)

        assert result is False


# ---------------------------------------------------------------------------
# Testes: preserve_apa_author_date
# ---------------------------------------------------------------------------


class TestPreserveApaAuthorDate:
    """Testes para verificação de citação autor-data APA."""

    def test_detects_apa_citation(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(
            text="Os resultados foram significativos (Silva, 2020)."
        )
        assert formatter.preserve_apa_author_date(paragraph) is True

    def test_no_apa_citation(self, formatter: CitationFormatter):
        paragraph = _create_paragraph(text="Texto sem citações.")
        assert formatter.preserve_apa_author_date(paragraph) is False


# ---------------------------------------------------------------------------
# Testes: custom template
# ---------------------------------------------------------------------------


class TestCustomTemplate:
    """Testes com template customizado."""

    def test_custom_font_applied_to_short(self, custom_formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_short_text(), font_name="Arial")
        custom_formatter.format_short_citation(paragraph)

        for run in paragraph.runs:
            assert run.font.name == "Times New Roman"
            assert run.font.size == Pt(14)

    def test_custom_indent_applied_to_long(self, custom_formatter: CitationFormatter):
        paragraph = _create_paragraph(text=_long_text())
        custom_formatter.format_long_citation(paragraph)

        pf = paragraph.paragraph_format
        assert abs(int(pf.left_indent) - int(Cm(2.0))) <= 1000
