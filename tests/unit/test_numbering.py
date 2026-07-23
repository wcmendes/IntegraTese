"""Testes unitários para o módulo de numeração independente por artigo.

Testa a renumeração de figuras, tabelas, quadros, gráficos, equações,
notas de rodapé e apêndices/anexos conforme os requisitos 7.1, 7.2,
7.3, 7.4, 15.2, 28.1, 28.2, 28.3.
"""

from __future__ import annotations

import pytest

from integratese.models.document import (
    ArticleContent,
    Equation,
    Footnote,
    Paragraph,
    ParagraphProperties,
    Run,
    Section,
)
from integratese.references.numbering import (
    NumberingMap,
    rename_annexes,
    rename_appendices,
    renumber_article_elements,
    renumber_charts,
    renumber_equations,
    renumber_figures,
    renumber_footnotes,
    renumber_graphs,
    renumber_tables,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_paragraph(text: str) -> Paragraph:
    """Cria um Paragraph simples para testes."""
    return Paragraph(
        text=text,
        style_name="Normal",
        runs=[Run(text=text, bold=False, italic=False, font_name="Arial", font_size=12.0, xml_element=None)],
        xml_element=None,
        properties=ParagraphProperties(
            alignment="justify",
            spacing_before=6.0,
            spacing_after=6.0,
            line_spacing=2.0,
            first_line_indent=1.25,
        ),
    )


def _make_section(title: str, paragraphs: list[Paragraph] | None = None) -> Section:
    """Cria uma Section simples para testes."""
    paras = paragraphs or []
    return Section(
        title=title,
        level=1,
        paragraphs=paras,
        subsections=[],
        start_index=0,
        end_index=len(paras),
    )


def _make_equation(number: str | None, paragraph_index: int = 0) -> Equation:
    """Cria uma Equation simples para testes."""
    return Equation(
        equation_type="omml",
        xml_element=None,
        paragraph_index=paragraph_index,
        number=number,
    )


def _make_footnote(footnote_id: int, text: str = "Nota de rodapé") -> Footnote:
    """Cria uma Footnote simples para testes."""
    return Footnote(
        footnote_id=footnote_id,
        text=text,
        runs=[Run(text=text, bold=False, italic=False, font_name="Arial", font_size=10.0, xml_element=None)],
        reference_paragraph_index=0,
    )


# ---------------------------------------------------------------------------
# Testes de renumeração de figuras
# ---------------------------------------------------------------------------


class TestRenumberFigures:
    """Testes para renumber_figures."""

    def test_figures_renumbered_from_one(self) -> None:
        """Figuras são renumeradas a partir de 1."""
        paragraphs = [
            _make_paragraph("Figura 5 – Modelo conceitual"),
            _make_paragraph("Texto normal sem figura."),
            _make_paragraph("Figura 8 – Gráfico de resultados"),
        ]

        mapping = renumber_figures(paragraphs)

        assert mapping == {5: 1, 8: 2}
        assert paragraphs[0].text == "Figura 1 – Modelo conceitual"
        assert paragraphs[2].text == "Figura 2 – Gráfico de resultados"

    def test_no_figures_returns_empty_map(self) -> None:
        """Retorna mapeamento vazio quando não há figuras."""
        paragraphs = [
            _make_paragraph("Texto simples sem elementos."),
            _make_paragraph("Outro parágrafo qualquer."),
        ]

        mapping = renumber_figures(paragraphs)

        assert mapping == {}

    def test_single_figure_mapped_to_one(self) -> None:
        """Figura única é mapeada para 1."""
        paragraphs = [_make_paragraph("Figura 3 – Diagrama")]

        mapping = renumber_figures(paragraphs)

        assert mapping == {3: 1}
        assert paragraphs[0].text == "Figura 1 – Diagrama"

    def test_already_numbered_from_one(self) -> None:
        """Figuras já numeradas a partir de 1 permanecem corretas."""
        paragraphs = [
            _make_paragraph("Figura 1 – Primeira"),
            _make_paragraph("Figura 2 – Segunda"),
        ]

        mapping = renumber_figures(paragraphs)

        assert mapping == {1: 1, 2: 2}
        assert paragraphs[0].text == "Figura 1 – Primeira"
        assert paragraphs[1].text == "Figura 2 – Segunda"

    def test_case_insensitive_detection(self) -> None:
        """Detecta figuras independente de casing."""
        paragraphs = [
            _make_paragraph("FIGURA 7 – Teste"),
            _make_paragraph("figura 9 – Outro teste"),
        ]

        mapping = renumber_figures(paragraphs)

        assert mapping == {7: 1, 9: 2}


# ---------------------------------------------------------------------------
# Testes de renumeração de tabelas
# ---------------------------------------------------------------------------


class TestRenumberTables:
    """Testes para renumber_tables."""

    def test_tables_renumbered_from_one(self) -> None:
        """Tabelas são renumeradas a partir de 1."""
        paragraphs = [
            _make_paragraph("Tabela 3 – Dados financeiros"),
            _make_paragraph("Texto entre tabelas."),
            _make_paragraph("Tabela 7 – Resultados"),
        ]

        mapping = renumber_tables(paragraphs)

        assert mapping == {3: 1, 7: 2}
        assert paragraphs[0].text == "Tabela 1 – Dados financeiros"
        assert paragraphs[2].text == "Tabela 2 – Resultados"

    def test_no_tables_returns_empty_map(self) -> None:
        """Retorna mapeamento vazio quando não há tabelas."""
        paragraphs = [_make_paragraph("Sem tabelas aqui.")]

        mapping = renumber_tables(paragraphs)

        assert mapping == {}

    def test_single_table(self) -> None:
        """Tabela única renumerada para 1."""
        paragraphs = [_make_paragraph("Tabela 10 – Amostra")]

        mapping = renumber_tables(paragraphs)

        assert mapping == {10: 1}
        assert paragraphs[0].text == "Tabela 1 – Amostra"


# ---------------------------------------------------------------------------
# Testes de renumeração de quadros
# ---------------------------------------------------------------------------


class TestRenumberCharts:
    """Testes para renumber_charts (quadros)."""

    def test_charts_renumbered_from_one(self) -> None:
        """Quadros são renumerados a partir de 1."""
        paragraphs = [
            _make_paragraph("Quadro 4 – Comparativo de métodos"),
            _make_paragraph("Quadro 6 – Resumo de variáveis"),
        ]

        mapping = renumber_charts(paragraphs)

        assert mapping == {4: 1, 6: 2}
        assert paragraphs[0].text == "Quadro 1 – Comparativo de métodos"
        assert paragraphs[1].text == "Quadro 2 – Resumo de variáveis"

    def test_no_charts_returns_empty_map(self) -> None:
        """Retorna mapeamento vazio quando não há quadros."""
        paragraphs = [_make_paragraph("Texto sem quadros.")]

        mapping = renumber_charts(paragraphs)

        assert mapping == {}


# ---------------------------------------------------------------------------
# Testes de renumeração de gráficos
# ---------------------------------------------------------------------------


class TestRenumberGraphs:
    """Testes para renumber_graphs."""

    def test_graphs_renumbered_from_one(self) -> None:
        """Gráficos são renumerados a partir de 1."""
        paragraphs = [
            _make_paragraph("Gráfico 2 – Evolução temporal"),
            _make_paragraph("Gráfico 5 – Distribuição"),
        ]

        mapping = renumber_graphs(paragraphs)

        assert mapping == {2: 1, 5: 2}
        assert paragraphs[0].text == "Gráfico 1 – Evolução temporal"
        assert paragraphs[1].text == "Gráfico 2 – Distribuição"


# ---------------------------------------------------------------------------
# Testes de renumeração de equações
# ---------------------------------------------------------------------------


class TestRenumberEquations:
    """Testes para renumber_equations."""

    def test_equations_renumbered_from_one(self) -> None:
        """Equações numeradas são renumeradas a partir de 1."""
        equations = [
            _make_equation("3", paragraph_index=5),
            _make_equation("7", paragraph_index=10),
            _make_equation("12", paragraph_index=15),
        ]

        mapping = renumber_equations(equations)

        assert mapping == {"3": "1", "7": "2", "12": "3"}
        assert equations[0].number == "1"
        assert equations[1].number == "2"
        assert equations[2].number == "3"

    def test_unnumbered_equations_ignored(self) -> None:
        """Equações sem numeração são ignoradas."""
        equations = [
            _make_equation(None, paragraph_index=1),
            _make_equation("5", paragraph_index=3),
            _make_equation(None, paragraph_index=7),
        ]

        mapping = renumber_equations(equations)

        assert mapping == {"5": "1"}
        assert equations[0].number is None
        assert equations[1].number == "1"
        assert equations[2].number is None

    def test_empty_equations_returns_empty_map(self) -> None:
        """Retorna mapeamento vazio para lista vazia."""
        mapping = renumber_equations([])

        assert mapping == {}

    def test_decimal_numbered_equations(self) -> None:
        """Equações com numeração decimal (2.1) são renumeradas."""
        equations = [
            _make_equation("2.1", paragraph_index=1),
            _make_equation("2.2", paragraph_index=5),
        ]

        mapping = renumber_equations(equations)

        assert mapping == {"2.1": "1", "2.2": "2"}
        assert equations[0].number == "1"
        assert equations[1].number == "2"


# ---------------------------------------------------------------------------
# Testes de renumeração de notas de rodapé
# ---------------------------------------------------------------------------


class TestRenumberFootnotes:
    """Testes para renumber_footnotes."""

    def test_footnotes_renumbered_sequentially(self) -> None:
        """Notas de rodapé são renumeradas sequencialmente a partir de 1."""
        footnotes = [
            _make_footnote(5, "Primeira nota"),
            _make_footnote(8, "Segunda nota"),
            _make_footnote(12, "Terceira nota"),
        ]

        mapping = renumber_footnotes(footnotes)

        assert mapping == {5: 1, 8: 2, 12: 3}
        assert footnotes[0].footnote_id == 1
        assert footnotes[1].footnote_id == 2
        assert footnotes[2].footnote_id == 3

    def test_empty_footnotes_returns_empty_map(self) -> None:
        """Retorna mapeamento vazio para lista vazia."""
        mapping = renumber_footnotes([])

        assert mapping == {}

    def test_single_footnote(self) -> None:
        """Nota de rodapé única renumerada para 1."""
        footnotes = [_make_footnote(99, "Nota única")]

        mapping = renumber_footnotes(footnotes)

        assert mapping == {99: 1}
        assert footnotes[0].footnote_id == 1


# ---------------------------------------------------------------------------
# Testes de renomeação de apêndices
# ---------------------------------------------------------------------------


class TestRenameAppendices:
    """Testes para rename_appendices."""

    def test_appendices_renamed_from_A(self) -> None:
        """Apêndices são renomeados a partir de A."""
        sections = [
            _make_section("APÊNDICE C — Questionário aplicado"),
            _make_section("APÊNDICE D — Roteiro de entrevista"),
        ]

        mapping = rename_appendices(sections)

        assert mapping == {"C": "A", "D": "B"}
        assert sections[0].title == "APÊNDICE A — Questionário aplicado"
        assert sections[1].title == "APÊNDICE B — Roteiro de entrevista"

    def test_single_appendix(self) -> None:
        """Apêndice único renomeado para A."""
        sections = [_make_section("APÊNDICE E — Dados complementares")]

        mapping = rename_appendices(sections)

        assert mapping == {"E": "A"}
        assert sections[0].title == "APÊNDICE A — Dados complementares"

    def test_appendices_already_from_A(self) -> None:
        """Apêndices já começando em A permanecem corretos."""
        sections = [
            _make_section("APÊNDICE A — Primeiro"),
            _make_section("APÊNDICE B — Segundo"),
        ]

        mapping = rename_appendices(sections)

        assert mapping == {"A": "A", "B": "B"}
        assert sections[0].title == "APÊNDICE A — Primeiro"
        assert sections[1].title == "APÊNDICE B — Segundo"

    def test_empty_appendices_returns_empty_map(self) -> None:
        """Retorna mapeamento vazio para lista vazia."""
        mapping = rename_appendices([])

        assert mapping == {}

    def test_appendix_without_pattern_gets_prefix(self) -> None:
        """Apêndice sem padrão reconhecido recebe prefixo com letra."""
        sections = [_make_section("Questionário de pesquisa")]

        mapping = rename_appendices(sections)

        assert "A" in mapping
        assert "APÊNDICE A" in sections[0].title


# ---------------------------------------------------------------------------
# Testes de renomeação de anexos
# ---------------------------------------------------------------------------


class TestRenameAnnexes:
    """Testes para rename_annexes."""

    def test_annexes_renamed_from_A(self) -> None:
        """Anexos são renomeados a partir de A."""
        sections = [
            _make_section("ANEXO D — Documento oficial"),
            _make_section("ANEXO F — Parecer jurídico"),
        ]

        mapping = rename_annexes(sections)

        assert mapping == {"D": "A", "F": "B"}
        assert sections[0].title == "ANEXO A — Documento oficial"
        assert sections[1].title == "ANEXO B — Parecer jurídico"

    def test_single_annex(self) -> None:
        """Anexo único renomeado para A."""
        sections = [_make_section("ANEXO C — Licença ambiental")]

        mapping = rename_annexes(sections)

        assert mapping == {"C": "A"}
        assert sections[0].title == "ANEXO A — Licença ambiental"

    def test_empty_annexes_returns_empty_map(self) -> None:
        """Retorna mapeamento vazio para lista vazia."""
        mapping = rename_annexes([])

        assert mapping == {}

    def test_annex_without_pattern_gets_prefix(self) -> None:
        """Anexo sem padrão reconhecido recebe prefixo com letra."""
        sections = [_make_section("Documento complementar")]

        mapping = rename_annexes(sections)

        assert "A" in mapping
        assert "ANEXO A" in sections[0].title


# ---------------------------------------------------------------------------
# Testes da função orquestradora renumber_article_elements
# ---------------------------------------------------------------------------


class TestRenumberArticleElements:
    """Testes para renumber_article_elements (orquestrador)."""

    def test_full_article_renumbering(self) -> None:
        """Renumera todos os elementos de um artigo completo."""
        article = ArticleContent(
            title="Artigo 1",
            sections=[
                _make_section(
                    "Introdução",
                    paragraphs=[
                        _make_paragraph("Conforme a Figura 3 demonstra..."),
                        _make_paragraph("Figura 3 – Modelo proposto"),
                        _make_paragraph("Na Tabela 5, observamos..."),
                        _make_paragraph("Tabela 5 – Resultados financeiros"),
                    ],
                ),
                _make_section(
                    "Resultados",
                    paragraphs=[
                        _make_paragraph("Quadro 2 – Comparativo"),
                        _make_paragraph("Gráfico 4 – Tendência"),
                    ],
                ),
            ],
            equations=[
                _make_equation("3", paragraph_index=0),
                _make_equation("5", paragraph_index=5),
            ],
            footnotes=[
                _make_footnote(7, "Nota 1"),
                _make_footnote(11, "Nota 2"),
            ],
            appendices=[
                _make_section("APÊNDICE C — Questionário"),
            ],
            annexes=[
                _make_section("ANEXO B — Documento"),
            ],
        )

        numbering_map = renumber_article_elements(article)

        # Figuras renumeradas
        assert numbering_map.figures == {3: 1}
        # Tabelas renumeradas
        assert numbering_map.tables == {5: 1}
        # Quadros renumerados
        assert numbering_map.charts == {2: 1}
        # Gráficos renumerados
        assert numbering_map.graphs == {4: 1}
        # Equações renumeradas
        assert numbering_map.equations == {"3": "1", "5": "2"}
        # Notas de rodapé renumeradas
        assert numbering_map.footnotes == {7: 1, 11: 2}
        # Apêndices renomeados
        assert numbering_map.appendices == {"C": "A"}
        # Anexos renomeados
        assert numbering_map.annexes == {"B": "A"}

    def test_empty_article(self) -> None:
        """Artigo vazio produz mapeamento vazio."""
        article = ArticleContent(title="Artigo Vazio")

        numbering_map = renumber_article_elements(article)

        assert numbering_map.figures == {}
        assert numbering_map.tables == {}
        assert numbering_map.charts == {}
        assert numbering_map.graphs == {}
        assert numbering_map.equations == {}
        assert numbering_map.footnotes == {}
        assert numbering_map.appendices == {}
        assert numbering_map.annexes == {}

    def test_two_articles_independent_numbering(self) -> None:
        """Dois artigos têm numeração independente (reinicia em 1)."""
        article1 = ArticleContent(
            title="Artigo 1",
            sections=[
                _make_section(
                    "Seção",
                    paragraphs=[
                        _make_paragraph("Figura 5 – Primeira"),
                        _make_paragraph("Tabela 3 – Dados"),
                    ],
                ),
            ],
            footnotes=[_make_footnote(10)],
        )

        article2 = ArticleContent(
            title="Artigo 2",
            sections=[
                _make_section(
                    "Seção",
                    paragraphs=[
                        _make_paragraph("Figura 8 – Outra"),
                        _make_paragraph("Tabela 12 – Mais dados"),
                    ],
                ),
            ],
            footnotes=[_make_footnote(20)],
        )

        map1 = renumber_article_elements(article1)
        map2 = renumber_article_elements(article2)

        # Ambos reiniciam em 1
        assert map1.figures == {5: 1}
        assert map2.figures == {8: 1}
        assert map1.tables == {3: 1}
        assert map2.tables == {12: 1}
        assert map1.footnotes == {10: 1}
        assert map2.footnotes == {20: 1}

    def test_article_with_subsections(self) -> None:
        """Renumera elementos em subseções aninhadas."""
        subsection = Section(
            title="Subseção",
            level=2,
            paragraphs=[_make_paragraph("Figura 9 – Em subseção")],
            subsections=[],
            start_index=0,
            end_index=1,
        )
        section = Section(
            title="Seção principal",
            level=1,
            paragraphs=[_make_paragraph("Figura 7 – Em seção")],
            subsections=[subsection],
            start_index=0,
            end_index=2,
        )

        article = ArticleContent(title="Artigo", sections=[section])

        numbering_map = renumber_article_elements(article)

        # Deve renumerar figuras de seção e subseção
        assert numbering_map.figures == {7: 1, 9: 2}
