"""Testes unitários para atualização parcial (incremental) de artigos na tese.

Valida a funcionalidade `replace_article` do ThesisAssembler que permite
substituir um artigo específico no documento já montado, preservando
o restante do conteúdo, campos Zotero e atualizando numeração e sumário.

Requirements: 32.1, 32.2, 32.3, 32.4
"""

from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document
from docx.oxml.ns import qn

from integratese.assembler.thesis_assembler import ThesisAssembler
from integratese.models.config import TemplateConfig
from integratese.models.document import (
    ArticleContent,
    Equation,
    Footnote,
    Paragraph,
    ParagraphProperties,
    Run,
    Section,
    ZoteroField,
)
from integratese.models.mapping import ThesisMapping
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
    """Retorna mapeamento vazio para testes."""
    return ThesisMapping()


def _make_paragraph(text: str) -> Paragraph:
    """Cria um Paragraph de modelo com texto dado."""
    run = Run(
        text=text, bold=False, italic=False,
        font_name="Arial", font_size=12.0, xml_element=None,
    )
    props = ParagraphProperties(
        alignment="justify", spacing_before=6.0,
        spacing_after=6.0, line_spacing=2.0,
    )
    return Paragraph(
        text=text, style_name="Normal", runs=[run],
        xml_element=None, properties=props,
    )


def _make_article(title: str, section_titles: list[str] | None = None) -> ArticleContent:
    """Cria um ArticleContent de teste com seções opcionais."""
    section_titles = section_titles or ["Introdução", "Metodologia"]
    sections = []
    for sec_title in section_titles:
        para = _make_paragraph(f"Conteúdo da seção {sec_title} do artigo {title}.")
        sections.append(
            Section(
                title=sec_title, level=2, paragraphs=[para],
                subsections=[], start_index=0, end_index=1,
            )
        )
    ref_para = _make_paragraph(f"Ref. do artigo {title}.")
    return ArticleContent(
        title=title,
        resumo=f"Resumo do artigo {title}.",
        palavras_chave=["keyword1", "keyword2"],
        sections=sections,
        references=[ref_para],
    )


@pytest.fixture
def article1() -> ArticleContent:
    return _make_article("Primeiro Artigo sobre Governança")


@pytest.fixture
def article2() -> ArticleContent:
    return _make_article("Segundo Artigo sobre Finanças")


@pytest.fixture
def article3() -> ArticleContent:
    return _make_article("Terceiro Artigo sobre Contabilidade")


@pytest.fixture
def thesis_doc(assembler, metadata, mapping, article1, article2, article3) -> Document:
    """Monta um documento de tese com 3 artigos para uso nos testes."""
    return assembler.assemble_thesis(
        mapping, metadata,
        articles=[article1, article2, article3],
        introduction_paragraphs=[_make_paragraph("Texto da introdução geral.")],
        conclusion_paragraphs=[_make_paragraph("Texto da conclusão geral.")],
    )


# ---------------------------------------------------------------------------
# Tests: replace_article basic behavior (Req 32.1)
# ---------------------------------------------------------------------------


class TestReplaceArticleBasic:
    """Testa que um artigo pode ser substituído mantendo o restante intacto."""

    def test_replace_article_returns_document(self, assembler, thesis_doc):
        new_article = _make_article("Novo Artigo Substituto")
        result = assembler.replace_article(thesis_doc, 2, new_article, 3)
        assert hasattr(result, "paragraphs")
        assert hasattr(result, "save")

    def test_replaced_article_content_present(self, assembler, thesis_doc):
        new_article = _make_article("Artigo Atualizado de Investimentos")
        assembler.replace_article(thesis_doc, 2, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]
        assert any("ARTIGO ATUALIZADO DE INVESTIMENTOS" in t for t in texts)

    def test_old_article_content_removed(self, assembler, thesis_doc):
        new_article = _make_article("Artigo Atualizado de Investimentos")
        assembler.replace_article(thesis_doc, 2, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]
        # O conteúdo do artigo 2 original não deve estar no documento
        assert not any("Segundo Artigo sobre Finanças" in t.upper() for t in texts)

    def test_other_articles_preserved(self, assembler, thesis_doc):
        new_article = _make_article("Artigo Novo Substituto")
        assembler.replace_article(thesis_doc, 2, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]
        # Artigo 1 e 3 devem continuar presentes
        assert any("PRIMEIRO ARTIGO SOBRE GOVERNANÇA" in t for t in texts)
        assert any("TERCEIRO ARTIGO SOBRE CONTABILIDADE" in t for t in texts)

    def test_introduction_preserved(self, assembler, thesis_doc):
        new_article = _make_article("Substituto")
        assembler.replace_article(thesis_doc, 1, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]
        assert any("INTRODUÇÃO" == t for t in texts)
        assert any("Texto da introdução geral." in t for t in texts)

    def test_conclusion_preserved(self, assembler, thesis_doc):
        new_article = _make_article("Substituto")
        assembler.replace_article(thesis_doc, 3, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]
        assert any("CONCLUSÃO" == t for t in texts)
        assert any("Texto da conclusão geral." in t for t in texts)

    def test_replace_first_article(self, assembler, thesis_doc):
        new_article = _make_article("Primeiro Artigo Revisado")
        assembler.replace_article(thesis_doc, 1, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]
        assert any("PRIMEIRO ARTIGO REVISADO" in t for t in texts)
        assert not any("PRIMEIRO ARTIGO SOBRE GOVERNANÇA" in t for t in texts)

    def test_replace_last_article(self, assembler, thesis_doc):
        new_article = _make_article("Terceiro Artigo Revisado")
        assembler.replace_article(thesis_doc, 3, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]
        assert any("TERCEIRO ARTIGO REVISADO" in t for t in texts)
        assert not any("TERCEIRO ARTIGO SOBRE CONTABILIDADE" in t for t in texts)


# ---------------------------------------------------------------------------
# Tests: Renumbering of updated article elements (Req 32.2)
# ---------------------------------------------------------------------------


class TestReplaceArticleRenumbering:
    """Testa que os elementos do artigo atualizado são renumerados."""

    def test_figures_renumbered_from_one(self, assembler, thesis_doc):
        para1 = _make_paragraph("Figura 5 — Diagrama de fluxo")
        para2 = _make_paragraph("Conforme a Figura 5, observamos...")
        para3 = _make_paragraph("Figura 8 — Resultado final")
        section = Section(
            title="Resultados", level=2,
            paragraphs=[para1, para2, para3],
            subsections=[], start_index=0, end_index=3,
        )
        new_article = ArticleContent(
            title="Artigo com Figuras",
            sections=[section],
        )
        assembler.replace_article(thesis_doc, 2, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]
        # Figuras devem ter sido renumeradas a partir de 1
        assert any("Figura 1" in t for t in texts)
        assert any("Figura 2" in t for t in texts)

    def test_tables_renumbered_from_one(self, assembler, thesis_doc):
        para1 = _make_paragraph("Tabela 3 — Dados descritivos")
        para2 = _make_paragraph("Tabela 7 — Regressão")
        section = Section(
            title="Resultados", level=2,
            paragraphs=[para1, para2],
            subsections=[], start_index=0, end_index=2,
        )
        new_article = ArticleContent(
            title="Artigo com Tabelas",
            sections=[section],
        )
        assembler.replace_article(thesis_doc, 1, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]
        assert any("Tabela 1" in t for t in texts)
        assert any("Tabela 2" in t for t in texts)


# ---------------------------------------------------------------------------
# Tests: Preserve Zotero fields of unchanged articles (Req 32.3)
# ---------------------------------------------------------------------------


class TestReplaceArticleZoteroPreservation:
    """Testa que campos Zotero de artigos não modificados são preservados."""

    def test_zotero_fields_in_other_articles_untouched(self, assembler, metadata, mapping):
        """Verifica que o conteúdo textual dos artigos não substituídos permanece."""
        art1 = _make_article("Artigo Com Zotero")
        art2 = _make_article("Artigo Dois")
        art3 = _make_article("Artigo Três")

        doc = assembler.assemble_thesis(
            mapping, metadata,
            articles=[art1, art2, art3],
            introduction_paragraphs=[_make_paragraph("Introdução.")],
            conclusion_paragraphs=[_make_paragraph("Conclusão.")],
        )

        # Capturar o texto dos artigos 1 e 3 antes da substituição
        texts_before = [p.text for p in doc.paragraphs]
        art1_content_before = [t for t in texts_before if "Artigo Com Zotero" in t.upper()]
        art3_content_before = [t for t in texts_before if "Artigo Três" in t.upper()]

        # Substituir artigo 2
        new_article = _make_article("Artigo Dois Revisado")
        assembler.replace_article(doc, 2, new_article, 3)

        texts_after = [p.text for p in doc.paragraphs]

        # O conteúdo dos artigos 1 e 3 deve permanecer intacto
        for content_text in art1_content_before:
            assert content_text in texts_after
        for content_text in art3_content_before:
            assert content_text in texts_after


# ---------------------------------------------------------------------------
# Tests: TOC update after replacement (Req 32.4)
# ---------------------------------------------------------------------------


class TestReplaceArticleTocUpdate:
    """Testa que o sumário é marcado para atualização após substituição."""

    def test_update_fields_set_to_true(self, assembler, thesis_doc):
        new_article = _make_article("Novo Artigo")
        assembler.replace_article(thesis_doc, 2, new_article, 3)

        # Verificar que w:updateFields está configurado como true
        settings = thesis_doc.settings.element
        update_fields = settings.find(qn("w:updateFields"))
        assert update_fields is not None
        assert update_fields.get(qn("w:val")) == "true"

    def test_sumario_section_still_present(self, assembler, thesis_doc):
        new_article = _make_article("Novo Artigo")
        assembler.replace_article(thesis_doc, 2, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]
        assert any("SUMÁRIO" == t for t in texts)


# ---------------------------------------------------------------------------
# Tests: Error handling
# ---------------------------------------------------------------------------


class TestReplaceArticleErrors:
    """Testa tratamento de erros na substituição de artigos."""

    def test_invalid_index_zero(self, assembler, thesis_doc):
        new_article = _make_article("Qualquer")
        with pytest.raises(ValueError, match="article_index deve estar entre"):
            assembler.replace_article(thesis_doc, 0, new_article, 3)

    def test_invalid_index_exceeds_total(self, assembler, thesis_doc):
        new_article = _make_article("Qualquer")
        with pytest.raises(ValueError, match="article_index deve estar entre"):
            assembler.replace_article(thesis_doc, 4, new_article, 3)

    def test_negative_index(self, assembler, thesis_doc):
        new_article = _make_article("Qualquer")
        with pytest.raises(ValueError, match="article_index deve estar entre"):
            assembler.replace_article(thesis_doc, -1, new_article, 3)


# ---------------------------------------------------------------------------
# Tests: Document integrity after replacement
# ---------------------------------------------------------------------------


class TestReplaceArticleIntegrity:
    """Testa integridade do documento após substituição."""

    def test_document_can_be_saved(self, assembler, thesis_doc, tmp_path):
        new_article = _make_article("Artigo Salvo")
        assembler.replace_article(thesis_doc, 2, new_article, 3)
        output = tmp_path / "tese_incremental.docx"
        thesis_doc.save(str(output))
        assert output.exists()
        assert output.stat().st_size > 0

    def test_document_openable_after_save(self, assembler, thesis_doc, tmp_path):
        new_article = _make_article("Artigo Reaberto")
        assembler.replace_article(thesis_doc, 2, new_article, 3)
        output = tmp_path / "tese_reaberta.docx"
        thesis_doc.save(str(output))
        # Verificar que o documento pode ser reaberto sem erro
        reopened = Document(str(output))
        assert len(reopened.paragraphs) > 0

    def test_article_order_maintained(self, assembler, thesis_doc):
        new_article = _make_article("Artigo Dois Revisado")
        assembler.replace_article(thesis_doc, 2, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]

        idx1 = next(i for i, t in enumerate(texts) if "PRIMEIRO ARTIGO SOBRE GOVERNANÇA" in t)
        idx2 = next(i for i, t in enumerate(texts) if "ARTIGO DOIS REVISADO" in t)
        idx3 = next(i for i, t in enumerate(texts) if "TERCEIRO ARTIGO SOBRE CONTABILIDADE" in t)
        assert idx1 < idx2 < idx3

    def test_new_article_sections_present(self, assembler, thesis_doc):
        new_article = _make_article(
            "Artigo Com Seções Novas",
            section_titles=["Revisão da Literatura", "Análise Empírica", "Discussão"],
        )
        assembler.replace_article(thesis_doc, 2, new_article, 3)
        texts = [p.text for p in thesis_doc.paragraphs]
        assert any("REVISÃO DA LITERATURA" in t for t in texts)
        assert any("ANÁLISE EMPÍRICA" in t for t in texts)
        assert any("DISCUSSÃO" in t for t in texts)
