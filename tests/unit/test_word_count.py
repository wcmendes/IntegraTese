"""Testes unitários para o módulo word_count.

Valida a contagem de palavras por seção e verificação de limites
conforme requisitos 14.2, 14.3, 38.1-38.5.
"""

from __future__ import annotations

import pytest

from integratese.validator.word_count import (
    WordCountChecker,
    SectionWordCount,
    count_words,
)


# ---------------------------------------------------------------------------
# Testes: count_words
# ---------------------------------------------------------------------------


class TestCountWords:
    """Testes para a função count_words."""

    def test_empty_string(self):
        """String vazia deve retornar 0."""
        assert count_words("") == 0

    def test_single_word(self):
        """Uma única palavra deve retornar 1."""
        assert count_words("hello") == 1

    def test_multiple_words(self):
        """Múltiplas palavras separadas por espaço."""
        assert count_words("one two three") == 3

    def test_multiple_spaces_between_words(self):
        """Múltiplos espaços entre palavras não devem gerar tokens extras."""
        assert count_words("one   two    three") == 3

    def test_leading_trailing_spaces(self):
        """Espaços no início e fim não devem contar como palavras."""
        assert count_words("  hello world  ") == 2

    def test_newlines_and_tabs(self):
        """Quebras de linha e tabs devem separar palavras."""
        assert count_words("one\ntwo\tthree") == 3

    def test_realistic_text(self):
        """Texto realista de resumo acadêmico."""
        text = (
            "Este estudo investiga a relação entre governança corporativa "
            "e desempenho financeiro em empresas brasileiras listadas na B3."
        )
        assert count_words(text) == 17

    def test_none_like_empty(self):
        """String vazia/None deve retornar 0."""
        assert count_words("") == 0

    def test_only_whitespace(self):
        """Texto contendo apenas espaços deve retornar 0."""
        assert count_words("   \t  \n  ") == 0

    def test_hyphenated_words_count_as_one(self):
        """Palavras hifenizadas contam como uma única palavra."""
        assert count_words("trade-off é um conceito") == 4

    def test_numbers_count_as_words(self):
        """Números separados por espaço contam como palavras."""
        assert count_words("1 2 3 4 5") == 5


# ---------------------------------------------------------------------------
# Testes: SectionWordCount
# ---------------------------------------------------------------------------


class TestSectionWordCount:
    """Testes para a dataclass SectionWordCount."""

    def test_within_limits(self):
        """Contagem dentro dos limites deve ser válida."""
        swc = SectionWordCount(
            section_name="Resumo", word_count=200, min_limit=150, max_limit=500
        )
        assert swc.is_within_limits is True
        assert swc.is_below_minimum is False
        assert swc.is_above_maximum is False

    def test_below_minimum(self):
        """Contagem abaixo do mínimo deve ser inválida."""
        swc = SectionWordCount(
            section_name="Resumo", word_count=100, min_limit=150, max_limit=500
        )
        assert swc.is_within_limits is False
        assert swc.is_below_minimum is True
        assert swc.is_above_maximum is False

    def test_above_maximum(self):
        """Contagem acima do máximo deve ser inválida."""
        swc = SectionWordCount(
            section_name="Resumo", word_count=600, min_limit=150, max_limit=500
        )
        assert swc.is_within_limits is False
        assert swc.is_below_minimum is False
        assert swc.is_above_maximum is True

    def test_exactly_at_minimum(self):
        """Contagem exatamente no mínimo é válida."""
        swc = SectionWordCount(
            section_name="Resumo", word_count=150, min_limit=150, max_limit=500
        )
        assert swc.is_within_limits is True

    def test_exactly_at_maximum(self):
        """Contagem exatamente no máximo é válida."""
        swc = SectionWordCount(
            section_name="Resumo", word_count=500, min_limit=150, max_limit=500
        )
        assert swc.is_within_limits is True

    def test_no_limits(self):
        """Sem limites, qualquer contagem é válida."""
        swc = SectionWordCount(section_name="Introdução", word_count=1000)
        assert swc.is_within_limits is True
        assert swc.is_below_minimum is False
        assert swc.is_above_maximum is False

    def test_only_max_limit(self):
        """Apenas limite máximo definido."""
        swc = SectionWordCount(
            section_name="Resumo Artigo", word_count=300, max_limit=250
        )
        assert swc.is_within_limits is False
        assert swc.is_above_maximum is True


# ---------------------------------------------------------------------------
# Testes: WordCountChecker.check_resumo_geral
# ---------------------------------------------------------------------------


class TestCheckResumoGeral:
    """Testes para verificação do resumo geral (150-500 palavras)."""

    @pytest.fixture
    def checker(self) -> WordCountChecker:
        return WordCountChecker()

    def test_resumo_within_limits(self, checker: WordCountChecker):
        """Resumo com 200 palavras não deve gerar issues."""
        text = " ".join(["palavra"] * 200)
        issues = checker.check_resumo_geral(text)
        assert len(issues) == 0

    def test_resumo_below_minimum(self, checker: WordCountChecker):
        """Resumo com menos de 150 palavras deve gerar warning."""
        text = " ".join(["palavra"] * 100)
        issues = checker.check_resumo_geral(text)
        assert len(issues) == 1
        assert issues[0].severity == "warning"
        assert issues[0].category == "word_count"
        assert "100" in issues[0].message
        assert "150" in issues[0].message
        assert issues[0].location == "Resumo geral"

    def test_resumo_above_maximum(self, checker: WordCountChecker):
        """Resumo com mais de 500 palavras deve gerar warning."""
        text = " ".join(["palavra"] * 550)
        issues = checker.check_resumo_geral(text)
        assert len(issues) == 1
        assert issues[0].severity == "warning"
        assert issues[0].category == "word_count"
        assert "550" in issues[0].message
        assert "500" in issues[0].message

    def test_resumo_exactly_150(self, checker: WordCountChecker):
        """Resumo com exatamente 150 palavras não deve gerar issues."""
        text = " ".join(["palavra"] * 150)
        issues = checker.check_resumo_geral(text)
        assert len(issues) == 0

    def test_resumo_exactly_500(self, checker: WordCountChecker):
        """Resumo com exatamente 500 palavras não deve gerar issues."""
        text = " ".join(["palavra"] * 500)
        issues = checker.check_resumo_geral(text)
        assert len(issues) == 0

    def test_resumo_empty(self, checker: WordCountChecker):
        """Resumo vazio deve gerar warning (abaixo do mínimo)."""
        issues = checker.check_resumo_geral("")
        assert len(issues) == 1
        assert "0" in issues[0].message


# ---------------------------------------------------------------------------
# Testes: WordCountChecker.check_resumo_artigo
# ---------------------------------------------------------------------------


class TestCheckResumoArtigo:
    """Testes para verificação do resumo de artigo (max 250 palavras)."""

    @pytest.fixture
    def checker(self) -> WordCountChecker:
        return WordCountChecker()

    def test_resumo_artigo_within_limit(self, checker: WordCountChecker):
        """Resumo de artigo com 200 palavras não deve gerar issues."""
        text = " ".join(["palavra"] * 200)
        issues = checker.check_resumo_artigo(text, article_number=1)
        assert len(issues) == 0

    def test_resumo_artigo_above_limit(self, checker: WordCountChecker):
        """Resumo de artigo com mais de 250 palavras deve gerar warning."""
        text = " ".join(["palavra"] * 300)
        issues = checker.check_resumo_artigo(text, article_number=2)
        assert len(issues) == 1
        assert issues[0].severity == "warning"
        assert issues[0].category == "word_count"
        assert "300" in issues[0].message
        assert "250" in issues[0].message
        assert "Artigo 2" in issues[0].location

    def test_resumo_artigo_exactly_250(self, checker: WordCountChecker):
        """Resumo de artigo com exatamente 250 palavras não deve gerar issues."""
        text = " ".join(["palavra"] * 250)
        issues = checker.check_resumo_artigo(text, article_number=1)
        assert len(issues) == 0

    def test_resumo_artigo_empty(self, checker: WordCountChecker):
        """Resumo de artigo vazio não deve gerar issues (0 <= 250)."""
        issues = checker.check_resumo_artigo("", article_number=3)
        assert len(issues) == 0

    def test_resumo_artigo_number_in_location(self, checker: WordCountChecker):
        """O número do artigo deve aparecer na localização."""
        text = " ".join(["palavra"] * 260)
        issues = checker.check_resumo_artigo(text, article_number=3)
        assert "Artigo 3" in issues[0].location


# ---------------------------------------------------------------------------
# Testes: WordCountChecker.check_abstract_geral
# ---------------------------------------------------------------------------


class TestCheckAbstractGeral:
    """Testes para verificação do abstract geral."""

    @pytest.fixture
    def checker(self) -> WordCountChecker:
        return WordCountChecker()

    def test_abstract_within_limits(self, checker: WordCountChecker):
        """Abstract com 300 palavras não deve gerar issues."""
        text = " ".join(["word"] * 300)
        issues = checker.check_abstract_geral(text)
        assert len(issues) == 0

    def test_abstract_below_minimum(self, checker: WordCountChecker):
        """Abstract com menos de 150 palavras deve gerar warning."""
        text = " ".join(["word"] * 50)
        issues = checker.check_abstract_geral(text)
        assert len(issues) == 1
        assert issues[0].location == "Abstract geral"
        assert "50" in issues[0].message

    def test_abstract_above_maximum(self, checker: WordCountChecker):
        """Abstract com mais de 500 palavras deve gerar warning."""
        text = " ".join(["word"] * 510)
        issues = checker.check_abstract_geral(text)
        assert len(issues) == 1
        assert issues[0].location == "Abstract geral"
        assert "510" in issues[0].message


# ---------------------------------------------------------------------------
# Testes: WordCountChecker.count_section
# ---------------------------------------------------------------------------


class TestCountSection:
    """Testes para contagem genérica de seção."""

    @pytest.fixture
    def checker(self) -> WordCountChecker:
        return WordCountChecker()

    def test_count_basic(self, checker: WordCountChecker):
        """Deve contar corretamente as palavras."""
        result = checker.count_section("uma duas três", "Seção Teste")
        assert result.section_name == "Seção Teste"
        assert result.word_count == 3
        assert result.is_within_limits is True

    def test_count_with_limits(self, checker: WordCountChecker):
        """Deve respeitar limites quando fornecidos."""
        result = checker.count_section(
            "uma duas", "Seção", min_limit=5, max_limit=10
        )
        assert result.word_count == 2
        assert result.is_within_limits is False
        assert result.is_below_minimum is True


# ---------------------------------------------------------------------------
# Testes: WordCountChecker.check_all_sections
# ---------------------------------------------------------------------------


class TestCheckAllSections:
    """Testes para verificação agregada de todas as seções."""

    @pytest.fixture
    def checker(self) -> WordCountChecker:
        return WordCountChecker()

    def test_all_sections_valid(self, checker: WordCountChecker):
        """Todas as seções dentro dos limites não devem gerar issues."""
        resumo = " ".join(["palavra"] * 200)
        abstract = " ".join(["word"] * 200)
        resumo_art = " ".join(["texto"] * 100)

        issues, counts = checker.check_all_sections(
            resumo_geral=resumo,
            abstract_geral=abstract,
            resumos_artigos={1: resumo_art},
            introducao_geral="texto da introdução geral",
            conclusao_geral="texto da conclusão geral",
        )

        assert len(issues) == 0
        assert counts["Resumo geral"] == 200
        assert counts["Abstract geral"] == 200
        assert counts["Resumo Artigo 1"] == 100
        assert counts["Introdução geral"] == 4
        assert counts["Conclusão geral"] == 4

    def test_multiple_issues(self, checker: WordCountChecker):
        """Múltiplas seções com problemas devem gerar múltiplas issues."""
        resumo_curto = " ".join(["p"] * 50)
        resumo_art_longo = " ".join(["p"] * 300)

        issues, counts = checker.check_all_sections(
            resumo_geral=resumo_curto,
            resumos_artigos={1: resumo_art_longo, 2: " ".join(["p"] * 100)},
        )

        assert len(issues) == 2  # resumo geral abaixo + artigo 1 acima
        assert counts["Resumo geral"] == 50
        assert counts["Resumo Artigo 1"] == 300
        assert counts["Resumo Artigo 2"] == 100

    def test_none_sections_ignored(self, checker: WordCountChecker):
        """Seções None devem ser ignoradas."""
        issues, counts = checker.check_all_sections()
        assert len(issues) == 0
        assert len(counts) == 0

    def test_word_counts_dict_returned(self, checker: WordCountChecker):
        """Deve retornar dicionário com contagens mesmo sem issues."""
        text = " ".join(["word"] * 200)
        issues, counts = checker.check_all_sections(resumo_geral=text)
        assert "Resumo geral" in counts
        assert counts["Resumo geral"] == 200
