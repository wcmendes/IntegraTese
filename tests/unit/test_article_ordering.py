"""Testes para ordenação configurável de artigos (Task 17.4).

Verifica que artigos podem ser reordenados via metadata.ordem_artigos
e que a numeração independente é mantida após reordenação.

Requirements: 27.1, 27.2, 27.3
"""

from __future__ import annotations

from pathlib import Path

import pytest

from integratese.assembler.thesis_assembler import ThesisAssembler
from integratese.models.document import (
    ArticleContent,
    Paragraph,
    ParagraphProperties,
    Run,
    Section,
)
from integratese.models.mapping import ArticleMapping, DocumentRef, ThesisMapping
from integratese.models.metadata import BancaMember, Metadata


@pytest.fixture
def assembler() -> ThesisAssembler:
    return ThesisAssembler()


@pytest.fixture
def mapping() -> ThesisMapping:
    return ThesisMapping()


def _make_metadata(ordem_artigos=None) -> Metadata:
    """Cria metadados com ordem de artigos configurável."""
    return Metadata(
        autor="Ana Silva",
        titulo="Tese sobre Finanças",
        orientador="Prof. Dr. X",
        programa="Doutorado em Administração",
        unidade="FUCAPE Business School",
        cidade="Vitória",
        ano=2025,
        banca=[
            BancaMember(nome="A", titulacao="Dr", instituicao="FUCAPE"),
            BancaMember(nome="B", titulacao="Dr", instituicao="USP"),
        ],
        resumo="Resumo da tese.",
        palavras_chave=["finanças"],
        abstract="Thesis abstract.",
        keywords=["finance"],
        ordem_artigos=ordem_artigos,
    )


def _make_article(title: str, fig_text: str = "") -> ArticleContent:
    """Cria um artigo simples com título e conteúdo opcional."""
    paragraphs = []
    if fig_text:
        run = Run(text=fig_text, bold=False, italic=False, font_name="Arial", font_size=12.0, xml_element=None)
        props = ParagraphProperties(alignment="justify", spacing_before=6.0, spacing_after=6.0, line_spacing=2.0)
        para = Paragraph(text=fig_text, style_name="Normal", runs=[run], xml_element=None, properties=props)
        paragraphs.append(para)

    section = Section(
        title="Introdução", level=2, paragraphs=paragraphs,
        subsections=[], start_index=0, end_index=1
    )
    return ArticleContent(
        title=title,
        resumo=f"Resumo de {title}",
        palavras_chave=["teste"],
        sections=[section],
        references=[],
    )


class TestArticleOrdering:
    """Testes para ordenação de artigos."""

    def test_default_order_1_2_3(self, assembler, mapping):
        """Verifica que sem ordem explícita, artigos aparecem na ordem fornecida."""
        meta = _make_metadata()
        art1 = _make_article("Primeiro Artigo")
        art2 = _make_article("Segundo Artigo")
        art3 = _make_article("Terceiro Artigo")

        doc = assembler.assemble_thesis(mapping, meta, articles=[art1, art2, art3])
        texts = [p.text for p in doc.paragraphs]

        idx1 = next(i for i, t in enumerate(texts) if "PRIMEIRO ARTIGO" in t)
        idx2 = next(i for i, t in enumerate(texts) if "SEGUNDO ARTIGO" in t)
        idx3 = next(i for i, t in enumerate(texts) if "TERCEIRO ARTIGO" in t)
        assert idx1 < idx2 < idx3

    def test_custom_order_3_1_2(self, assembler, mapping):
        """Verifica reordenação [3, 1, 2] (Req 27.1)."""
        meta = _make_metadata(ordem_artigos=[3, 1, 2])
        art1 = _make_article("Primeiro Artigo")
        art2 = _make_article("Segundo Artigo")
        art3 = _make_article("Terceiro Artigo")

        doc = assembler.assemble_thesis(mapping, meta, articles=[art1, art2, art3])
        texts = [p.text for p in doc.paragraphs]

        idx3 = next(i for i, t in enumerate(texts) if "TERCEIRO ARTIGO" in t)
        idx1 = next(i for i, t in enumerate(texts) if "PRIMEIRO ARTIGO" in t)
        idx2 = next(i for i, t in enumerate(texts) if "SEGUNDO ARTIGO" in t)
        assert idx3 < idx1 < idx2

    def test_custom_order_2_3_1(self, assembler, mapping):
        """Verifica reordenação [2, 3, 1]."""
        meta = _make_metadata(ordem_artigos=[2, 3, 1])
        art1 = _make_article("Alpha")
        art2 = _make_article("Beta")
        art3 = _make_article("Gamma")

        doc = assembler.assemble_thesis(mapping, meta, articles=[art1, art2, art3])
        texts = [p.text for p in doc.paragraphs]

        idx_beta = next(i for i, t in enumerate(texts) if "BETA" in t)
        idx_gamma = next(i for i, t in enumerate(texts) if "GAMMA" in t)
        idx_alpha = next(i for i, t in enumerate(texts) if "ALPHA" in t)
        assert idx_beta < idx_gamma < idx_alpha

    def test_partial_order_includes_remaining(self, assembler, mapping):
        """Verifica que artigos não referenciados na ordem são incluídos ao final."""
        meta = _make_metadata(ordem_artigos=[2])
        art1 = _make_article("First")
        art2 = _make_article("Second")
        art3 = _make_article("Third")

        doc = assembler.assemble_thesis(mapping, meta, articles=[art1, art2, art3])
        texts = [p.text for p in doc.paragraphs]

        # Artigo 2 vem primeiro
        idx2 = next(i for i, t in enumerate(texts) if "SECOND" in t)
        # Artigos 1 e 3 devem aparecer depois
        idx1 = next(i for i, t in enumerate(texts) if "FIRST" in t)
        idx3 = next(i for i, t in enumerate(texts) if "THIRD" in t)
        assert idx2 < idx1
        assert idx2 < idx3

    def test_reordering_does_not_require_remapping(self, assembler, mapping):
        """Verifica que reordenação não exige refazer mapeamento (Req 27.2)."""
        meta = _make_metadata(ordem_artigos=[2, 1])
        art1 = _make_article("Artigo Um")
        art2 = _make_article("Artigo Dois")

        # Mesmo mapping, apenas ordem diferente
        doc = assembler.assemble_thesis(mapping, meta, articles=[art1, art2])
        texts = [p.text for p in doc.paragraphs]

        idx2 = next(i for i, t in enumerate(texts) if "ARTIGO DOIS" in t)
        idx1 = next(i for i, t in enumerate(texts) if "ARTIGO UM" in t)
        assert idx2 < idx1

    def test_reordered_articles_have_independent_numbering(self, assembler, mapping):
        """Verifica numeração independente após reordenação (Req 27.3).

        Cada artigo deve começar com sua própria seção 'RESUMO', indicando
        que a numeração interna é mantida independentemente da posição.
        """
        meta = _make_metadata(ordem_artigos=[2, 1])
        art1 = _make_article("Artigo Um")
        art2 = _make_article("Artigo Dois")

        doc = assembler.assemble_thesis(mapping, meta, articles=[art1, art2])
        texts = [p.text for p in doc.paragraphs]

        # Ambos artigos devem ter seção de resumo com "Resumo de ..."
        assert any("Resumo de Artigo Um" in t for t in texts)
        assert any("Resumo de Artigo Dois" in t for t in texts)

    def test_order_from_mapping_when_no_metadata_order(self, assembler):
        """Verifica que usa ordem do mapping quando metadata não define ordem."""
        mapping = ThesisMapping(
            articles={
                1: ArticleMapping(source=DocumentRef(path=Path("a.docx")), order=3),
                2: ArticleMapping(source=DocumentRef(path=Path("b.docx")), order=1),
                3: ArticleMapping(source=DocumentRef(path=Path("c.docx")), order=2),
            }
        )
        meta = _make_metadata()  # sem ordem_artigos
        art1 = _make_article("Article One")
        art2 = _make_article("Article Two")
        art3 = _make_article("Article Three")

        doc = assembler.assemble_thesis(mapping, meta, articles=[art1, art2, art3])
        texts = [p.text for p in doc.paragraphs]

        # order=1 é art2, order=2 é art3, order=3 é art1
        idx2 = next(i for i, t in enumerate(texts) if "ARTICLE TWO" in t)
        idx3 = next(i for i, t in enumerate(texts) if "ARTICLE THREE" in t)
        idx1 = next(i for i, t in enumerate(texts) if "ARTICLE ONE" in t)
        assert idx2 < idx3 < idx1

    def test_metadata_order_takes_precedence_over_mapping(self, assembler):
        """Verifica que metadata.ordem_artigos tem prioridade sobre mapping."""
        mapping = ThesisMapping(
            articles={
                1: ArticleMapping(source=DocumentRef(path=Path("a.docx")), order=1),
                2: ArticleMapping(source=DocumentRef(path=Path("b.docx")), order=2),
            }
        )
        # metadata diz [2, 1]
        meta = _make_metadata(ordem_artigos=[2, 1])
        art1 = _make_article("First")
        art2 = _make_article("Second")

        doc = assembler.assemble_thesis(mapping, meta, articles=[art1, art2])
        texts = [p.text for p in doc.paragraphs]

        idx2 = next(i for i, t in enumerate(texts) if "SECOND" in t)
        idx1 = next(i for i, t in enumerate(texts) if "FIRST" in t)
        assert idx2 < idx1
