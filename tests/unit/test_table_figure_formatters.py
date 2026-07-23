"""Testes unitários para TableFormatter e FigureFormatter.

Valida a formatação de tabelas (normas IBGE/FUCAPE) e ilustrações
(figuras, quadros, gráficos) conforme os requisitos 5.1-5.5 e 6.1-6.4.
"""

from __future__ import annotations

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

from integratese.models.config import TemplateConfig
from integratese.styles.table_formatter import TableFormatter
from integratese.styles.figure_formatter import FigureFormatter


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def table_formatter() -> TableFormatter:
    """TableFormatter com configuração padrão FUCAPE."""
    return TableFormatter()


@pytest.fixture
def figure_formatter() -> FigureFormatter:
    """FigureFormatter com configuração padrão FUCAPE."""
    return FigureFormatter()


@pytest.fixture
def doc() -> Document:
    """Documento python-docx vazio para testes."""
    return Document()


# ---------------------------------------------------------------------------
# Testes: TableFormatter
# ---------------------------------------------------------------------------


class TestTableFormatterTitle:
    """Testes para formatação do título da tabela (Req 5.1)."""

    def test_title_format_text(self, table_formatter: TableFormatter, doc: Document):
        """Título deve ser 'Tabela N — Título' com travessão."""
        paragraph = doc.add_paragraph()
        table_formatter.format_title(paragraph, 1, "Distribuição de frequência")

        assert paragraph.text == "Tabela 1 \u2014 Distribuição de frequência"

    def test_title_format_font_arial_10(self, table_formatter: TableFormatter, doc: Document):
        """Título deve estar em Arial 10."""
        paragraph = doc.add_paragraph()
        table_formatter.format_title(paragraph, 3, "Dados demográficos")

        for run in paragraph.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(10)

    def test_title_alignment_centered(self, table_formatter: TableFormatter, doc: Document):
        """Título deve estar centralizado."""
        paragraph = doc.add_paragraph()
        table_formatter.format_title(paragraph, 1, "Teste")

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.CENTER

    def test_title_not_bold(self, table_formatter: TableFormatter, doc: Document):
        """Título não deve estar em negrito."""
        paragraph = doc.add_paragraph()
        table_formatter.format_title(paragraph, 2, "Variáveis do estudo")

        for run in paragraph.runs:
            assert run.bold is False

    def test_title_clears_existing_content(self, table_formatter: TableFormatter, doc: Document):
        """Título deve substituir conteúdo pré-existente."""
        paragraph = doc.add_paragraph("Conteúdo anterior qualquer")
        table_formatter.format_title(paragraph, 1, "Novo título")

        assert "Conteúdo anterior" not in paragraph.text
        assert paragraph.text == "Tabela 1 \u2014 Novo título"

    def test_title_sequential_numbers(self, table_formatter: TableFormatter, doc: Document):
        """Títulos devem aceitar números sequenciais."""
        for i in range(1, 6):
            p = doc.add_paragraph()
            table_formatter.format_title(p, i, f"Título {i}")
            assert f"Tabela {i}" in p.text


class TestTableFormatterContent:
    """Testes para formatação do conteúdo da tabela (Req 5.2)."""

    def test_content_font_arial_10(self, table_formatter: TableFormatter, doc: Document):
        """Conteúdo da tabela deve estar em Arial 10."""
        table = doc.add_table(rows=2, cols=3)
        table.cell(0, 0).text = "Header 1"
        table.cell(0, 1).text = "Header 2"
        table.cell(1, 0).text = "Data 1"
        table.cell(1, 1).text = "Data 2"

        table_formatter.format_content(table)

        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        assert run.font.name == "Arial"
                        assert run.font.size == Pt(10)

    def test_content_preserves_text(self, table_formatter: TableFormatter, doc: Document):
        """Formatação deve preservar o texto das células."""
        table = doc.add_table(rows=1, cols=2)
        table.cell(0, 0).text = "Valor A"
        table.cell(0, 1).text = "Valor B"

        table_formatter.format_content(table)

        assert table.cell(0, 0).text == "Valor A"
        assert table.cell(0, 1).text == "Valor B"


class TestTableFormatterSource:
    """Testes para formatação da fonte da tabela (Req 5.3)."""

    def test_source_format_text(self, table_formatter: TableFormatter, doc: Document):
        """Fonte deve ser 'Fonte: ...'."""
        paragraph = doc.add_paragraph()
        table_formatter.format_source(paragraph, "Elaboração própria (2025)")

        assert paragraph.text == "Fonte: Elaboração própria (2025)"

    def test_source_font_arial_10(self, table_formatter: TableFormatter, doc: Document):
        """Fonte deve estar em Arial 10."""
        paragraph = doc.add_paragraph()
        table_formatter.format_source(paragraph, "Dados do IBGE")

        for run in paragraph.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(10)

    def test_source_alignment_left(self, table_formatter: TableFormatter, doc: Document):
        """Fonte deve estar alinhada à esquerda."""
        paragraph = doc.add_paragraph()
        table_formatter.format_source(paragraph, "Autor (2024)")

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.LEFT


class TestTableFormatterBorders:
    """Testes para remoção de bordas laterais (Req 5.4)."""

    def test_no_lateral_borders(self, table_formatter: TableFormatter, doc: Document):
        """Tabela não deve ter bordas laterais (left e right = none)."""
        table = doc.add_table(rows=2, cols=2)
        table_formatter.remove_lateral_borders(table)

        tbl_pr = table._tbl.tblPr
        borders = tbl_pr.find(qn("w:tblBorders"))
        assert borders is not None

        # Bordas laterais = none
        left = borders.find(qn("w:left"))
        right = borders.find(qn("w:right"))
        assert left is not None
        assert left.get(qn("w:val")) == "none"
        assert right is not None
        assert right.get(qn("w:val")) == "none"

    def test_top_and_bottom_borders_preserved(self, table_formatter: TableFormatter, doc: Document):
        """Bordas superior e inferior devem ser mantidas."""
        table = doc.add_table(rows=2, cols=2)
        table_formatter.remove_lateral_borders(table)

        tbl_pr = table._tbl.tblPr
        borders = tbl_pr.find(qn("w:tblBorders"))

        top = borders.find(qn("w:top"))
        bottom = borders.find(qn("w:bottom"))
        assert top is not None
        assert top.get(qn("w:val")) == "single"
        assert bottom is not None
        assert bottom.get(qn("w:val")) == "single"

    def test_no_inside_vertical_borders(self, table_formatter: TableFormatter, doc: Document):
        """Bordas verticais internas também devem ser removidas."""
        table = doc.add_table(rows=2, cols=3)
        table_formatter.remove_lateral_borders(table)

        tbl_pr = table._tbl.tblPr
        borders = tbl_pr.find(qn("w:tblBorders"))

        inside_v = borders.find(qn("w:insideV"))
        assert inside_v is not None
        assert inside_v.get(qn("w:val")) == "none"


class TestTableFormatterNotes:
    """Testes para formatação de notas abaixo da fonte (Req 5.5)."""

    def test_notes_format_text(self, table_formatter: TableFormatter, doc: Document):
        """Notas devem conter o texto fornecido."""
        paragraph = doc.add_paragraph()
        table_formatter.format_notes(paragraph, "Nota: valores em milhares de reais.")

        assert paragraph.text == "Nota: valores em milhares de reais."

    def test_notes_font_arial_10(self, table_formatter: TableFormatter, doc: Document):
        """Notas devem estar em Arial 10."""
        paragraph = doc.add_paragraph()
        table_formatter.format_notes(paragraph, "Nota explicativa")

        for run in paragraph.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(10)

    def test_notes_not_bold(self, table_formatter: TableFormatter, doc: Document):
        """Notas não devem estar em negrito."""
        paragraph = doc.add_paragraph()
        table_formatter.format_notes(paragraph, "Nota")

        for run in paragraph.runs:
            assert run.bold is False


class TestTableFormatterComplete:
    """Testes para formatação completa de tabela."""

    def test_complete_formatting(self, table_formatter: TableFormatter, doc: Document):
        """format_table_complete deve aplicar todas as regras."""
        title_p = doc.add_paragraph()
        table = doc.add_table(rows=2, cols=2)
        table.cell(0, 0).text = "A"
        table.cell(0, 1).text = "B"
        source_p = doc.add_paragraph()
        notes_p = doc.add_paragraph()

        table_formatter.format_table_complete(
            table=table,
            title_paragraph=title_p,
            source_paragraph=source_p,
            number=1,
            title="Resultados principais",
            source_text="Elaboração própria",
            notes_paragraph=notes_p,
            notes_text="Nota: p < 0.05",
        )

        # Título
        assert "Tabela 1" in title_p.text
        assert "Resultados principais" in title_p.text

        # Fonte
        assert "Fonte: Elaboração própria" in source_p.text

        # Notas
        assert "Nota: p < 0.05" in notes_p.text

        # Bordas laterais removidas
        tbl_pr = table._tbl.tblPr
        borders = tbl_pr.find(qn("w:tblBorders"))
        left = borders.find(qn("w:left"))
        assert left.get(qn("w:val")) == "none"

    def test_complete_without_notes(self, table_formatter: TableFormatter, doc: Document):
        """format_table_complete deve funcionar sem notas."""
        title_p = doc.add_paragraph()
        table = doc.add_table(rows=1, cols=1)
        table.cell(0, 0).text = "X"
        source_p = doc.add_paragraph()

        table_formatter.format_table_complete(
            table=table,
            title_paragraph=title_p,
            source_paragraph=source_p,
            number=2,
            title="Análise",
            source_text="Dados do estudo",
        )

        assert "Tabela 2" in title_p.text
        assert "Fonte: Dados do estudo" in source_p.text


# ---------------------------------------------------------------------------
# Testes: FigureFormatter
# ---------------------------------------------------------------------------


class TestFigureFormatterTitle:
    """Testes para formatação do título da ilustração (Req 6.1)."""

    def test_title_format_figura(self, figure_formatter: FigureFormatter, doc: Document):
        """Título de Figura deve ser 'Figura N — Título'."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_title(paragraph, "Figura", 1, "Modelo conceitual")

        assert paragraph.text == "Figura 1 \u2014 Modelo conceitual"

    def test_title_format_quadro(self, figure_formatter: FigureFormatter, doc: Document):
        """Título de Quadro deve ser 'Quadro N — Título'."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_title(paragraph, "Quadro", 3, "Resumo das variáveis")

        assert paragraph.text == "Quadro 3 \u2014 Resumo das variáveis"

    def test_title_format_grafico(self, figure_formatter: FigureFormatter, doc: Document):
        """Título de Gráfico deve ser 'Gráfico N — Título'."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_title(paragraph, "Gráfico", 2, "Evolução temporal")

        assert paragraph.text == "Gráfico 2 \u2014 Evolução temporal"

    def test_title_font_arial_10(self, figure_formatter: FigureFormatter, doc: Document):
        """Título deve estar em Arial 10."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_title(paragraph, "Figura", 1, "Teste")

        for run in paragraph.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(10)

    def test_title_not_bold(self, figure_formatter: FigureFormatter, doc: Document):
        """Título deve ser sem negrito."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_title(paragraph, "Figura", 1, "Teste")

        for run in paragraph.runs:
            assert run.bold is False

    def test_title_alignment_centered(self, figure_formatter: FigureFormatter, doc: Document):
        """Título deve estar centralizado."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_title(paragraph, "Figura", 1, "Teste")

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.CENTER

    def test_title_invalid_type_raises_error(self, figure_formatter: FigureFormatter, doc: Document):
        """Tipo inválido deve gerar ValueError."""
        paragraph = doc.add_paragraph()
        with pytest.raises(ValueError, match="Tipo de ilustração inválido"):
            figure_formatter.format_title(paragraph, "Tabela", 1, "Teste")  # type: ignore

    def test_title_clears_existing_content(self, figure_formatter: FigureFormatter, doc: Document):
        """Título deve substituir conteúdo pré-existente."""
        paragraph = doc.add_paragraph("Conteúdo antigo")
        figure_formatter.format_title(paragraph, "Figura", 1, "Novo")

        assert "Conteúdo antigo" not in paragraph.text
        assert paragraph.text == "Figura 1 \u2014 Novo"


class TestFigureFormatterSource:
    """Testes para formatação da fonte da ilustração (Req 6.2)."""

    def test_source_format_text(self, figure_formatter: FigureFormatter, doc: Document):
        """Fonte deve ser 'Fonte: ...'."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_source(paragraph, "Adaptado de Silva (2023)")

        assert paragraph.text == "Fonte: Adaptado de Silva (2023)"

    def test_source_font_arial_10(self, figure_formatter: FigureFormatter, doc: Document):
        """Fonte deve estar em Arial 10."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_source(paragraph, "Autor")

        for run in paragraph.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(10)

    def test_source_not_bold(self, figure_formatter: FigureFormatter, doc: Document):
        """Fonte não deve estar em negrito."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_source(paragraph, "Dados")

        for run in paragraph.runs:
            assert run.bold is False

    def test_source_alignment_left(self, figure_formatter: FigureFormatter, doc: Document):
        """Fonte deve estar alinhada à esquerda."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_source(paragraph, "Teste")

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.LEFT


class TestFigureFormatterLegend:
    """Testes para formatação de legendas/notas da ilustração (Req 6.3)."""

    def test_legend_format_text(self, figure_formatter: FigureFormatter, doc: Document):
        """Legenda deve conter o texto fornecido."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_legend(paragraph, "Legenda: cores indicam categorias")

        assert paragraph.text == "Legenda: cores indicam categorias"

    def test_legend_font_arial_10(self, figure_formatter: FigureFormatter, doc: Document):
        """Legenda deve estar em Arial 10."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_legend(paragraph, "Nota explicativa")

        for run in paragraph.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(10)

    def test_legend_not_bold(self, figure_formatter: FigureFormatter, doc: Document):
        """Legenda não deve estar em negrito."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_legend(paragraph, "Texto")

        for run in paragraph.runs:
            assert run.bold is False

    def test_legend_alignment_left(self, figure_formatter: FigureFormatter, doc: Document):
        """Legenda deve estar alinhada à esquerda."""
        paragraph = doc.add_paragraph()
        figure_formatter.format_legend(paragraph, "Texto")

        assert paragraph.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.LEFT


class TestFigureFormatterComplete:
    """Testes para formatação completa de ilustração."""

    def test_complete_formatting_with_legend(self, figure_formatter: FigureFormatter, doc: Document):
        """format_illustration_complete deve aplicar todas as regras."""
        title_p = doc.add_paragraph()
        source_p = doc.add_paragraph()
        legend_p = doc.add_paragraph()

        figure_formatter.format_illustration_complete(
            title_paragraph=title_p,
            source_paragraph=source_p,
            illustration_type="Figura",
            number=1,
            title="Estrutura do modelo",
            source_text="Elaboração própria",
            legend_paragraph=legend_p,
            legend_text="Nota: setas indicam causalidade",
        )

        assert "Figura 1" in title_p.text
        assert "Estrutura do modelo" in title_p.text
        assert "Fonte: Elaboração própria" in source_p.text
        assert "Nota: setas indicam causalidade" in legend_p.text

    def test_complete_without_legend(self, figure_formatter: FigureFormatter, doc: Document):
        """format_illustration_complete deve funcionar sem legenda."""
        title_p = doc.add_paragraph()
        source_p = doc.add_paragraph()

        figure_formatter.format_illustration_complete(
            title_paragraph=title_p,
            source_paragraph=source_p,
            illustration_type="Quadro",
            number=2,
            title="Categorias",
            source_text="Adaptado de Autor (2024)",
        )

        assert "Quadro 2" in title_p.text
        assert "Fonte: Adaptado de Autor (2024)" in source_p.text

    def test_complete_grafico_type(self, figure_formatter: FigureFormatter, doc: Document):
        """Deve funcionar com tipo Gráfico."""
        title_p = doc.add_paragraph()
        source_p = doc.add_paragraph()

        figure_formatter.format_illustration_complete(
            title_paragraph=title_p,
            source_paragraph=source_p,
            illustration_type="Gráfico",
            number=5,
            title="Tendência de crescimento",
            source_text="IBGE (2023)",
        )

        assert paragraph_text_equals(title_p, "Gráfico 5 \u2014 Tendência de crescimento")
        assert paragraph_text_equals(source_p, "Fonte: IBGE (2023)")


# ---------------------------------------------------------------------------
# Testes: TemplateConfig customizado
# ---------------------------------------------------------------------------


class TestCustomTemplateConfig:
    """Testes para formatadores com TemplateConfig customizado."""

    def test_table_formatter_custom_font(self, doc: Document):
        """TableFormatter deve respeitar configuração customizada."""
        config = TemplateConfig(caption_font="Times New Roman", caption_size=8.0)
        formatter = TableFormatter(config)

        paragraph = doc.add_paragraph()
        formatter.format_title(paragraph, 1, "Teste")

        for run in paragraph.runs:
            assert run.font.name == "Times New Roman"
            assert run.font.size == Pt(8)

    def test_figure_formatter_custom_font(self, doc: Document):
        """FigureFormatter deve respeitar configuração customizada."""
        config = TemplateConfig(caption_font="Courier New", caption_size=9.0)
        formatter = FigureFormatter(config)

        paragraph = doc.add_paragraph()
        formatter.format_title(paragraph, "Figura", 1, "Teste")

        for run in paragraph.runs:
            assert run.font.name == "Courier New"
            assert run.font.size == Pt(9)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def paragraph_text_equals(paragraph, expected: str) -> bool:
    """Verifica igualdade do texto do parágrafo."""
    return paragraph.text == expected
