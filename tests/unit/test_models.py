"""Testes unitários para os modelos de dados do IntegraTese."""

from __future__ import annotations

from pathlib import Path

import pytest

from integratese.models import (
    ArticleContent,
    ArticleMapping,
    BancaMember,
    DocumentRef,
    DocumentStatistics,
    EmbeddedImage,
    Equation,
    Footnote,
    Heading,
    Metadata,
    Paragraph,
    ParagraphProperties,
    Run,
    Section,
    TemplateConfig,
    ThesisMapping,
    ValidationIssue,
    ValidationReport,
    ZoteroField,
)


# ---------------------------------------------------------------------------
# Tests: Run
# ---------------------------------------------------------------------------
class TestRun:
    def test_create_basic_run(self):
        run = Run(
            text="Hello",
            bold=True,
            italic=False,
            font_name="Arial",
            font_size=12.0,
            xml_element=None,
        )
        assert run.text == "Hello"
        assert run.bold is True
        assert run.italic is False
        assert run.font_name == "Arial"
        assert run.font_size == 12.0

    def test_run_with_none_font(self):
        run = Run(
            text="text",
            bold=False,
            italic=True,
            font_name=None,
            font_size=None,
            xml_element=None,
        )
        assert run.font_name is None
        assert run.font_size is None


# ---------------------------------------------------------------------------
# Tests: ParagraphProperties
# ---------------------------------------------------------------------------
class TestParagraphProperties:
    def test_create_with_defaults(self):
        props = ParagraphProperties(
            alignment="justify",
            spacing_before=6.0,
            spacing_after=6.0,
            line_spacing=2.0,
        )
        assert props.alignment == "justify"
        assert props.first_line_indent is None
        assert props.left_indent is None

    def test_create_with_all_fields(self):
        props = ParagraphProperties(
            alignment="left",
            spacing_before=24.0,
            spacing_after=24.0,
            line_spacing=1.0,
            first_line_indent=1.25,
            left_indent=0.0,
        )
        assert props.first_line_indent == 1.25
        assert props.left_indent == 0.0


# ---------------------------------------------------------------------------
# Tests: Paragraph
# ---------------------------------------------------------------------------
class TestParagraph:
    def test_create_paragraph(self):
        run = Run(text="Test", bold=False, italic=False, font_name="Arial", font_size=12.0, xml_element=None)
        props = ParagraphProperties(alignment="justify", spacing_before=6.0, spacing_after=6.0, line_spacing=2.0)
        para = Paragraph(text="Test", style_name="Normal", runs=[run], xml_element=None, properties=props)
        assert para.text == "Test"
        assert para.style_name == "Normal"
        assert len(para.runs) == 1
        assert para.properties.alignment == "justify"


# ---------------------------------------------------------------------------
# Tests: Heading
# ---------------------------------------------------------------------------
class TestHeading:
    def test_create_heading(self):
        h = Heading(text="INTRODUÇÃO", level=1, paragraph_index=5, style_name="Heading 1")
        assert h.text == "INTRODUÇÃO"
        assert h.level == 1
        assert h.paragraph_index == 5

    def test_heading_levels(self):
        for level in range(1, 5):
            h = Heading(text=f"Title L{level}", level=level, paragraph_index=0, style_name=f"Heading {level}")
            assert h.level == level


# ---------------------------------------------------------------------------
# Tests: ZoteroField
# ---------------------------------------------------------------------------
class TestZoteroField:
    def test_create_citation_field(self):
        zf = ZoteroField(
            field_type="citation",
            code="ADDIN ZOTERO_ITEM CSL_CITATION {...}",
            result="(Silva, 2023)",
            xml_element=None,
            paragraph_index=10,
            source_document=Path("artigo1.docx"),
        )
        assert zf.field_type == "citation"
        assert "ZOTERO" in zf.code
        assert zf.result == "(Silva, 2023)"

    def test_create_bibliography_field(self):
        zf = ZoteroField(
            field_type="bibliography",
            code="ADDIN ZOTERO_BIBL {...}",
            result="Silva, J. (2023). Título...",
            xml_element=None,
            paragraph_index=100,
            source_document=Path("artigo1.docx"),
        )
        assert zf.field_type == "bibliography"


# ---------------------------------------------------------------------------
# Tests: EmbeddedImage
# ---------------------------------------------------------------------------
class TestEmbeddedImage:
    def test_create_image(self):
        img = EmbeddedImage(
            rel_id="rId5",
            content_type="image/png",
            data=b"\x89PNG\r\n",
            width_emu=914400,
            height_emu=457200,
            dpi_x=300,
            dpi_y=300,
            paragraph_index=20,
            description="Figura 1",
        )
        assert img.content_type == "image/png"
        assert img.width_emu == 914400
        assert img.dpi_x == 300

    def test_image_without_dpi(self):
        img = EmbeddedImage(
            rel_id="rId6",
            content_type="image/jpeg",
            data=b"\xff\xd8",
            width_emu=100000,
            height_emu=100000,
            dpi_x=None,
            dpi_y=None,
            paragraph_index=25,
        )
        assert img.dpi_x is None
        assert img.description is None


# ---------------------------------------------------------------------------
# Tests: Equation
# ---------------------------------------------------------------------------
class TestEquation:
    def test_create_equation(self):
        eq = Equation(
            equation_type="omml",
            xml_element=None,
            paragraph_index=30,
            number="(1)",
        )
        assert eq.equation_type == "omml"
        assert eq.number == "(1)"

    def test_equation_without_number(self):
        eq = Equation(
            equation_type="ole",
            xml_element=None,
            paragraph_index=31,
        )
        assert eq.number is None


# ---------------------------------------------------------------------------
# Tests: Footnote
# ---------------------------------------------------------------------------
class TestFootnote:
    def test_create_footnote(self):
        run = Run(text="Nota explicativa.", bold=False, italic=False, font_name="Arial", font_size=10.0, xml_element=None)
        fn = Footnote(footnote_id=1, text="Nota explicativa.", runs=[run], reference_paragraph_index=15)
        assert fn.footnote_id == 1
        assert fn.text == "Nota explicativa."
        assert len(fn.runs) == 1


# ---------------------------------------------------------------------------
# Tests: Section
# ---------------------------------------------------------------------------
class TestSection:
    def test_create_section(self):
        sec = Section(title="Metodologia", level=2, paragraphs=[], subsections=[], start_index=10, end_index=25)
        assert sec.title == "Metodologia"
        assert sec.level == 2
        assert sec.start_index == 10
        assert sec.end_index == 25

    def test_nested_sections(self):
        sub = Section(title="Sub", level=3, paragraphs=[], subsections=[], start_index=12, end_index=15)
        parent = Section(title="Parent", level=2, paragraphs=[], subsections=[sub], start_index=10, end_index=20)
        assert len(parent.subsections) == 1
        assert parent.subsections[0].title == "Sub"


# ---------------------------------------------------------------------------
# Tests: ArticleContent
# ---------------------------------------------------------------------------
class TestArticleContent:
    def test_create_minimal_article(self):
        article = ArticleContent(title="Artigo sobre Governança")
        assert article.title == "Artigo sobre Governança"
        assert article.resumo is None
        assert article.sections == []
        assert article.figures == []
        assert article.zotero_fields == []

    def test_article_with_content(self):
        article = ArticleContent(
            title="Artigo Completo",
            resumo="Este artigo analisa...",
            palavras_chave=["contabilidade", "finanças"],
        )
        assert article.resumo == "Este artigo analisa..."
        assert len(article.palavras_chave) == 2


# ---------------------------------------------------------------------------
# Tests: BancaMember
# ---------------------------------------------------------------------------
class TestBancaMember:
    def test_create_member(self):
        m = BancaMember(nome="Prof. Dr. João", titulacao="Doutor", instituicao="FUCAPE")
        assert m.nome == "Prof. Dr. João"
        assert m.titulacao == "Doutor"
        assert m.instituicao == "FUCAPE"


# ---------------------------------------------------------------------------
# Tests: Metadata
# ---------------------------------------------------------------------------
class TestMetadata:
    @pytest.fixture
    def valid_metadata(self) -> Metadata:
        return Metadata(
            autor="João da Silva",
            titulo="Uma Tese de Exemplo",
            orientador="Prof. Dr. Maria Souza",
            programa="Doutorado em Ciências Contábeis",
            unidade="FUCAPE Business School",
            cidade="Vitória",
            ano=2025,
            banca=[
                BancaMember(nome="Prof. Dr. A", titulacao="Doutor", instituicao="FUCAPE"),
                BancaMember(nome="Prof. Dr. B", titulacao="Doutora", instituicao="USP"),
            ],
            resumo="Este é o resumo.",
            palavras_chave=["contabilidade", "governança"],
            abstract="This is the abstract.",
            keywords=["accounting", "governance"],
        )

    def test_valid_metadata_passes_validation(self, valid_metadata: Metadata):
        errors = valid_metadata.validate()
        assert errors == []

    def test_missing_author_fails_validation(self, valid_metadata: Metadata):
        valid_metadata.autor = ""
        errors = valid_metadata.validate()
        assert any("autor" in e for e in errors)

    def test_invalid_year_fails_validation(self, valid_metadata: Metadata):
        valid_metadata.ano = 1800
        errors = valid_metadata.validate()
        assert any("ano" in e for e in errors)

    def test_insufficient_banca_fails_for_defesa(self, valid_metadata: Metadata):
        valid_metadata.banca = [BancaMember(nome="A", titulacao="Dr", instituicao="X")]
        errors = valid_metadata.validate()
        assert any("banca" in e.lower() or "Banca" in e for e in errors)

    def test_empty_palavras_chave_fails(self, valid_metadata: Metadata):
        valid_metadata.palavras_chave = []
        errors = valid_metadata.validate()
        assert any("palavras_chave" in e for e in errors)

    def test_empty_keywords_fails(self, valid_metadata: Metadata):
        valid_metadata.keywords = []
        errors = valid_metadata.validate()
        assert any("keywords" in e for e in errors)

    def test_qualification_profile_accepts_smaller_banca(self):
        meta = Metadata(
            autor="Ana",
            titulo="Qualificação",
            orientador="Prof. X",
            programa="Doutorado",
            unidade="FUCAPE",
            cidade="Vitória",
            ano=2025,
            banca=[BancaMember(nome="A", titulacao="Dr", instituicao="X")],
            resumo="Resumo.",
            palavras_chave=["teste"],
            abstract="Abstract.",
            keywords=["test"],
            perfil="qualificacao",
        )
        errors = meta.validate()
        assert not any("banca" in e.lower() or "Banca" in e for e in errors)

    def test_from_dict(self, sample_metadata: dict):
        meta = Metadata.from_dict(sample_metadata)
        assert meta.autor == "João da Silva"
        assert meta.titulo == "Uma Tese de Exemplo"
        assert meta.ano == 2025
        assert len(meta.banca) == 2
        assert meta.banca[0].nome == "Prof. Dr. Carlos Pereira"
        assert meta.perfil == "defesa"
        assert meta.subtitulo is None

    def test_from_dict_with_optional_fields(self, sample_metadata: dict):
        sample_metadata["subtitulo"] = "Um Subtítulo"
        sample_metadata["perfil"] = "qualificacao"
        sample_metadata["num_artigos"] = 2
        meta = Metadata.from_dict(sample_metadata)
        assert meta.subtitulo == "Um Subtítulo"
        assert meta.perfil == "qualificacao"
        assert meta.num_artigos == 2


# ---------------------------------------------------------------------------
# Tests: DocumentRef
# ---------------------------------------------------------------------------
class TestDocumentRef:
    def test_create_full_document_ref(self):
        ref = DocumentRef(path=Path("artigo1.docx"))
        assert ref.path == Path("artigo1.docx")
        assert ref.start_paragraph is None
        assert ref.end_paragraph is None

    def test_create_partial_ref(self):
        ref = DocumentRef(path=Path("doc.docx"), start_paragraph=5, end_paragraph=20, description="Introdução")
        assert ref.start_paragraph == 5
        assert ref.end_paragraph == 20
        assert ref.description == "Introdução"


# ---------------------------------------------------------------------------
# Tests: ArticleMapping
# ---------------------------------------------------------------------------
class TestArticleMapping:
    def test_create_mapping(self):
        ref = DocumentRef(path=Path("art1.docx"))
        mapping = ArticleMapping(source=ref, title="Artigo 1", order=1)
        assert mapping.source.path == Path("art1.docx")
        assert mapping.title == "Artigo 1"
        assert mapping.order == 1
        assert mapping.sections_map == {}


# ---------------------------------------------------------------------------
# Tests: ThesisMapping
# ---------------------------------------------------------------------------
class TestThesisMapping:
    def test_create_empty_mapping(self):
        tm = ThesisMapping()
        assert tm.articles == {}
        assert tm.introduction is None
        assert tm.conclusion is None

    def test_create_with_articles(self):
        ref1 = DocumentRef(path=Path("art1.docx"))
        ref2 = DocumentRef(path=Path("art2.docx"))
        tm = ThesisMapping(
            articles={
                1: ArticleMapping(source=ref1, order=1),
                2: ArticleMapping(source=ref2, order=2),
            },
            introduction=DocumentRef(path=Path("intro.docx")),
        )
        assert len(tm.articles) == 2
        assert tm.introduction is not None


# ---------------------------------------------------------------------------
# Tests: ValidationIssue
# ---------------------------------------------------------------------------
class TestValidationIssue:
    def test_create_error(self):
        issue = ValidationIssue(
            severity="error",
            category="word_count",
            message="Resumo excede 250 palavras",
            location="Artigo 1, Resumo",
            suggestion="Reduza o resumo para no máximo 250 palavras",
        )
        assert issue.severity == "error"
        assert issue.category == "word_count"

    def test_create_warning_minimal(self):
        issue = ValidationIssue(
            severity="warning",
            category="image_dpi",
            message="Imagem com DPI inferior a 300",
        )
        assert issue.location is None
        assert issue.suggestion is None


# ---------------------------------------------------------------------------
# Tests: DocumentStatistics
# ---------------------------------------------------------------------------
class TestDocumentStatistics:
    def test_default_values(self):
        stats = DocumentStatistics()
        assert stats.total_paragraphs == 0
        assert stats.word_counts == {}
        assert stats.processing_time_seconds == 0.0

    def test_with_values(self):
        stats = DocumentStatistics(
            total_paragraphs=150,
            total_zotero_fields=25,
            total_images=8,
            total_tables=5,
            total_equations=3,
            total_footnotes=12,
            word_counts={"Introdução": 500, "Artigo 1": 3000},
            processing_time_seconds=2.5,
        )
        assert stats.total_paragraphs == 150
        assert stats.word_counts["Artigo 1"] == 3000


# ---------------------------------------------------------------------------
# Tests: ValidationReport
# ---------------------------------------------------------------------------
class TestValidationReport:
    def test_empty_report(self):
        report = ValidationReport()
        assert report.issues == []
        assert report.critical_errors() == []
        assert report.warnings() == []
        assert not report.has_errors()

    def test_report_with_mixed_issues(self):
        report = ValidationReport(
            issues=[
                ValidationIssue(severity="error", category="missing_field", message="Falta título"),
                ValidationIssue(severity="warning", category="dpi", message="DPI baixo"),
                ValidationIssue(severity="error", category="word_count", message="Excede limite"),
            ]
        )
        assert len(report.critical_errors()) == 2
        assert len(report.warnings()) == 1
        assert report.has_errors()

    def test_to_text_output(self):
        report = ValidationReport(
            issues=[
                ValidationIssue(
                    severity="error",
                    category="word_count",
                    message="Resumo excede limite",
                    location="Artigo 1",
                    suggestion="Reduza o texto",
                ),
            ],
            statistics=DocumentStatistics(total_paragraphs=50, total_images=3),
        )
        text = report.to_text()
        assert "RELATÓRIO DE VALIDAÇÃO" in text
        assert "Erros: 1" in text
        assert "word_count" in text
        assert "Resumo excede limite" in text
        assert "Parágrafos: 50" in text


# ---------------------------------------------------------------------------
# Tests: TemplateConfig
# ---------------------------------------------------------------------------
class TestTemplateConfig:
    def test_default_fucape_values(self):
        config = TemplateConfig()
        # Margens
        assert config.margin_top == 3.0
        assert config.margin_bottom == 2.0
        assert config.margin_left == 3.0
        assert config.margin_right == 2.0
        # Corpo
        assert config.body_font == "Arial"
        assert config.body_size == 12.0
        assert config.body_line_spacing == 2.0
        assert config.body_paragraph_indent == 1.25
        assert config.body_spacing_before == 6.0
        assert config.body_spacing_after == 6.0
        assert config.body_alignment == "justify"
        # Headings
        assert config.heading_font == "Arial"
        assert config.heading_size == 12.0
        assert config.heading_spacing_before == 24.0
        assert config.heading_spacing_after == 24.0
        assert config.heading_line_spacing == 1.0
        # Legendas
        assert config.caption_font == "Arial"
        assert config.caption_size == 10.0
        # Citação em bloco
        assert config.block_quote_indent == 1.25
        assert config.block_quote_line_spacing == 1.0
        # Notas de rodapé
        assert config.footnote_font == "Arial"
        assert config.footnote_size == 10.0
        assert config.footnote_line_spacing == 1.0
        # Referências
        assert config.reference_line_spacing == 1.0
        assert config.reference_hanging_indent == 1.25

    def test_custom_values(self):
        config = TemplateConfig(
            margin_top=2.5,
            body_font="Times New Roman",
            body_size=11.0,
        )
        assert config.margin_top == 2.5
        assert config.body_font == "Times New Roman"
        assert config.body_size == 11.0
        # Other defaults still apply
        assert config.margin_bottom == 2.0
