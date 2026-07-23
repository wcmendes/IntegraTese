"""Testes unitários para o HeuristicDetector.

Testa a detecção de seções acadêmicas por padrões textuais,
cálculo de confidence scores e classificação de tipo de documento.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from integratese.detector.heuristic_detector import HeuristicDetector, HeuristicMatch
from integratese.detector.style_detector import DocumentStructure
from integratese.models.document import (
    Paragraph,
    ParagraphProperties,
    ParsedDocument,
    Run,
)


def _make_paragraph(text: str, bold: bool = False, style: str = "Normal") -> Paragraph:
    """Helper para criar um parágrafo simples para testes."""
    runs = [
        Run(
            text=text,
            bold=bold,
            italic=False,
            font_name="Arial",
            font_size=12.0,
            xml_element=None,
        )
    ]
    props = ParagraphProperties(
        alignment="left",
        spacing_before=0.0,
        spacing_after=0.0,
        line_spacing=1.0,
    )
    return Paragraph(
        text=text,
        style_name=style,
        runs=runs,
        xml_element=None,
        properties=props,
    )


def _make_parsed_doc(paragraphs: list[Paragraph], path: str = "test.docx") -> ParsedDocument:
    """Helper para criar um ParsedDocument a partir de parágrafos."""
    return ParsedDocument(
        path=Path(path),
        paragraphs=paragraphs,
        headings=[],  # sem headings — cenário de fallback
    )


@pytest.fixture
def detector() -> HeuristicDetector:
    """Instância do HeuristicDetector para testes."""
    return HeuristicDetector()


@pytest.fixture
def article_doc() -> ParsedDocument:
    """Documento simulando um artigo acadêmico típico sem estilos de heading."""
    paragraphs = [
        _make_paragraph("RESUMO"),
        _make_paragraph("Este artigo analisa os efeitos da governança corporativa..."),
        _make_paragraph("Palavras-chave: governança, desempenho, Brasil"),
        _make_paragraph("INTRODUÇÃO"),
        _make_paragraph("A governança corporativa tem sido tema de grande interesse..."),
        _make_paragraph("O objetivo deste estudo é analisar..."),
        _make_paragraph("REFERENCIAL TEÓRICO"),
        _make_paragraph("Segundo Jensen e Meckling (1976), a teoria da agência..."),
        _make_paragraph("A literatura sobre governança corporativa no Brasil..."),
        _make_paragraph("METODOLOGIA"),
        _make_paragraph("Este estudo adota uma abordagem quantitativa..."),
        _make_paragraph("A amostra compreende empresas listadas na B3..."),
        _make_paragraph("RESULTADOS"),
        _make_paragraph("Os resultados indicam uma relação positiva entre..."),
        _make_paragraph("A Tabela 1 apresenta as estatísticas descritivas..."),
        _make_paragraph("CONCLUSÃO"),
        _make_paragraph("Este estudo contribui para a literatura ao evidenciar..."),
        _make_paragraph("REFERÊNCIAS"),
        _make_paragraph("JENSEN, M.; MECKLING, W. Theory of the firm..."),
    ]
    return _make_parsed_doc(paragraphs)


@pytest.fixture
def introduction_doc() -> ParsedDocument:
    """Documento simulando uma introdução geral de tese."""
    paragraphs = [
        _make_paragraph("INTRODUÇÃO GERAL"),
        _make_paragraph("Esta tese é composta por três artigos que abordam..."),
        _make_paragraph("O primeiro artigo investiga a relação entre..."),
        _make_paragraph("O segundo artigo analisa o impacto de..."),
    ]
    return _make_parsed_doc(paragraphs)


@pytest.fixture
def numbered_doc() -> ParsedDocument:
    """Documento com numeração de seções mas sem estilos de heading."""
    paragraphs = [
        _make_paragraph("1 INTRODUÇÃO", bold=True),
        _make_paragraph("O estudo da contabilidade tem evoluído..."),
        _make_paragraph("1.1 Objetivos", bold=True),
        _make_paragraph("O objetivo geral deste trabalho é..."),
        _make_paragraph("1.2 Justificativa", bold=True),
        _make_paragraph("A relevância deste estudo justifica-se pela..."),
        _make_paragraph("2 METODOLOGIA", bold=True),
        _make_paragraph("Para atingir os objetivos propostos..."),
        _make_paragraph("2.1 Amostra", bold=True),
        _make_paragraph("A amostra é composta por 200 empresas..."),
    ]
    return _make_parsed_doc(paragraphs)


@pytest.fixture
def empty_doc() -> ParsedDocument:
    """Documento vazio."""
    return _make_parsed_doc([])


@pytest.fixture
def plain_text_doc() -> ParsedDocument:
    """Documento com apenas texto corrido, sem títulos detectáveis."""
    paragraphs = [
        _make_paragraph("Este é um parágrafo comum sem estrutura de título."),
        _make_paragraph("Outro parágrafo de texto corrido com conteúdo genérico."),
        _make_paragraph("Mais um parágrafo sem padrão reconhecível de seção acadêmica."),
    ]
    return _make_parsed_doc(paragraphs)


class TestHeuristicDetectorBasicDetection:
    """Testes de detecção básica de seções por padrões textuais."""

    def test_detects_introducao(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Detecta seção INTRODUÇÃO pelo padrão textual."""
        result = detector.detect(article_doc)

        section_titles = [s.title for s in result.sections]
        assert "INTRODUÇÃO" in section_titles

    def test_detects_metodologia(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Detecta seção METODOLOGIA pelo padrão textual."""
        result = detector.detect(article_doc)

        section_titles = [s.title for s in result.sections]
        assert "METODOLOGIA" in section_titles

    def test_detects_resultados(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Detecta seção RESULTADOS pelo padrão textual."""
        result = detector.detect(article_doc)

        section_titles = [s.title for s in result.sections]
        assert "RESULTADOS" in section_titles

    def test_detects_conclusao(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Detecta seção CONCLUSÃO pelo padrão textual."""
        result = detector.detect(article_doc)

        section_titles = [s.title for s in result.sections]
        assert "CONCLUSÃO" in section_titles

    def test_detects_referencias(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Detecta seção REFERÊNCIAS pelo padrão textual."""
        result = detector.detect(article_doc)

        section_titles = [s.title for s in result.sections]
        assert "REFERÊNCIAS" in section_titles

    def test_detects_resumo(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Detecta seção RESUMO pelo padrão textual."""
        result = detector.detect(article_doc)

        section_titles = [s.title for s in result.sections]
        assert "RESUMO" in section_titles

    def test_detects_referencial_teorico(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Detecta seção REFERENCIAL TEÓRICO pelo padrão textual."""
        result = detector.detect(article_doc)

        section_titles = [s.title for s in result.sections]
        assert "REFERENCIAL TEÓRICO" in section_titles


class TestHeuristicDetectorDocumentStructure:
    """Testes da estrutura DocumentStructure retornada."""

    def test_returns_document_structure(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Retorna instância de DocumentStructure."""
        result = detector.detect(article_doc)

        assert isinstance(result, DocumentStructure)

    def test_sections_are_populated(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Sections não está vazia para documento com seções detectáveis."""
        result = detector.detect(article_doc)

        assert len(result.sections) > 0

    def test_empty_doc_returns_unknown(self, detector: HeuristicDetector, empty_doc: ParsedDocument) -> None:
        """Documento vazio retorna tipo 'unknown' e confiança 0."""
        result = detector.detect(empty_doc)

        assert result.detected_type == "unknown"
        assert result.confidence == 0.0
        assert result.sections == []

    def test_plain_text_returns_unknown(self, detector: HeuristicDetector, plain_text_doc: ParsedDocument) -> None:
        """Documento sem títulos retorna tipo 'unknown'."""
        result = detector.detect(plain_text_doc)

        assert result.detected_type == "unknown"
        assert result.confidence == 0.0

    def test_source_path_is_set(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """O source_path é preenchido com o caminho do documento."""
        result = detector.detect(article_doc)

        assert result.source_path == "test.docx"


class TestHeuristicDetectorDocumentClassification:
    """Testes de classificação do tipo de documento."""

    def test_classifies_article(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Classifica documento com múltiplas seções acadêmicas como 'article'."""
        result = detector.detect(article_doc)

        assert result.detected_type == "article"

    def test_classifies_introduction(self, detector: HeuristicDetector, introduction_doc: ParsedDocument) -> None:
        """Classifica documento com 'INTRODUÇÃO GERAL' como 'introduction'."""
        result = detector.detect(introduction_doc)

        assert result.detected_type == "introduction"

    def test_classifies_conclusion(self, detector: HeuristicDetector) -> None:
        """Classifica documento com 'CONCLUSÃO GERAL' como 'conclusion'."""
        paragraphs = [
            _make_paragraph("CONCLUSÃO GERAL"),
            _make_paragraph("Os três artigos apresentados nesta tese demonstram..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        result = detector.detect(doc)

        assert result.detected_type == "conclusion"

    def test_classifies_consideracoes_finais_as_conclusion(self, detector: HeuristicDetector) -> None:
        """Classifica documento com 'CONSIDERAÇÕES FINAIS' como 'conclusion'."""
        paragraphs = [
            _make_paragraph("CONSIDERAÇÕES FINAIS"),
            _make_paragraph("A presente pesquisa buscou contribuir..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        result = detector.detect(doc)

        assert result.detected_type == "conclusion"


class TestHeuristicDetectorConfidence:
    """Testes de cálculo de confidence score."""

    def test_confidence_between_0_and_1(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Confiança está sempre no intervalo [0.0, 1.0]."""
        result = detector.detect(article_doc)

        assert 0.0 <= result.confidence <= 1.0

    def test_article_has_high_confidence(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Artigo com múltiplas seções reconhecidas tem confiança alta."""
        result = detector.detect(article_doc)

        assert result.confidence >= 0.70

    def test_single_section_has_lower_confidence(self, detector: HeuristicDetector) -> None:
        """Documento com apenas uma seção detectada tem confiança menor."""
        paragraphs = [
            _make_paragraph("INTRODUÇÃO"),
            _make_paragraph("Texto da introdução..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        result = detector.detect(doc)

        assert result.confidence < 0.90

    def test_heuristic_confidence_capped_at_095(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Confiança heurística nunca ultrapassa 0.95 (penalidade por ser heurístico)."""
        result = detector.detect(article_doc)

        assert result.confidence <= 0.95

    def test_individual_match_confidence(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Matches individuais têm confiança atribuída."""
        matches = detector.detect_matches(article_doc)

        for match in matches:
            assert 0.0 < match.confidence <= 1.0


class TestHeuristicDetectorNumbering:
    """Testes de detecção por numeração de seções."""

    def test_detects_numbered_level_1(self, detector: HeuristicDetector, numbered_doc: ParsedDocument) -> None:
        """Detecta seção de nível 1 por numeração (ex: '1 INTRODUÇÃO')."""
        matches = detector.detect_matches(numbered_doc)

        level_1_matches = [m for m in matches if m.level == 1]
        # Deve ter ao menos "1 INTRODUÇÃO" e "2 METODOLOGIA"
        assert len(level_1_matches) >= 2

    def test_detects_numbered_level_2(self, detector: HeuristicDetector, numbered_doc: ParsedDocument) -> None:
        """Detecta seção de nível 2 por numeração (ex: '1.1 Objetivos')."""
        matches = detector.detect_matches(numbered_doc)

        level_2_matches = [m for m in matches if m.level == 2]
        assert len(level_2_matches) >= 2

    def test_numbered_sections_have_correct_hierarchy(
        self, detector: HeuristicDetector, numbered_doc: ParsedDocument
    ) -> None:
        """Seções numeradas geram hierarquia correta."""
        result = detector.detect(numbered_doc)

        # Deve ter seções de nível 1 com subseções
        level_1_sections = [s for s in result.sections if s.level == 1]
        assert len(level_1_sections) >= 1

        # Primeira seção de nível 1 deve ter subseções
        first_section = level_1_sections[0]
        assert len(first_section.subsections) >= 1


class TestHeuristicDetectorPatternVariations:
    """Testes de variações nos padrões textuais."""

    def test_detects_lowercase_introducao(self, detector: HeuristicDetector) -> None:
        """Detecta 'introdução' mesmo em minúsculas."""
        paragraphs = [
            _make_paragraph("introdução"),
            _make_paragraph("Texto..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        matches = detector.detect_matches(doc)

        assert len(matches) >= 1
        assert matches[0].section_name == "INTRODUÇÃO"

    def test_detects_with_leading_number(self, detector: HeuristicDetector) -> None:
        """Detecta 'INTRODUÇÃO' precedida de número (ex: '1. INTRODUÇÃO')."""
        paragraphs = [
            _make_paragraph("1. INTRODUÇÃO"),
            _make_paragraph("Texto..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        matches = detector.detect_matches(doc)

        assert len(matches) >= 1

    def test_detects_resultados_e_discussao(self, detector: HeuristicDetector) -> None:
        """Detecta variação 'RESULTADOS E DISCUSSÃO'."""
        paragraphs = [
            _make_paragraph("RESULTADOS E DISCUSSÃO"),
            _make_paragraph("Os dados mostraram que..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        matches = detector.detect_matches(doc)

        assert len(matches) >= 1
        assert matches[0].section_name == "RESULTADOS E DISCUSSÃO"

    def test_detects_revisao_da_literatura(self, detector: HeuristicDetector) -> None:
        """Detecta variação 'REVISÃO DA LITERATURA'."""
        paragraphs = [
            _make_paragraph("REVISÃO DA LITERATURA"),
            _make_paragraph("A literatura existente sobre o tema..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        matches = detector.detect_matches(doc)

        assert len(matches) >= 1
        assert matches[0].section_name == "REVISÃO DA LITERATURA"

    def test_detects_procedimentos_metodologicos(self, detector: HeuristicDetector) -> None:
        """Detecta variação 'PROCEDIMENTOS METODOLÓGICOS'."""
        paragraphs = [
            _make_paragraph("PROCEDIMENTOS METODOLÓGICOS"),
            _make_paragraph("Os procedimentos adotados incluem..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        matches = detector.detect_matches(doc)

        assert len(matches) >= 1
        assert matches[0].section_name == "PROCEDIMENTOS METODOLÓGICOS"

    def test_ignores_long_paragraphs(self, detector: HeuristicDetector) -> None:
        """Não detecta títulos em parágrafos muito longos."""
        long_text = "INTRODUÇÃO " + "x " * 100  # Muito longo para ser título
        paragraphs = [
            _make_paragraph(long_text),
        ]
        doc = _make_parsed_doc(paragraphs)
        matches = detector.detect_matches(doc)

        # Não deve detectar como título
        assert len(matches) == 0

    def test_detects_abstract(self, detector: HeuristicDetector) -> None:
        """Detecta seção 'ABSTRACT'."""
        paragraphs = [
            _make_paragraph("ABSTRACT"),
            _make_paragraph("This paper analyzes the effects of..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        matches = detector.detect_matches(doc)

        assert len(matches) >= 1
        assert matches[0].section_name == "ABSTRACT"


class TestHeuristicDetectorLevel2Patterns:
    """Testes de detecção de padrões de nível 2."""

    def test_detects_coleta_de_dados(self, detector: HeuristicDetector) -> None:
        """Detecta subseção 'COLETA DE DADOS'."""
        paragraphs = [
            _make_paragraph("METODOLOGIA"),
            _make_paragraph("Texto introdutório..."),
            _make_paragraph("COLETA DE DADOS"),
            _make_paragraph("Os dados foram coletados..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        matches = detector.detect_matches(doc)

        section_names = [m.section_name for m in matches]
        assert "Coleta de Dados" in section_names

    def test_detects_analise_de_dados(self, detector: HeuristicDetector) -> None:
        """Detecta subseção 'ANÁLISE DE DADOS'."""
        paragraphs = [
            _make_paragraph("METODOLOGIA"),
            _make_paragraph("Texto..."),
            _make_paragraph("ANÁLISE DOS DADOS"),
            _make_paragraph("A análise foi realizada..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        matches = detector.detect_matches(doc)

        section_names = [m.section_name for m in matches]
        assert "Análise de Dados" in section_names

    def test_detects_hipoteses(self, detector: HeuristicDetector) -> None:
        """Detecta subseção 'HIPÓTESES'."""
        paragraphs = [
            _make_paragraph("INTRODUÇÃO"),
            _make_paragraph("Texto..."),
            _make_paragraph("HIPÓTESES"),
            _make_paragraph("H1: Existe relação positiva entre..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        matches = detector.detect_matches(doc)

        section_names = [m.section_name for m in matches]
        assert "Hipóteses" in section_names

    def test_level_2_nested_in_level_1(self, detector: HeuristicDetector) -> None:
        """Seções de nível 2 são aninhadas dentro de seções de nível 1."""
        paragraphs = [
            _make_paragraph("METODOLOGIA"),
            _make_paragraph("Texto introdutório..."),
            _make_paragraph("COLETA DE DADOS"),
            _make_paragraph("Os dados foram coletados..."),
            _make_paragraph("RESULTADOS"),
            _make_paragraph("Os resultados indicam..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        result = detector.detect(doc)

        # METODOLOGIA deve ter "Coleta de Dados" como subseção
        metodologia = next((s for s in result.sections if s.title == "METODOLOGIA"), None)
        assert metodologia is not None
        assert len(metodologia.subsections) >= 1
        assert metodologia.subsections[0].title == "Coleta de Dados"


class TestHeuristicDetectorSectionContent:
    """Testes de atribuição de parágrafos às seções."""

    def test_section_contains_correct_paragraphs(self, detector: HeuristicDetector) -> None:
        """Seções contêm os parágrafos corretos (entre um título e o próximo)."""
        paragraphs = [
            _make_paragraph("INTRODUÇÃO"),
            _make_paragraph("Primeiro parágrafo da introdução."),
            _make_paragraph("Segundo parágrafo da introdução."),
            _make_paragraph("METODOLOGIA"),
            _make_paragraph("Parágrafo da metodologia."),
        ]
        doc = _make_parsed_doc(paragraphs)
        result = detector.detect(doc)

        intro = next((s for s in result.sections if s.title == "INTRODUÇÃO"), None)
        assert intro is not None
        assert len(intro.paragraphs) == 2
        assert intro.paragraphs[0].text == "Primeiro parágrafo da introdução."
        assert intro.paragraphs[1].text == "Segundo parágrafo da introdução."

    def test_last_section_includes_remaining_paragraphs(self, detector: HeuristicDetector) -> None:
        """Última seção inclui todos os parágrafos restantes."""
        paragraphs = [
            _make_paragraph("CONCLUSÃO"),
            _make_paragraph("Primeira conclusão."),
            _make_paragraph("Segunda conclusão."),
            _make_paragraph("Terceira conclusão."),
        ]
        doc = _make_parsed_doc(paragraphs)
        result = detector.detect(doc)

        conclusao = next((s for s in result.sections if s.title == "CONCLUSÃO"), None)
        assert conclusao is not None
        assert len(conclusao.paragraphs) == 3


class TestHeuristicDetectorMatchDetails:
    """Testes dos detalhes dos HeuristicMatch retornados."""

    def test_match_has_paragraph_index(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Cada match tem o índice correto do parágrafo."""
        matches = detector.detect_matches(article_doc)

        # INTRODUÇÃO está no índice 3 do article_doc
        intro_match = next((m for m in matches if m.section_name == "INTRODUÇÃO"), None)
        assert intro_match is not None
        assert intro_match.paragraph_index == 3

    def test_match_has_matched_text(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Cada match preserva o texto original do parágrafo."""
        matches = detector.detect_matches(article_doc)

        intro_match = next((m for m in matches if m.section_name == "INTRODUÇÃO"), None)
        assert intro_match is not None
        assert intro_match.matched_text == "INTRODUÇÃO"

    def test_match_has_pattern_type(self, detector: HeuristicDetector, article_doc: ParsedDocument) -> None:
        """Matches de padrão textual têm pattern_type='textual'."""
        matches = detector.detect_matches(article_doc)

        for match in matches:
            assert match.pattern_type in ("textual", "numbering")

    def test_numbered_match_has_numbering_type(self, detector: HeuristicDetector) -> None:
        """Matches por numeração têm pattern_type='numbering'."""
        # Usar títulos que NÃO correspondem aos padrões textuais predefinidos
        paragraphs = [
            _make_paragraph("1 CONTEXTO HISTÓRICO", bold=True),
            _make_paragraph("Texto do contexto..."),
            _make_paragraph("1.1 Período Colonial", bold=True),
            _make_paragraph("Durante o período colonial..."),
        ]
        doc = _make_parsed_doc(paragraphs)
        matches = detector.detect_matches(doc)

        numbering_matches = [m for m in matches if m.pattern_type == "numbering"]
        assert len(numbering_matches) >= 1
