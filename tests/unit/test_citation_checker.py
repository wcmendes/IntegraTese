"""Testes unitários para o verificador de consistência citação-referência.

Valida extração de citações autor-data do texto, extração de entradas da
lista de referências, verificação de consistência (citações órfãs e
referências não utilizadas), e geração de ValidationIssues.

Requisitos: 33.1, 33.2, 33.3, 33.4
"""

from __future__ import annotations

import pytest

from integratese.references.citation_checker import (
    CitationArticleResult,
    CitationChecker,
    CitationCheckResult,
    CitationEntry,
    ReferenceEntry,
    check_citation_reference_consistency,
    extract_citations_from_text,
    extract_references_from_list,
    generate_validation_issues,
    normalize_surname,
)


# ---------------------------------------------------------------------------
# Testes: normalize_surname
# ---------------------------------------------------------------------------


class TestNormalizeSurname:
    """Testes para normalização de sobrenomes."""

    def test_lowercase(self):
        assert normalize_surname("Silva") == "silva"

    def test_strip_whitespace(self):
        assert normalize_surname("  Santos  ") == "santos"

    def test_accented_chars(self):
        assert normalize_surname("López") == "lópez"

    def test_hyphenated(self):
        assert normalize_surname("Oliveira-Costa") == "oliveira-costa"


# ---------------------------------------------------------------------------
# Testes: extract_citations_from_text
# ---------------------------------------------------------------------------


class TestExtractCitationsFromText:
    """Testes para extração de citações autor-data do texto."""

    def test_parenthetical_simple(self):
        """Deve extrair citação parentética simples (Silva, 2020)."""
        paragraphs = ["Conforme pesquisa anterior (Silva, 2020)."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "Silva"
        assert citations[0].year == "2020"
        assert citations[0].is_et_al is False

    def test_parenthetical_with_et_al(self):
        """Deve extrair citação com et al. (Silva et al., 2020)."""
        paragraphs = ["Os resultados (Silva et al., 2020) confirmam."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "Silva"
        assert citations[0].year == "2020"
        assert citations[0].is_et_al is True

    def test_parenthetical_two_authors(self):
        """Deve extrair citação com dois autores (Silva & Santos, 2020)."""
        paragraphs = ["Dados indicam (Silva & Santos, 2020)."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "Silva"
        assert citations[0].year == "2020"

    def test_parenthetical_with_page(self):
        """Deve extrair citação com página (Silva, 2020, p. 45)."""
        paragraphs = ["O autor afirma (Silva, 2020, p. 45) que..."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "Silva"
        assert citations[0].year == "2020"

    def test_parenthetical_with_disambiguation_suffix(self):
        """Deve extrair citação com sufixo de desambiguação (Silva, 2020a)."""
        paragraphs = ["Primeiro estudo (Silva, 2020a) e segundo (Silva, 2020b)."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 2
        assert citations[0].year == "2020a"
        assert citations[1].year == "2020b"

    def test_narrative_citation(self):
        """Deve extrair citação narrativa: Silva (2020)."""
        paragraphs = ["Silva (2020) demonstrou que o efeito é significativo."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "Silva"
        assert citations[0].year == "2020"

    def test_narrative_et_al(self):
        """Deve extrair citação narrativa com et al.: Silva et al. (2020)."""
        paragraphs = ["Silva et al. (2020) observaram resultados."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "Silva"
        assert citations[0].is_et_al is True

    def test_narrative_two_authors(self):
        """Deve extrair citação narrativa com dois autores: Silva e Santos (2020)."""
        paragraphs = ["Silva e Santos (2020) encontraram evidências."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "Silva"
        assert citations[0].year == "2020"

    def test_multiple_citations_same_parentheses(self):
        """Deve extrair múltiplas citações num mesmo parênteses (Silva, 2020; Santos, 2019)."""
        paragraphs = ["Estudos anteriores (Silva, 2020; Santos, 2019) sugerem."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 2
        authors = {c.author_key for c in citations}
        assert "Silva" in authors
        assert "Santos" in authors

    def test_multiple_paragraphs(self):
        """Deve extrair citações de múltiplos parágrafos."""
        paragraphs = [
            "Primeiro parágrafo (Silva, 2020).",
            "Segundo parágrafo (Santos, 2019).",
        ]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 2
        assert citations[0].paragraph_index == 0
        assert citations[1].paragraph_index == 1

    def test_start_index_offset(self):
        """Deve aplicar start_index ao índice do parágrafo."""
        paragraphs = ["Texto (Silva, 2020)."]
        citations = extract_citations_from_text(paragraphs, start_index=10)

        assert citations[0].paragraph_index == 10

    def test_empty_paragraphs(self):
        """Deve retornar lista vazia para parágrafos vazios."""
        citations = extract_citations_from_text(["", "", ""])
        assert citations == []

    def test_no_citations(self):
        """Deve retornar lista vazia quando não há citações."""
        paragraphs = ["Texto normal sem nenhuma citação acadêmica."]
        citations = extract_citations_from_text(paragraphs)
        assert citations == []

    def test_deduplication_same_paragraph(self):
        """Deve deduplicar mesma citação no mesmo parágrafo."""
        paragraphs = ["(Silva, 2020) confirma (Silva, 2020)."]
        citations = extract_citations_from_text(paragraphs)

        # Same author+year in same paragraph should be deduplicated
        silva_citations = [c for c in citations if c.author_key == "Silva" and c.year == "2020"]
        assert len(silva_citations) == 1

    def test_accented_author_name(self):
        """Deve extrair autores com nomes acentuados."""
        paragraphs = ["Conforme (López, 2021) mostrou."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "López"


# ---------------------------------------------------------------------------
# Testes: extract_references_from_list
# ---------------------------------------------------------------------------


class TestExtractReferencesFromList:
    """Testes para extração de entradas da lista de referências."""

    def test_simple_apa_reference(self):
        """Deve extrair autor e ano de referência APA simples."""
        refs = ["Silva, A. B. (2020). Título do artigo. Revista, 10(2), 1-15."]
        references = extract_references_from_list(refs)

        assert len(references) == 1
        assert references[0].author_key == "Silva"
        assert references[0].year == "2020"

    def test_multiple_author_reference(self):
        """Deve extrair primeiro autor de referência com múltiplos autores."""
        refs = ["Silva, A. B., & Santos, C. D. (2019). Título. Editora."]
        references = extract_references_from_list(refs)

        assert len(references) == 1
        assert references[0].author_key == "Silva"
        assert references[0].year == "2019"

    def test_year_with_suffix(self):
        """Deve extrair ano com sufixo de desambiguação."""
        refs = ["Silva, A. B. (2020a). Primeiro estudo. Revista, 5, 1-10."]
        references = extract_references_from_list(refs)

        assert len(references) == 1
        assert references[0].year == "2020a"

    def test_multiple_references(self):
        """Deve extrair múltiplas referências."""
        refs = [
            "Lima, R. (2018). Artigo A. Revista X, 1(1), 5-10.",
            "Santos, M. P. (2021). Artigo B. Editora Y.",
            "Silva, A. B. (2020). Artigo C. Revista Z, 3(2), 20-30.",
        ]
        references = extract_references_from_list(refs)

        assert len(references) == 3
        authors = [r.author_key for r in references]
        assert "Lima" in authors
        assert "Santos" in authors
        assert "Silva" in authors

    def test_empty_lines_skipped(self):
        """Deve ignorar linhas vazias."""
        refs = [
            "Silva, A. B. (2020). Artigo. Revista, 1, 1-5.",
            "",
            "   ",
            "Santos, C. (2019). Outro. Editora.",
        ]
        references = extract_references_from_list(refs)
        assert len(references) == 2

    def test_start_index_offset(self):
        """Deve aplicar start_index ao índice do parágrafo."""
        refs = ["Silva, A. B. (2020). Título. Revista, 1, 1-5."]
        references = extract_references_from_list(refs, start_index=50)

        assert references[0].paragraph_index == 50

    def test_unrecognizable_reference_skipped(self):
        """Deve ignorar referências que não seguem o padrão APA."""
        refs = [
            "Este texto não é uma referência válida.",
            "Silva, A. B. (2020). Título. Revista, 1, 1-5.",
        ]
        references = extract_references_from_list(refs)

        # Only the valid APA reference is extracted
        assert len(references) == 1
        assert references[0].author_key == "Silva"

    def test_accented_author_in_reference(self):
        """Deve extrair autores com acentos na lista de referências."""
        refs = ["López, J. M. (2021). Estudio de caso. Editorial ABC."]
        references = extract_references_from_list(refs)

        assert len(references) == 1
        assert references[0].author_key == "López"


# ---------------------------------------------------------------------------
# Testes: check_citation_reference_consistency
# ---------------------------------------------------------------------------


class TestCheckCitationReferenceConsistency:
    """Testes para verificação de consistência citação-referência."""

    def test_all_matched(self):
        """Citações e referências que correspondem totalmente."""
        citations = [
            CitationEntry("Silva", "2020", "(Silva, 2020)", 0),
            CitationEntry("Santos", "2019", "(Santos, 2019)", 1),
        ]
        references = [
            ReferenceEntry("Silva", "2020", "Silva, A. (2020). Título.", 100),
            ReferenceEntry("Santos", "2019", "Santos, B. (2019). Título.", 101),
        ]

        result = check_citation_reference_consistency(citations, references)

        assert result.orphan_citations == []
        assert result.unused_references == []
        assert result.matched_count == 2
        assert result.total_citations == 2
        assert result.total_references == 2

    def test_orphan_citation_detected(self):
        """Deve detectar citação sem referência correspondente."""
        citations = [
            CitationEntry("Silva", "2020", "(Silva, 2020)", 0),
            CitationEntry("Lima", "2018", "(Lima, 2018)", 1),
        ]
        references = [
            ReferenceEntry("Silva", "2020", "Silva, A. (2020). Título.", 100),
        ]

        result = check_citation_reference_consistency(citations, references)

        assert len(result.orphan_citations) == 1
        assert result.orphan_citations[0].author_key == "Lima"
        assert result.orphan_citations[0].year == "2018"
        assert result.matched_count == 1

    def test_unused_reference_detected(self):
        """Deve detectar referência não citada no texto."""
        citations = [
            CitationEntry("Silva", "2020", "(Silva, 2020)", 0),
        ]
        references = [
            ReferenceEntry("Silva", "2020", "Silva, A. (2020). Título.", 100),
            ReferenceEntry("Santos", "2019", "Santos, B. (2019). Título.", 101),
        ]

        result = check_citation_reference_consistency(citations, references)

        assert len(result.unused_references) == 1
        assert result.unused_references[0].author_key == "Santos"
        assert result.unused_references[0].year == "2019"

    def test_case_insensitive_matching(self):
        """Deve corresponder sobrenomes independente de maiúsculas/minúsculas."""
        citations = [
            CitationEntry("silva", "2020", "(Silva, 2020)", 0),
        ]
        references = [
            ReferenceEntry("Silva", "2020", "Silva, A. (2020). Título.", 100),
        ]

        result = check_citation_reference_consistency(citations, references)

        assert result.orphan_citations == []
        assert result.unused_references == []
        assert result.matched_count == 1

    def test_year_suffix_matching(self):
        """Deve corresponder citação com sufixo (2020a) à referência com sufixo."""
        citations = [
            CitationEntry("Silva", "2020a", "(Silva, 2020a)", 0),
        ]
        references = [
            ReferenceEntry("Silva", "2020a", "Silva, A. (2020a). Título.", 100),
        ]

        result = check_citation_reference_consistency(citations, references)

        assert result.orphan_citations == []
        assert result.matched_count == 1

    def test_year_suffix_fallback_to_base_year(self):
        """Deve tentar match sem sufixo quando exato falha (2020a -> 2020)."""
        citations = [
            CitationEntry("Silva", "2020a", "(Silva, 2020a)", 0),
        ]
        references = [
            ReferenceEntry("Silva", "2020", "Silva, A. (2020). Título.", 100),
        ]

        result = check_citation_reference_consistency(citations, references)

        assert result.orphan_citations == []
        assert result.matched_count == 1

    def test_empty_citations_list(self):
        """Deve lidar com lista de citações vazia."""
        citations: list[CitationEntry] = []
        references = [
            ReferenceEntry("Silva", "2020", "Silva, A. (2020). Título.", 100),
        ]

        result = check_citation_reference_consistency(citations, references)

        assert result.total_citations == 0
        assert result.matched_count == 0
        assert len(result.unused_references) == 1

    def test_empty_references_list(self):
        """Deve lidar com lista de referências vazia."""
        citations = [
            CitationEntry("Silva", "2020", "(Silva, 2020)", 0),
        ]
        references: list[ReferenceEntry] = []

        result = check_citation_reference_consistency(citations, references)

        assert result.total_references == 0
        assert result.matched_count == 0
        assert len(result.orphan_citations) == 1

    def test_both_empty(self):
        """Deve lidar com ambas as listas vazias."""
        result = check_citation_reference_consistency([], [])

        assert result.total_citations == 0
        assert result.total_references == 0
        assert result.matched_count == 0
        assert result.orphan_citations == []
        assert result.unused_references == []

    def test_multiple_orphans_and_unused(self):
        """Deve detectar múltiplas órfãs e múltiplas não utilizadas."""
        citations = [
            CitationEntry("Silva", "2020", "(Silva, 2020)", 0),
            CitationEntry("Lima", "2018", "(Lima, 2018)", 1),
            CitationEntry("Costa", "2021", "(Costa, 2021)", 2),
        ]
        references = [
            ReferenceEntry("Silva", "2020", "Silva, A. (2020). Título.", 100),
            ReferenceEntry("Pereira", "2017", "Pereira, M. (2017). Título.", 101),
            ReferenceEntry("Alves", "2022", "Alves, J. (2022). Título.", 102),
        ]

        result = check_citation_reference_consistency(citations, references)

        assert result.matched_count == 1
        assert len(result.orphan_citations) == 2
        assert len(result.unused_references) == 2

        orphan_authors = {c.author_key for c in result.orphan_citations}
        assert "Lima" in orphan_authors
        assert "Costa" in orphan_authors

        unused_authors = {r.author_key for r in result.unused_references}
        assert "Pereira" in unused_authors
        assert "Alves" in unused_authors

    def test_deduplicates_orphan_citations(self):
        """Não deve reportar mesma citação órfã mais de uma vez."""
        citations = [
            CitationEntry("Lima", "2018", "(Lima, 2018)", 0),
            CitationEntry("Lima", "2018", "(Lima, 2018)", 5),
        ]
        references: list[ReferenceEntry] = []

        result = check_citation_reference_consistency(citations, references)

        # Only one orphan entry for Lima 2018
        assert len(result.orphan_citations) == 1
        assert result.orphan_citations[0].author_key == "Lima"


# ---------------------------------------------------------------------------
# Testes: generate_validation_issues
# ---------------------------------------------------------------------------


class TestGenerateValidationIssues:
    """Testes para geração de ValidationIssues."""

    def test_orphan_citation_generates_warning(self):
        """Deve gerar warning para citação órfã."""
        check_result = CitationCheckResult(
            orphan_citations=[
                CitationEntry("Silva", "2020", "(Silva, 2020)", 5),
            ],
            unused_references=[],
            matched_count=0,
            total_citations=1,
            total_references=0,
        )

        issues = generate_validation_issues(check_result, "Artigo 1")

        assert len(issues) == 1
        assert issues[0].severity == "warning"
        assert issues[0].category == "orphan_citation"
        assert "Silva" in issues[0].message
        assert "2020" in issues[0].message
        assert "Artigo 1" in issues[0].location

    def test_unused_reference_generates_warning(self):
        """Deve gerar warning para referência não utilizada."""
        check_result = CitationCheckResult(
            orphan_citations=[],
            unused_references=[
                ReferenceEntry("Santos", "2019", "Santos, B. (2019). Título.", 100),
            ],
            matched_count=0,
            total_citations=0,
            total_references=1,
        )

        issues = generate_validation_issues(check_result, "Artigo 2")

        assert len(issues) == 1
        assert issues[0].severity == "warning"
        assert issues[0].category == "unused_reference"
        assert "Santos" in issues[0].message
        assert "2019" in issues[0].message
        assert "Artigo 2" in issues[0].location

    def test_no_issues_when_all_matched(self):
        """Não deve gerar issues quando tudo corresponde."""
        check_result = CitationCheckResult(
            orphan_citations=[],
            unused_references=[],
            matched_count=3,
            total_citations=3,
            total_references=3,
        )

        issues = generate_validation_issues(check_result, "Artigo 1")
        assert issues == []

    def test_issues_include_suggestion(self):
        """Issues devem incluir sugestão de correção."""
        check_result = CitationCheckResult(
            orphan_citations=[
                CitationEntry("Lima", "2018", "(Lima, 2018)", 2),
            ],
            unused_references=[
                ReferenceEntry("Costa", "2021", "Costa, J. (2021). Título.", 50),
            ],
        )

        issues = generate_validation_issues(check_result, "Artigo 1")

        assert len(issues) == 2
        for issue in issues:
            assert issue.suggestion is not None
            assert len(issue.suggestion) > 0

    def test_custom_article_label(self):
        """Deve usar o rótulo do artigo fornecido nas locations."""
        check_result = CitationCheckResult(
            orphan_citations=[
                CitationEntry("Silva", "2020", "(Silva, 2020)", 0),
            ],
            unused_references=[],
        )

        issues = generate_validation_issues(check_result, "Artigo 3")

        assert "Artigo 3" in issues[0].location


# ---------------------------------------------------------------------------
# Testes: CitationChecker (API de alto nível)
# ---------------------------------------------------------------------------


class TestCitationChecker:
    """Testes para o CitationChecker (classe de alto nível)."""

    @pytest.fixture
    def checker(self) -> CitationChecker:
        return CitationChecker()

    def test_check_article_full_match(self, checker: CitationChecker):
        """Deve retornar sem issues quando tudo corresponde."""
        body = [
            "Conforme (Silva, 2020) e Santos (2019), os resultados...",
        ]
        refs = [
            "Silva, A. B. (2020). Estudo sobre X. Revista Y, 1, 1-10.",
            "Santos, C. D. (2019). Análise de Z. Editora W.",
        ]

        result = checker.check_article(body, refs, "Artigo 1")

        assert isinstance(result, CitationArticleResult)
        assert result.check_result.orphan_citations == []
        assert result.check_result.unused_references == []
        assert result.issues == []
        assert len(result.citations) == 2
        assert len(result.references) == 2

    def test_check_article_orphan_detected(self, checker: CitationChecker):
        """Deve detectar citação órfã via API de alto nível."""
        body = [
            "Resultados (Silva, 2020) e (Lima, 2018) mostram...",
        ]
        refs = [
            "Silva, A. B. (2020). Estudo sobre X. Revista Y, 1, 1-10.",
        ]

        result = checker.check_article(body, refs, "Artigo 1")

        assert len(result.check_result.orphan_citations) == 1
        assert result.check_result.orphan_citations[0].author_key == "Lima"
        assert len(result.issues) == 1
        assert result.issues[0].category == "orphan_citation"

    def test_check_article_unused_reference_detected(self, checker: CitationChecker):
        """Deve detectar referência não utilizada via API de alto nível."""
        body = [
            "Resultados (Silva, 2020) mostram...",
        ]
        refs = [
            "Silva, A. B. (2020). Estudo sobre X. Revista Y, 1, 1-10.",
            "Santos, C. D. (2019). Análise de Z. Editora W.",
        ]

        result = checker.check_article(body, refs, "Artigo 2")

        assert len(result.check_result.unused_references) == 1
        assert result.check_result.unused_references[0].author_key == "Santos"
        assert len(result.issues) == 1
        assert result.issues[0].category == "unused_reference"

    def test_check_article_with_et_al(self, checker: CitationChecker):
        """Deve corresponder citação com et al. à referência."""
        body = [
            "Estudos (Silva et al., 2020) confirmam a hipótese.",
        ]
        refs = [
            "Silva, A. B., Santos, C. D., & Lima, E. F. (2020). Título. Revista, 5, 1-15.",
        ]

        result = checker.check_article(body, refs, "Artigo 1")

        assert result.check_result.orphan_citations == []
        assert result.check_result.unused_references == []

    def test_check_article_narrative_citation(self, checker: CitationChecker):
        """Deve corresponder citação narrativa à referência."""
        body = [
            "Silva (2020) demonstrou que o efeito é significativo.",
        ]
        refs = [
            "Silva, A. B. (2020). Demonstração do efeito. Revista X, 3, 10-20.",
        ]

        result = checker.check_article(body, refs, "Artigo 1")

        assert result.check_result.orphan_citations == []
        assert result.check_result.unused_references == []
        assert result.check_result.matched_count == 1

    def test_check_article_with_start_indices(self, checker: CitationChecker):
        """Deve respeitar start indices para numeração de parágrafos."""
        body = ["Texto (Silva, 2020)."]
        refs = ["Silva, A. B. (2020). Título. Revista, 1, 1-5."]

        result = checker.check_article(
            body, refs, "Artigo 1",
            body_start_index=10,
            ref_start_index=50,
        )

        assert result.citations[0].paragraph_index == 10
        assert result.references[0].paragraph_index == 50

    def test_check_article_empty_body(self, checker: CitationChecker):
        """Deve lidar com corpo vazio (sem citações)."""
        body: list[str] = []
        refs = ["Silva, A. B. (2020). Título. Revista, 1, 1-5."]

        result = checker.check_article(body, refs, "Artigo 1")

        assert result.check_result.total_citations == 0
        assert len(result.check_result.unused_references) == 1

    def test_check_article_empty_refs(self, checker: CitationChecker):
        """Deve lidar com lista de referências vazia."""
        body = ["Texto (Silva, 2020)."]
        refs: list[str] = []

        result = checker.check_article(body, refs, "Artigo 1")

        assert result.check_result.total_references == 0
        assert len(result.check_result.orphan_citations) == 1

    def test_check_article_multiple_citations_one_parenthetical(
        self, checker: CitationChecker
    ):
        """Deve lidar com múltiplas citações em um parênteses."""
        body = [
            "Diversos autores (Silva, 2020; Santos, 2019; Lima, 2018) concordam.",
        ]
        refs = [
            "Lima, E. F. (2018). Artigo A. Revista W, 2, 5-10.",
            "Santos, C. D. (2019). Artigo B. Editora V.",
            "Silva, A. B. (2020). Artigo C. Revista U, 4, 20-30.",
        ]

        result = checker.check_article(body, refs, "Artigo 1")

        assert result.check_result.orphan_citations == []
        assert result.check_result.unused_references == []
        assert result.check_result.matched_count == 3


# ---------------------------------------------------------------------------
# Testes: Casos de borda e integração
# ---------------------------------------------------------------------------


class TestEdgeCases:
    """Testes para cenários de borda."""

    def test_author_with_hyphenated_surname(self):
        """Deve extrair e corresponder sobrenome hifenizado."""
        paragraphs = ["Conforme (Oliveira-Costa, 2020) indicou."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "Oliveira-Costa"

    def test_author_ampersand_connector(self):
        """Deve extrair citação com & como conector."""
        paragraphs = ["Dados (Silva & Santos, 2020) confirmam."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "Silva"

    def test_author_e_connector_in_portuguese(self):
        """Deve extrair citação narrativa com 'e' como conector em português."""
        paragraphs = ["Silva e Santos (2020) encontraram evidências."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "Silva"

    def test_reference_with_multiple_years_in_text(self):
        """Deve extrair o ano correto da referência (primeiro entre parênteses)."""
        refs = ["Silva, A. B. (2020). Estudo de 2015 revisitado. Revista, 10, 1-5."]
        references = extract_references_from_list(refs)

        assert len(references) == 1
        assert references[0].year == "2020"

    def test_parenthetical_with_page_range(self):
        """Deve extrair citação com intervalo de páginas."""
        paragraphs = ["O autor afirma (Silva, 2020, pp. 45-50) que..."]
        citations = extract_citations_from_text(paragraphs)

        assert len(citations) == 1
        assert citations[0].author_key == "Silva"
        assert citations[0].year == "2020"

    def test_long_reference_list(self):
        """Deve processar lista longa de referências sem problemas."""
        refs = [
            f"Autor{i}, X. (20{i:02d}). Título {i}. Revista, {i}, 1-10."
            for i in range(10, 25)
        ]
        references = extract_references_from_list(refs)

        assert len(references) == 15
