"""Testes para perfis de formatação - qualificação vs. defesa (Task 17.2).

Verifica que o perfil "qualificacao" trata resumo, abstract, introdução e
conclusão como opcionais, enquanto o perfil "defesa" exige todos os
elementos obrigatórios.

Requirements: 43.1, 43.2, 43.3, 43.4
"""

from __future__ import annotations

import pytest

from integratese.assembler.thesis_assembler import ThesisAssembler
from integratese.models.document import ArticleContent, Paragraph, ParagraphProperties, Run
from integratese.models.mapping import ThesisMapping
from integratese.models.metadata import BancaMember, Metadata


@pytest.fixture
def assembler() -> ThesisAssembler:
    return ThesisAssembler()


@pytest.fixture
def mapping() -> ThesisMapping:
    return ThesisMapping()


@pytest.fixture
def base_metadata_defesa() -> Metadata:
    """Metadados com perfil defesa e todos os campos obrigatórios."""
    return Metadata(
        autor="João da Silva",
        titulo="Governança Corporativa",
        orientador="Prof. Dr. Maria Souza",
        programa="Doutorado em Administração",
        unidade="FUCAPE Business School",
        cidade="Vitória",
        ano=2025,
        banca=[
            BancaMember(nome="Prof. Dr. A", titulacao="Dr", instituicao="FUCAPE"),
            BancaMember(nome="Prof. Dr. B", titulacao="Dr", instituicao="USP"),
        ],
        resumo="Resumo completo da tese.",
        palavras_chave=["governança"],
        abstract="Complete thesis abstract.",
        keywords=["governance"],
        perfil="defesa",
    )


@pytest.fixture
def base_metadata_qualificacao() -> Metadata:
    """Metadados com perfil qualificação."""
    return Metadata(
        autor="João da Silva",
        titulo="Governança Corporativa",
        orientador="Prof. Dr. Maria Souza",
        programa="Doutorado em Administração",
        unidade="FUCAPE Business School",
        cidade="Vitória",
        ano=2025,
        banca=[
            BancaMember(nome="Prof. Dr. A", titulacao="Dr", instituicao="FUCAPE"),
            BancaMember(nome="Prof. Dr. B", titulacao="Dr", instituicao="USP"),
        ],
        resumo="Resumo completo da tese.",
        palavras_chave=["governança"],
        abstract="Complete thesis abstract.",
        keywords=["governance"],
        perfil="qualificacao",
    )


@pytest.fixture
def sample_paragraph() -> Paragraph:
    """Parágrafo de exemplo para introdução/conclusão."""
    run = Run(text="Conteúdo de texto.", bold=False, italic=False, font_name="Arial", font_size=12.0, xml_element=None)
    props = ParagraphProperties(alignment="justify", spacing_before=6.0, spacing_after=6.0, line_spacing=2.0)
    return Paragraph(text="Conteúdo de texto.", style_name="Normal", runs=[run], xml_element=None, properties=props)


class TestProfileDefault:
    """Testes para o perfil padrão."""

    def test_default_profile_is_defesa(self):
        """Verifica que o perfil padrão é 'defesa' (Req 43.4)."""
        meta = Metadata(
            autor="Ana", titulo="Tese", orientador="Prof. X",
            programa="Doutorado", unidade="FUCAPE", cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="R", palavras_chave=["a"], abstract="A", keywords=["b"],
        )
        assert meta.perfil == "defesa"


class TestProfileDefesa:
    """Testes para o perfil 'defesa'."""

    def test_defesa_includes_resumo(self, assembler, mapping, base_metadata_defesa):
        """Verifica que perfil defesa inclui seção de resumo."""
        doc = assembler.assemble_thesis(mapping, base_metadata_defesa)
        texts = [p.text for p in doc.paragraphs]
        assert any("RESUMO" == t for t in texts)

    def test_defesa_includes_abstract(self, assembler, mapping, base_metadata_defesa):
        """Verifica que perfil defesa inclui seção de abstract."""
        doc = assembler.assemble_thesis(mapping, base_metadata_defesa)
        texts = [p.text for p in doc.paragraphs]
        assert any("ABSTRACT" == t for t in texts)

    def test_defesa_includes_introducao(self, assembler, mapping, base_metadata_defesa):
        """Verifica que perfil defesa inclui introdução."""
        doc = assembler.assemble_thesis(mapping, base_metadata_defesa)
        texts = [p.text for p in doc.paragraphs]
        assert any("INTRODUÇÃO" == t for t in texts)

    def test_defesa_includes_conclusao(self, assembler, mapping, base_metadata_defesa):
        """Verifica que perfil defesa inclui conclusão."""
        doc = assembler.assemble_thesis(mapping, base_metadata_defesa)
        texts = [p.text for p in doc.paragraphs]
        assert any("CONCLUSÃO" == t for t in texts)

    def test_defesa_raises_error_without_resumo(self, assembler, mapping):
        """Verifica que perfil defesa reporta erro se resumo ausente (Req 43.3)."""
        meta = Metadata(
            autor="Ana", titulo="Tese", orientador="Prof. X",
            programa="Doutorado", unidade="FUCAPE", cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="",  # vazio
            palavras_chave=["a"], abstract="Abstract text.", keywords=["b"],
            perfil="defesa",
        )
        with pytest.raises(ValueError, match="obrigatórios ausentes"):
            assembler.assemble_thesis(mapping, meta)

    def test_defesa_raises_error_without_abstract(self, assembler, mapping):
        """Verifica que perfil defesa reporta erro se abstract ausente (Req 43.3)."""
        meta = Metadata(
            autor="Ana", titulo="Tese", orientador="Prof. X",
            programa="Doutorado", unidade="FUCAPE", cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="Resumo.", palavras_chave=["a"],
            abstract="",  # vazio
            keywords=["b"],
            perfil="defesa",
        )
        with pytest.raises(ValueError, match="obrigatórios ausentes"):
            assembler.assemble_thesis(mapping, meta)


class TestProfileQualificacao:
    """Testes para o perfil 'qualificacao'."""

    def test_qualificacao_omits_resumo_when_empty(self, assembler, mapping):
        """Verifica que perfil qualificação omite resumo se não fornecido (Req 43.2)."""
        meta = Metadata(
            autor="Ana", titulo="Tese", orientador="Prof. X",
            programa="Doutorado", unidade="FUCAPE", cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="",
            palavras_chave=["a"],
            abstract="",
            keywords=["b"],
            perfil="qualificacao",
        )
        doc = assembler.assemble_thesis(mapping, meta)
        texts = [p.text for p in doc.paragraphs]
        # Não deve ter seção RESUMO (como título standalone)
        resumo_titles = [t for t in texts if t == "RESUMO"]
        assert len(resumo_titles) == 0

    def test_qualificacao_omits_abstract_when_empty(self, assembler, mapping):
        """Verifica que perfil qualificação omite abstract se não fornecido."""
        meta = Metadata(
            autor="Ana", titulo="Tese", orientador="Prof. X",
            programa="Doutorado", unidade="FUCAPE", cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="",
            palavras_chave=["a"],
            abstract="",
            keywords=["b"],
            perfil="qualificacao",
        )
        doc = assembler.assemble_thesis(mapping, meta)
        texts = [p.text for p in doc.paragraphs]
        abstract_titles = [t for t in texts if t == "ABSTRACT"]
        assert len(abstract_titles) == 0

    def test_qualificacao_omits_introducao_when_no_content(self, assembler, mapping):
        """Verifica que perfil qualificação omite introdução se não há conteúdo."""
        meta = Metadata(
            autor="Ana", titulo="Tese", orientador="Prof. X",
            programa="Doutorado", unidade="FUCAPE", cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="Resumo",
            palavras_chave=["a"],
            abstract="Abstract",
            keywords=["b"],
            perfil="qualificacao",
        )
        # Sem parágrafos de introdução
        doc = assembler.assemble_thesis(mapping, meta, introduction_paragraphs=[])
        texts = [p.text for p in doc.paragraphs]
        intro_titles = [t for t in texts if t == "INTRODUÇÃO"]
        assert len(intro_titles) == 0

    def test_qualificacao_omits_conclusao_when_no_content(self, assembler, mapping):
        """Verifica que perfil qualificação omite conclusão se não há conteúdo."""
        meta = Metadata(
            autor="Ana", titulo="Tese", orientador="Prof. X",
            programa="Doutorado", unidade="FUCAPE", cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="Resumo",
            palavras_chave=["a"],
            abstract="Abstract",
            keywords=["b"],
            perfil="qualificacao",
        )
        doc = assembler.assemble_thesis(mapping, meta, conclusion_paragraphs=[])
        texts = [p.text for p in doc.paragraphs]
        conclusao_titles = [t for t in texts if t == "CONCLUSÃO"]
        assert len(conclusao_titles) == 0

    def test_qualificacao_includes_resumo_when_provided(
        self, assembler, mapping, base_metadata_qualificacao
    ):
        """Verifica que perfil qualificação inclui resumo se fornecido."""
        doc = assembler.assemble_thesis(mapping, base_metadata_qualificacao)
        texts = [p.text for p in doc.paragraphs]
        assert any("RESUMO" == t for t in texts)

    def test_qualificacao_includes_introducao_when_provided(
        self, assembler, mapping, base_metadata_qualificacao, sample_paragraph
    ):
        """Verifica que perfil qualificação inclui introdução se fornecida."""
        doc = assembler.assemble_thesis(
            mapping, base_metadata_qualificacao,
            introduction_paragraphs=[sample_paragraph]
        )
        texts = [p.text for p in doc.paragraphs]
        assert any("INTRODUÇÃO" == t for t in texts)

    def test_qualificacao_does_not_raise_error_without_resumo(self, assembler, mapping):
        """Verifica que perfil qualificação NÃO reporta erro se resumo ausente."""
        meta = Metadata(
            autor="Ana", titulo="Tese", orientador="Prof. X",
            programa="Doutorado", unidade="FUCAPE", cidade="Vitória", ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="",
            palavras_chave=["a"],
            abstract="",
            keywords=["b"],
            perfil="qualificacao",
        )
        # Não deve levantar exceção
        doc = assembler.assemble_thesis(mapping, meta)
        assert doc is not None
