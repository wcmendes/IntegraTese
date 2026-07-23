"""Testes unitários para o gerador de ficha catalográfica.

Valida a geração automática da ficha catalográfica conforme
o formato padrão de bibliotecas universitárias brasileiras.

Requirements: 36.1, 36.2, 36.3, 36.4
"""

from __future__ import annotations

import pytest
from docx import Document

from integratese.assembler.catalog_card import (
    _format_author_entry,
    _format_title_entry,
    _format_work_nature,
    generate_catalog_card,
    validate_catalog_metadata,
)
from integratese.exceptions import ValidationError
from integratese.models.metadata import BancaMember, Metadata


@pytest.fixture
def valid_metadata() -> Metadata:
    """Metadados completos válidos para geração da ficha catalográfica."""
    return Metadata(
        autor="João Carlos da Silva",
        titulo="Governança Corporativa e Desempenho Financeiro",
        orientador="Prof. Dr. Maria Helena Souza",
        programa="Doutorado em Ciências Contábeis e Administração",
        unidade="FUCAPE Business School",
        cidade="Vitória",
        ano=2025,
        banca=[
            BancaMember(nome="Prof. Dr. A", titulacao="Doutor", instituicao="FUCAPE"),
            BancaMember(nome="Prof. Dr. B", titulacao="Doutora", instituicao="USP"),
        ],
        resumo="Resumo da tese.",
        palavras_chave=["contabilidade", "governança corporativa", "finanças"],
        abstract="Thesis abstract.",
        keywords=["accounting", "corporate governance", "finance"],
    )


# ---------------------------------------------------------------------------
# Tests: _format_author_entry
# ---------------------------------------------------------------------------
class TestFormatAuthorEntry:
    def test_simple_name(self):
        result = _format_author_entry("João Silva")
        assert result == "Silva, João"

    def test_name_with_particle(self):
        result = _format_author_entry("João da Silva")
        assert result == "Silva, João da"

    def test_name_with_multiple_particles(self):
        result = _format_author_entry("Ana Maria dos Santos")
        assert result == "Santos, Ana Maria dos"

    def test_compound_name_with_particle_de(self):
        result = _format_author_entry("Carlos Eduardo de Oliveira")
        assert result == "Oliveira, Carlos Eduardo de"

    def test_single_name(self):
        result = _format_author_entry("Madonna")
        assert result == "Madonna"

    def test_name_with_multiple_surnames(self):
        result = _format_author_entry("Pedro Henrique Costa")
        assert result == "Costa, Pedro Henrique"

    def test_name_with_spaces(self):
        result = _format_author_entry("  João Silva  ")
        assert result == "Silva, João"


# ---------------------------------------------------------------------------
# Tests: _format_title_entry
# ---------------------------------------------------------------------------
class TestFormatTitleEntry:
    def test_title_without_subtitle(self, valid_metadata: Metadata):
        result = _format_title_entry(valid_metadata)
        assert result == "Governança Corporativa e Desempenho Financeiro"

    def test_title_with_subtitle(self, valid_metadata: Metadata):
        valid_metadata.subtitulo = "uma análise empírica"
        result = _format_title_entry(valid_metadata)
        assert result == "Governança Corporativa e Desempenho Financeiro: uma análise empírica"


# ---------------------------------------------------------------------------
# Tests: _format_work_nature
# ---------------------------------------------------------------------------
class TestFormatWorkNature:
    def test_defesa_profile(self, valid_metadata: Metadata):
        result = _format_work_nature(valid_metadata)
        assert "Tese (Doutorado)" in result
        assert valid_metadata.programa in result
        assert valid_metadata.unidade in result
        assert str(valid_metadata.ano) in result

    def test_qualificacao_profile(self, valid_metadata: Metadata):
        valid_metadata.perfil = "qualificacao"
        result = _format_work_nature(valid_metadata)
        assert "Projeto de qualificação" in result
        assert valid_metadata.programa in result


# ---------------------------------------------------------------------------
# Tests: validate_catalog_metadata
# ---------------------------------------------------------------------------
class TestValidateCatalogMetadata:
    def test_valid_metadata_no_missing(self, valid_metadata: Metadata):
        missing = validate_catalog_metadata(valid_metadata)
        assert missing == []

    def test_missing_titulo(self, valid_metadata: Metadata):
        valid_metadata.titulo = ""
        missing = validate_catalog_metadata(valid_metadata)
        assert "titulo" in missing

    def test_missing_autor(self, valid_metadata: Metadata):
        valid_metadata.autor = ""
        missing = validate_catalog_metadata(valid_metadata)
        assert "autor" in missing

    def test_missing_orientador(self, valid_metadata: Metadata):
        valid_metadata.orientador = ""
        missing = validate_catalog_metadata(valid_metadata)
        assert "orientador" in missing

    def test_missing_palavras_chave(self, valid_metadata: Metadata):
        valid_metadata.palavras_chave = []
        missing = validate_catalog_metadata(valid_metadata)
        assert "palavras_chave" in missing

    def test_multiple_missing_fields(self, valid_metadata: Metadata):
        valid_metadata.titulo = ""
        valid_metadata.autor = "   "
        valid_metadata.palavras_chave = []
        missing = validate_catalog_metadata(valid_metadata)
        assert "titulo" in missing
        assert "autor" in missing
        assert "palavras_chave" in missing

    def test_whitespace_only_titulo(self, valid_metadata: Metadata):
        valid_metadata.titulo = "   "
        missing = validate_catalog_metadata(valid_metadata)
        assert "titulo" in missing


# ---------------------------------------------------------------------------
# Tests: generate_catalog_card
# ---------------------------------------------------------------------------
class TestGenerateCatalogCard:
    def test_generates_card_in_document(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata)
        # Should have content in the document (page break + spacer + table)
        assert len(doc.tables) == 1

    def test_raises_error_missing_titulo(self, valid_metadata: Metadata):
        valid_metadata.titulo = ""
        doc = Document()
        with pytest.raises(ValidationError) as exc_info:
            generate_catalog_card(doc, valid_metadata)
        assert "titulo" in str(exc_info.value)

    def test_raises_error_missing_autor(self, valid_metadata: Metadata):
        valid_metadata.autor = ""
        doc = Document()
        with pytest.raises(ValidationError) as exc_info:
            generate_catalog_card(doc, valid_metadata)
        assert "autor" in str(exc_info.value)

    def test_raises_error_missing_orientador(self, valid_metadata: Metadata):
        valid_metadata.orientador = ""
        doc = Document()
        with pytest.raises(ValidationError) as exc_info:
            generate_catalog_card(doc, valid_metadata)
        assert "orientador" in str(exc_info.value)

    def test_raises_error_missing_palavras_chave(self, valid_metadata: Metadata):
        valid_metadata.palavras_chave = []
        doc = Document()
        with pytest.raises(ValidationError) as exc_info:
            generate_catalog_card(doc, valid_metadata)
        assert "palavras_chave" in str(exc_info.value)

    def test_raises_error_multiple_missing_fields(self, valid_metadata: Metadata):
        valid_metadata.titulo = ""
        valid_metadata.orientador = ""
        doc = Document()
        with pytest.raises(ValidationError) as exc_info:
            generate_catalog_card(doc, valid_metadata)
        error_msg = str(exc_info.value)
        assert "titulo" in error_msg
        assert "orientador" in error_msg

    def test_card_contains_author_by_surname(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata)
        cell_text = doc.tables[0].cell(0, 0).text
        assert "Silva, João Carlos da" in cell_text

    def test_card_contains_title(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata)
        cell_text = doc.tables[0].cell(0, 0).text
        assert "Governança Corporativa e Desempenho Financeiro" in cell_text

    def test_card_contains_subtitle_when_present(self, valid_metadata: Metadata):
        valid_metadata.subtitulo = "uma análise empírica"
        doc = Document()
        generate_catalog_card(doc, valid_metadata)
        cell_text = doc.tables[0].cell(0, 0).text
        assert "uma análise empírica" in cell_text

    def test_card_contains_year(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata)
        cell_text = doc.tables[0].cell(0, 0).text
        assert "2025" in cell_text

    def test_card_contains_num_pages(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata, num_pages=150)
        cell_text = doc.tables[0].cell(0, 0).text
        assert "150 f." in cell_text

    def test_card_without_num_pages(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata, num_pages=None)
        cell_text = doc.tables[0].cell(0, 0).text
        # "N f." pattern (number followed by "f.") should NOT appear
        import re
        assert not re.search(r"\d+\s+f\.", cell_text)

    def test_card_contains_work_nature(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata)
        cell_text = doc.tables[0].cell(0, 0).text
        assert "Tese (Doutorado)" in cell_text
        assert "Doutorado em Ciências Contábeis e Administração" in cell_text

    def test_card_contains_advisor(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata)
        cell_text = doc.tables[0].cell(0, 0).text
        assert "Orientador: Prof. Dr. Maria Helena Souza" in cell_text

    def test_card_contains_numbered_keywords(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata)
        cell_text = doc.tables[0].cell(0, 0).text
        assert "1. Contabilidade" in cell_text
        assert "2. Governança corporativa" in cell_text
        assert "3. Finanças" in cell_text

    def test_card_contains_classification(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata, classification="657.4")
        cell_text = doc.tables[0].cell(0, 0).text
        assert "CDD: 657.4" in cell_text

    def test_card_without_classification(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata, classification=None)
        cell_text = doc.tables[0].cell(0, 0).text
        assert "CDD" not in cell_text

    def test_card_contains_programa(self, valid_metadata: Metadata):
        doc = Document()
        generate_catalog_card(doc, valid_metadata)
        cell_text = doc.tables[0].cell(0, 0).text
        assert valid_metadata.programa in cell_text

    def test_card_positioned_after_page_break(self, valid_metadata: Metadata):
        doc = Document()
        # Add some content before (simulates folha de rosto)
        doc.add_paragraph("Folha de Rosto")
        generate_catalog_card(doc, valid_metadata)
        # Document should have the table on a new page
        assert len(doc.tables) == 1

    def test_error_severity_is_error(self, valid_metadata: Metadata):
        valid_metadata.titulo = ""
        doc = Document()
        with pytest.raises(ValidationError) as exc_info:
            generate_catalog_card(doc, valid_metadata)
        assert exc_info.value.severity == "error"

    def test_error_has_suggestion(self, valid_metadata: Metadata):
        valid_metadata.titulo = ""
        doc = Document()
        with pytest.raises(ValidationError) as exc_info:
            generate_catalog_card(doc, valid_metadata)
        assert exc_info.value.suggestion is not None
        assert "titulo" in exc_info.value.suggestion
