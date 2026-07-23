"""Testes unitários para o módulo element_checker.

Valida a verificação de conformidade de elementos gráficos (tabelas e
ilustrações), incluindo detecção de títulos, fontes e palavras-chave.

Validates: Requirements 14.4, 14.5, 14.6
"""

from __future__ import annotations

import pytest

from integratese.validator.element_checker import (
    ElementChecker,
    ElementInfo,
    detect_element_title,
    detect_source_indication,
)


# ---------------------------------------------------------------------------
# Testes: detect_element_title
# ---------------------------------------------------------------------------


class TestDetectElementTitle:
    """Testes para a função detect_element_title."""

    def test_tabela_with_dash(self):
        """Detecta título de tabela com travessão."""
        result = detect_element_title("Tabela 1 — Dados demográficos")
        assert result == ("Tabela", 1, "Dados demográficos")

    def test_figura_with_dash(self):
        """Detecta título de figura com travessão."""
        result = detect_element_title("Figura 3 — Modelo conceitual")
        assert result == ("Figura", 3, "Modelo conceitual")

    def test_quadro_with_hyphen(self):
        """Detecta título de quadro com hífen simples."""
        result = detect_element_title("Quadro 2 - Resumo dos resultados")
        assert result == ("Quadro", 2, "Resumo dos resultados")

    def test_grafico_with_en_dash(self):
        """Detecta título de gráfico com en-dash."""
        result = detect_element_title("Gráfico 5 – Evolução temporal")
        assert result == ("Gráfico", 5, "Evolução temporal")

    def test_case_insensitive(self):
        """Detecta título independente de maiúsculas/minúsculas."""
        result = detect_element_title("TABELA 1 — Dados")
        assert result is not None
        assert result[0].upper() == "TABELA"
        assert result[1] == 1

    def test_no_match_random_text(self):
        """Texto aleatório não deve ser detectado como título."""
        result = detect_element_title("Este é um parágrafo normal.")
        assert result is None

    def test_no_match_without_number(self):
        """Título sem número não deve ser detectado."""
        result = detect_element_title("Tabela — sem número")
        assert result is None

    def test_no_match_empty_string(self):
        """String vazia não deve ser detectada."""
        result = detect_element_title("")
        assert result is None

    def test_leading_whitespace(self):
        """Texto com espaços à esquerda deve ser detectado."""
        result = detect_element_title("  Tabela 1 — Dados")
        assert result is not None
        assert result == ("Tabela", 1, "Dados")

    def test_multi_digit_number(self):
        """Números com múltiplos dígitos devem funcionar."""
        result = detect_element_title("Figura 12 — Fluxograma completo")
        assert result == ("Figura", 12, "Fluxograma completo")


# ---------------------------------------------------------------------------
# Testes: detect_source_indication
# ---------------------------------------------------------------------------


class TestDetectSourceIndication:
    """Testes para a função detect_source_indication."""

    def test_fonte_with_colon(self):
        """Detecta indicação de fonte padrão."""
        result = detect_source_indication("Fonte: Elaboração própria (2024)")
        assert result == "Elaboração própria (2024)"

    def test_fonte_with_space_before_colon(self):
        """Detecta fonte com espaço antes dos dois pontos."""
        result = detect_source_indication("Fonte : Dados da pesquisa")
        assert result == "Dados da pesquisa"

    def test_case_insensitive(self):
        """Detecta fonte independente de maiúsculas."""
        result = detect_source_indication("FONTE: IBGE (2023)")
        assert result == "IBGE (2023)"

    def test_no_match_random_text(self):
        """Texto normal não deve ser detectado como fonte."""
        result = detect_source_indication("Este parágrafo menciona a fonte.")
        assert result is None

    def test_no_match_empty_string(self):
        """String vazia não deve ser detectada."""
        result = detect_source_indication("")
        assert result is None

    def test_leading_whitespace(self):
        """Espaços à esquerda devem ser ignorados."""
        result = detect_source_indication("   Fonte: Autor (2024)")
        assert result == "Autor (2024)"

    def test_fonte_lowercase(self):
        """Fonte em minúsculas deve ser detectada."""
        result = detect_source_indication("fonte: dados primários")
        assert result == "dados primários"


# ---------------------------------------------------------------------------
# Testes: ElementChecker.check_elements
# ---------------------------------------------------------------------------


class TestCheckElements:
    """Testes para verificação de elementos gráficos com fonte."""

    @pytest.fixture
    def checker(self) -> ElementChecker:
        return ElementChecker()

    def test_element_with_source_no_issues(self, checker: ElementChecker):
        """Elemento com título e fonte não deve gerar issues."""
        paragraphs = [
            "Texto introdutório.",
            "Tabela 1 — Dados demográficos",
            "Conteúdo da tabela...",
            "Fonte: Elaboração própria (2024)",
            "Texto após tabela.",
        ]
        issues = checker.check_elements(paragraphs)
        assert len(issues) == 0

    def test_element_without_source(self, checker: ElementChecker):
        """Elemento sem fonte deve gerar warning."""
        paragraphs = [
            "Texto introdutório.",
            "Figura 1 — Modelo conceitual",
            "Descrição da figura...",
            "Outro parágrafo sem fonte.",
            "Mais texto.",
        ]
        issues = checker.check_elements(paragraphs)
        assert len(issues) == 1
        assert issues[0].severity == "warning"
        assert issues[0].category == "missing_source"
        assert "Figura 1" in issues[0].message

    def test_multiple_elements_some_without_source(self, checker: ElementChecker):
        """Múltiplos elementos, apenas os sem fonte devem gerar issues."""
        paragraphs = [
            "Tabela 1 — Primeira tabela",
            "Dados...",
            "Fonte: IBGE (2023)",
            "Texto...",
            "Figura 1 — Gráfico de resultados",
            "Imagem...",
            "Sem indicação de fonte aqui.",
            "Texto final.",
        ]
        issues = checker.check_elements(paragraphs)
        assert len(issues) == 1
        assert "Figura 1" in issues[0].message

    def test_source_found_within_search_limit(self, checker: ElementChecker):
        """Fonte encontrada dentro do limite de busca (10 parágrafos)."""
        paragraphs = ["Tabela 1 — Dados"]
        # Adicionar 8 parágrafos intermediários
        paragraphs.extend(["texto intermediário"] * 8)
        paragraphs.append("Fonte: Dados da pesquisa")
        paragraphs.append("Mais texto.")

        issues = checker.check_elements(paragraphs)
        assert len(issues) == 0

    def test_source_not_found_beyond_search_limit(self, checker: ElementChecker):
        """Fonte além do limite de busca deve gerar warning."""
        paragraphs = ["Tabela 1 — Dados"]
        # Adicionar 11 parágrafos intermediários (além do limite de 10)
        paragraphs.extend(["texto intermediário"] * 11)
        paragraphs.append("Fonte: Dados da pesquisa")

        issues = checker.check_elements(paragraphs)
        assert len(issues) == 1
        assert "Tabela 1" in issues[0].message

    def test_source_search_stops_at_next_title(self, checker: ElementChecker):
        """Busca por fonte para antes do próximo título de elemento."""
        paragraphs = [
            "Figura 1 — Primeira figura",
            "Conteúdo.",
            "Figura 2 — Segunda figura",
            "Fonte: Dados",  # Esta fonte é para Figura 2, não Figura 1
        ]
        issues = checker.check_elements(paragraphs)
        # Figura 1 não tem fonte (busca para antes da Figura 2)
        assert len(issues) == 1
        assert "Figura 1" in issues[0].message

    def test_article_label_in_location(self, checker: ElementChecker):
        """O rótulo do artigo deve aparecer na localização."""
        paragraphs = [
            "Tabela 1 — Dados",
            "Conteúdo sem fonte.",
        ]
        issues = checker.check_elements(paragraphs, article_label="Artigo 2")
        assert len(issues) == 1
        assert "Artigo 2" in issues[0].location

    def test_no_elements_no_issues(self, checker: ElementChecker):
        """Documento sem elementos gráficos não deve gerar issues."""
        paragraphs = [
            "Parágrafo normal.",
            "Outro parágrafo.",
            "Texto sem elementos gráficos.",
        ]
        issues = checker.check_elements(paragraphs)
        assert len(issues) == 0

    def test_suggestion_present(self, checker: ElementChecker):
        """Issues devem conter sugestão de correção."""
        paragraphs = [
            "Quadro 1 — Comparação",
            "Conteúdo do quadro.",
        ]
        issues = checker.check_elements(paragraphs)
        assert len(issues) == 1
        assert issues[0].suggestion is not None
        assert "Fonte" in issues[0].suggestion


# ---------------------------------------------------------------------------
# Testes: ElementChecker.check_elements_have_titles
# ---------------------------------------------------------------------------


class TestCheckElementsHaveTitles:
    """Testes para verificação de títulos de elementos esperados."""

    @pytest.fixture
    def checker(self) -> ElementChecker:
        return ElementChecker()

    def test_all_elements_have_titles(self, checker: ElementChecker):
        """Todos os elementos esperados com título não gera issues."""
        paragraphs = [
            "Tabela 1 — Primeira tabela",
            "Conteúdo.",
            "Figura 1 — Primeira figura",
            "Conteúdo.",
        ]
        expected = [("Tabela", 1), ("Figura", 1)]
        issues = checker.check_elements_have_titles(paragraphs, expected)
        assert len(issues) == 0

    def test_missing_title(self, checker: ElementChecker):
        """Elemento esperado sem título deve gerar warning."""
        paragraphs = [
            "Tabela 1 — Dados",
            "Conteúdo.",
        ]
        expected = [("Tabela", 1), ("Figura", 1)]
        issues = checker.check_elements_have_titles(paragraphs, expected)
        assert len(issues) == 1
        assert issues[0].category == "missing_title"
        assert "Figura 1" in issues[0].message

    def test_no_expected_elements(self, checker: ElementChecker):
        """Sem elementos esperados não deve gerar issues."""
        paragraphs = ["Texto qualquer."]
        issues = checker.check_elements_have_titles(paragraphs, None)
        assert len(issues) == 0

    def test_empty_expected_list(self, checker: ElementChecker):
        """Lista vazia de elementos esperados não deve gerar issues."""
        paragraphs = ["Texto qualquer."]
        issues = checker.check_elements_have_titles(paragraphs, [])
        assert len(issues) == 0

    def test_article_label_in_location(self, checker: ElementChecker):
        """Rótulo do artigo deve aparecer na localização."""
        paragraphs = ["Texto."]
        expected = [("Tabela", 1)]
        issues = checker.check_elements_have_titles(
            paragraphs, expected, article_label="Artigo 1"
        )
        assert len(issues) == 1
        assert "Artigo 1" in issues[0].location

    def test_suggestion_has_format_example(self, checker: ElementChecker):
        """Sugestão deve incluir exemplo de formato esperado."""
        paragraphs = ["Texto."]
        expected = [("Quadro", 3)]
        issues = checker.check_elements_have_titles(paragraphs, expected)
        assert len(issues) == 1
        assert "Quadro 3" in issues[0].suggestion


# ---------------------------------------------------------------------------
# Testes: ElementChecker.check_keywords_after_resumo
# ---------------------------------------------------------------------------


class TestCheckKeywordsAfterResumo:
    """Testes para verificação de palavras-chave após resumo."""

    @pytest.fixture
    def checker(self) -> ElementChecker:
        return ElementChecker()

    def test_keywords_present(self, checker: ElementChecker):
        """Palavras-chave presentes após resumo não gera issues."""
        paragraphs = [
            "RESUMO",
            "Texto do resumo com conteúdo acadêmico relevante.",
            "Palavras-chave: governança; desempenho; Brasil",
        ]
        issues = checker.check_keywords_after_resumo(paragraphs)
        assert len(issues) == 0

    def test_keywords_missing(self, checker: ElementChecker):
        """Palavras-chave ausentes deve gerar warning."""
        paragraphs = [
            "RESUMO",
            "Texto do resumo.",
            "Outro parágrafo sem palavras-chave.",
            "INTRODUÇÃO",
        ]
        issues = checker.check_keywords_after_resumo(paragraphs)
        assert len(issues) == 1
        assert issues[0].category == "missing_keywords"
        assert issues[0].severity == "warning"

    def test_keywords_english_format(self, checker: ElementChecker):
        """Keywords em inglês também devem ser aceitas."""
        paragraphs = [
            "ABSTRACT",
            "This is the abstract text.",
            "Keywords: governance; performance; Brazil",
        ]
        issues = checker.check_keywords_after_resumo(paragraphs)
        assert len(issues) == 0

    def test_no_resumo_section(self, checker: ElementChecker):
        """Sem seção de resumo não deve gerar issues."""
        paragraphs = [
            "INTRODUÇÃO",
            "Texto da introdução.",
            "Desenvolvimento do tema.",
        ]
        issues = checker.check_keywords_after_resumo(paragraphs)
        assert len(issues) == 0

    def test_keywords_with_space_variant(self, checker: ElementChecker):
        """Palavras chave com espaço (sem hífen) deve funcionar."""
        paragraphs = [
            "RESUMO",
            "Texto do resumo.",
            "Palavras chave: termo1; termo2",
        ]
        issues = checker.check_keywords_after_resumo(paragraphs)
        assert len(issues) == 0

    def test_article_label_in_location(self, checker: ElementChecker):
        """Rótulo do artigo deve aparecer na localização."""
        paragraphs = [
            "RESUMO",
            "Texto sem palavras-chave.",
        ]
        issues = checker.check_keywords_after_resumo(
            paragraphs, article_label="Artigo 1"
        )
        assert len(issues) == 1
        assert "Artigo 1" in issues[0].location

    def test_suggestion_present(self, checker: ElementChecker):
        """Issue deve conter sugestão de correção."""
        paragraphs = [
            "RESUMO",
            "Texto do resumo sem keywords.",
        ]
        issues = checker.check_keywords_after_resumo(paragraphs)
        assert len(issues) == 1
        assert issues[0].suggestion is not None
        assert "Palavras-chave" in issues[0].suggestion

    def test_keywords_far_from_resumo(self, checker: ElementChecker):
        """Palavras-chave encontradas dentro do limite de busca."""
        paragraphs = ["RESUMO"]
        # Simular um resumo longo
        paragraphs.extend(["texto do resumo"] * 15)
        paragraphs.append("Palavras-chave: termo1; termo2")

        issues = checker.check_keywords_after_resumo(paragraphs)
        assert len(issues) == 0

    def test_keywords_beyond_search_limit(self, checker: ElementChecker):
        """Palavras-chave além do limite (20 parágrafos) gera warning."""
        paragraphs = ["RESUMO"]
        # Adicionar mais de 20 parágrafos
        paragraphs.extend(["texto do resumo"] * 21)
        paragraphs.append("Palavras-chave: termo1; termo2")

        issues = checker.check_keywords_after_resumo(paragraphs)
        assert len(issues) == 1


# ---------------------------------------------------------------------------
# Testes: ElementInfo dataclass
# ---------------------------------------------------------------------------


class TestElementInfo:
    """Testes para a dataclass ElementInfo."""

    def test_basic_creation(self):
        """Criação básica de ElementInfo."""
        info = ElementInfo(
            element_type="Tabela",
            number=1,
            has_title=True,
            has_source=True,
            location="Artigo 1, Tabela 1",
        )
        assert info.element_type == "Tabela"
        assert info.number == 1
        assert info.has_title is True
        assert info.has_source is True
        assert info.location == "Artigo 1, Tabela 1"

    def test_default_location_none(self):
        """Location deve ser None por padrão."""
        info = ElementInfo(
            element_type="Figura",
            number=2,
            has_title=True,
            has_source=False,
        )
        assert info.location is None
