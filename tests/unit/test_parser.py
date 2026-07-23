"""Testes unitários para o DocumentParser.

Testa a extração de parágrafos, estilos, runs, propriedades, headings,
validação de formato e tratamento de arquivos corrompidos.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from integratese.exceptions import DocumentParseError
from integratese.parser.document_parser import DocumentParser


@pytest.fixture
def parser() -> DocumentParser:
    """Instância do DocumentParser para testes."""
    return DocumentParser()


@pytest.fixture
def simple_docx(tmp_path: Path) -> Path:
    """Cria um .docx simples com parágrafos para testes."""
    doc = Document()
    doc.add_paragraph("Primeiro parágrafo de texto normal.")
    doc.add_paragraph("Segundo parágrafo com mais conteúdo.")

    filepath = tmp_path / "simple.docx"
    doc.save(str(filepath))
    return filepath


@pytest.fixture
def styled_docx(tmp_path: Path) -> Path:
    """Cria um .docx com estilos variados, headings e formatação."""
    doc = Document()

    # Heading 1
    doc.add_heading("Introdução", level=1)

    # Parágrafo com formatação
    para = doc.add_paragraph()
    run = para.add_run("Texto em negrito")
    run.bold = True
    run2 = para.add_run(" e texto em itálico")
    run2.italic = True
    run3 = para.add_run(" com fonte específica.")
    run3.font.name = "Times New Roman"
    run3.font.size = Pt(14)

    # Heading 2
    doc.add_heading("Metodologia", level=2)

    # Parágrafo com propriedades
    para2 = doc.add_paragraph("Parágrafo justificado com recuo.")
    para2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    para2.paragraph_format.first_line_indent = Cm(1.25)
    para2.paragraph_format.space_before = Pt(6)
    para2.paragraph_format.space_after = Pt(6)

    # Heading 3
    doc.add_heading("Coleta de Dados", level=3)

    # Heading 4
    doc.add_heading("Instrumentos", level=4)

    # Parágrafo normal
    doc.add_paragraph("Texto final do documento.")

    filepath = tmp_path / "styled.docx"
    doc.save(str(filepath))
    return filepath


@pytest.fixture
def corrupted_file(tmp_path: Path) -> Path:
    """Cria um arquivo com extensão .docx mas conteúdo inválido."""
    filepath = tmp_path / "corrupted.docx"
    filepath.write_text("isto não é um arquivo docx válido")
    return filepath


@pytest.fixture
def pdf_file(tmp_path: Path) -> Path:
    """Cria um arquivo .pdf para teste de rejeição de formato."""
    filepath = tmp_path / "document.pdf"
    filepath.write_text("%PDF-1.4 fake content")
    return filepath


@pytest.fixture
def txt_file(tmp_path: Path) -> Path:
    """Cria um arquivo .txt para teste de rejeição de formato."""
    filepath = tmp_path / "document.txt"
    filepath.write_text("conteúdo de texto simples")
    return filepath


class TestDocumentParserValidation:
    """Testes de validação de formato e caminho."""

    def test_rejects_pdf_file(self, parser: DocumentParser, pdf_file: Path) -> None:
        """Rejeita arquivo .pdf com mensagem descritiva."""
        with pytest.raises(DocumentParseError) as exc_info:
            parser.parse(pdf_file)

        assert ".pdf" in str(exc_info.value)
        assert ".docx" in str(exc_info.value)

    def test_rejects_txt_file(self, parser: DocumentParser, txt_file: Path) -> None:
        """Rejeita arquivo .txt com mensagem descritiva."""
        with pytest.raises(DocumentParseError) as exc_info:
            parser.parse(txt_file)

        assert ".txt" in str(exc_info.value)

    def test_rejects_nonexistent_file(self, parser: DocumentParser, tmp_path: Path) -> None:
        """Rejeita arquivo que não existe."""
        fake_path = tmp_path / "nao_existe.docx"
        with pytest.raises(DocumentParseError) as exc_info:
            parser.parse(fake_path)

        assert "não encontrado" in str(exc_info.value).lower() or "encontrado" in str(exc_info.value).lower()

    def test_handles_corrupted_file(self, parser: DocumentParser, corrupted_file: Path) -> None:
        """Trata arquivo corrompido sem crash, reportando erro."""
        with pytest.raises(DocumentParseError) as exc_info:
            parser.parse(corrupted_file)

        assert "corrompido" in str(exc_info.value).lower() or "válido" in str(exc_info.value).lower()

    def test_error_has_severity(self, parser: DocumentParser, pdf_file: Path) -> None:
        """Erros de validação têm severidade correta."""
        with pytest.raises(DocumentParseError) as exc_info:
            parser.parse(pdf_file)

        assert exc_info.value.severity == "error"

    def test_error_has_suggestion(self, parser: DocumentParser, pdf_file: Path) -> None:
        """Erros incluem sugestão de correção."""
        with pytest.raises(DocumentParseError) as exc_info:
            parser.parse(pdf_file)

        assert exc_info.value.suggestion is not None


class TestDocumentParserBasicParsing:
    """Testes de parsing básico de documentos válidos."""

    def test_parses_simple_document(self, parser: DocumentParser, simple_docx: Path) -> None:
        """Parse documento simples retorna ParsedDocument."""
        result = parser.parse(simple_docx)

        assert result.path == simple_docx
        assert len(result.paragraphs) == 2

    def test_extracts_paragraph_text(self, parser: DocumentParser, simple_docx: Path) -> None:
        """Extrai texto dos parágrafos corretamente."""
        result = parser.parse(simple_docx)

        assert result.paragraphs[0].text == "Primeiro parágrafo de texto normal."
        assert result.paragraphs[1].text == "Segundo parágrafo com mais conteúdo."

    def test_extracts_paragraph_style_name(self, parser: DocumentParser, simple_docx: Path) -> None:
        """Extrai o nome do estilo de cada parágrafo."""
        result = parser.parse(simple_docx)

        # Parágrafos normais devem ter estilo "Normal"
        assert result.paragraphs[0].style_name == "Normal"

    def test_paragraphs_have_xml_element(self, parser: DocumentParser, simple_docx: Path) -> None:
        """Parágrafos mantêm referência ao elemento XML original."""
        result = parser.parse(simple_docx)

        for para in result.paragraphs:
            assert para.xml_element is not None

    def test_returns_empty_lists_for_unextracted_elements(
        self, parser: DocumentParser, simple_docx: Path
    ) -> None:
        """Campos não extraídos (zotero, images, etc.) são listas vazias."""
        result = parser.parse(simple_docx)

        assert result.zotero_fields == []
        assert result.images == []
        assert result.equations == []
        assert result.footnotes == []


class TestDocumentParserRuns:
    """Testes de extração de runs com formatação."""

    def test_extracts_runs_from_paragraph(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Extrai runs com formatação individual."""
        result = parser.parse(styled_docx)

        # O segundo parágrafo (índice 1) tem runs com bold, italic e fonte
        para = result.paragraphs[1]
        assert len(para.runs) == 3

    def test_run_bold_property(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Detecta propriedade bold nos runs."""
        result = parser.parse(styled_docx)
        para = result.paragraphs[1]

        assert para.runs[0].bold is True
        assert para.runs[0].text == "Texto em negrito"

    def test_run_italic_property(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Detecta propriedade italic nos runs."""
        result = parser.parse(styled_docx)
        para = result.paragraphs[1]

        assert para.runs[1].italic is True
        assert para.runs[1].text == " e texto em itálico"

    def test_run_font_name(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Extrai nome da fonte dos runs."""
        result = parser.parse(styled_docx)
        para = result.paragraphs[1]

        assert para.runs[2].font_name == "Times New Roman"

    def test_run_font_size(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Extrai tamanho da fonte dos runs."""
        result = parser.parse(styled_docx)
        para = result.paragraphs[1]

        assert para.runs[2].font_size == 14.0

    def test_run_has_xml_element(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Runs mantêm referência ao elemento XML original."""
        result = parser.parse(styled_docx)
        para = result.paragraphs[1]

        for run in para.runs:
            assert run.xml_element is not None


class TestDocumentParserProperties:
    """Testes de extração de propriedades de parágrafos."""

    def test_extracts_alignment(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Extrai alinhamento do parágrafo."""
        result = parser.parse(styled_docx)

        # Parágrafo com alignment justify (índice 3, após heading 2)
        para = result.paragraphs[3]
        assert para.properties.alignment == "justify"

    def test_extracts_first_line_indent(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Extrai recuo de primeira linha em cm."""
        result = parser.parse(styled_docx)

        para = result.paragraphs[3]
        assert para.properties.first_line_indent is not None
        assert abs(para.properties.first_line_indent - 1.25) < 0.01

    def test_extracts_spacing_before(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Extrai espaçamento antes do parágrafo em pt."""
        result = parser.parse(styled_docx)

        para = result.paragraphs[3]
        assert para.properties.spacing_before == 6.0

    def test_extracts_spacing_after(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Extrai espaçamento depois do parágrafo em pt."""
        result = parser.parse(styled_docx)

        para = result.paragraphs[3]
        assert para.properties.spacing_after == 6.0

    def test_default_properties_for_unformatted_paragraph(
        self, parser: DocumentParser, simple_docx: Path
    ) -> None:
        """Parágrafos sem formatação explícita têm defaults razoáveis."""
        result = parser.parse(simple_docx)

        para = result.paragraphs[0]
        assert para.properties.alignment in ("left", "justify")
        assert para.properties.spacing_before >= 0.0
        assert para.properties.spacing_after >= 0.0
        assert para.properties.line_spacing >= 1.0


class TestDocumentParserHeadings:
    """Testes de detecção de headings."""

    def test_detects_heading_1(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Detecta Heading 1 pelo estilo."""
        result = parser.parse(styled_docx)

        h1_headings = [h for h in result.headings if h.level == 1]
        assert len(h1_headings) == 1
        assert h1_headings[0].text == "Introdução"

    def test_detects_heading_2(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Detecta Heading 2 pelo estilo."""
        result = parser.parse(styled_docx)

        h2_headings = [h for h in result.headings if h.level == 2]
        assert len(h2_headings) == 1
        assert h2_headings[0].text == "Metodologia"

    def test_detects_heading_3(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Detecta Heading 3 pelo estilo."""
        result = parser.parse(styled_docx)

        h3_headings = [h for h in result.headings if h.level == 3]
        assert len(h3_headings) == 1
        assert h3_headings[0].text == "Coleta de Dados"

    def test_detects_heading_4(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Detecta Heading 4 pelo estilo."""
        result = parser.parse(styled_docx)

        h4_headings = [h for h in result.headings if h.level == 4]
        assert len(h4_headings) == 1
        assert h4_headings[0].text == "Instrumentos"

    def test_heading_has_paragraph_index(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Headings têm índice correto do parágrafo."""
        result = parser.parse(styled_docx)

        # Heading 1 deve ser o primeiro parágrafo (índice 0)
        h1 = next(h for h in result.headings if h.level == 1)
        assert h1.paragraph_index == 0

    def test_heading_has_style_name(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Headings preservam o nome do estilo."""
        result = parser.parse(styled_docx)

        h1 = next(h for h in result.headings if h.level == 1)
        assert "Heading" in h1.style_name

    def test_no_headings_in_plain_document(self, parser: DocumentParser, simple_docx: Path) -> None:
        """Documento sem headings retorna lista vazia."""
        result = parser.parse(simple_docx)

        assert result.headings == []


class TestDocumentParserStyles:
    """Testes de extração de estilos do documento."""

    def test_extracts_styles_dict(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Extrai dicionário de estilos do documento."""
        result = parser.parse(styled_docx)

        assert isinstance(result.styles, dict)
        assert len(result.styles) > 0

    def test_style_has_name(self, parser: DocumentParser, styled_docx: Path) -> None:
        """Estilos extraídos têm nome."""
        result = parser.parse(styled_docx)

        for name, style in result.styles.items():
            assert style.name == name


class TestDocumentParserMultiple:
    """Testes de parsing de múltiplos documentos."""

    def test_parses_multiple_documents(
        self, parser: DocumentParser, simple_docx: Path, styled_docx: Path
    ) -> None:
        """Parse múltiplos documentos com sucesso."""
        results = parser.parse_multiple([simple_docx, styled_docx])

        assert len(results) == 2

    def test_rejects_empty_list(self, parser: DocumentParser) -> None:
        """Rejeita lista vazia de documentos."""
        with pytest.raises(DocumentParseError) as exc_info:
            parser.parse_multiple([])

        assert exc_info.value.severity == "fatal"

    def test_rejects_too_many_documents(self, parser: DocumentParser, tmp_path: Path) -> None:
        """Rejeita mais de 10 documentos."""
        paths = [tmp_path / f"doc{i}.docx" for i in range(11)]
        with pytest.raises(DocumentParseError) as exc_info:
            parser.parse_multiple(paths)

        assert exc_info.value.severity == "fatal"
        assert "10" in str(exc_info.value)

    def test_continues_on_individual_failure(
        self, parser: DocumentParser, simple_docx: Path, corrupted_file: Path
    ) -> None:
        """Continua processando se um arquivo falha."""
        results = parser.parse_multiple([simple_docx, corrupted_file])

        # Deve retornar apenas o documento válido
        assert len(results) == 1
        assert results[0].path == simple_docx

    def test_fatal_error_when_all_fail(
        self, parser: DocumentParser, corrupted_file: Path, pdf_file: Path
    ) -> None:
        """Erro fatal quando todos os arquivos falham."""
        with pytest.raises(DocumentParseError) as exc_info:
            parser.parse_multiple([corrupted_file, pdf_file])

        assert exc_info.value.severity == "fatal"
