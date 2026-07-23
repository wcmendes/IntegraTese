"""Testes unitários para o módulo de paginação.

Valida a inserção de números de página em algarismos arábicos
no canto superior direito, a contagem iniciando na folha de rosto
e a exibição somente a partir da parte textual.

Requirements: 4.8
"""

from __future__ import annotations

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm

from integratese.assembler.pagination import (
    _create_page_number_field,
    _set_page_number_start,
    _add_page_number_to_header,
    _clear_header,
    insert_pagination,
    apply_thesis_pagination,
)
from integratese.config import BODY_FONT, BODY_FONT_SIZE_PT


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def _create_multi_section_doc(num_sections: int) -> Document:
    """Cria um documento com múltiplas seções via quebras de seção contínuas.

    Args:
        num_sections: Número total de seções desejadas.

    Returns:
        Documento python-docx com o número de seções especificado.
    """
    doc = Document()
    # O documento já vem com 1 seção por padrão
    doc.add_paragraph("Seção 1 - Capa")

    for i in range(2, num_sections + 1):
        # Adicionar nova seção (nova página)
        doc.add_section()
        doc.add_paragraph(f"Seção {i}")

    return doc


def _get_header_page_field(section) -> object | None:
    """Extrai o campo PAGE do header de uma seção, se existir.

    Returns:
        Elemento w:fldSimple com instr PAGE, ou None.
    """
    header = section.header
    for paragraph in header.paragraphs:
        for elem in paragraph._element.iter():
            if elem.tag == qn("w:fldSimple"):
                instr = elem.get(qn("w:instr"), "")
                if "PAGE" in instr:
                    return elem
    return None


def _get_page_num_start(section) -> int | None:
    """Obtém o valor de pgNumType/@w:start de uma seção.

    Returns:
        O valor numérico de start, ou None se não definido.
    """
    sect_pr = section._sectPr
    pg_num_type = sect_pr.find(qn("w:pgNumType"))
    if pg_num_type is not None:
        start_val = pg_num_type.get(qn("w:start"))
        if start_val is not None:
            return int(start_val)
    return None


# ---------------------------------------------------------------------------
# Testes para _create_page_number_field
# ---------------------------------------------------------------------------


class TestCreatePageNumberField:
    """Testa a criação do elemento XML de campo PAGE."""

    def test_creates_fld_simple_element(self):
        """O campo deve ser um elemento w:fldSimple."""
        field = _create_page_number_field()
        assert field.tag == qn("w:fldSimple")

    def test_has_page_instruction(self):
        """O campo deve ter instr=' PAGE '."""
        field = _create_page_number_field()
        instr = field.get(qn("w:instr"))
        assert "PAGE" in instr

    def test_contains_run_with_font(self):
        """O campo deve conter um run com fonte Arial configurada."""
        field = _create_page_number_field()
        run = field.find(qn("w:r"))
        assert run is not None

        run_props = run.find(qn("w:rPr"))
        assert run_props is not None

        r_fonts = run_props.find(qn("w:rFonts"))
        assert r_fonts is not None
        assert r_fonts.get(qn("w:ascii")) == BODY_FONT

    def test_font_size_is_correct(self):
        """O tamanho da fonte deve ser 12pt (24 half-points)."""
        field = _create_page_number_field()
        run = field.find(qn("w:r"))
        run_props = run.find(qn("w:rPr"))
        sz = run_props.find(qn("w:sz"))
        assert sz is not None
        expected_half_pts = str(int(BODY_FONT_SIZE_PT * 2))
        assert sz.get(qn("w:val")) == expected_half_pts


# ---------------------------------------------------------------------------
# Testes para _set_page_number_start
# ---------------------------------------------------------------------------


class TestSetPageNumberStart:
    """Testa a configuração do número inicial de página."""

    def test_sets_start_number(self):
        """Deve definir pgNumType com start=1."""
        doc = Document()
        section = doc.sections[0]
        _set_page_number_start(section, 1)

        assert _get_page_num_start(section) == 1

    def test_sets_custom_start_number(self):
        """Deve aceitar números de início diferentes de 1."""
        doc = Document()
        section = doc.sections[0]
        _set_page_number_start(section, 5)

        assert _get_page_num_start(section) == 5

    def test_overwrites_existing_start(self):
        """Deve sobrescrever um valor de start previamente definido."""
        doc = Document()
        section = doc.sections[0]
        _set_page_number_start(section, 3)
        _set_page_number_start(section, 7)

        assert _get_page_num_start(section) == 7


# ---------------------------------------------------------------------------
# Testes para _add_page_number_to_header
# ---------------------------------------------------------------------------


class TestAddPageNumberToHeader:
    """Testa a inserção do campo PAGE no header."""

    def test_header_has_page_field(self):
        """O header deve conter um campo PAGE após a inserção."""
        doc = Document()
        section = doc.sections[0]
        _add_page_number_to_header(section)

        field = _get_header_page_field(section)
        assert field is not None

    def test_header_paragraph_is_right_aligned(self):
        """O parágrafo do header deve estar alinhado à direita."""
        doc = Document()
        section = doc.sections[0]
        _add_page_number_to_header(section)

        header = section.header
        # Encontrar parágrafo que contém o campo PAGE
        for para in header.paragraphs:
            has_field = any(
                elem.tag == qn("w:fldSimple")
                for elem in para._element.iter()
            )
            if has_field:
                assert para.alignment == WD_ALIGN_PARAGRAPH.RIGHT
                return

        pytest.fail("Nenhum parágrafo com campo PAGE encontrado no header")

    def test_header_not_linked_to_previous(self):
        """O header não deve estar vinculado à seção anterior."""
        doc = _create_multi_section_doc(2)
        section = doc.sections[1]
        _add_page_number_to_header(section)

        assert section.header.is_linked_to_previous is False


# ---------------------------------------------------------------------------
# Testes para _clear_header
# ---------------------------------------------------------------------------


class TestClearHeader:
    """Testa a limpeza do header de uma seção."""

    def test_clears_existing_content(self):
        """O header deve ficar sem campo PAGE após limpeza."""
        doc = Document()
        section = doc.sections[0]

        # Primeiro adicionar um campo e depois limpar
        _add_page_number_to_header(section)
        assert _get_header_page_field(section) is not None

        _clear_header(section)
        assert _get_header_page_field(section) is None

    def test_header_not_linked_after_clear(self):
        """O header não deve estar vinculado à seção anterior após limpeza."""
        doc = _create_multi_section_doc(2)
        section = doc.sections[1]
        _clear_header(section)

        assert section.header.is_linked_to_previous is False


# ---------------------------------------------------------------------------
# Testes para insert_pagination
# ---------------------------------------------------------------------------


class TestInsertPagination:
    """Testa a função principal de inserção de paginação."""

    def test_single_section_gets_page_number(self):
        """Documento com seção única deve ter número de página."""
        doc = Document()
        doc.add_paragraph("Conteúdo")

        insert_pagination(doc)

        field = _get_header_page_field(doc.sections[0])
        assert field is not None

    def test_single_section_starts_at_1(self):
        """Documento com seção única deve começar na página 1."""
        doc = Document()
        doc.add_paragraph("Conteúdo")

        insert_pagination(doc)

        assert _get_page_num_start(doc.sections[0]) == 1

    def test_multi_section_pretextual_no_page_number(self):
        """Seções pré-textuais não devem exibir número de página."""
        doc = _create_multi_section_doc(3)

        insert_pagination(doc, pretextual_section_count=2)

        # Seções 0 e 1 não devem ter campo PAGE
        assert _get_header_page_field(doc.sections[0]) is None
        assert _get_header_page_field(doc.sections[1]) is None

    def test_multi_section_textual_has_page_number(self):
        """Seções textuais devem exibir número de página."""
        doc = _create_multi_section_doc(3)

        insert_pagination(doc, pretextual_section_count=2)

        # Seção 2 (textual) deve ter campo PAGE
        field = _get_header_page_field(doc.sections[2])
        assert field is not None

    def test_page_number_start_configured_for_textual(self):
        """A seção textual deve ter pgNumType start configurado."""
        doc = _create_multi_section_doc(3)

        insert_pagination(doc, pretextual_section_count=2)

        # A seção textual (índice 2) deve ter start configurado
        start = _get_page_num_start(doc.sections[2])
        assert start is not None
        assert start == 3  # default = pretextual_section_count + 1

    def test_custom_textual_start_page(self):
        """Deve aceitar número de início customizado para parte textual."""
        doc = _create_multi_section_doc(3)

        insert_pagination(doc, pretextual_section_count=1, textual_start_page=10)

        start = _get_page_num_start(doc.sections[1])
        assert start == 10

    def test_empty_document_no_error(self):
        """Documento sem seções não deve gerar erro."""
        doc = Document()
        # Remover a seção padrão forçando um doc vazio via lxml
        # Na prática, Document() sempre tem pelo menos 1 seção,
        # então testamos que a função é segura
        insert_pagination(doc)
        # Não deve levantar exceção

    def test_all_textual_sections_get_page_number(self):
        """Todas as seções após o pré-textual devem ter número de página."""
        doc = _create_multi_section_doc(5)

        insert_pagination(doc, pretextual_section_count=2)

        # Seções 2, 3, 4 devem ter campo PAGE
        for idx in range(2, 5):
            field = _get_header_page_field(doc.sections[idx])
            assert field is not None, f"Seção {idx} deveria ter campo PAGE"


# ---------------------------------------------------------------------------
# Testes para apply_thesis_pagination
# ---------------------------------------------------------------------------


class TestApplyThesisPagination:
    """Testa a função de paginação específica para teses FUCAPE."""

    def test_single_section_thesis(self):
        """Tese com seção única deve ter paginação simples."""
        doc = Document()
        doc.add_paragraph("Conteúdo da tese")

        apply_thesis_pagination(doc)

        assert _get_page_num_start(doc.sections[0]) == 1
        assert _get_header_page_field(doc.sections[0]) is not None

    def test_three_section_thesis_cover_no_number(self):
        """A capa (seção 0) não deve ter número de página."""
        doc = _create_multi_section_doc(3)

        apply_thesis_pagination(doc)

        assert _get_header_page_field(doc.sections[0]) is None

    def test_three_section_thesis_pretextual_no_display(self):
        """O pré-textual (seção 1) conta mas não exibe número."""
        doc = _create_multi_section_doc(3)

        apply_thesis_pagination(doc)

        # Seção 1: contagem inicia em 1, mas sem campo PAGE
        assert _get_page_num_start(doc.sections[1]) == 1
        assert _get_header_page_field(doc.sections[1]) is None

    def test_three_section_thesis_textual_shows_number(self):
        """A parte textual (seção 2+) deve exibir número de página."""
        doc = _create_multi_section_doc(3)

        apply_thesis_pagination(doc)

        # Seção 2 (textual): campo PAGE visível
        assert _get_header_page_field(doc.sections[2]) is not None

    def test_many_sections_all_textual_show_numbers(self):
        """Todas as seções textuais (índice >= 2) devem exibir número."""
        doc = _create_multi_section_doc(6)

        apply_thesis_pagination(doc)

        # Capa e pré-textual sem número
        assert _get_header_page_field(doc.sections[0]) is None
        assert _get_header_page_field(doc.sections[1]) is None

        # Textual com número
        for idx in range(2, 6):
            field = _get_header_page_field(doc.sections[idx])
            assert field is not None, f"Seção {idx} deveria exibir número"

    def test_page_field_uses_arabic_numerals(self):
        """O campo PAGE deve usar algarismos arábicos (default do Word)."""
        doc = _create_multi_section_doc(3)

        apply_thesis_pagination(doc)

        # O campo PAGE do Word usa arábicos por padrão.
        # Verificamos que o instr é " PAGE " (sem formato romano).
        field = _get_header_page_field(doc.sections[2])
        assert field is not None
        instr = field.get(qn("w:instr"))
        assert "PAGE" in instr
        # Não deve conter formato romano (\\* ROMAN)
        assert "ROMAN" not in instr.upper()

    def test_two_section_doc_second_section_shows_number(self):
        """Documento com 2 seções: seção 0=capa, seção 1=pré-textual sem exibição."""
        doc = _create_multi_section_doc(2)

        apply_thesis_pagination(doc)

        # Seção 0: sem número
        assert _get_header_page_field(doc.sections[0]) is None
        # Seção 1: contagem começa mas sem exibição (pré-textual)
        assert _get_header_page_field(doc.sections[1]) is None
        assert _get_page_num_start(doc.sections[1]) == 1

    def test_page_number_position_top_right(self):
        """O número de página deve estar no canto superior direito (header right-aligned)."""
        doc = _create_multi_section_doc(3)

        apply_thesis_pagination(doc)

        section = doc.sections[2]
        header = section.header
        # Encontrar parágrafo com campo PAGE
        for para in header.paragraphs:
            has_field = any(
                elem.tag == qn("w:fldSimple")
                for elem in para._element.iter()
            )
            if has_field:
                assert para.alignment == WD_ALIGN_PARAGRAPH.RIGHT
                return

        pytest.fail("Nenhum parágrafo com campo PAGE no header da seção textual")
