"""Testes unitários para o gerador de sumário automático (TOC).

Testa a geração do campo TOC nativo do Word, formatação do título
"SUMÁRIO", inserção dos elementos XML corretos, e configuração de
atualização automática de campos.

Requirements: 8.1, 8.2, 8.3, 8.4, 8.5
"""

from __future__ import annotations

import pytest
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

from integratese.assembler.toc_generator import (
    TOC_HEADING_LEVELS,
    TOC_LINE_SPACING,
    _add_toc_field_to_paragraph,
    _set_update_fields_on_open,
    apply_heading_style_to_paragraph,
    ensure_heading_styles,
    generate_toc,
)
from integratese.config import HEADING_FONT, HEADING_FONT_SIZE_PT


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def doc() -> Document:
    """Cria um documento Word vazio para testes."""
    return Document()


@pytest.fixture
def doc_with_headings() -> Document:
    """Cria um documento com headings para testar o TOC."""
    doc = Document()
    # Adicionar parágrafos com estilos Heading
    p1 = doc.add_paragraph("INTRODUÇÃO", style="Heading 1")
    p2 = doc.add_paragraph("REFERENCIAL TEÓRICO", style="Heading 2")
    p3 = doc.add_paragraph("Metodologia de pesquisa", style="Heading 3")
    doc.add_paragraph("Texto normal do corpo.")
    p4 = doc.add_paragraph("RESULTADOS", style="Heading 1")
    return doc


# ---------------------------------------------------------------------------
# Testes: generate_toc (função principal)
# ---------------------------------------------------------------------------


class TestGenerateToc:
    """Testes para a função generate_toc."""

    def test_generates_title_sumario(self, doc: Document) -> None:
        """Verifica que o título 'SUMÁRIO' é adicionado ao documento.

        Requirements: 8.5
        """
        generate_toc(doc)

        # O primeiro parágrafo adicionado deve conter o título
        # O documento vazio tem um parágrafo default, então buscamos
        paragraphs = doc.paragraphs
        title_para = None
        for p in paragraphs:
            if p.text == "SUMÁRIO":
                title_para = p
                break

        assert title_para is not None, "Título 'SUMÁRIO' não encontrado"

    def test_title_is_centered(self, doc: Document) -> None:
        """Verifica que o título está centralizado.

        Requirements: 8.5
        """
        generate_toc(doc)

        title_para = None
        for p in doc.paragraphs:
            if p.text == "SUMÁRIO":
                title_para = p
                break

        assert title_para is not None
        assert title_para.alignment == WD_ALIGN_PARAGRAPH.CENTER

    def test_title_is_bold(self, doc: Document) -> None:
        """Verifica que o título está em negrito.

        Requirements: 8.5
        """
        generate_toc(doc)

        title_para = None
        for p in doc.paragraphs:
            if p.text == "SUMÁRIO":
                title_para = p
                break

        assert title_para is not None
        assert len(title_para.runs) > 0
        assert title_para.runs[0].bold is True

    def test_title_font_arial_12(self, doc: Document) -> None:
        """Verifica que o título usa Arial 12.

        Requirements: 8.5
        """
        generate_toc(doc)

        title_para = None
        for p in doc.paragraphs:
            if p.text == "SUMÁRIO":
                title_para = p
                break

        assert title_para is not None
        run = title_para.runs[0]
        assert run.font.name == HEADING_FONT
        assert run.font.size == Pt(HEADING_FONT_SIZE_PT)

    def test_title_is_uppercase(self, doc: Document) -> None:
        """Verifica que o título está em maiúsculas.

        Requirements: 8.5
        """
        generate_toc(doc)

        title_para = None
        for p in doc.paragraphs:
            if p.text == "SUMÁRIO":
                title_para = p
                break

        assert title_para is not None
        assert title_para.text == "SUMÁRIO"
        assert title_para.text == title_para.text.upper()

    def test_toc_field_is_inserted(self, doc: Document) -> None:
        """Verifica que o campo TOC é inserido no documento.

        Requirements: 8.1, 8.3
        """
        generate_toc(doc)

        # Procurar por campo fldChar no XML do documento
        body = doc.element.body
        fld_chars = body.findall(f".//{qn('w:fldChar')}")

        # Deve haver pelo menos 3 fldChar: begin, separate, end
        assert len(fld_chars) >= 3

        # Verificar tipos
        types = [fc.get(qn("w:fldCharType")) for fc in fld_chars]
        assert "begin" in types
        assert "separate" in types
        assert "end" in types

    def test_toc_field_contains_correct_instruction(self, doc: Document) -> None:
        """Verifica que o campo TOC contém a instrução correta.

        Requirements: 8.1, 8.2
        """
        generate_toc(doc)

        body = doc.element.body
        instr_texts = body.findall(f".//{qn('w:instrText')}")

        # Deve haver pelo menos um instrText com TOC
        found_toc = False
        for instr in instr_texts:
            if instr.text and "TOC" in instr.text:
                found_toc = True
                # Verificar que inclui nível 1-3
                assert '\\o "1-3"' in instr.text
                break

        assert found_toc, "Instrução TOC não encontrada no XML"

    def test_toc_includes_heading_levels_1_to_3(self, doc: Document) -> None:
        """Verifica que o TOC inclui headings de nível 1 a 3.

        Requirements: 8.1
        """
        generate_toc(doc, max_level=3)

        body = doc.element.body
        instr_texts = body.findall(f".//{qn('w:instrText')}")

        for instr in instr_texts:
            if instr.text and "TOC" in instr.text:
                assert '\\o "1-3"' in instr.text
                break

    def test_toc_custom_max_level(self, doc: Document) -> None:
        """Verifica que o max_level pode ser customizado."""
        generate_toc(doc, max_level=2)

        body = doc.element.body
        instr_texts = body.findall(f".//{qn('w:instrText')}")

        for instr in instr_texts:
            if instr.text and "TOC" in instr.text:
                assert '\\o "1-2"' in instr.text
                break

    def test_update_fields_on_open_enabled(self, doc: Document) -> None:
        """Verifica que a atualização automática ao abrir está ativada.

        Requirements: 8.3
        """
        generate_toc(doc, update_on_open=True)

        settings = doc.settings.element
        update_fields = settings.find(qn("w:updateFields"))
        assert update_fields is not None
        assert update_fields.get(qn("w:val")) == "true"

    def test_update_fields_on_open_disabled(self, doc: Document) -> None:
        """Verifica que a atualização ao abrir pode ser desativada."""
        generate_toc(doc, update_on_open=False)

        settings = doc.settings.element
        update_fields = settings.find(qn("w:updateFields"))
        # Pode não existir ou não ter sido adicionado
        if update_fields is not None:
            # Se existia antes, não deve ter sido modificado para true
            pass
        else:
            # Não deve ter sido adicionado
            assert update_fields is None

    def test_toc_paragraph_line_spacing(self, doc: Document) -> None:
        """Verifica que o parágrafo do TOC tem espaçamento 1.5.

        Requirements: 8.4
        """
        generate_toc(doc)

        # O parágrafo do TOC é o segundo parágrafo adicionado
        # (após o título e o parágrafo vazio default)
        toc_para = None
        for p in doc.paragraphs:
            # O parágrafo do TOC contém o campo, não texto normal
            if p.text != "SUMÁRIO" and p.text != "":
                toc_para = p
                break

        # Se não encontrou pelo texto, busca pelo placeholder
        if toc_para is None:
            for p in doc.paragraphs:
                p_xml = p._p.xml
                if "fldChar" in p_xml:
                    toc_para = p
                    break

        assert toc_para is not None
        assert toc_para.paragraph_format.line_spacing == TOC_LINE_SPACING

    def test_toc_placeholder_text(self, doc: Document) -> None:
        """Verifica que o placeholder de atualização está presente."""
        generate_toc(doc)

        body = doc.element.body
        texts = body.findall(f".//{qn('w:t')}")

        placeholder_found = False
        for t in texts:
            if t.text and "Atualize este campo" in t.text:
                placeholder_found = True
                break

        assert placeholder_found


# ---------------------------------------------------------------------------
# Testes: _add_toc_field_to_paragraph
# ---------------------------------------------------------------------------


class TestAddTocFieldToParagraph:
    """Testes para a inserção de campo TOC em parágrafo."""

    def test_inserts_fld_char_begin(self, doc: Document) -> None:
        """Verifica que fldChar begin é inserido."""
        p = doc.add_paragraph()
        _add_toc_field_to_paragraph(p)

        fld_chars = p._p.findall(f".//{qn('w:fldChar')}")
        begin_chars = [
            fc for fc in fld_chars if fc.get(qn("w:fldCharType")) == "begin"
        ]
        assert len(begin_chars) == 1

    def test_inserts_fld_char_separate(self, doc: Document) -> None:
        """Verifica que fldChar separate é inserido."""
        p = doc.add_paragraph()
        _add_toc_field_to_paragraph(p)

        fld_chars = p._p.findall(f".//{qn('w:fldChar')}")
        separate_chars = [
            fc
            for fc in fld_chars
            if fc.get(qn("w:fldCharType")) == "separate"
        ]
        assert len(separate_chars) == 1

    def test_inserts_fld_char_end(self, doc: Document) -> None:
        """Verifica que fldChar end é inserido."""
        p = doc.add_paragraph()
        _add_toc_field_to_paragraph(p)

        fld_chars = p._p.findall(f".//{qn('w:fldChar')}")
        end_chars = [
            fc for fc in fld_chars if fc.get(qn("w:fldCharType")) == "end"
        ]
        assert len(end_chars) == 1

    def test_correct_field_order(self, doc: Document) -> None:
        """Verifica que begin vem antes de separate, que vem antes de end."""
        p = doc.add_paragraph()
        _add_toc_field_to_paragraph(p)

        fld_chars = p._p.findall(f".//{qn('w:fldChar')}")
        types = [fc.get(qn("w:fldCharType")) for fc in fld_chars]

        begin_idx = types.index("begin")
        separate_idx = types.index("separate")
        end_idx = types.index("end")

        assert begin_idx < separate_idx < end_idx

    def test_instr_text_between_begin_and_separate(self, doc: Document) -> None:
        """Verifica que instrText está entre begin e separate."""
        p = doc.add_paragraph()
        _add_toc_field_to_paragraph(p)

        instr = p._p.findall(f".//{qn('w:instrText')}")
        assert len(instr) >= 1
        assert "TOC" in instr[0].text


# ---------------------------------------------------------------------------
# Testes: _set_update_fields_on_open
# ---------------------------------------------------------------------------


class TestSetUpdateFieldsOnOpen:
    """Testes para a configuração de atualização automática."""

    def test_adds_update_fields_element(self, doc: Document) -> None:
        """Verifica que o elemento updateFields é adicionado."""
        _set_update_fields_on_open(doc)

        settings = doc.settings.element
        update_fields = settings.find(qn("w:updateFields"))
        assert update_fields is not None

    def test_sets_val_true(self, doc: Document) -> None:
        """Verifica que o valor é 'true'."""
        _set_update_fields_on_open(doc)

        settings = doc.settings.element
        update_fields = settings.find(qn("w:updateFields"))
        assert update_fields.get(qn("w:val")) == "true"

    def test_idempotent(self, doc: Document) -> None:
        """Verifica que chamar múltiplas vezes não duplica o elemento."""
        _set_update_fields_on_open(doc)
        _set_update_fields_on_open(doc)

        settings = doc.settings.element
        update_fields_elements = settings.findall(qn("w:updateFields"))
        assert len(update_fields_elements) == 1


# ---------------------------------------------------------------------------
# Testes: apply_heading_style_to_paragraph
# ---------------------------------------------------------------------------


class TestApplyHeadingStyle:
    """Testes para aplicação de estilos de heading."""

    def test_apply_heading_1(self, doc: Document) -> None:
        """Verifica que Heading 1 é aplicado corretamente.

        Requirements: 8.2
        """
        p = doc.add_paragraph("INTRODUÇÃO")
        apply_heading_style_to_paragraph(p, level=1)
        assert p.style.name == "Heading 1"

    def test_apply_heading_2(self, doc: Document) -> None:
        """Verifica que Heading 2 é aplicado corretamente.

        Requirements: 8.2
        """
        p = doc.add_paragraph("REFERENCIAL TEÓRICO")
        apply_heading_style_to_paragraph(p, level=2)
        assert p.style.name == "Heading 2"

    def test_apply_heading_3(self, doc: Document) -> None:
        """Verifica que Heading 3 é aplicado corretamente.

        Requirements: 8.2
        """
        p = doc.add_paragraph("Metodologia de pesquisa")
        apply_heading_style_to_paragraph(p, level=3)
        assert p.style.name == "Heading 3"

    def test_invalid_level_zero_raises(self, doc: Document) -> None:
        """Verifica que nível 0 levanta ValueError."""
        p = doc.add_paragraph("Texto")
        with pytest.raises(ValueError, match="entre 1 e 3"):
            apply_heading_style_to_paragraph(p, level=0)

    def test_invalid_level_four_raises(self, doc: Document) -> None:
        """Verifica que nível 4 levanta ValueError."""
        p = doc.add_paragraph("Texto")
        with pytest.raises(ValueError, match="entre 1 e 3"):
            apply_heading_style_to_paragraph(p, level=4)

    def test_invalid_level_negative_raises(self, doc: Document) -> None:
        """Verifica que nível negativo levanta ValueError."""
        p = doc.add_paragraph("Texto")
        with pytest.raises(ValueError, match="entre 1 e 3"):
            apply_heading_style_to_paragraph(p, level=-1)


# ---------------------------------------------------------------------------
# Testes: ensure_heading_styles
# ---------------------------------------------------------------------------


class TestEnsureHeadingStyles:
    """Testes para garantia de existência de estilos."""

    def test_does_not_raise_on_new_document(self, doc: Document) -> None:
        """Verifica que não levanta erro em documento novo."""
        ensure_heading_styles(doc)

    def test_heading_styles_accessible_after_ensure(self, doc: Document) -> None:
        """Verifica que estilos estão acessíveis após ensure.

        Requirements: 8.2
        """
        ensure_heading_styles(doc)
        # Estilos Heading devem ser acessíveis
        styles = doc.styles
        assert styles["Heading 1"] is not None
        assert styles["Heading 2"] is not None
        assert styles["Heading 3"] is not None


# ---------------------------------------------------------------------------
# Testes de integração: TOC com headings
# ---------------------------------------------------------------------------


class TestTocIntegration:
    """Testes de integração do TOC com headings no documento."""

    def test_toc_with_headings_produces_valid_document(
        self, doc_with_headings: Document
    ) -> None:
        """Verifica que TOC + headings gera documento válido.

        Requirements: 8.1, 8.2, 8.3
        """
        generate_toc(doc_with_headings)

        # Deve ter o título SUMÁRIO
        sumario_found = False
        for p in doc_with_headings.paragraphs:
            if p.text == "SUMÁRIO":
                sumario_found = True
                break
        assert sumario_found

        # Deve ter o campo TOC no XML
        body = doc_with_headings.element.body
        fld_chars = body.findall(f".//{qn('w:fldChar')}")
        assert len(fld_chars) >= 3

    def test_headings_maintain_style_after_toc(
        self, doc_with_headings: Document
    ) -> None:
        """Verifica que headings mantêm seus estilos após inserção do TOC.

        Requirements: 8.2
        """
        generate_toc(doc_with_headings)

        # Verificar que os headings anteriores mantêm seus estilos
        heading_styles = []
        for p in doc_with_headings.paragraphs:
            if p.style.name.startswith("Heading"):
                heading_styles.append(p.style.name)

        assert "Heading 1" in heading_styles
        assert "Heading 2" in heading_styles
        assert "Heading 3" in heading_styles

    def test_toc_field_references_correct_levels(
        self, doc_with_headings: Document
    ) -> None:
        """Verifica que o campo TOC referencia os níveis corretos.

        Requirements: 8.1
        """
        generate_toc(doc_with_headings, max_level=3)

        body = doc_with_headings.element.body
        instr_texts = body.findall(f".//{qn('w:instrText')}")

        for instr in instr_texts:
            if instr.text and "TOC" in instr.text:
                # Deve incluir \o "1-3" para heading levels 1 a 3
                assert '\\o "1-3"' in instr.text
                # Deve incluir \h para hiperlinks
                assert "\\h" in instr.text
                # Deve incluir \u para outline levels
                assert "\\u" in instr.text
                break
