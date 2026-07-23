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
