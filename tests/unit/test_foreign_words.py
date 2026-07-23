"""Testes unitários para detecção e formatação de palavras estrangeiras.

Testa o módulo foreign_words: dicionário de termos, detecção de uni-gramas,
bi-gramas e tri-gramas, preservação de itálico existente, e exclusão de
seções em idioma estrangeiro.
"""

from __future__ import annotations

import pytest
from docx import Document
from docx.shared import Pt

from integratese.styles.foreign_words import (
    ForeignWordDetector,
    ForeignWordDictionary,
    ForeignWordMatch,
    _is_foreign_language_section,
    _normalize_for_lookup,
    _strip_trailing_punctuation,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def dictionary() -> ForeignWordDictionary:
    """Dicionário padrão sem termos customizados."""
    return ForeignWordDictionary()


@pytest.fixture
def detector() -> ForeignWordDetector:
    """Detector com dicionário padrão."""
    return ForeignWordDetector()


@pytest.fixture
def custom_detector() -> ForeignWordDetector:
    """Detector com termos customizados adicionais."""
    custom_dict = ForeignWordDictionary(custom_terms=["blockchain", "fintech"])
    return ForeignWordDetector(dictionary=custom_dict)


def _make_paragraph(text: str, italic: bool = False) -> "Paragraph":
    """Cria um parágrafo simples com um único run."""
    doc = Document()
    paragraph = doc.add_paragraph()
    run = paragraph.add_run(text)
    run.font.name = "Arial"
    run.font.size = Pt(12)
    if italic:
        run.italic = True
    return paragraph


def _make_paragraph_multi_runs(
    parts: list[tuple[str, bool]],
) -> "Paragraph":
    """Cria um parágrafo com múltiplos runs (texto, italic).

    Args:
        parts: Lista de (texto, italic) para cada run.
    """
    doc = Document()
    paragraph = doc.add_paragraph()
    for text, is_italic in parts:
        run = paragraph.add_run(text)
        run.font.name = "Arial"
        run.font.size = Pt(12)
        run.italic = is_italic
    return paragraph


# ---------------------------------------------------------------------------
# Testes: ForeignWordDictionary
# ---------------------------------------------------------------------------


class TestForeignWordDictionary:
    """Testes para o dicionário de termos estrangeiros."""

    def test_default_terms_loaded(self, dictionary: ForeignWordDictionary):
        """Dicionário padrão contém termos esperados."""
        assert "software" in dictionary.all_terms
        assert "framework" in dictionary.all_terms
        assert "stakeholders" in dictionary.all_terms
        assert "et al." in dictionary.all_terms
        assert "a priori" in dictionary.all_terms
        assert "ad hoc" in dictionary.all_terms

    def test_unigrams_classification(self, dictionary: ForeignWordDictionary):
        """Uni-gramas são classificados corretamente."""
        assert "software" in dictionary.unigrams
        assert "framework" in dictionary.unigrams
        assert "feedback" in dictionary.unigrams

    def test_bigrams_classification(self, dictionary: ForeignWordDictionary):
        """Bi-gramas são classificados corretamente."""
        assert "a priori" in dictionary.bigrams
        assert "ad hoc" in dictionary.bigrams
        assert "in vitro" in dictionary.bigrams
        assert "cash flow" in dictionary.bigrams

    def test_trigrams_classification(self, dictionary: ForeignWordDictionary):
        """Tri-gramas são classificados corretamente."""
        # "business intelligence" é bi-grama; adicionamos tri-grama para verificar
        dictionary.add_term("internet of things")
        assert "internet of things" in dictionary.trigrams

    def test_custom_terms_added(self):
        """Termos customizados são adicionados ao dicionário."""
        custom = ForeignWordDictionary(custom_terms=["blockchain", "Fintech"])
        assert "blockchain" in custom.all_terms
        assert "fintech" in custom.all_terms  # normalizado para lowercase

    def test_add_term(self, dictionary: ForeignWordDictionary):
        """add_term adiciona termos dinamicamente."""
        dictionary.add_term("cryptocurrency")
        assert "cryptocurrency" in dictionary.all_terms
        assert "cryptocurrency" in dictionary.unigrams

    def test_add_bigram_term(self, dictionary: ForeignWordDictionary):
        """add_term classifica bi-gramas corretamente."""
        dictionary.add_term("smart contract")
        assert "smart contract" in dictionary.all_terms
        assert "smart contract" in dictionary.bigrams

    def test_contains_exact_match(self, dictionary: ForeignWordDictionary):
        """contains retorna True para match exato."""
        assert dictionary.contains("software")
        assert dictionary.contains("Software")  # case-insensitive
        assert dictionary.contains("  software  ")  # com espaços

    def test_contains_no_match(self, dictionary: ForeignWordDictionary):
        """contains retorna False para termos ausentes."""
        assert not dictionary.contains("python")
        assert not dictionary.contains("programa")


# ---------------------------------------------------------------------------
# Testes: Helper functions
# ---------------------------------------------------------------------------


class TestHelperFunctions:
    """Testes para funções auxiliares."""

    def test_is_foreign_language_section_abstract(self):
        assert _is_foreign_language_section("Abstract") is True
        assert _is_foreign_language_section("ABSTRACT") is True
        assert _is_foreign_language_section("abstract") is True

    def test_is_foreign_language_section_keywords(self):
        assert _is_foreign_language_section("Keywords") is True
        assert _is_foreign_language_section("KEYWORDS") is True

    def test_is_foreign_language_section_portuguese(self):
        assert _is_foreign_language_section("Resumo") is False
        assert _is_foreign_language_section("Introdução") is False
        assert _is_foreign_language_section("Metodologia") is False

    def test_is_foreign_language_section_empty(self):
        assert _is_foreign_language_section("") is False

    def test_strip_trailing_punctuation(self):
        assert _strip_trailing_punctuation("stakeholders,") == "stakeholders"
        assert _strip_trailing_punctuation("framework;") == "framework"
        assert _strip_trailing_punctuation("software!") == "software"
        assert _strip_trailing_punctuation("et al.") == "et al."  # preserva ponto
        assert _strip_trailing_punctuation("word") == "word"

    def test_normalize_for_lookup(self):
        assert _normalize_for_lookup("Software") == "software"
        assert _normalize_for_lookup("  FRAMEWORK  ") == "framework"
        assert _normalize_for_lookup("Et Al.") == "et al."


# ---------------------------------------------------------------------------
# Testes: ForeignWordDetector — Detecção de uni-gramas
# ---------------------------------------------------------------------------


class TestDetectUnigrams:
    """Testes para detecção de uni-gramas (termos de uma palavra)."""

    def test_detects_single_foreign_word(self, detector: ForeignWordDetector):
        """Detecta um único termo estrangeiro e aplica itálico."""
        paragraph = _make_paragraph("O software foi desenvolvido em Python.")
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        assert len(matches) == 1
        assert matches[0].term == "software"
        assert not matches[0].already_italic

    def test_detects_multiple_foreign_words(self, detector: ForeignWordDetector):
        """Detecta múltiplos termos estrangeiros no mesmo parágrafo."""
        paragraph = _make_paragraph("O software e o hardware são fundamentais.")
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        terms_found = {m.term for m in matches}
        assert "software" in terms_found
        assert "hardware" in terms_found

    def test_applies_italic_to_detected_word(self, detector: ForeignWordDetector):
        """Verifica que itálico é efetivamente aplicado ao run."""
        paragraph = _make_paragraph("O framework é útil.")
        detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        # Após split, devemos ter runs onde "framework" está em itálico
        full_text = paragraph.text
        assert "framework" in full_text

        # Encontrar o run que contém "framework" e verificar itálico
        found_italic = False
        for run in paragraph.runs:
            if "framework" in run.text:
                found_italic = run.italic is True
                break
        assert found_italic, "O run contendo 'framework' deveria estar em itálico"

    def test_case_insensitive_detection(self, detector: ForeignWordDetector):
        """Detecta termos independente de maiúsculas/minúsculas."""
        paragraph = _make_paragraph("O Software foi criado.")
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        assert len(matches) == 1
        assert matches[0].term == "software"

    def test_detects_word_with_trailing_punctuation(self, detector: ForeignWordDetector):
        """Detecta termos seguidos de pontuação."""
        paragraph = _make_paragraph("Utilizamos o framework, que é bom.")
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        terms_found = {m.term for m in matches}
        assert "framework" in terms_found

    def test_custom_terms_detected(self, custom_detector: ForeignWordDetector):
        """Detecta termos customizados adicionados pelo usuário."""
        paragraph = _make_paragraph("A blockchain revolucionou o mercado.")
        matches = custom_detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        terms_found = {m.term for m in matches}
        assert "blockchain" in terms_found


# ---------------------------------------------------------------------------
# Testes: ForeignWordDetector — Detecção de bi-gramas e tri-gramas
# ---------------------------------------------------------------------------


class TestDetectNgrams:
    """Testes para detecção de bi-gramas e tri-gramas."""

    def test_detects_bigram(self, detector: ForeignWordDetector):
        """Detecta termos compostos de duas palavras."""
        paragraph = _make_paragraph("O estudo a priori demonstrou o resultado.")
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        terms_found = {m.term for m in matches}
        assert "a priori" in terms_found

    def test_detects_trigram(self, detector: ForeignWordDetector):
        """Detecta termos compostos de múltiplas palavras (bi-grama 'machine learning')."""
        paragraph = _make_paragraph("Utilizamos técnicas de machine learning avançadas.")
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        terms_found = {m.term for m in matches}
        assert "machine learning" in terms_found

    def test_detects_ad_hoc(self, detector: ForeignWordDetector):
        """Detecta 'ad hoc' como bi-grama."""
        paragraph = _make_paragraph("A solução ad hoc foi adotada.")
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        terms_found = {m.term for m in matches}
        assert "ad hoc" in terms_found

    def test_detects_in_vitro(self, detector: ForeignWordDetector):
        """Detecta 'in vitro' como bi-grama."""
        paragraph = _make_paragraph("Os testes in vitro confirmaram a hipótese.")
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        terms_found = {m.term for m in matches}
        assert "in vitro" in terms_found

    def test_bigram_italic_applied(self, detector: ForeignWordDetector):
        """Verifica que itálico é aplicado ao bi-grama inteiro."""
        paragraph = _make_paragraph("A análise a priori foi feita.")
        detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        # O texto completo deve ser preservado
        assert "a priori" in paragraph.text

        # Verificar itálico nos runs que contêm o bi-grama
        italic_text = ""
        for run in paragraph.runs:
            if run.italic:
                italic_text += run.text

        assert "a priori" in italic_text


# ---------------------------------------------------------------------------
# Testes: Preservação de itálico existente
# ---------------------------------------------------------------------------


class TestPreserveExistingItalic:
    """Testes para preservação de itálico já existente (sem duplicar)."""

    def test_preserves_already_italic_word(self, detector: ForeignWordDetector):
        """Não altera run que já está em itálico."""
        paragraph = _make_paragraph("O software foi criado.", italic=True)
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        # Match deve indicar que já estava em itálico
        assert len(matches) == 1
        assert matches[0].already_italic is True

    def test_mixed_italic_and_non_italic(self, detector: ForeignWordDetector):
        """Aplica itálico apenas em termos que não estão italicizados."""
        paragraph = _make_paragraph_multi_runs([
            ("O ", False),
            ("software", True),  # já itálico
            (" e o hardware são essenciais.", False),  # hardware precisa de itálico
        ])
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        software_match = next((m for m in matches if m.term == "software"), None)
        hardware_match = next((m for m in matches if m.term == "hardware"), None)

        assert software_match is not None
        assert software_match.already_italic is True

        assert hardware_match is not None
        assert hardware_match.already_italic is False


# ---------------------------------------------------------------------------
# Testes: Exclusão de seções em idioma estrangeiro
# ---------------------------------------------------------------------------


class TestForeignLanguageSections:
    """Testes para exclusão de seções em idioma estrangeiro."""

    def test_no_italic_in_abstract_section(self, detector: ForeignWordDetector):
        """Não aplica itálico em parágrafos da seção Abstract."""
        paragraph = _make_paragraph("The software framework was developed using benchmarking.")
        matches = detector.apply_foreign_word_italic(
            paragraph, paragraph_index=0, section_title="Abstract"
        )

        assert len(matches) == 0

    def test_no_italic_in_keywords_section(self, detector: ForeignWordDetector):
        """Não aplica itálico em parágrafos da seção Keywords."""
        paragraph = _make_paragraph("software, hardware, framework, benchmarking")
        matches = detector.apply_foreign_word_italic(
            paragraph, paragraph_index=0, section_title="Keywords"
        )

        assert len(matches) == 0

    def test_applies_italic_in_portuguese_section(self, detector: ForeignWordDetector):
        """Aplica itálico normalmente em seções em português."""
        paragraph = _make_paragraph("O software foi desenvolvido.")
        matches = detector.apply_foreign_word_italic(
            paragraph, paragraph_index=0, section_title="Introdução"
        )

        assert len(matches) == 1

    def test_applies_italic_when_no_section_title(self, detector: ForeignWordDetector):
        """Aplica itálico quando nenhuma seção é especificada."""
        paragraph = _make_paragraph("O software foi desenvolvido.")
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        assert len(matches) == 1


# ---------------------------------------------------------------------------
# Testes: Preservação de texto
# ---------------------------------------------------------------------------


class TestTextPreservation:
    """Testes para garantir que o texto original não é alterado."""

    def test_text_content_preserved_after_italic(self, detector: ForeignWordDetector):
        """O texto completo do parágrafo é preservado após aplicação de itálico."""
        original_text = "O framework e o software são ferramentas importantes."
        paragraph = _make_paragraph(original_text)
        detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        assert paragraph.text == original_text

    def test_text_preserved_with_bigrams(self, detector: ForeignWordDetector):
        """Texto preservado ao aplicar itálico em bi-gramas."""
        original_text = "A análise a priori foi realizada com sucesso."
        paragraph = _make_paragraph(original_text)
        detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        assert paragraph.text == original_text

    def test_empty_paragraph_returns_no_matches(self, detector: ForeignWordDetector):
        """Parágrafos vazios retornam lista vazia."""
        paragraph = _make_paragraph("")
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        assert matches == []

    def test_paragraph_without_foreign_words(self, detector: ForeignWordDetector):
        """Parágrafos sem termos estrangeiros retornam lista vazia."""
        paragraph = _make_paragraph("Este texto não contém termos estrangeiros conhecidos.")
        matches = detector.apply_foreign_word_italic(paragraph, paragraph_index=0)

        assert matches == []


# ---------------------------------------------------------------------------
# Testes: ForeignWordMatch dataclass
# ---------------------------------------------------------------------------


class TestForeignWordMatch:
    """Testes para a dataclass ForeignWordMatch."""

    def test_match_attributes(self):
        match = ForeignWordMatch(
            term="software",
            original_text="Software",
            paragraph_index=5,
            already_italic=False,
        )
        assert match.term == "software"
        assert match.original_text == "Software"
        assert match.paragraph_index == 5
        assert match.already_italic is False

    def test_match_default_not_italic(self):
        match = ForeignWordMatch(
            term="framework",
            original_text="framework",
            paragraph_index=0,
        )
        assert match.already_italic is False
