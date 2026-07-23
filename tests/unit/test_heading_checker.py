"""Testes unitários para o módulo heading_checker.

Valida a verificação de capitalização e negrito de headings
conforme requisitos 37.1, 37.2, 37.3, 37.4.
"""

from __future__ import annotations

import pytest

from integratese.models.document import Heading, Paragraph, Run, ParagraphProperties
from integratese.validator.heading_checker import (
    HeadingChecker,
    _is_all_uppercase,
    _is_sentence_case,
    _is_bold,
    _is_not_bold,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_paragraph(
    text: str, bold: bool = False, paragraph_index: int = 0
) -> Paragraph:
    """Cria um Paragraph com um único Run para testes."""
    run = Run(
        text=text,
        bold=bold,
        italic=False,
        font_name="Arial",
        font_size=12.0,
        xml_element=None,
    )
    props = ParagraphProperties(
        alignment="left",
        spacing_before=24.0,
        spacing_after=24.0,
        line_spacing=1.0,
    )
    return Paragraph(
        text=text,
        style_name="Heading 1",
        runs=[run],
        xml_element=None,
        properties=props,
    )


def _make_heading(text: str, level: int, paragraph_index: int = 0) -> Heading:
    """Cria um Heading para testes."""
    return Heading(
        text=text,
        level=level,
        paragraph_index=paragraph_index,
        style_name=f"Heading {level}",
    )


# ---------------------------------------------------------------------------
# Testes: _is_all_uppercase
# ---------------------------------------------------------------------------


class TestIsAllUppercase:
    """Testes para a função _is_all_uppercase."""

    def test_all_uppercase(self):
        """Texto todo em maiúsculas deve retornar True."""
        assert _is_all_uppercase("INTRODUÇÃO GERAL") is True

    def test_mixed_case(self):
        """Texto com maiúsculas e minúsculas deve retornar False."""
        assert _is_all_uppercase("Introdução Geral") is False

    def test_all_lowercase(self):
        """Texto todo em minúsculas deve retornar False."""
        assert _is_all_uppercase("introdução geral") is False

    def test_with_numbers_and_punctuation(self):
        """Texto com números e pontuação (sem letras minúsculas) deve retornar True."""
        assert _is_all_uppercase("ARTIGO 1 — TÍTULO") is True

    def test_empty_string(self):
        """String vazia deve retornar True (sem caracteres para violar)."""
        assert _is_all_uppercase("") is True

    def test_only_numbers(self):
        """Texto com apenas números deve retornar True."""
        assert _is_all_uppercase("123 456") is True

    def test_single_lowercase_letter(self):
        """Uma única letra minúscula misturada deve retornar False."""
        assert _is_all_uppercase("INTRODUÇÃo") is False

    def test_accented_uppercase(self):
        """Letras acentuadas em maiúsculas devem retornar True."""
        assert _is_all_uppercase("AÇÃO MÉTODO ÁREA") is True


# ---------------------------------------------------------------------------
# Testes: _is_sentence_case
# ---------------------------------------------------------------------------


class TestIsSentenceCase:
    """Testes para a função _is_sentence_case."""

    def test_valid_sentence_case(self):
        """Texto com inicial maiúscula e demais minúsculas deve retornar True."""
        assert _is_sentence_case("Análise de dados quantitativos") is True

    def test_all_uppercase(self):
        """Texto todo em maiúsculas deve retornar False."""
        assert _is_sentence_case("ANÁLISE DE DADOS") is False

    def test_first_letter_lowercase(self):
        """Texto com primeira letra minúscula deve retornar False."""
        assert _is_sentence_case("análise de dados") is False

    def test_uppercase_in_middle(self):
        """Texto com maiúscula no meio deve retornar False."""
        assert _is_sentence_case("Análise De Dados") is False

    def test_empty_string(self):
        """String vazia deve retornar True."""
        assert _is_sentence_case("") is True

    def test_single_uppercase_letter(self):
        """Uma única letra maiúscula deve retornar True."""
        assert _is_sentence_case("A") is True

    def test_single_lowercase_letter(self):
        """Uma única letra minúscula deve retornar False."""
        assert _is_sentence_case("a") is False

    def test_numbers_ignored(self):
        """Números não devem afetar a verificação."""
        assert _is_sentence_case("Artigo 1 com 3 seções") is True

    def test_only_non_alpha(self):
        """Texto sem letras deve retornar True."""
        assert _is_sentence_case("123 — 456") is True


# ---------------------------------------------------------------------------
# Testes: _is_bold / _is_not_bold
# ---------------------------------------------------------------------------


class TestBoldChecks:
    """Testes para as funções _is_bold e _is_not_bold."""

    def test_is_bold_all_bold_runs(self):
        """Todos os runs em negrito deve retornar True."""
        para = _make_paragraph("TÍTULO", bold=True)
        assert _is_bold(para) is True

    def test_is_bold_no_bold_runs(self):
        """Nenhum run em negrito deve retornar False."""
        para = _make_paragraph("TÍTULO", bold=False)
        assert _is_bold(para) is False

    def test_is_bold_mixed_runs(self):
        """Runs mistos (alguns bold, outros não) deve retornar False."""
        run1 = Run(text="INTRO", bold=True, italic=False, font_name="Arial", font_size=12.0, xml_element=None)
        run2 = Run(text="DUÇÃO", bold=False, italic=False, font_name="Arial", font_size=12.0, xml_element=None)
        props = ParagraphProperties(alignment="left", spacing_before=24.0, spacing_after=24.0, line_spacing=1.0)
        para = Paragraph(text="INTRODUÇÃO", style_name="Heading 1", runs=[run1, run2], xml_element=None, properties=props)
        assert _is_bold(para) is False

    def test_is_bold_empty_runs(self):
        """Parágrafo sem runs deve retornar False."""
        props = ParagraphProperties(alignment="left", spacing_before=24.0, spacing_after=24.0, line_spacing=1.0)
        para = Paragraph(text="", style_name="Heading 1", runs=[], xml_element=None, properties=props)
        assert _is_bold(para) is False

    def test_is_not_bold_all_not_bold(self):
        """Nenhum run em negrito deve retornar True para _is_not_bold."""
        para = _make_paragraph("TÍTULO", bold=False)
        assert _is_not_bold(para) is True

    def test_is_not_bold_has_bold(self):
        """Algum run em negrito deve retornar False para _is_not_bold."""
        para = _make_paragraph("TÍTULO", bold=True)
        assert _is_not_bold(para) is False

    def test_is_not_bold_empty_runs(self):
        """Parágrafo sem runs deve retornar True para _is_not_bold."""
        props = ParagraphProperties(alignment="left", spacing_before=24.0, spacing_after=24.0, line_spacing=1.0)
        para = Paragraph(text="", style_name="Heading 1", runs=[], xml_element=None, properties=props)
        assert _is_not_bold(para) is True


# ---------------------------------------------------------------------------
# Testes: HeadingChecker — Capitalização
# ---------------------------------------------------------------------------


class TestHeadingCheckerCapitalization:
    """Testes de capitalização de headings por nível."""

    @pytest.fixture
    def checker(self) -> HeadingChecker:
        return HeadingChecker()

    def test_level1_uppercase_no_issue(self, checker: HeadingChecker):
        """Nível 1 em maiúsculas não deve gerar issues."""
        heading = _make_heading("INTRODUÇÃO GERAL", level=1, paragraph_index=0)
        para = _make_paragraph("INTRODUÇÃO GERAL", bold=True)
        issues = checker.check([heading], [para])
        cap_issues = [i for i in issues if i.category == "heading_case"]
        assert len(cap_issues) == 0

    def test_level1_not_uppercase_generates_issue(self, checker: HeadingChecker):
        """Nível 1 não em maiúsculas deve gerar issue."""
        heading = _make_heading("Introdução Geral", level=1, paragraph_index=0)
        para = _make_paragraph("Introdução Geral", bold=True)
        issues = checker.check([heading], [para])
        cap_issues = [i for i in issues if i.category == "heading_case"]
        assert len(cap_issues) == 1
        assert cap_issues[0].severity == "warning"
        assert "Seção Primária" in cap_issues[0].message

    def test_level2_uppercase_no_issue(self, checker: HeadingChecker):
        """Nível 2 em maiúsculas não deve gerar issues."""
        heading = _make_heading("REFERENCIAL TEÓRICO", level=2, paragraph_index=0)
        para = _make_paragraph("REFERENCIAL TEÓRICO", bold=False)
        issues = checker.check([heading], [para])
        cap_issues = [i for i in issues if i.category == "heading_case"]
        assert len(cap_issues) == 0

    def test_level2_not_uppercase_generates_issue(self, checker: HeadingChecker):
        """Nível 2 não em maiúsculas deve gerar issue."""
        heading = _make_heading("Referencial Teórico", level=2, paragraph_index=0)
        para = _make_paragraph("Referencial Teórico", bold=False)
        issues = checker.check([heading], [para])
        cap_issues = [i for i in issues if i.category == "heading_case"]
        assert len(cap_issues) == 1
        assert "Seção Secundária" in cap_issues[0].message

    def test_level3_sentence_case_no_issue(self, checker: HeadingChecker):
        """Nível 3 em sentence case não deve gerar issues."""
        heading = _make_heading("Análise de dados", level=3, paragraph_index=0)
        para = _make_paragraph("Análise de dados", bold=True)
        issues = checker.check([heading], [para])
        cap_issues = [i for i in issues if i.category == "heading_case"]
        assert len(cap_issues) == 0

    def test_level3_not_sentence_case_generates_issue(self, checker: HeadingChecker):
        """Nível 3 não em sentence case deve gerar issue."""
        heading = _make_heading("ANÁLISE DE DADOS", level=3, paragraph_index=0)
        para = _make_paragraph("ANÁLISE DE DADOS", bold=True)
        issues = checker.check([heading], [para])
        cap_issues = [i for i in issues if i.category == "heading_case"]
        assert len(cap_issues) == 1
        assert "Seção Terciária" in cap_issues[0].message

    def test_level4_sentence_case_no_issue(self, checker: HeadingChecker):
        """Nível 4 em sentence case não deve gerar issues."""
        heading = _make_heading("Variáveis dependentes", level=4, paragraph_index=0)
        para = _make_paragraph("Variáveis dependentes", bold=False)
        issues = checker.check([heading], [para])
        cap_issues = [i for i in issues if i.category == "heading_case"]
        assert len(cap_issues) == 0

    def test_level4_not_sentence_case_generates_issue(self, checker: HeadingChecker):
        """Nível 4 não em sentence case deve gerar issue."""
        heading = _make_heading("Variáveis Dependentes", level=4, paragraph_index=0)
        para = _make_paragraph("Variáveis Dependentes", bold=False)
        issues = checker.check([heading], [para])
        cap_issues = [i for i in issues if i.category == "heading_case"]
        assert len(cap_issues) == 1
        assert "Seção Quaternária" in cap_issues[0].message


# ---------------------------------------------------------------------------
# Testes: HeadingChecker — Negrito
# ---------------------------------------------------------------------------


class TestHeadingCheckerBold:
    """Testes de formatação em negrito de headings por nível."""

    @pytest.fixture
    def checker(self) -> HeadingChecker:
        return HeadingChecker()

    def test_level1_bold_no_issue(self, checker: HeadingChecker):
        """Nível 1 em negrito não deve gerar issues."""
        heading = _make_heading("INTRODUÇÃO", level=1, paragraph_index=0)
        para = _make_paragraph("INTRODUÇÃO", bold=True)
        issues = checker.check([heading], [para])
        bold_issues = [i for i in issues if i.category == "heading_bold"]
        assert len(bold_issues) == 0

    def test_level1_not_bold_generates_issue(self, checker: HeadingChecker):
        """Nível 1 sem negrito deve gerar issue."""
        heading = _make_heading("INTRODUÇÃO", level=1, paragraph_index=0)
        para = _make_paragraph("INTRODUÇÃO", bold=False)
        issues = checker.check([heading], [para])
        bold_issues = [i for i in issues if i.category == "heading_bold"]
        assert len(bold_issues) == 1
        assert "negrito" in bold_issues[0].message
        assert "Seção Primária" in bold_issues[0].message

    def test_level2_not_bold_no_issue(self, checker: HeadingChecker):
        """Nível 2 sem negrito não deve gerar issues."""
        heading = _make_heading("MÉTODO", level=2, paragraph_index=0)
        para = _make_paragraph("MÉTODO", bold=False)
        issues = checker.check([heading], [para])
        bold_issues = [i for i in issues if i.category == "heading_bold"]
        assert len(bold_issues) == 0

    def test_level2_bold_generates_issue(self, checker: HeadingChecker):
        """Nível 2 em negrito deve gerar issue."""
        heading = _make_heading("MÉTODO", level=2, paragraph_index=0)
        para = _make_paragraph("MÉTODO", bold=True)
        issues = checker.check([heading], [para])
        bold_issues = [i for i in issues if i.category == "heading_bold"]
        assert len(bold_issues) == 1
        assert "não deveria estar em negrito" in bold_issues[0].message

    def test_level3_bold_no_issue(self, checker: HeadingChecker):
        """Nível 3 em negrito não deve gerar issues."""
        heading = _make_heading("Coleta de dados", level=3, paragraph_index=0)
        para = _make_paragraph("Coleta de dados", bold=True)
        issues = checker.check([heading], [para])
        bold_issues = [i for i in issues if i.category == "heading_bold"]
        assert len(bold_issues) == 0

    def test_level3_not_bold_generates_issue(self, checker: HeadingChecker):
        """Nível 3 sem negrito deve gerar issue."""
        heading = _make_heading("Coleta de dados", level=3, paragraph_index=0)
        para = _make_paragraph("Coleta de dados", bold=False)
        issues = checker.check([heading], [para])
        bold_issues = [i for i in issues if i.category == "heading_bold"]
        assert len(bold_issues) == 1
        assert "deveria estar em negrito" in bold_issues[0].message

    def test_level4_not_bold_no_issue(self, checker: HeadingChecker):
        """Nível 4 sem negrito não deve gerar issues."""
        heading = _make_heading("Variáveis dependentes", level=4, paragraph_index=0)
        para = _make_paragraph("Variáveis dependentes", bold=False)
        issues = checker.check([heading], [para])
        bold_issues = [i for i in issues if i.category == "heading_bold"]
        assert len(bold_issues) == 0

    def test_level4_bold_generates_issue(self, checker: HeadingChecker):
        """Nível 4 em negrito deve gerar issue."""
        heading = _make_heading("Variáveis dependentes", level=4, paragraph_index=0)
        para = _make_paragraph("Variáveis dependentes", bold=True)
        issues = checker.check([heading], [para])
        bold_issues = [i for i in issues if i.category == "heading_bold"]
        assert len(bold_issues) == 1
        assert "não deveria estar em negrito" in bold_issues[0].message


# ---------------------------------------------------------------------------
# Testes: HeadingChecker — Cenários combinados
# ---------------------------------------------------------------------------


class TestHeadingCheckerCombined:
    """Testes de cenários combinados (múltiplos headings)."""

    @pytest.fixture
    def checker(self) -> HeadingChecker:
        return HeadingChecker()

    def test_multiple_headings_all_correct(self, checker: HeadingChecker):
        """Múltiplos headings todos corretos não devem gerar issues."""
        headings = [
            _make_heading("INTRODUÇÃO", level=1, paragraph_index=0),
            _make_heading("REFERENCIAL TEÓRICO", level=2, paragraph_index=1),
            _make_heading("Análise de dados", level=3, paragraph_index=2),
            _make_heading("Variáveis dependentes", level=4, paragraph_index=3),
        ]
        paragraphs = [
            _make_paragraph("INTRODUÇÃO", bold=True),
            _make_paragraph("REFERENCIAL TEÓRICO", bold=False),
            _make_paragraph("Análise de dados", bold=True),
            _make_paragraph("Variáveis dependentes", bold=False),
        ]
        issues = checker.check(headings, paragraphs)
        assert len(issues) == 0

    def test_multiple_headings_mixed_issues(self, checker: HeadingChecker):
        """Headings com problemas variados devem gerar issues correspondentes."""
        headings = [
            _make_heading("Introdução", level=1, paragraph_index=0),  # não uppercase
            _make_heading("MÉTODO", level=2, paragraph_index=1),  # ok capitalização
        ]
        paragraphs = [
            _make_paragraph("Introdução", bold=False),  # não bold (nível 1 precisa)
            _make_paragraph("MÉTODO", bold=True),  # bold (nível 2 não deve)
        ]
        issues = checker.check(headings, paragraphs)
        # Nível 1: capitalização + bold = 2 issues
        # Nível 2: bold = 1 issue
        assert len(issues) == 3

    def test_heading_with_invalid_paragraph_index(self, checker: HeadingChecker):
        """Heading com paragraph_index inválido não deve causar erro."""
        heading = _make_heading("TESTE", level=1, paragraph_index=99)
        paragraphs = [_make_paragraph("TESTE", bold=True)]
        # Não deve levantar exceção
        issues = checker.check([heading], paragraphs)
        # Verifica capitalização mas não bold (parágrafo não encontrado)
        cap_issues = [i for i in issues if i.category == "heading_case"]
        bold_issues = [i for i in issues if i.category == "heading_bold"]
        assert len(cap_issues) == 0  # TESTE está em maiúsculas
        assert len(bold_issues) == 0  # sem parágrafo para verificar

    def test_empty_heading_text_no_issue(self, checker: HeadingChecker):
        """Heading com texto vazio não deve gerar issues."""
        heading = _make_heading("", level=1, paragraph_index=0)
        para = _make_paragraph("", bold=True)
        issues = checker.check([heading], [para])
        assert len(issues) == 0

    def test_issue_location_has_paragraph_index(self, checker: HeadingChecker):
        """Issues devem indicar o índice do parágrafo na localização."""
        heading = _make_heading("introdução", level=1, paragraph_index=5)
        para = _make_paragraph("introdução", bold=True)
        paragraphs = [_make_paragraph("x", bold=False)] * 5 + [para]
        issues = checker.check([heading], paragraphs)
        assert any("Parágrafo 5" in i.location for i in issues if i.location)
