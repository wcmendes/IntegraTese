"""Testes para suporte a múltiplos idiomas de resumo (Task 17.1).

Verifica que resumos em idiomas adicionais são posicionados após o Abstract,
com formatação correta (título centralizado, negrito, maiúsculas, Arial 12;
texto justificado, espaçamento 1.5) e palavras-chave por idioma.

Requirements: 26.1, 26.2, 26.3
"""

from __future__ import annotations

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

from integratese.assembler.thesis_assembler import ThesisAssembler
from integratese.models.mapping import ThesisMapping
from integratese.models.metadata import BancaMember, Metadata


@pytest.fixture
def assembler() -> ThesisAssembler:
    return ThesisAssembler()


@pytest.fixture
def mapping() -> ThesisMapping:
    return ThesisMapping()


@pytest.fixture
def metadata_with_spanish() -> Metadata:
    """Metadados com resumo adicional em espanhol."""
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
        resumo="Resumo em português.",
        palavras_chave=["governança", "contabilidade"],
        abstract="Abstract in English.",
        keywords=["governance", "accounting"],
        idiomas_adicionais=[
            {
                "idioma": "es",
                "resumo": "Resumen en español sobre gobernanza corporativa.",
                "palavras_chave": ["gobernanza", "contabilidad"],
            }
        ],
    )


@pytest.fixture
def metadata_with_multiple_languages() -> Metadata:
    """Metadados com resumos em espanhol e francês."""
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
        resumo="Resumo em português.",
        palavras_chave=["governança"],
        abstract="Abstract in English.",
        keywords=["governance"],
        idiomas_adicionais=[
            {
                "idioma": "es",
                "resumo": "Resumen en español.",
                "palavras_chave": ["gobernanza"],
            },
            {
                "idioma": "fr",
                "resumo": "Résumé en français.",
                "palavras_chave": ["gouvernance"],
            },
        ],
    )


class TestMultipleLanguageAbstracts:
    """Testes para resumos em múltiplos idiomas."""

    def test_spanish_abstract_title_is_resumen(
        self, assembler, mapping, metadata_with_spanish
    ):
        """Verifica que resumo em espanhol usa título 'RESUMEN'."""
        doc = assembler.assemble_thesis(mapping, metadata_with_spanish)
        texts = [p.text for p in doc.paragraphs]
        assert any("RESUMEN" == t for t in texts)

    def test_spanish_abstract_text_present(
        self, assembler, mapping, metadata_with_spanish
    ):
        """Verifica que texto do resumo em espanhol é inserido."""
        doc = assembler.assemble_thesis(mapping, metadata_with_spanish)
        texts = [p.text for p in doc.paragraphs]
        assert any("gobernanza corporativa" in t for t in texts)

    def test_spanish_keywords_present(
        self, assembler, mapping, metadata_with_spanish
    ):
        """Verifica que palavras-chave em espanhol são incluídas."""
        doc = assembler.assemble_thesis(mapping, metadata_with_spanish)
        texts = [p.text for p in doc.paragraphs]
        assert any("Palabras clave:" in t and "gobernanza" in t for t in texts)

    def test_additional_abstract_positioned_after_english_abstract(
        self, assembler, mapping, metadata_with_spanish
    ):
        """Verifica que resumo adicional vem após o Abstract."""
        doc = assembler.assemble_thesis(mapping, metadata_with_spanish)
        texts = [p.text for p in doc.paragraphs]
        abstract_idx = next(i for i, t in enumerate(texts) if t == "ABSTRACT")
        resumen_idx = next(i for i, t in enumerate(texts) if t == "RESUMEN")
        assert resumen_idx > abstract_idx

    def test_additional_abstract_title_is_centered_bold_uppercase(
        self, assembler, mapping, metadata_with_spanish
    ):
        """Verifica formatação do título: centralizado, negrito, maiúsculas."""
        doc = assembler.assemble_thesis(mapping, metadata_with_spanish)
        for para in doc.paragraphs:
            if para.text == "RESUMEN":
                assert para.alignment == WD_ALIGN_PARAGRAPH.CENTER
                assert para.runs[0].bold is True
                assert para.text == para.text.upper()
                break
        else:
            pytest.fail("Título RESUMEN não encontrado")

    def test_additional_abstract_text_justified_spacing_1_5(
        self, assembler, mapping, metadata_with_spanish
    ):
        """Verifica que texto do resumo adicional tem espaçamento 1.5 e justificado."""
        doc = assembler.assemble_thesis(mapping, metadata_with_spanish)
        for para in doc.paragraphs:
            if "gobernanza corporativa" in para.text:
                assert para.alignment == WD_ALIGN_PARAGRAPH.JUSTIFY
                assert para.paragraph_format.line_spacing == 1.5
                break
        else:
            pytest.fail("Texto do resumo em espanhol não encontrado")

    def test_multiple_additional_languages(
        self, assembler, mapping, metadata_with_multiple_languages
    ):
        """Verifica que múltiplos idiomas adicionais são inseridos."""
        doc = assembler.assemble_thesis(mapping, metadata_with_multiple_languages)
        texts = [p.text for p in doc.paragraphs]
        assert any("RESUMEN" == t for t in texts)
        assert any("RÉSUMÉ" == t for t in texts)

    def test_french_keywords_use_correct_label(
        self, assembler, mapping, metadata_with_multiple_languages
    ):
        """Verifica que francês usa label 'Mots-clés'."""
        doc = assembler.assemble_thesis(mapping, metadata_with_multiple_languages)
        texts = [p.text for p in doc.paragraphs]
        assert any("Mots-clés:" in t for t in texts)

    def test_no_additional_abstracts_when_none_configured(self, assembler, mapping):
        """Verifica que nenhum resumo adicional é inserido sem configuração."""
        meta = Metadata(
            autor="Ana",
            titulo="Tese",
            orientador="Prof. X",
            programa="Doutorado",
            unidade="FUCAPE",
            cidade="Vitória",
            ano=2025,
            banca=[
                BancaMember(nome="A", titulacao="Dr", instituicao="X"),
                BancaMember(nome="B", titulacao="Dr", instituicao="Y"),
            ],
            resumo="Resumo",
            palavras_chave=["a"],
            abstract="Abstract",
            keywords=["b"],
        )
        doc = assembler.assemble_thesis(mapping, meta)
        texts = [p.text for p in doc.paragraphs]
        # Não deve haver RESUMEN nem RÉSUMÉ
        assert not any("RESUMEN" == t for t in texts)
        assert not any("RÉSUMÉ" == t for t in texts)
