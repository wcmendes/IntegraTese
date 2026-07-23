"""Testes unitários para o StyleDetector.

Testa a detecção de hierarquia de seções via estilos de heading
e a classificação do tipo de documento (article, introduction,
conclusion, unknown).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document

from integratese.detector.style_detector import DocumentStructure, StyleDetector
from integratese.models.document import Heading, Paragraph, ParagraphProperties, ParsedDocument, Run


@pytest.fixture
def detector() -> StyleDetector:
    """Instância do StyleDetector para testes."""
    return StyleDetector()


def _make_paragraph(text: str, style_name: str = "Normal") -> Paragraph:
    """Cria um Paragraph simples para testes."""
    return Paragraph(
        text=text,
        style_name=style_name,
        runs=[Run(text=text, bold=False, italic=False, font_name=None, font_size=None, xml_element=None)],
        xml_element=None,
        properties=ParagraphProperties(
            alignment="left",
            spacing_before=0.0,
            spacing_after=0.0,
            line_spacing=1.0,
        ),
    )


def _make_parsed_doc(
    paragraphs: list[Paragraph],
    headings: list[Heading],
) -> ParsedDocument:
    """Cria um ParsedDocument para testes."""
    return ParsedDocument(
        path=Path("test.docx"),
        paragraphs=paragraphs,
        headings=headings,
    )


class TestStyleDetectorEmptyDocument:
    """Testes para documentos sem headings."""

    def test_empty_document_returns_unknown(self, detector: StyleDetector) -> None:
        """Documento sem headings é classificado como unknown."""
        doc = _make_parsed_doc(
            paragraphs=[_make_paragraph("Texto simples.")],
            headings=[],
        )
        result = detector.detect(doc)

        assert result.detected_type == "unknown"
        assert result.sections == []
        assert result.confidence == 0.0

    def test_empty_paragraphs_and_headings(self, detector: StyleDetector) -> None:
        """Documento totalmente vazio retorna unknown."""
        doc = _make_parsed_doc(paragraphs=[], headings=[])
        result = detector.detect(doc)

        assert result.detected_type == "unknown"
        assert result.sections == []


class TestStyleDetectorHierarchy:
    """Testes para detecção de hierarquia via Heading styles."""

    def test_single_heading_1_creates_section(self, detector: StyleDetector) -> None:
        """Um Heading 1 isolado cria uma seção de topo."""
        paragraphs = [
            _make_paragraph("Introdução", "Heading 1"),
            _make_paragraph("Texto do corpo."),
        ]
        headings = [Heading(text="Introdução", level=1, paragraph_index=0, style_name="Heading 1")]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)

        assert len(result.sections) == 1
        assert result.sections[0].title == "Introdução"
        assert result.sections[0].level == 1

    def test_heading_2_nested_under_heading_1(self, detector: StyleDetector) -> None:
        """Heading 2 é aninhado como subseção de Heading 1 anterior."""
        paragraphs = [
            _make_paragraph("Cap 1", "Heading 1"),
            _make_paragraph("Texto cap 1."),
            _make_paragraph("Seção 1.1", "Heading 2"),
            _make_paragraph("Texto seção 1.1."),
        ]
        headings = [
            Heading(text="Cap 1", level=1, paragraph_index=0, style_name="Heading 1"),
            Heading(text="Seção 1.1", level=2, paragraph_index=2, style_name="Heading 2"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)

        assert len(result.sections) == 1
        assert result.sections[0].title == "Cap 1"
        assert len(result.sections[0].subsections) == 1
        assert result.sections[0].subsections[0].title == "Seção 1.1"
        assert result.sections[0].subsections[0].level == 2

    def test_heading_3_nested_under_heading_2(self, detector: StyleDetector) -> None:
        """Heading 3 é aninhado como subseção de Heading 2 anterior."""
        paragraphs = [
            _make_paragraph("Cap 1", "Heading 1"),
            _make_paragraph("Seção 1.1", "Heading 2"),
            _make_paragraph("Subseção 1.1.1", "Heading 3"),
            _make_paragraph("Texto subseção."),
        ]
        headings = [
            Heading(text="Cap 1", level=1, paragraph_index=0, style_name="Heading 1"),
            Heading(text="Seção 1.1", level=2, paragraph_index=1, style_name="Heading 2"),
            Heading(text="Subseção 1.1.1", level=3, paragraph_index=2, style_name="Heading 3"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)

        assert len(result.sections) == 1
        h1 = result.sections[0]
        assert len(h1.subsections) == 1
        h2 = h1.subsections[0]
        assert len(h2.subsections) == 1
        h3 = h2.subsections[0]
        assert h3.title == "Subseção 1.1.1"
        assert h3.level == 3

    def test_multiple_heading_1_creates_multiple_top_sections(self, detector: StyleDetector) -> None:
        """Múltiplos Heading 1 criam seções de topo independentes."""
        paragraphs = [
            _make_paragraph("Cap 1", "Heading 1"),
            _make_paragraph("Texto cap 1."),
            _make_paragraph("Cap 2", "Heading 1"),
            _make_paragraph("Texto cap 2."),
        ]
        headings = [
            Heading(text="Cap 1", level=1, paragraph_index=0, style_name="Heading 1"),
            Heading(text="Cap 2", level=1, paragraph_index=2, style_name="Heading 1"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)

        assert len(result.sections) == 2
        assert result.sections[0].title == "Cap 1"
        assert result.sections[1].title == "Cap 2"

    def test_heading_2_without_heading_1_becomes_top_level(self, detector: StyleDetector) -> None:
        """Heading 2 sem Heading 1 anterior vira seção de topo."""
        paragraphs = [
            _make_paragraph("Seção Órfã", "Heading 2"),
            _make_paragraph("Texto."),
        ]
        headings = [
            Heading(text="Seção Órfã", level=2, paragraph_index=0, style_name="Heading 2"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)

        assert len(result.sections) == 1
        assert result.sections[0].title == "Seção Órfã"

    def test_section_contains_correct_paragraphs(self, detector: StyleDetector) -> None:
        """Seções contêm apenas os parágrafos entre headings."""
        paragraphs = [
            _make_paragraph("Cap 1", "Heading 1"),
            _make_paragraph("Parágrafo A."),
            _make_paragraph("Parágrafo B."),
            _make_paragraph("Cap 2", "Heading 1"),
            _make_paragraph("Parágrafo C."),
        ]
        headings = [
            Heading(text="Cap 1", level=1, paragraph_index=0, style_name="Heading 1"),
            Heading(text="Cap 2", level=1, paragraph_index=3, style_name="Heading 1"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)

        # Cap 1 deve ter parágrafos A e B (índices 1, 2)
        assert len(result.sections[0].paragraphs) == 2
        assert result.sections[0].paragraphs[0].text == "Parágrafo A."
        assert result.sections[0].paragraphs[1].text == "Parágrafo B."

        # Cap 2 deve ter parágrafo C (índice 4)
        assert len(result.sections[1].paragraphs) == 1
        assert result.sections[1].paragraphs[0].text == "Parágrafo C."

    def test_complex_hierarchy(self, detector: StyleDetector) -> None:
        """Testa hierarquia complexa com múltiplos níveis."""
        paragraphs = [
            _make_paragraph("Introdução", "Heading 1"),
            _make_paragraph("Texto intro."),
            _make_paragraph("Contexto", "Heading 2"),
            _make_paragraph("Texto contexto."),
            _make_paragraph("Objetivos", "Heading 2"),
            _make_paragraph("Texto obj."),
            _make_paragraph("Objetivo Geral", "Heading 3"),
            _make_paragraph("Texto obj geral."),
            _make_paragraph("Metodologia", "Heading 1"),
            _make_paragraph("Texto metod."),
        ]
        headings = [
            Heading(text="Introdução", level=1, paragraph_index=0, style_name="Heading 1"),
            Heading(text="Contexto", level=2, paragraph_index=2, style_name="Heading 2"),
            Heading(text="Objetivos", level=2, paragraph_index=4, style_name="Heading 2"),
            Heading(text="Objetivo Geral", level=3, paragraph_index=6, style_name="Heading 3"),
            Heading(text="Metodologia", level=1, paragraph_index=8, style_name="Heading 1"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)

        # 2 seções de topo
        assert len(result.sections) == 2
        intro = result.sections[0]
        metod = result.sections[1]

        assert intro.title == "Introdução"
        assert metod.title == "Metodologia"

        # Introdução tem 2 subseções
        assert len(intro.subsections) == 2
        assert intro.subsections[0].title == "Contexto"
        assert intro.subsections[1].title == "Objetivos"

        # Objetivos tem 1 subseção
        assert len(intro.subsections[1].subsections) == 1
        assert intro.subsections[1].subsections[0].title == "Objetivo Geral"


class TestStyleDetectorClassification:
    """Testes para classificação do tipo de documento."""

    def test_article_with_typical_sections(self, detector: StyleDetector) -> None:
        """Documento com seções típicas de artigo é classificado como article."""
        paragraphs = [
            _make_paragraph("Resumo", "Heading 1"),
            _make_paragraph("Introdução", "Heading 1"),
            _make_paragraph("Referencial Teórico", "Heading 1"),
            _make_paragraph("Metodologia", "Heading 1"),
            _make_paragraph("Resultados", "Heading 1"),
            _make_paragraph("Conclusão", "Heading 1"),
            _make_paragraph("Referências", "Heading 1"),
        ]
        headings = [
            Heading(text="Resumo", level=1, paragraph_index=0, style_name="Heading 1"),
            Heading(text="Introdução", level=1, paragraph_index=1, style_name="Heading 1"),
            Heading(text="Referencial Teórico", level=1, paragraph_index=2, style_name="Heading 1"),
            Heading(text="Metodologia", level=1, paragraph_index=3, style_name="Heading 1"),
            Heading(text="Resultados", level=1, paragraph_index=4, style_name="Heading 1"),
            Heading(text="Conclusão", level=1, paragraph_index=5, style_name="Heading 1"),
            Heading(text="Referências", level=1, paragraph_index=6, style_name="Heading 1"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)
        assert result.detected_type == "article"

    def test_introduction_general(self, detector: StyleDetector) -> None:
        """Documento com apenas 'Introdução Geral' é classificado como introduction."""
        paragraphs = [
            _make_paragraph("Introdução Geral", "Heading 1"),
            _make_paragraph("Texto da introdução geral."),
        ]
        headings = [
            Heading(text="Introdução Geral", level=1, paragraph_index=0, style_name="Heading 1"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)
        assert result.detected_type == "introduction"

    def test_introduction_simple(self, detector: StyleDetector) -> None:
        """Documento com apenas 'Introdução' (sem seções de artigo) é introduction."""
        paragraphs = [
            _make_paragraph("Introdução", "Heading 1"),
            _make_paragraph("Texto da introdução."),
        ]
        headings = [
            Heading(text="Introdução", level=1, paragraph_index=0, style_name="Heading 1"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)
        assert result.detected_type == "introduction"

    def test_conclusion_general(self, detector: StyleDetector) -> None:
        """Documento com 'Conclusão Geral' é classificado como conclusion."""
        paragraphs = [
            _make_paragraph("Conclusão Geral", "Heading 1"),
            _make_paragraph("Texto da conclusão."),
        ]
        headings = [
            Heading(text="Conclusão Geral", level=1, paragraph_index=0, style_name="Heading 1"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)
        assert result.detected_type == "conclusion"

    def test_conclusions_general_plural(self, detector: StyleDetector) -> None:
        """Documento com 'Conclusões Gerais' é classificado como conclusion."""
        paragraphs = [
            _make_paragraph("Conclusões Gerais", "Heading 1"),
            _make_paragraph("Texto."),
        ]
        headings = [
            Heading(text="Conclusões Gerais", level=1, paragraph_index=0, style_name="Heading 1"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)
        assert result.detected_type == "conclusion"

    def test_consideracoes_finais_gerais(self, detector: StyleDetector) -> None:
        """Documento com 'Considerações Finais Gerais' é conclusion."""
        paragraphs = [
            _make_paragraph("Considerações Finais Gerais", "Heading 1"),
            _make_paragraph("Texto."),
        ]
        headings = [
            Heading(text="Considerações Finais Gerais", level=1, paragraph_index=0, style_name="Heading 1"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)
        assert result.detected_type == "conclusion"

    def test_unknown_document_with_arbitrary_headings(self, detector: StyleDetector) -> None:
        """Documento com headings não reconhecíveis é unknown."""
        paragraphs = [
            _make_paragraph("Capítulo Alpha", "Heading 1"),
            _make_paragraph("Seção Beta", "Heading 2"),
        ]
        headings = [
            Heading(text="Capítulo Alpha", level=1, paragraph_index=0, style_name="Heading 1"),
            Heading(text="Seção Beta", level=2, paragraph_index=1, style_name="Heading 2"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)
        assert result.detected_type == "unknown"

    def test_no_headings_is_unknown(self, detector: StyleDetector) -> None:
        """Documento sem headings reconhecíveis é classificado como unknown."""
        doc = _make_parsed_doc(
            paragraphs=[_make_paragraph("Apenas texto sem estrutura.")],
            headings=[],
        )
        result = detector.detect(doc)
        assert result.detected_type == "unknown"

    def test_article_needs_minimum_sections(self, detector: StyleDetector) -> None:
        """Artigo precisa de pelo menos 3 seções típicas para ser classificado."""
        paragraphs = [
            _make_paragraph("Introdução", "Heading 1"),
            _make_paragraph("Metodologia", "Heading 1"),
        ]
        headings = [
            Heading(text="Introdução", level=1, paragraph_index=0, style_name="Heading 1"),
            Heading(text="Metodologia", level=1, paragraph_index=1, style_name="Heading 1"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)
        # Com apenas 2 seções típicas, não deve ser classificado como article
        assert result.detected_type != "article"

    def test_article_with_mixed_levels(self, detector: StyleDetector) -> None:
        """Artigo com seções em diferentes níveis é detectado corretamente."""
        paragraphs = [
            _make_paragraph("Introdução", "Heading 1"),
            _make_paragraph("Objetivos", "Heading 2"),
            _make_paragraph("Metodologia", "Heading 1"),
            _make_paragraph("Coleta de Dados", "Heading 2"),
            _make_paragraph("Resultados", "Heading 1"),
            _make_paragraph("Discussão", "Heading 1"),
            _make_paragraph("Referências", "Heading 1"),
        ]
        headings = [
            Heading(text="Introdução", level=1, paragraph_index=0, style_name="Heading 1"),
            Heading(text="Objetivos", level=2, paragraph_index=1, style_name="Heading 2"),
            Heading(text="Metodologia", level=1, paragraph_index=2, style_name="Heading 1"),
            Heading(text="Coleta de Dados", level=2, paragraph_index=3, style_name="Heading 2"),
            Heading(text="Resultados", level=1, paragraph_index=4, style_name="Heading 1"),
            Heading(text="Discussão", level=1, paragraph_index=5, style_name="Heading 1"),
            Heading(text="Referências", level=1, paragraph_index=6, style_name="Heading 1"),
        ]
        doc = _make_parsed_doc(paragraphs, headings)

        result = detector.detect(doc)
        assert result.detected_type == "article"


class TestStyleDetectorWithRealDocx:
    """Testes de integração com documentos .docx reais criados em memória."""

    def test_detect_from_real_docx(self, detector: StyleDetector, tmp_path: Path) -> None:
        """Testa detecção com documento .docx real criado por python-docx."""
        from integratese.parser.document_parser import DocumentParser

        doc = Document()
        doc.add_heading("Introdução", level=1)
        doc.add_paragraph("Texto da introdução.")
        doc.add_heading("Referencial Teórico", level=1)
        doc.add_paragraph("Texto do referencial.")
        doc.add_heading("Metodologia", level=1)
        doc.add_heading("Amostra", level=2)
        doc.add_paragraph("Descrição da amostra.")
        doc.add_heading("Resultados", level=1)
        doc.add_paragraph("Texto dos resultados.")
        doc.add_heading("Referências", level=1)

        filepath = tmp_path / "artigo.docx"
        doc.save(str(filepath))

        parser = DocumentParser()
        parsed = parser.parse(filepath)
        result = detector.detect(parsed)

        assert result.detected_type == "article"
        assert len(result.sections) >= 4

    def test_detect_introduction_from_real_docx(self, detector: StyleDetector, tmp_path: Path) -> None:
        """Detecta introdução geral a partir de .docx real."""
        from integratese.parser.document_parser import DocumentParser

        doc = Document()
        doc.add_heading("Introdução Geral", level=1)
        doc.add_paragraph("Esta tese aborda temas relevantes...")
        doc.add_paragraph("O objetivo principal é investigar...")

        filepath = tmp_path / "introducao.docx"
        doc.save(str(filepath))

        parser = DocumentParser()
        parsed = parser.parse(filepath)
        result = detector.detect(parsed)

        assert result.detected_type == "introduction"

    def test_detect_no_headings_from_real_docx(self, detector: StyleDetector, tmp_path: Path) -> None:
        """Documento sem headings retorna unknown."""
        from integratese.parser.document_parser import DocumentParser

        doc = Document()
        doc.add_paragraph("Primeiro parágrafo sem heading.")
        doc.add_paragraph("Segundo parágrafo sem heading.")

        filepath = tmp_path / "sem_headings.docx"
        doc.save(str(filepath))

        parser = DocumentParser()
        parsed = parser.parse(filepath)
        result = detector.detect(parsed)

        assert result.detected_type == "unknown"
        assert result.sections == []


class TestDocumentStructureDataclass:
    """Testes para a dataclass DocumentStructure."""

    def test_default_values(self) -> None:
        """DocumentStructure tem valores padrão corretos."""
        ds = DocumentStructure()
        assert ds.sections == []
        assert ds.detected_type == "unknown"
        assert ds.confidence == 0.0
        assert ds.source_path == ""

    def test_custom_values(self) -> None:
        """DocumentStructure aceita valores customizados."""
        ds = DocumentStructure(
            sections=[],
            detected_type="article",
            confidence=0.85,
            source_path="test.docx",
        )
        assert ds.detected_type == "article"
        assert ds.confidence == 0.85
        assert ds.source_path == "test.docx"
