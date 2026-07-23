"""Testes unitários para ListGenerator.

Valida a geração automática de listas de ilustrações e tabelas
conforme os requisitos 17.1, 17.2, 17.3, 17.4.
"""

from __future__ import annotations

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from integratese.assembler.list_generator import ListEntry, ListGenerator
from integratese.models.config import TemplateConfig


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def generator() -> ListGenerator:
    """ListGenerator com configuração padrão FUCAPE."""
    return ListGenerator()


@pytest.fixture
def doc() -> Document:
    """Documento python-docx vazio para testes."""
    return Document()


def _make_illustration_entries(count: int) -> list[ListEntry]:
    """Cria N entradas de ilustrações para teste."""
    return [
        ListEntry(
            element_type="Figura",
            number=i + 1,
            description=f"Descrição da figura {i + 1}",
            page_number=10 + i,
        )
        for i in range(count)
    ]


def _make_table_entries(count: int) -> list[ListEntry]:
    """Cria N entradas de tabelas para teste."""
    return [
        ListEntry(
            element_type="Tabela",
            number=i + 1,
            description=f"Descrição da tabela {i + 1}",
            page_number=20 + i,
        )
        for i in range(count)
    ]


# ---------------------------------------------------------------------------
# Testes: Threshold de geração (Req 17.1, 17.2, 17.4)
# ---------------------------------------------------------------------------


class TestListGenerationThreshold:
    """Testes para o threshold de 5 itens na geração de listas."""

    def test_illustration_list_not_generated_below_threshold(
        self, generator: ListGenerator
    ):
        """Lista de ilustrações não deve ser gerada com menos de 5 itens (Req 17.4)."""
        entries = _make_illustration_entries(4)
        assert generator.should_generate_illustration_list(entries) is False

    def test_illustration_list_generated_at_threshold(
        self, generator: ListGenerator
    ):
        """Lista de ilustrações deve ser gerada com exatamente 5 itens (Req 17.1)."""
        entries = _make_illustration_entries(5)
        assert generator.should_generate_illustration_list(entries) is True

    def test_illustration_list_generated_above_threshold(
        self, generator: ListGenerator
    ):
        """Lista de ilustrações deve ser gerada com mais de 5 itens."""
        entries = _make_illustration_entries(10)
        assert generator.should_generate_illustration_list(entries) is True

    def test_table_list_not_generated_below_threshold(
        self, generator: ListGenerator
    ):
        """Lista de tabelas não deve ser gerada com menos de 5 itens (Req 17.4)."""
        entries = _make_table_entries(4)
        assert generator.should_generate_table_list(entries) is False

    def test_table_list_generated_at_threshold(
        self, generator: ListGenerator
    ):
        """Lista de tabelas deve ser gerada com exatamente 5 itens (Req 17.2)."""
        entries = _make_table_entries(5)
        assert generator.should_generate_table_list(entries) is True

    def test_table_list_generated_above_threshold(
        self, generator: ListGenerator
    ):
        """Lista de tabelas deve ser gerada com mais de 5 itens."""
        entries = _make_table_entries(8)
        assert generator.should_generate_table_list(entries) is True

    def test_empty_list_not_generated(self, generator: ListGenerator):
        """Lista vazia não deve ser gerada."""
        assert generator.should_generate_illustration_list([]) is False
        assert generator.should_generate_table_list([]) is False

    def test_generate_illustration_returns_false_below_threshold(
        self, generator: ListGenerator, doc: Document
    ):
        """generate_illustration_list deve retornar False quando threshold não atingido."""
        entries = _make_illustration_entries(3)
        result = generator.generate_illustration_list(doc, entries)
        assert result is False

    def test_generate_table_returns_false_below_threshold(
        self, generator: ListGenerator, doc: Document
    ):
        """generate_table_list deve retornar False quando threshold não atingido."""
        entries = _make_table_entries(2)
        result = generator.generate_table_list(doc, entries)
        assert result is False


# ---------------------------------------------------------------------------
# Testes: Formatação do título (Req 17.3)
# ---------------------------------------------------------------------------


class TestListTitleFormatting:
    """Testes para formatação do título da lista."""

    def test_illustration_list_title_text(
        self, generator: ListGenerator, doc: Document
    ):
        """Título da lista de ilustrações deve ser 'LISTA DE ILUSTRAÇÕES'."""
        entries = _make_illustration_entries(5)
        generator.generate_illustration_list(doc, entries)

        # O primeiro parágrafo adicionado é o título
        title_para = doc.paragraphs[0]
        assert title_para.text == "LISTA DE ILUSTRAÇÕES"

    def test_table_list_title_text(
        self, generator: ListGenerator, doc: Document
    ):
        """Título da lista de tabelas deve ser 'LISTA DE TABELAS'."""
        entries = _make_table_entries(5)
        generator.generate_table_list(doc, entries)

        title_para = doc.paragraphs[0]
        assert title_para.text == "LISTA DE TABELAS"

    def test_title_is_centered(
        self, generator: ListGenerator, doc: Document
    ):
        """Título deve estar centralizado."""
        entries = _make_illustration_entries(5)
        generator.generate_illustration_list(doc, entries)

        title_para = doc.paragraphs[0]
        assert title_para.alignment == WD_ALIGN_PARAGRAPH.CENTER

    def test_title_is_bold(
        self, generator: ListGenerator, doc: Document
    ):
        """Título deve estar em negrito."""
        entries = _make_illustration_entries(5)
        generator.generate_illustration_list(doc, entries)

        title_para = doc.paragraphs[0]
        for run in title_para.runs:
            assert run.bold is True

    def test_title_is_uppercase(
        self, generator: ListGenerator, doc: Document
    ):
        """Título deve estar em maiúsculas."""
        entries = _make_table_entries(5)
        generator.generate_table_list(doc, entries)

        title_para = doc.paragraphs[0]
        assert title_para.text == title_para.text.upper()

    def test_title_font_arial_12(
        self, generator: ListGenerator, doc: Document
    ):
        """Título deve usar Arial 12."""
        entries = _make_illustration_entries(5)
        generator.generate_illustration_list(doc, entries)

        title_para = doc.paragraphs[0]
        for run in title_para.runs:
            assert run.font.name == "Arial"
            assert run.font.size == Pt(12)


# ---------------------------------------------------------------------------
# Testes: Formatação do conteúdo (Req 17.3)
# ---------------------------------------------------------------------------


class TestListContentFormatting:
    """Testes para formatação das entradas da lista."""

    def test_entry_contains_element_type(
        self, generator: ListGenerator, doc: Document
    ):
        """Cada entrada deve conter o tipo do elemento."""
        entries = [
            ListEntry("Figura", 1, "Modelo conceitual", 15),
            ListEntry("Quadro", 2, "Resumo de variáveis", 18),
            ListEntry("Gráfico", 3, "Evolução temporal", 21),
            ListEntry("Figura", 4, "Diagrama de fluxo", 25),
            ListEntry("Figura", 5, "Resultados finais", 30),
        ]
        generator.generate_illustration_list(doc, entries)

        # Entradas começam no parágrafo 1 (parágrafo 0 é o título)
        assert "Figura 1" in doc.paragraphs[1].text
        assert "Quadro 2" in doc.paragraphs[2].text
        assert "Gráfico 3" in doc.paragraphs[3].text

    def test_entry_contains_number(
        self, generator: ListGenerator, doc: Document
    ):
        """Cada entrada deve conter o número de ordem."""
        entries = _make_table_entries(5)
        generator.generate_table_list(doc, entries)

        for i in range(5):
            assert f"Tabela {i + 1}" in doc.paragraphs[i + 1].text

    def test_entry_contains_description(
        self, generator: ListGenerator, doc: Document
    ):
        """Cada entrada deve conter a descrição do elemento."""
        entries = [
            ListEntry("Figura", 1, "Modelo conceitual da pesquisa", 10),
            ListEntry("Figura", 2, "Framework teórico", 12),
            ListEntry("Figura", 3, "Diagrama de análise", 14),
            ListEntry("Figura", 4, "Resultados parciais", 16),
            ListEntry("Figura", 5, "Conclusão visual", 18),
        ]
        generator.generate_illustration_list(doc, entries)

        assert "Modelo conceitual da pesquisa" in doc.paragraphs[1].text
        assert "Framework teórico" in doc.paragraphs[2].text

    def test_entry_contains_page_number(
        self, generator: ListGenerator, doc: Document
    ):
        """Cada entrada deve conter o número da página."""
        entries = [
            ListEntry("Tabela", 1, "Dados demográficos", 42),
            ListEntry("Tabela", 2, "Variáveis do estudo", 45),
            ListEntry("Tabela", 3, "Resultados da regressão", 48),
            ListEntry("Tabela", 4, "Análise de robustez", 51),
            ListEntry("Tabela", 5, "Testes de sensibilidade", 54),
        ]
        generator.generate_table_list(doc, entries)

        assert "42" in doc.paragraphs[1].text
        assert "45" in doc.paragraphs[2].text
        assert "54" in doc.paragraphs[5].text

    def test_entry_contains_dash_separator(
        self, generator: ListGenerator, doc: Document
    ):
        """Cada entrada deve usar travessão (—) como separador."""
        entries = _make_illustration_entries(5)
        generator.generate_illustration_list(doc, entries)

        # Verifica que as entradas usam travessão
        entry_para = doc.paragraphs[1]
        assert "\u2014" in entry_para.text

    def test_entries_line_spacing_1_5(
        self, generator: ListGenerator, doc: Document
    ):
        """Entradas devem ter espaçamento de 1,5 entre linhas."""
        entries = _make_illustration_entries(5)
        generator.generate_illustration_list(doc, entries)

        # Verificar espaçamento nos parágrafos de entrada (não o título)
        for i in range(1, 6):
            p_format = doc.paragraphs[i].paragraph_format
            assert p_format.line_spacing == 1.5

    def test_entries_font_arial_12(
        self, generator: ListGenerator, doc: Document
    ):
        """Texto das entradas deve estar em Arial 12."""
        entries = _make_table_entries(5)
        generator.generate_table_list(doc, entries)

        for i in range(1, 6):
            for run in doc.paragraphs[i].runs:
                assert run.font.name == "Arial"
                assert run.font.size == Pt(12)


# ---------------------------------------------------------------------------
# Testes: generate_lists (método de conveniência)
# ---------------------------------------------------------------------------


class TestGenerateListsConvenience:
    """Testes para o método generate_lists que gera ambas as listas."""

    def test_both_lists_generated(
        self, generator: ListGenerator, doc: Document
    ):
        """Ambas as listas são geradas quando threshold atingido."""
        illustrations = _make_illustration_entries(6)
        tables = _make_table_entries(7)

        result = generator.generate_lists(doc, illustrations, tables)

        assert result["illustrations"] is True
        assert result["tables"] is True

    def test_only_illustrations_generated(
        self, generator: ListGenerator, doc: Document
    ):
        """Só lista de ilustrações gerada quando tabelas abaixo do threshold."""
        illustrations = _make_illustration_entries(5)
        tables = _make_table_entries(3)

        result = generator.generate_lists(doc, illustrations, tables)

        assert result["illustrations"] is True
        assert result["tables"] is False

    def test_only_tables_generated(
        self, generator: ListGenerator, doc: Document
    ):
        """Só lista de tabelas gerada quando ilustrações abaixo do threshold."""
        illustrations = _make_illustration_entries(2)
        tables = _make_table_entries(5)

        result = generator.generate_lists(doc, illustrations, tables)

        assert result["illustrations"] is False
        assert result["tables"] is True

    def test_neither_list_generated(
        self, generator: ListGenerator, doc: Document
    ):
        """Nenhuma lista gerada quando ambas abaixo do threshold."""
        illustrations = _make_illustration_entries(4)
        tables = _make_table_entries(4)

        result = generator.generate_lists(doc, illustrations, tables)

        assert result["illustrations"] is False
        assert result["tables"] is False


# ---------------------------------------------------------------------------
# Testes: Configuração customizada
# ---------------------------------------------------------------------------


class TestCustomConfig:
    """Testes para ListGenerator com TemplateConfig customizado."""

    def test_custom_heading_font(self, doc: Document):
        """Título deve usar fonte do config customizado."""
        config = TemplateConfig(heading_font="Times New Roman", heading_size=14.0)
        generator = ListGenerator(config)

        entries = _make_illustration_entries(5)
        generator.generate_illustration_list(doc, entries)

        title_para = doc.paragraphs[0]
        for run in title_para.runs:
            assert run.font.name == "Times New Roman"
            assert run.font.size == Pt(14)

    def test_custom_body_font_in_entries(self, doc: Document):
        """Entradas devem usar fonte do config customizado."""
        config = TemplateConfig(body_font="Courier New", body_size=10.0)
        generator = ListGenerator(config)

        entries = _make_table_entries(5)
        generator.generate_table_list(doc, entries)

        entry_para = doc.paragraphs[1]
        for run in entry_para.runs:
            assert run.font.name == "Courier New"
            assert run.font.size == Pt(10)


# ---------------------------------------------------------------------------
# Testes: Casos de borda
# ---------------------------------------------------------------------------


class TestEdgeCases:
    """Testes para casos de borda."""

    def test_exactly_threshold_generates_list(
        self, generator: ListGenerator, doc: Document
    ):
        """Exatamente 5 itens (threshold) deve gerar a lista."""
        entries = _make_illustration_entries(5)
        result = generator.generate_illustration_list(doc, entries)
        assert result is True

    def test_one_below_threshold_does_not_generate(
        self, generator: ListGenerator, doc: Document
    ):
        """4 itens (um abaixo do threshold) não deve gerar a lista."""
        entries = _make_illustration_entries(4)
        result = generator.generate_illustration_list(doc, entries)
        assert result is False

    def test_mixed_illustration_types(
        self, generator: ListGenerator, doc: Document
    ):
        """Lista de ilustrações deve suportar tipos mistos (Figura, Quadro, Gráfico)."""
        entries = [
            ListEntry("Figura", 1, "Modelo A", 10),
            ListEntry("Quadro", 1, "Quadro comparativo", 12),
            ListEntry("Gráfico", 1, "Tendência X", 14),
            ListEntry("Figura", 2, "Diagrama B", 16),
            ListEntry("Quadro", 2, "Síntese das variáveis", 18),
        ]
        result = generator.generate_illustration_list(doc, entries)
        assert result is True

        # Verificar que cada tipo aparece corretamente
        assert "Figura 1" in doc.paragraphs[1].text
        assert "Quadro 1" in doc.paragraphs[2].text
        assert "Gráfico 1" in doc.paragraphs[3].text

    def test_no_document_modification_when_below_threshold(
        self, generator: ListGenerator, doc: Document
    ):
        """Documento não deve ser modificado quando threshold não atingido."""
        # Adicionar um parágrafo de referência
        doc.add_paragraph("Existente")
        initial_count = len(doc.paragraphs)

        entries = _make_illustration_entries(3)
        generator.generate_illustration_list(doc, entries)

        # O documento não deve ter novos parágrafos
        assert len(doc.paragraphs) == initial_count

    def test_large_page_numbers(
        self, generator: ListGenerator, doc: Document
    ):
        """Deve funcionar com números de página grandes."""
        entries = [
            ListEntry("Tabela", i + 1, f"Tabela {i + 1}", 100 + i * 10)
            for i in range(5)
        ]
        generator.generate_table_list(doc, entries)

        assert "100" in doc.paragraphs[1].text
        assert "140" in doc.paragraphs[5].text
