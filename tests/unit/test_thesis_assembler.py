"""Testes unitários para o ThesisAssembler — montagem de tese FUCAPE."""

from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document
from docx.shared import Cm

from integratese.assembler.thesis_assembler import (
    THESIS_SECTION_ORDER,
    ThesisAssembler,
)
from integratese.models.config import TemplateConfig
from integratese.models.document import (
    ArticleContent,
    Paragraph,
    ParagraphProperties,
    Run,
    Section,
)
from integratese.models.mapping import (
    ArticleMapping,
    DocumentRef,
    ThesisMapping,
)
from integratese.models.metadata import BancaMember, Metadata


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def assembler() -> ThesisAssembler:
    """Retorna um assembler com configuração padrão FUCAPE."""
    return ThesisAssembler()


@pytest.fixture
def metadata() -> Metadata:
    """Retorna metadados válidos para testes."""
    return Metadata(
        autor="João da Silva",
        titulo="Governança Corporativa e Desempenho",
        orientador="Prof. Dr. Maria Souza",
        programa="Doutorado em Ciências Contábeis",
        unidade="FUCAPE Business School",
        cidade="Vitória",
        ano=2025,
        banca=[
            BancaMember(nome="Prof. Dr. Carlos", titulacao="Doutor", instituicao="FUCAPE"),
            BancaMember(nome="Prof. Dr. Ana", titulacao="Doutora", instituicao="USP"),
        ],
        resumo="Este resumo descreve a tese sobre governança.",
        palavras_chave=["governança", "contabilidade", "finanças"],
        abstract="This abstract describes the thesis on governance.",
        keywords=["governance", "accounting", "finance"],
    )


@pytest.fixture
def mapping() -> ThesisMapping:
    """Retorna um mapeamento básico para testes."""
    return ThesisMapping()


@pytest.fixture
def sample_paragraph() -> Paragraph:
    """Retorna um parágrafo de exemplo."""
    run = Run(
        text="Texto de exemplo para teste.",
        bold=False,
        italic=False,
        font_name="Arial",
        font_size=12.0,
        xml_element=None,
    )
    props = ParagraphProperties(
        alignment="justify",
        spacing_before=6.0,
        spacing_after=6.0,
        line_spacing=2.0,
    )
    return Paragraph(
        text="Texto de exemplo para teste.",
        style_name="Normal",
        runs=[run],
        xml_element=None,
        properties=props,
    )


@pytest.fixture
def sample_article() -> ArticleContent:
    """Retorna um artigo de exemplo com estrutura completa."""
    run = Run(text="Conteúdo da seção.", bold=False, italic=False, font_name="Arial", font_size=12.0, xml_element=None)
    props = ParagraphProperties(alignment="justify", spacing_before=6.0, spacing_after=6.0, line_spacing=2.0)
    para = Paragraph(text="Conteúdo da seção.", style_name="Normal", runs=[run], xml_element=None, properties=props)

    intro_section = Section(
        title="Introdução", level=2, paragraphs=[para], subsections=[], start_index=0, end_index=1
    )
    metodo_section = Section(
        title="Metodologia", level=2, paragraphs=[para], subsections=[], start_index=2, end_index=3
    )

    ref_run = Run(text="Silva, J. (2023). Título.", bold=False, italic=False, font_name="Arial", font_size=12.0, xml_element=None)
    ref_para = Paragraph(text="Silva, J. (2023). Título.", style_name="Normal", runs=[ref_run], xml_element=None, properties=props)

    appendix = Section(
        title="Questionário Aplicado", level=1, paragraphs=[para], subsections=[], start_index=10, end_index=11
    )

    return ArticleContent(
        title="Artigo sobre Governança Corporativa",
        resumo="Este artigo analisa os efeitos da governança corporativa.",
        palavras_chave=["governança", "desempenho"],
        sections=[intro_section, metodo_section],
        references=[ref_para],
        appendices=[appendix],
        annexes=[],
    )


# ---------------------------------------------------------------------------
# Tests: ThesisAssembler.__init__
# ---------------------------------------------------------------------------


class TestThesisAssemblerInit:
    def test_default_config(self):
        assembler = ThesisAssembler()
        assert assembler.config.body_font == "Arial"
        assert assembler.config.margin_top == 3.0

    def test_custom_config(self):
        config = TemplateConfig(body_font="Times New Roman")
        assembler = ThesisAssembler(config=config)
        assert assembler.config.body_font == "Times New Roman"


# ---------------------------------------------------------------------------
# Tests: get_section_order
# ---------------------------------------------------------------------------


class TestGetSectionOrder:
    def test_returns_correct_order(self, assembler: ThesisAssembler):
        order = assembler.get_section_order()
        assert order == THESIS_SECTION_ORDER

    def test_order_starts_with_capa(self, assembler: ThesisAssembler):
        order = assembler.get_section_order()
        assert order[0] == "capa"

    def test_order_ends_with_conclusao(self, assembler: ThesisAssembler):
        order = assembler.get_section_order()
        assert order[-1] == "conclusao"

    def test_artigos_after_introducao(self, assembler: ThesisAssembler):
        order = assembler.get_section_order()
        intro_idx = order.index("introducao")
        artigos_idx = order.index("artigos")
        assert artigos_idx > intro_idx

    def test_resumo_before_abstract(self, assembler: ThesisAssembler):
        order = assembler.get_section_order()
        resumo_idx = order.index("resumo")
        abstract_idx = order.index("abstract")
        assert resumo_idx < abstract_idx

    def test_all_required_sections_present(self, assembler: ThesisAssembler):
        order = assembler.get_section_order()
        required = [
            "capa", "folha_de_rosto", "folha_de_aprovacao",
            "resumo", "abstract", "sumario", "introducao",
            "artigos", "conclusao",
        ]
        for section in required:
            assert section in order


# ---------------------------------------------------------------------------
# Tests: assemble_thesis
# ---------------------------------------------------------------------------


class TestAssembleThesis:
    def test_returns_document(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        # python-docx Document is a function — check for the type by attribute
        assert hasattr(doc, "paragraphs")
        assert hasattr(doc, "sections")
        assert hasattr(doc, "save")

    def test_document_has_paragraphs(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        assert len(doc.paragraphs) > 0

    def test_capa_contains_institution(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("FUCAPE BUSINESS SCHOOL" in t for t in texts)

    def test_capa_contains_author_uppercase(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("JOÃO DA SILVA" in t for t in texts)

    def test_capa_contains_title_uppercase(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("GOVERNANÇA CORPORATIVA E DESEMPENHO" in t for t in texts)

    def test_capa_contains_city_and_year(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("VITÓRIA" in t for t in texts)
        assert any("2025" in t for t in texts)

    def test_resumo_section_present(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("RESUMO" == t for t in texts)
        assert any("governança" in t for t in texts)

    def test_abstract_section_present(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("ABSTRACT" == t for t in texts)
        assert any("governance" in t for t in texts)

    def test_palavras_chave_present(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("Palavras-chave:" in t for t in texts)

    def test_keywords_present(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("Keywords:" in t for t in texts)

    def test_folha_aprovacao_has_banca(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("Prof. Dr. Carlos" in t for t in texts)
        assert any("Prof. Dr. Ana" in t for t in texts)

    def test_introducao_title_present(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("INTRODUÇÃO" == t for t in texts)

    def test_conclusao_title_present(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("CONCLUSÃO" == t for t in texts)

    def test_sumario_placeholder_present(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("SUMÁRIO" == t for t in texts)

    def test_page_setup_a4(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        section = doc.sections[0]
        # A4 = 21cm x 29.7cm — allow small EMU rounding tolerance
        assert abs(section.page_width - Cm(21.0)) < 1000
        assert abs(section.page_height - Cm(29.7)) < 1000

    def test_page_margins(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        section = doc.sections[0]
        # Allow small EMU rounding tolerance
        assert abs(section.top_margin - Cm(3.0)) < 1000
        assert abs(section.bottom_margin - Cm(2.0)) < 1000
        assert abs(section.left_margin - Cm(3.0)) < 1000
        assert abs(section.right_margin - Cm(2.0)) < 1000


# ---------------------------------------------------------------------------
# Tests: Article insertion
# ---------------------------------------------------------------------------


class TestArticleInsertion:
    def test_article_title_inserted(self, assembler, metadata, mapping, sample_article):
        doc = assembler.assemble_thesis(
            mapping, metadata, articles=[sample_article]
        )
        texts = [p.text for p in doc.paragraphs]
        assert any("ARTIGO SOBRE GOVERNANÇA CORPORATIVA" in t for t in texts)

    def test_article_resumo_inserted(self, assembler, metadata, mapping, sample_article):
        doc = assembler.assemble_thesis(
            mapping, metadata, articles=[sample_article]
        )
        texts = [p.text for p in doc.paragraphs]
        assert any("efeitos da governança" in t for t in texts)

    def test_article_palavras_chave_inserted(self, assembler, metadata, mapping, sample_article):
        doc = assembler.assemble_thesis(
            mapping, metadata, articles=[sample_article]
        )
        texts = [p.text for p in doc.paragraphs]
        assert any("governança" in t and "desempenho" in t for t in texts)

    def test_article_sections_inserted(self, assembler, metadata, mapping, sample_article):
        doc = assembler.assemble_thesis(
            mapping, metadata, articles=[sample_article]
        )
        texts = [p.text for p in doc.paragraphs]
        # Seções level 2 são uppercase
        assert any("INTRODUÇÃO" in t for t in texts)
        assert any("METODOLOGIA" in t for t in texts)

    def test_article_references_inserted(self, assembler, metadata, mapping, sample_article):
        doc = assembler.assemble_thesis(
            mapping, metadata, articles=[sample_article]
        )
        texts = [p.text for p in doc.paragraphs]
        assert any("REFERÊNCIAS" == t for t in texts)
        assert any("Silva, J. (2023)" in t for t in texts)

    def test_article_appendices_inserted(self, assembler, metadata, mapping, sample_article):
        doc = assembler.assemble_thesis(
            mapping, metadata, articles=[sample_article]
        )
        texts = [p.text for p in doc.paragraphs]
        assert any("APÊNDICE A" in t for t in texts)

    def test_multiple_articles(self, assembler, metadata, mapping, sample_article):
        article2 = ArticleContent(
            title="Segundo Artigo sobre Finanças",
            resumo="Resumo do segundo artigo.",
            palavras_chave=["finanças"],
            sections=[],
            references=[],
        )
        doc = assembler.assemble_thesis(
            mapping, metadata, articles=[sample_article, article2]
        )
        texts = [p.text for p in doc.paragraphs]
        assert any("ARTIGO SOBRE GOVERNANÇA CORPORATIVA" in t for t in texts)
        assert any("SEGUNDO ARTIGO SOBRE FINANÇAS" in t for t in texts)


# ---------------------------------------------------------------------------
# Tests: Article ordering
# ---------------------------------------------------------------------------


class TestArticleOrdering:
    def test_default_order_preserved(self, assembler, mapping):
        meta = Metadata(
            autor="Ana", titulo="Tese", orientador="Prof. X",
            programa="Doutorado", unidade="FUCAPE", cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="R", palavras_chave=["a"], abstract="A", keywords=["b"],
        )
        art1 = ArticleContent(title="Primeiro")
        art2 = ArticleContent(title="Segundo")
        art3 = ArticleContent(title="Terceiro")

        doc = assembler.assemble_thesis(
            mapping, meta, articles=[art1, art2, art3]
        )
        texts = [p.text for p in doc.paragraphs]

        idx1 = next(i for i, t in enumerate(texts) if "PRIMEIRO" in t)
        idx2 = next(i for i, t in enumerate(texts) if "SEGUNDO" in t)
        idx3 = next(i for i, t in enumerate(texts) if "TERCEIRO" in t)
        assert idx1 < idx2 < idx3

    def test_custom_order_from_metadata(self, assembler, mapping):
        meta = Metadata(
            autor="Ana", titulo="Tese", orientador="Prof. X",
            programa="Doutorado", unidade="FUCAPE", cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="R", palavras_chave=["a"], abstract="A", keywords=["b"],
            ordem_artigos=[3, 1, 2],
        )
        art1 = ArticleContent(title="Primeiro")
        art2 = ArticleContent(title="Segundo")
        art3 = ArticleContent(title="Terceiro")

        doc = assembler.assemble_thesis(
            mapping, meta, articles=[art1, art2, art3]
        )
        texts = [p.text for p in doc.paragraphs]

        idx3 = next(i for i, t in enumerate(texts) if "TERCEIRO" in t)
        idx1 = next(i for i, t in enumerate(texts) if "PRIMEIRO" in t)
        idx2 = next(i for i, t in enumerate(texts) if "SEGUNDO" in t)
        # Order should be: Terceiro, Primeiro, Segundo
        assert idx3 < idx1 < idx2

    def test_order_from_mapping(self, assembler):
        mapping = ThesisMapping(
            articles={
                1: ArticleMapping(source=DocumentRef(path=Path("a.docx")), order=2),
                2: ArticleMapping(source=DocumentRef(path=Path("b.docx")), order=1),
            }
        )
        meta = Metadata(
            autor="Ana", titulo="Tese", orientador="Prof. X",
            programa="Doutorado", unidade="FUCAPE", cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="R", palavras_chave=["a"], abstract="A", keywords=["b"],
        )
        art1 = ArticleContent(title="Artigo Um")
        art2 = ArticleContent(title="Artigo Dois")

        doc = assembler.assemble_thesis(
            mapping, meta, articles=[art1, art2]
        )
        texts = [p.text for p in doc.paragraphs]

        # Mapping order: article 2 (order=1) first, then article 1 (order=2)
        idx2 = next(i for i, t in enumerate(texts) if "ARTIGO DOIS" in t)
        idx1 = next(i for i, t in enumerate(texts) if "ARTIGO UM" in t)
        assert idx2 < idx1


# ---------------------------------------------------------------------------
# Tests: Introduction and conclusion content
# ---------------------------------------------------------------------------


class TestIntroductionConclusion:
    def test_introduction_with_paragraphs(self, assembler, metadata, mapping, sample_paragraph):
        doc = assembler.assemble_thesis(
            mapping, metadata, introduction_paragraphs=[sample_paragraph]
        )
        texts = [p.text for p in doc.paragraphs]
        assert any("Texto de exemplo para teste." in t for t in texts)

    def test_conclusion_with_paragraphs(self, assembler, metadata, mapping, sample_paragraph):
        doc = assembler.assemble_thesis(
            mapping, metadata, conclusion_paragraphs=[sample_paragraph]
        )
        texts = [p.text for p in doc.paragraphs]
        assert any("Texto de exemplo para teste." in t for t in texts)

    def test_empty_introduction(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        # Título deve existir mesmo sem conteúdo
        assert any("INTRODUÇÃO" == t for t in texts)

    def test_empty_conclusion(self, assembler, metadata, mapping):
        doc = assembler.assemble_thesis(mapping, metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any("CONCLUSÃO" == t for t in texts)


# ---------------------------------------------------------------------------
# Tests: Section hierarchy formatting
# ---------------------------------------------------------------------------


class TestSectionHierarchy:
    def test_level1_uppercase_bold(self, assembler, metadata, mapping):
        section = Section(
            title="Resultados", level=1, paragraphs=[], subsections=[], start_index=0, end_index=1
        )
        article = ArticleContent(title="Test Article", sections=[section])
        doc = assembler.assemble_thesis(mapping, metadata, articles=[article])
        texts = [p.text for p in doc.paragraphs]
        assert any("RESULTADOS" == t for t in texts)

    def test_level2_uppercase_no_bold(self, assembler, metadata, mapping):
        section = Section(
            title="Análise de Dados", level=2, paragraphs=[], subsections=[], start_index=0, end_index=1
        )
        article = ArticleContent(title="Test Article", sections=[section])
        doc = assembler.assemble_thesis(mapping, metadata, articles=[article])
        texts = [p.text for p in doc.paragraphs]
        assert any("ANÁLISE DE DADOS" == t for t in texts)

    def test_level3_sentence_case(self, assembler, metadata, mapping):
        section = Section(
            title="análise multivariada", level=3, paragraphs=[], subsections=[], start_index=0, end_index=1
        )
        article = ArticleContent(title="Test Article", sections=[section])
        doc = assembler.assemble_thesis(mapping, metadata, articles=[article])
        texts = [p.text for p in doc.paragraphs]
        assert any("Análise multivariada" == t for t in texts)

    def test_nested_sections(self, assembler, metadata, mapping):
        sub = Section(
            title="sub tópico", level=3, paragraphs=[], subsections=[], start_index=2, end_index=3
        )
        parent = Section(
            title="Metodologia", level=2, paragraphs=[], subsections=[sub], start_index=0, end_index=3
        )
        article = ArticleContent(title="Test Article", sections=[parent])
        doc = assembler.assemble_thesis(mapping, metadata, articles=[article])
        texts = [p.text for p in doc.paragraphs]
        assert any("METODOLOGIA" == t for t in texts)
        assert any("Sub tópico" == t for t in texts)


# ---------------------------------------------------------------------------
# Tests: Subtitle handling
# ---------------------------------------------------------------------------


class TestSubtitleHandling:
    def test_title_with_subtitle_on_capa(self, assembler, mapping):
        meta = Metadata(
            autor="Ana", titulo="Governança", subtitulo="uma análise empírica",
            orientador="Prof. X", programa="Doutorado", unidade="FUCAPE",
            cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="R", palavras_chave=["a"], abstract="A", keywords=["b"],
        )
        doc = assembler.assemble_thesis(mapping, meta)
        texts = [p.text for p in doc.paragraphs]
        assert any("GOVERNANÇA: uma análise empírica" in t for t in texts)


# ---------------------------------------------------------------------------
# Tests: Document can be saved
# ---------------------------------------------------------------------------


class TestDocumentSave:
    def test_assembled_document_can_be_saved(self, assembler, metadata, mapping, tmp_path):
        doc = assembler.assemble_thesis(mapping, metadata)
        output_path = tmp_path / "tese.docx"
        doc.save(str(output_path))
        assert output_path.exists()
        assert output_path.stat().st_size > 0

    def test_assembled_document_with_articles_can_be_saved(
        self, assembler, metadata, mapping, sample_article, tmp_path
    ):
        doc = assembler.assemble_thesis(
            mapping, metadata, articles=[sample_article]
        )
        output_path = tmp_path / "tese_artigos.docx"
        doc.save(str(output_path))
        assert output_path.exists()
        assert output_path.stat().st_size > 0


# ---------------------------------------------------------------------------
# Tests: THESIS_SECTION_ORDER constant
# ---------------------------------------------------------------------------


class TestThesisSectionOrderConstant:
    def test_has_14_sections(self):
        assert len(THESIS_SECTION_ORDER) == 14

    def test_no_duplicates(self):
        assert len(THESIS_SECTION_ORDER) == len(set(THESIS_SECTION_ORDER))

    def test_order_matches_fucape_template(self):
        expected = [
            "capa", "folha_de_rosto", "ficha_catalografica",
            "folha_de_aprovacao", "dedicatoria", "agradecimentos",
            "epigrafe", "resumo", "abstract", "listas",
            "sumario", "introducao", "artigos", "conclusao",
        ]
        assert THESIS_SECTION_ORDER == expected
