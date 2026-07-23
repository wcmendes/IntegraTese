"""Testes unitários para DuplicateRefChecker.

Valida a detecção de referências duplicadas entre artigos (mesmo autor + ano),
normalização de nomes de autores e geração de ValidationIssues.

Requisitos: 34.1, 34.2, 34.3
"""

from __future__ import annotations

import pytest

from integratese.validator.duplicate_ref_checker import (
    AUTHOR_YEAR_PATTERN,
    DuplicateCheckResult,
    DuplicateRefChecker,
    DuplicateReference,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def checker() -> DuplicateRefChecker:
    """Instância padrão do DuplicateRefChecker."""
    return DuplicateRefChecker()


# ---------------------------------------------------------------------------
# Testes: AUTHOR_YEAR_PATTERN
# ---------------------------------------------------------------------------


class TestAuthorYearPattern:
    """Testes para o padrão regex de extração autor + ano."""

    def test_single_author_with_year(self):
        """Deve capturar autor único e ano."""
        match = AUTHOR_YEAR_PATTERN.match("Silva, J. (2020). Título do artigo.")
        assert match is not None
        assert match.group(1).strip() == "Silva, J."
        assert match.group(2) == "2020"

    def test_multiple_authors_with_ampersand(self):
        """Deve capturar múltiplos autores separados por &."""
        match = AUTHOR_YEAR_PATTERN.match(
            "Silva, J., & Santos, M. (2021). Título."
        )
        assert match is not None
        assert "2021" == match.group(2)

    def test_author_with_et_al(self):
        """Deve capturar autor com et al."""
        match = AUTHOR_YEAR_PATTERN.match(
            "Silva, J. et al. (2019). Título do artigo."
        )
        assert match is not None
        assert match.group(2) == "2019"

    def test_year_with_letter_suffix(self):
        """Deve capturar ano com sufixo de letra (2020a, 2020b)."""
        match = AUTHOR_YEAR_PATTERN.match("Silva, J. (2020a). Título.")
        assert match is not None
        assert match.group(2) == "2020a"

    def test_no_match_for_non_reference(self):
        """Não deve capturar texto que não é referência."""
        match = AUTHOR_YEAR_PATTERN.match("Este é um texto comum sem referência.")
        assert match is None

    def test_no_match_for_empty_string(self):
        """Não deve capturar string vazia."""
        match = AUTHOR_YEAR_PATTERN.match("")
        assert match is None


# ---------------------------------------------------------------------------
# Testes: normalize_author
# ---------------------------------------------------------------------------


class TestNormalizeAuthor:
    """Testes para normalização de nomes de autores."""

    def test_lowercase_conversion(self, checker: DuplicateRefChecker):
        """Deve converter para lowercase."""
        # Trailing period is stripped as punctuation during normalization
        assert checker.normalize_author("Silva, J.") == "silva, j"

    def test_removes_trailing_punctuation(self, checker: DuplicateRefChecker):
        """Deve remover pontuação final."""
        assert checker.normalize_author("Silva, J.,") == "silva, j"

    def test_removes_extra_spaces(self, checker: DuplicateRefChecker):
        """Deve remover espaços extras."""
        assert checker.normalize_author("Silva,   J.") == "silva, j"

    def test_normalizes_ampersand(self, checker: DuplicateRefChecker):
        """Deve substituir & por vírgula."""
        result = checker.normalize_author("Silva, J. & Santos, M.")
        assert "&" not in result
        assert "silva, j., santos, m" == result

    def test_normalizes_and_word(self, checker: DuplicateRefChecker):
        """Deve substituir 'and' por vírgula."""
        result = checker.normalize_author("Silva, J. and Santos, M.")
        assert "and" not in result

    def test_removes_et_al(self, checker: DuplicateRefChecker):
        """Deve remover et al. para comparação."""
        result = checker.normalize_author("Silva, J. et al.")
        assert "et al" not in result
        assert result == "silva, j."

    def test_empty_string(self, checker: DuplicateRefChecker):
        """Deve retornar string vazia para input vazio."""
        assert checker.normalize_author("") == ""

    def test_preserves_accented_characters(self, checker: DuplicateRefChecker):
        """Deve preservar caracteres acentuados (lowercase)."""
        result = checker.normalize_author("Müller, H.")
        assert "müller" in result


# ---------------------------------------------------------------------------
# Testes: extract_author_year
# ---------------------------------------------------------------------------


class TestExtractAuthorYear:
    """Testes para extração de autor + ano de referências."""

    def test_simple_reference(self, checker: DuplicateRefChecker):
        """Deve extrair autor e ano de referência simples."""
        result = checker.extract_author_year(
            "Silva, J. (2020). Título do artigo. Revista, 5(2), 1-10."
        )
        assert result is not None
        author, year = result
        assert "silva" in author
        assert year == "2020"

    def test_multiple_authors(self, checker: DuplicateRefChecker):
        """Deve extrair autores múltiplos e ano."""
        result = checker.extract_author_year(
            "Silva, J., & Santos, M. (2021). Título."
        )
        assert result is not None
        _, year = result
        assert year == "2021"

    def test_year_with_suffix(self, checker: DuplicateRefChecker):
        """Deve capturar ano com sufixo de letra."""
        result = checker.extract_author_year("Silva, J. (2020b). Segundo artigo.")
        assert result is not None
        _, year = result
        assert year == "2020b"

    def test_returns_none_for_invalid(self, checker: DuplicateRefChecker):
        """Deve retornar None para texto sem padrão de referência."""
        result = checker.extract_author_year("Texto comum sem referência")
        assert result is None

    def test_returns_none_for_empty(self, checker: DuplicateRefChecker):
        """Deve retornar None para string vazia."""
        result = checker.extract_author_year("")
        assert result is None

    def test_returns_none_for_whitespace_only(self, checker: DuplicateRefChecker):
        """Deve retornar None para string com apenas espaços."""
        result = checker.extract_author_year("   ")
        assert result is None


# ---------------------------------------------------------------------------
# Testes: check_duplicates
# ---------------------------------------------------------------------------


class TestCheckDuplicates:
    """Testes para detecção de referências duplicadas entre artigos."""

    def test_detects_duplicate_same_author_year(self, checker: DuplicateRefChecker):
        """Deve detectar referência duplicada com mesmo autor e ano (Req 34.1)."""
        refs = {
            "Artigo 1": [
                "Silva, J. (2020). Título A. Revista X, 1(1), 1-10.",
            ],
            "Artigo 2": [
                "Silva, J. (2020). Título A. Revista X, 1(1), 1-10.",
            ],
        }

        result = checker.check_duplicates(refs)

        assert len(result.duplicates) == 1
        dup = result.duplicates[0]
        assert dup.year == "2020"
        assert "Artigo 1" in dup.articles
        assert "Artigo 2" in dup.articles

    def test_detects_duplicate_with_formatting_variations(
        self, checker: DuplicateRefChecker
    ):
        """Deve detectar duplicata mesmo com pequenas variações (Req 34.3)."""
        refs = {
            "Artigo 1": [
                "Silva, J. (2020). Título do artigo completo. Revista, 5(2), 1-10.",
            ],
            "Artigo 2": [
                # Mesma referência com espaçamento ligeiramente diferente
                "Silva, J.  (2020). Título com variação. Revista, 5(2), 1-10.",
            ],
        }

        result = checker.check_duplicates(refs)

        # Mesmo autor + ano = duplicata
        assert len(result.duplicates) == 1

    def test_no_duplicate_different_authors(self, checker: DuplicateRefChecker):
        """Não deve detectar duplicata com autores diferentes."""
        refs = {
            "Artigo 1": [
                "Silva, J. (2020). Título A. Revista, 1(1), 1-10.",
            ],
            "Artigo 2": [
                "Santos, M. (2020). Título B. Revista, 2(1), 5-15.",
            ],
        }

        result = checker.check_duplicates(refs)

        assert len(result.duplicates) == 0

    def test_no_duplicate_different_years(self, checker: DuplicateRefChecker):
        """Não deve detectar duplicata com anos diferentes."""
        refs = {
            "Artigo 1": [
                "Silva, J. (2020). Título A. Revista, 1(1), 1-10.",
            ],
            "Artigo 2": [
                "Silva, J. (2021). Título B. Revista, 2(1), 5-15.",
            ],
        }

        result = checker.check_duplicates(refs)

        assert len(result.duplicates) == 0

    def test_no_duplicate_same_article(self, checker: DuplicateRefChecker):
        """Não deve detectar duplicata dentro do mesmo artigo."""
        refs = {
            "Artigo 1": [
                "Silva, J. (2020). Título A. Revista, 1(1), 1-10.",
                "Silva, J. (2020). Título A. Revista, 1(1), 1-10.",
            ],
        }

        result = checker.check_duplicates(refs)

        # Mesma referência no mesmo artigo não é "duplicata entre artigos"
        assert len(result.duplicates) == 0

    def test_multiple_duplicates(self, checker: DuplicateRefChecker):
        """Deve detectar múltiplas referências duplicadas."""
        refs = {
            "Artigo 1": [
                "Silva, J. (2020). Título A. Revista X.",
                "Santos, M. (2019). Título B. Revista Y.",
            ],
            "Artigo 2": [
                "Silva, J. (2020). Título A. Revista X.",
                "Santos, M. (2019). Título B. Revista Y.",
            ],
        }

        result = checker.check_duplicates(refs)

        assert len(result.duplicates) == 2

    def test_duplicate_across_three_articles(self, checker: DuplicateRefChecker):
        """Deve detectar duplicata em 3 artigos."""
        refs = {
            "Artigo 1": ["Silva, J. (2020). Título. Revista."],
            "Artigo 2": ["Silva, J. (2020). Título. Revista."],
            "Artigo 3": ["Silva, J. (2020). Título. Revista."],
        }

        result = checker.check_duplicates(refs)

        assert len(result.duplicates) == 1
        assert len(result.duplicates[0].articles) == 3

    def test_empty_references(self, checker: DuplicateRefChecker):
        """Deve lidar com dicionário de referências vazio."""
        result = checker.check_duplicates({})

        assert result.duplicates == []
        assert result.total_references_checked == 0
        assert result.articles_checked == 0

    def test_references_without_author_year(self, checker: DuplicateRefChecker):
        """Deve ignorar referências que não seguem padrão autor(ano)."""
        refs = {
            "Artigo 1": [
                "Texto sem padrão de referência reconhecível.",
            ],
            "Artigo 2": [
                "Outro texto sem referência.",
            ],
        }

        result = checker.check_duplicates(refs)

        assert len(result.duplicates) == 0
        assert result.total_references_checked == 2

    def test_counts_articles_and_references(self, checker: DuplicateRefChecker):
        """Deve contar artigos e referências verificados."""
        refs = {
            "Artigo 1": [
                "Silva, J. (2020). A. Rev.",
                "Santos, M. (2021). B. Rev.",
            ],
            "Artigo 2": [
                "Costa, A. (2019). C. Rev.",
            ],
        }

        result = checker.check_duplicates(refs)

        assert result.articles_checked == 2
        assert result.total_references_checked == 3

    def test_duplicates_sorted_by_author(self, checker: DuplicateRefChecker):
        """Duplicatas devem estar ordenadas por autor."""
        refs = {
            "Artigo 1": [
                "Zeta, Z. (2020). Título. Rev.",
                "Alpha, A. (2019). Título. Rev.",
            ],
            "Artigo 2": [
                "Zeta, Z. (2020). Título. Rev.",
                "Alpha, A. (2019). Título. Rev.",
            ],
        }

        result = checker.check_duplicates(refs)

        assert len(result.duplicates) == 2
        # Devem estar em ordem alfabética
        assert result.duplicates[0].author_key < result.duplicates[1].author_key


# ---------------------------------------------------------------------------
# Testes: generate_issues
# ---------------------------------------------------------------------------


class TestGenerateIssues:
    """Testes para geração de ValidationIssues."""

    def test_generates_warning_for_duplicate(self, checker: DuplicateRefChecker):
        """Deve gerar warning para cada referência duplicada (Req 34.2)."""
        check_result = DuplicateCheckResult(
            duplicates=[
                DuplicateReference(
                    author_key="silva, j.",
                    year="2020",
                    articles=["Artigo 1", "Artigo 2"],
                    reference_texts={
                        "Artigo 1": "Silva, J. (2020). Título A.",
                        "Artigo 2": "Silva, J. (2020). Título A.",
                    },
                )
            ],
            total_references_checked=4,
            articles_checked=2,
        )

        issues = checker.generate_issues(check_result)

        assert len(issues) == 1
        assert issues[0].severity == "warning"
        assert issues[0].category == "duplicate_reference"
        assert "silva, j." in issues[0].message
        assert "2020" in issues[0].message
        assert "Artigo 1" in issues[0].message
        assert "Artigo 2" in issues[0].message

    def test_no_issues_when_no_duplicates(self, checker: DuplicateRefChecker):
        """Não deve gerar issues quando não há duplicatas."""
        check_result = DuplicateCheckResult(
            duplicates=[],
            total_references_checked=10,
            articles_checked=3,
        )

        issues = checker.generate_issues(check_result)

        assert issues == []

    def test_multiple_issues_for_multiple_duplicates(
        self, checker: DuplicateRefChecker
    ):
        """Deve gerar uma issue para cada duplicata encontrada."""
        check_result = DuplicateCheckResult(
            duplicates=[
                DuplicateReference(
                    author_key="silva, j.",
                    year="2020",
                    articles=["Artigo 1", "Artigo 2"],
                    reference_texts={},
                ),
                DuplicateReference(
                    author_key="santos, m.",
                    year="2019",
                    articles=["Artigo 1", "Artigo 3"],
                    reference_texts={},
                ),
            ],
            total_references_checked=6,
            articles_checked=3,
        )

        issues = checker.generate_issues(check_result)

        assert len(issues) == 2

    def test_issue_includes_location(self, checker: DuplicateRefChecker):
        """Issue deve incluir localização com artigos afetados."""
        check_result = DuplicateCheckResult(
            duplicates=[
                DuplicateReference(
                    author_key="silva, j.",
                    year="2020",
                    articles=["Artigo 1", "Artigo 2"],
                    reference_texts={},
                )
            ],
        )

        issues = checker.generate_issues(check_result)

        assert issues[0].location is not None
        assert "Artigo 1" in issues[0].location
        assert "Artigo 2" in issues[0].location

    def test_issue_includes_suggestion_with_variants(
        self, checker: DuplicateRefChecker
    ):
        """Issue deve incluir sugestão com textos das variantes."""
        check_result = DuplicateCheckResult(
            duplicates=[
                DuplicateReference(
                    author_key="silva, j.",
                    year="2020",
                    articles=["Artigo 1", "Artigo 2"],
                    reference_texts={
                        "Artigo 1": "Silva, J. (2020). Título A.",
                        "Artigo 2": "Silva, J. (2020). Título A. (edição).",
                    },
                )
            ],
        )

        issues = checker.generate_issues(check_result)

        assert issues[0].suggestion is not None
        assert "Artigo 1" in issues[0].suggestion
        assert "Artigo 2" in issues[0].suggestion
