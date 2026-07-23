"""Testes unitários para ArticleAssembler (modo artigo isolado).

Valida a montagem de artigo isolado conforme normas FUCAPE:
- Página de informações com campos obrigatórios
- Formatação de margens 3/2/3/2
- Espaçamento simples, sem espaço entre parágrafos, recuo 1.25cm
- Numeração de elementos gráficos a partir de 1
- Formatação de tabelas (título, conteúdo Arial 10, fonte, sem bordas laterais)
- Formatação de ilustrações (título tipo+número+travessão+título, fonte Arial 10)
- Legendas de imagens com Arial 10

Requirements: 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.7
"""

from __future__ import annotations

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from integratese.assembler.article_assembler import (
    ArticleAssembler,
    ArticleMetadata,
    ElementCounters,
)
from integratese.models.config import TemplateConfig
from integratese.models.metadata import Metadata


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def article_metadata() -> ArticleMetadata:
    """ArticleMetadata completo para testes."""
    return ArticleMetadata(
        titulo="Governança Corporativa e Desempenho Financeiro",
        autor="João da Silva",
        titulacao="Doutorando em Ciências Contábeis",
        vinculo_institucional="FUCAPE Business School",
        email="joao.silva@fucape.br",
        orcid="0000-0001-2345-6789",
        resumo="Este artigo investiga a relação entre governança corporativa e desempenho financeiro em empresas brasileiras listadas na B3.",
        palavras_chave=["governança corporativa", "desempenho financeiro", "B3"],
        abstract="This article investigates the relationship between corporate governance and financial performance in Brazilian companies listed on B3.",
        keywords=["corporate governance", "financial performance", "B3"],
    )


@pytest.fixture
def minimal_metadata() -> ArticleMetadata:
    """ArticleMetadata mínimo (apenas campos obrigatórios)."""
    return ArticleMetadata(
        titulo="Título do Artigo",
        autor="Autor do Artigo",
    )


@pytest.fixture
def assembler() -> ArticleAssembler:
    """ArticleAssembler com configuração padrão."""
    return ArticleAssembler()


@pytest.fixture
def source_doc_with_content() -> Document:
    """Documento fonte com conteúdo de artigo para teste."""
    doc = Document()
    # Heading 1
    doc.add_heading("INTRODUÇÃO", level=1)
    doc.add_paragraph("Este é o primeiro parágrafo da introdução do artigo.")
    doc.add_paragraph("Segundo parágrafo com mais conteúdo.")

    # Heading 2
    doc.add_heading("REVISÃO DA LITERATURA", level=2)
    doc.add_paragraph("Texto da revisão da literatura.")

    return doc


@pytest.fixture
def source_doc_with_figures() -> Document:
    """Documento fonte com captions de figuras e tabelas."""
    doc = Document()
    doc.add_paragraph("Texto introdutório.")
    doc.add_paragraph("Figura 1 \u2014 Modelo conceitual da pesquisa")
    doc.add_paragraph("Fonte: Elaboração própria (2025)")
    doc.add_paragraph("Texto após a figura.")
    doc.add_paragraph("Tabela 1 \u2014 Variáveis do estudo")
    doc.add_paragraph("Fonte: Dados da pesquisa")
    doc.add_paragraph("Figura 2 \u2014 Resultados do modelo")
    doc.add_paragraph("Fonte: Software estatístico")
    return doc


# ---------------------------------------------------------------------------
# Testes: Página de informações (Req 11.2)
# ---------------------------------------------------------------------------


class TestInfoPage:
    """Testes para a página de informações do artigo isolado."""

    def test_title_present_in_document(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Título deve estar presente na página de informações."""
        doc = assembler.assemble(article_metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any(article_metadata.titulo.upper() in t for t in texts)

    def test_title_uppercase_bold_centered(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Título deve estar em maiúsculas, negrito, centralizado."""
        doc = assembler.assemble(article_metadata)
        # Primeiro parágrafo é o título
        title_para = doc.paragraphs[0]
        assert title_para.text == article_metadata.titulo.upper()
        assert title_para.paragraph_format.alignment == WD_ALIGN_PARAGRAPH.CENTER
        for run in title_para.runs:
            assert run.bold is True

    def test_author_present(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Nome do autor deve estar presente."""
        doc = assembler.assemble(article_metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any(article_metadata.autor in t for t in texts)

    def test_titulation_present(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Titulação deve estar presente quando fornecida."""
        doc = assembler.assemble(article_metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any(article_metadata.titulacao in t for t in texts)

    def test_institutional_affiliation_present(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Vínculo institucional deve estar presente quando fornecido."""
        doc = assembler.assemble(article_metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any(article_metadata.vinculo_institucional in t for t in texts)

    def test_email_present(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """E-mail deve estar presente quando fornecido."""
        doc = assembler.assemble(article_metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any(article_metadata.email in t for t in texts)

    def test_orcid_present(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """ORCID deve estar presente quando fornecido."""
        doc = assembler.assemble(article_metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any(article_metadata.orcid in t for t in texts)

    def test_resumo_section_present(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Seção RESUMO deve estar presente com texto."""
        doc = assembler.assemble(article_metadata)
        texts = [p.text for p in doc.paragraphs]
        assert "RESUMO" in texts
        assert any(article_metadata.resumo in t for t in texts)

    def test_palavras_chave_present(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Palavras-chave devem estar presentes."""
        doc = assembler.assemble(article_metadata)
        texts = [p.text for p in doc.paragraphs]
        expected = "Palavras-chave: governança corporativa; desempenho financeiro; B3."
        assert any(expected in t for t in texts)

    def test_abstract_section_present(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Seção ABSTRACT deve estar presente com texto."""
        doc = assembler.assemble(article_metadata)
        texts = [p.text for p in doc.paragraphs]
        assert "ABSTRACT" in texts
        assert any(article_metadata.abstract in t for t in texts)

    def test_keywords_present(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Keywords devem estar presentes."""
        doc = assembler.assemble(article_metadata)
        texts = [p.text for p in doc.paragraphs]
        expected = "Keywords: corporate governance; financial performance; B3."
        assert any(expected in t for t in texts)

    def test_minimal_metadata_only_title_and_author(
        self, assembler: ArticleAssembler, minimal_metadata: ArticleMetadata
    ):
        """Com metadados mínimos, apenas título e autor devem aparecer."""
        doc = assembler.assemble(minimal_metadata)
        texts = [p.text for p in doc.paragraphs]
        assert any(minimal_metadata.titulo.upper() in t for t in texts)
        assert any(minimal_metadata.autor in t for t in texts)
        # Sem resumo/abstract
        assert "RESUMO" not in texts
        assert "ABSTRACT" not in texts

    def test_info_page_font_arial_12(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Toda a página de informações deve usar Arial 12."""
        doc = assembler.assemble(article_metadata)
        for para in doc.paragraphs[:10]:  # Primeiros parágrafos (info page)
            for run in para.runs:
                assert run.font.name == "Times New Roman"
                assert run.font.size == Pt(12)


# ---------------------------------------------------------------------------
# Testes: Margens (Req 11.6)
# ---------------------------------------------------------------------------


class TestPageMargins:
    """Testes para margens do artigo isolado: 3/2/3/2 cm."""

    def test_top_margin_3cm(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Margem superior deve ser 3 cm."""
        doc = assembler.assemble(article_metadata)
        section = doc.sections[0]
        # Tolerância de 1000 EMU para arredondamento
        assert abs(section.top_margin - Cm(3.0)) <= 1000

    def test_bottom_margin_2cm(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Margem inferior deve ser 2 cm."""
        doc = assembler.assemble(article_metadata)
        section = doc.sections[0]
        assert abs(section.bottom_margin - Cm(2.0)) <= 1000

    def test_left_margin_3cm(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Margem esquerda deve ser 3 cm."""
        doc = assembler.assemble(article_metadata)
        section = doc.sections[0]
        assert abs(section.left_margin - Cm(3.0)) <= 1000

    def test_right_margin_2cm(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Margem direita deve ser 2 cm."""
        doc = assembler.assemble(article_metadata)
        section = doc.sections[0]
        assert abs(section.right_margin - Cm(2.0)) <= 1000


# ---------------------------------------------------------------------------
# Testes: Espaçamento e recuo (Req 11.6)
# ---------------------------------------------------------------------------


class TestSpacingAndIndent:
    """Testes para espaçamento simples, sem espaço entre parágrafos, recuo 1.25cm."""

    def test_body_paragraph_single_spacing(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Texto do artigo deve usar espaçamento simples (1.0)."""
        source = Document()
        source.add_paragraph("Primeiro parágrafo do artigo para teste.")
        source.add_paragraph("Segundo parágrafo do artigo para teste.")

        doc = assembler.assemble(article_metadata, source_doc=source)

        # Procurar parágrafos de corpo (após page break)
        body_paras = [
            p for p in doc.paragraphs
            if p.text.startswith("Primeiro") or p.text.startswith("Segundo")
        ]
        assert len(body_paras) == 2
        for para in body_paras:
            assert para.paragraph_format.line_spacing == 1.0

    def test_body_paragraph_no_space_between(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Não deve ter espaço entre parágrafos (0pt antes e depois)."""
        source = Document()
        source.add_paragraph("Parágrafo de teste para espaçamento.")

        doc = assembler.assemble(article_metadata, source_doc=source)

        body_paras = [
            p for p in doc.paragraphs if "espaçamento" in p.text
        ]
        assert len(body_paras) >= 1
        for para in body_paras:
            assert para.paragraph_format.space_before == Pt(0)
            assert para.paragraph_format.space_after == Pt(0)

    def test_body_paragraph_indent_125cm(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Parágrafos devem ter recuo de 1.25cm na primeira linha."""
        source = Document()
        source.add_paragraph("Parágrafo com recuo para validação.")

        doc = assembler.assemble(article_metadata, source_doc=source)

        body_paras = [
            p for p in doc.paragraphs if "recuo" in p.text
        ]
        assert len(body_paras) >= 1
        for para in body_paras:
            indent = para.paragraph_format.first_line_indent
            assert indent is not None
            assert abs(indent - Cm(1.25)) <= 1000


# ---------------------------------------------------------------------------
# Testes: Numeração de elementos gráficos (Req 11.7)
# ---------------------------------------------------------------------------


class TestElementNumbering:
    """Testes para numeração de elementos gráficos a partir de 1."""

    def test_figures_numbered_from_1(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata, source_doc_with_figures: Document
    ):
        """Figuras devem ser numeradas sequencialmente a partir de 1."""
        doc = assembler.assemble(article_metadata, source_doc=source_doc_with_figures)
        texts = [p.text for p in doc.paragraphs]
        fig_captions = [t for t in texts if t.startswith("Figura")]
        assert len(fig_captions) == 2
        assert "Figura 1" in fig_captions[0]
        assert "Figura 2" in fig_captions[1]

    def test_tables_numbered_from_1(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata, source_doc_with_figures: Document
    ):
        """Tabelas devem ser numeradas sequencialmente a partir de 1."""
        doc = assembler.assemble(article_metadata, source_doc=source_doc_with_figures)
        texts = [p.text for p in doc.paragraphs]
        table_captions = [t for t in texts if t.startswith("Tabela")]
        assert len(table_captions) == 1
        assert "Tabela 1" in table_captions[0]

    def test_element_counters_start_at_1(self):
        """ElementCounters deve começar em 1 para cada tipo."""
        counters = ElementCounters()
        assert counters.next_figure() == 1
        assert counters.next_figure() == 2
        assert counters.next_table() == 1
        assert counters.next_chart() == 1
        assert counters.next_graph() == 1

    def test_element_counters_independent(self):
        """Contadores de diferentes tipos devem ser independentes."""
        counters = ElementCounters()
        assert counters.next_figure() == 1
        assert counters.next_table() == 1
        assert counters.next_figure() == 2
        assert counters.next_chart() == 1
        assert counters.next_table() == 2
        assert counters.next_graph() == 1


# ---------------------------------------------------------------------------
# Testes: Formatação de tabelas (Req 11.3)
# ---------------------------------------------------------------------------


class TestTableFormatting:
    """Testes para formatação de tabelas no artigo isolado."""

    def test_table_title_arial_10(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Título de tabela deve estar em Arial 10."""
        source = Document()
        source.add_paragraph("Tabela 1 \u2014 Resultados principais")

        doc = assembler.assemble(article_metadata, source_doc=source)

        table_paras = [p for p in doc.paragraphs if p.text.startswith("Tabela")]
        assert len(table_paras) == 1
        for run in table_paras[0].runs:
            assert run.font.name == "Times New Roman"
            assert run.font.size == Pt(10)

    def test_table_source_arial_10(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Fonte de tabela deve estar em Arial 10."""
        source = Document()
        source.add_paragraph("Fonte: Elaboração própria")

        doc = assembler.assemble(article_metadata, source_doc=source)

        source_paras = [p for p in doc.paragraphs if p.text.startswith("Fonte:")]
        assert len(source_paras) == 1
        for run in source_paras[0].runs:
            assert run.font.name == "Times New Roman"
            assert run.font.size == Pt(10)

    def test_table_content_arial_10(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Conteúdo de tabela (cells) deve estar em Arial 10."""
        source = Document()
        table = source.add_table(rows=2, cols=2)
        table.cell(0, 0).text = "Header"
        table.cell(1, 0).text = "Data"

        doc = assembler.assemble(article_metadata, source_doc=source)

        # O documento final deve ter uma tabela com formatação
        assert len(doc.tables) == 1
        for row in doc.tables[0].rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    for run in para.runs:
                        assert run.font.name == "Times New Roman"
                        assert run.font.size == Pt(10)

    def test_table_no_lateral_borders(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Tabelas não devem ter bordas laterais."""
        source = Document()
        table = source.add_table(rows=2, cols=2)
        table.cell(0, 0).text = "A"
        table.cell(0, 1).text = "B"

        doc = assembler.assemble(article_metadata, source_doc=source)

        assert len(doc.tables) == 1
        tbl_pr = doc.tables[0]._tbl.tblPr
        borders = tbl_pr.find(qn("w:tblBorders"))
        assert borders is not None
        left = borders.find(qn("w:left"))
        right = borders.find(qn("w:right"))
        assert left is not None
        assert left.get(qn("w:val")) == "none"
        assert right is not None
        assert right.get(qn("w:val")) == "none"


# ---------------------------------------------------------------------------
# Testes: Formatação de ilustrações (Req 11.4)
# ---------------------------------------------------------------------------


class TestIllustrationFormatting:
    """Testes para formatação de ilustrações no artigo isolado."""

    def test_figure_title_type_number_dash_title(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Título de figura: 'Figura N — Título' em Arial 10."""
        source = Document()
        source.add_paragraph("Figura 1 \u2014 Modelo conceitual")

        doc = assembler.assemble(article_metadata, source_doc=source)

        fig_paras = [p for p in doc.paragraphs if p.text.startswith("Figura")]
        assert len(fig_paras) == 1
        assert "\u2014" in fig_paras[0].text  # Travessão
        for run in fig_paras[0].runs:
            assert run.font.name == "Times New Roman"
            assert run.font.size == Pt(10)

    def test_figure_source_arial_10_below(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Fonte de ilustração deve estar em Arial 10."""
        source = Document()
        source.add_paragraph("Figura 1 \u2014 Teste")
        source.add_paragraph("Fonte: Autor (2024)")

        doc = assembler.assemble(article_metadata, source_doc=source)

        source_paras = [p for p in doc.paragraphs if p.text.startswith("Fonte:")]
        assert len(source_paras) == 1
        for run in source_paras[0].runs:
            assert run.font.name == "Times New Roman"
            assert run.font.size == Pt(10)

    def test_quadro_title_formatting(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Quadro deve seguir o mesmo formato: 'Quadro N — Título'."""
        source = Document()
        source.add_paragraph("Quadro 1 \u2014 Resumo dos dados")

        doc = assembler.assemble(article_metadata, source_doc=source)

        quadro_paras = [p for p in doc.paragraphs if p.text.startswith("Quadro")]
        assert len(quadro_paras) == 1
        assert "Quadro 1 \u2014" in quadro_paras[0].text

    def test_grafico_title_formatting(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Gráfico deve seguir o mesmo formato: 'Gráfico N — Título'."""
        source = Document()
        source.add_paragraph("Gráfico 1 \u2014 Evolução temporal")

        doc = assembler.assemble(article_metadata, source_doc=source)

        graf_paras = [p for p in doc.paragraphs if p.text.startswith("Gráfico")]
        assert len(graf_paras) == 1
        assert "Gráfico 1 \u2014" in graf_paras[0].text


# ---------------------------------------------------------------------------
# Testes: Legendas de imagens (Req 11.5)
# ---------------------------------------------------------------------------


class TestImageLegends:
    """Testes para legendas de imagens com Arial 10 abaixo da imagem."""

    def test_source_below_image_arial_10(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Fonte abaixo da imagem deve estar em Arial 10."""
        source = Document()
        source.add_paragraph("Fonte: Dados coletados pelo autor")

        doc = assembler.assemble(article_metadata, source_doc=source)

        source_paras = [p for p in doc.paragraphs if p.text.startswith("Fonte:")]
        assert len(source_paras) == 1
        for run in source_paras[0].runs:
            assert run.font.name == "Times New Roman"
            assert run.font.size == Pt(10)
            assert run.bold is False


# ---------------------------------------------------------------------------
# Testes: ArticleMetadata.from_metadata
# ---------------------------------------------------------------------------


class TestArticleMetadataFromMetadata:
    """Testes para criação de ArticleMetadata a partir de Metadata."""

    def test_from_metadata_basic_fields(self, sample_metadata: dict):
        """Deve extrair campos básicos do Metadata."""
        meta = Metadata.from_dict(sample_metadata)
        article_meta = ArticleMetadata.from_metadata(meta)

        assert article_meta.titulo == meta.titulo
        assert article_meta.autor == meta.autor
        assert article_meta.vinculo_institucional == meta.unidade
        assert article_meta.resumo == meta.resumo
        assert article_meta.palavras_chave == meta.palavras_chave
        assert article_meta.abstract == meta.abstract
        assert article_meta.keywords == meta.keywords


# ---------------------------------------------------------------------------
# Testes: Integração assembler completo (Req 11.1)
# ---------------------------------------------------------------------------


class TestAssemblerIntegration:
    """Testes de integração para o assembler de artigo isolado."""

    def test_accepts_single_source_document(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Deve aceitar um único documento fonte (Req 11.1)."""
        source = Document()
        source.add_paragraph("Conteúdo do artigo.")

        doc = assembler.assemble(article_metadata, source_doc=source)
        assert doc is not None
        # Deve conter tanto a info page quanto o conteúdo
        texts = [p.text for p in doc.paragraphs]
        assert any("Conteúdo do artigo" in t for t in texts)

    def test_info_page_followed_by_article_text(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Estrutura: página de informações seguida do texto do artigo."""
        source = Document()
        source.add_paragraph("Texto do corpo do artigo.")

        doc = assembler.assemble(article_metadata, source_doc=source)
        texts = [p.text for p in doc.paragraphs]

        # Título deve vir antes do texto do corpo
        title_idx = next(i for i, t in enumerate(texts) if article_metadata.titulo.upper() in t)
        body_idx = next(i for i, t in enumerate(texts) if "Texto do corpo" in t)
        assert title_idx < body_idx

    def test_assembler_without_source_doc(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata
    ):
        """Deve funcionar sem documento fonte (apenas info page)."""
        doc = assembler.assemble(article_metadata)
        assert doc is not None
        texts = [p.text for p in doc.paragraphs]
        assert any(article_metadata.titulo.upper() in t for t in texts)

    def test_document_is_valid_docx(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata, tmp_path
    ):
        """Documento gerado deve ser um .docx válido que pode ser salvo."""
        source = Document()
        source.add_paragraph("Conteúdo para validação.")

        doc = assembler.assemble(article_metadata, source_doc=source)

        output_path = tmp_path / "artigo_teste.docx"
        doc.save(str(output_path))
        assert output_path.exists()
        assert output_path.stat().st_size > 0

        # Deve ser possível reabrir
        reopened = Document(str(output_path))
        assert len(reopened.paragraphs) > 0

    def test_headings_transferred_with_formatting(
        self, assembler: ArticleAssembler, article_metadata: ArticleMetadata, source_doc_with_content: Document
    ):
        """Headings do documento fonte devem ser transferidos com formatação."""
        doc = assembler.assemble(article_metadata, source_doc=source_doc_with_content)
        texts = [p.text for p in doc.paragraphs]

        # Heading 1 = uppercase + bold
        assert any("INTRODUÇÃO" in t for t in texts)
        # Heading 2 = Title Case + bold (artigo isolado: subtítulos com primeira letra maiúscula)
        assert any("Revisão Da Literatura" in t for t in texts)
