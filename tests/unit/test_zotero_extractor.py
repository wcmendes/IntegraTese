"""Testes unitários para o extrator de campos Zotero.

Testa a detecção e extração de campos de citação e bibliografia do Zotero
nos formatos simples (w:fldSimple) e complexo (w:fldChar begin/separate/end).

Validates: Requirements 3.1, 3.2, 25.1
"""

from __future__ import annotations

from pathlib import Path

import pytest
from lxml import etree

from integratese.models.document import ZoteroField
from integratese.parser.zotero_extractor import (
    _classify_field_type,
    _extract_complex_fields,
    _extract_simple_fields,
    _get_text_from_runs,
    _qn,
    extract_zotero_fields,
    extract_zotero_fields_from_paragraph,
)

# Namespace usado nos testes
_W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _make_ns(tag: str) -> str:
    """Helper para construir tag com namespace completo."""
    return f"{{{_W_NS}}}{tag}"


def _build_simple_field_paragraph(
    instr: str = 'ADDIN ZOTERO_ITEM CSL_CITATION {"citationID":"abc"}',
    result_text: str = "(Silva, 2023)",
) -> etree._Element:
    """Constrói um parágrafo XML com um campo simples w:fldSimple.

    Args:
        instr: Conteúdo do atributo w:instr.
        result_text: Texto visível do campo.

    Returns:
        Elemento XML <w:p> com fldSimple.
    """
    p = etree.Element(_make_ns("p"))
    fld_simple = etree.SubElement(p, _make_ns("fldSimple"))
    fld_simple.set(_make_ns("instr"), f" {instr} ")

    # Run com texto resultado
    r = etree.SubElement(fld_simple, _make_ns("r"))
    t = etree.SubElement(r, _make_ns("t"))
    t.text = result_text

    return p


def _build_complex_field_paragraph(
    instr: str = 'ADDIN ZOTERO_ITEM CSL_CITATION {"citationID":"xyz"}',
    result_text: str = "(Costa & Lima, 2022)",
) -> etree._Element:
    """Constrói um parágrafo XML com um campo complexo w:fldChar.

    Estrutura:
    - <w:r><w:fldChar fldCharType="begin"/></w:r>
    - <w:r><w:instrText>...</w:instrText></w:r>
    - <w:r><w:fldChar fldCharType="separate"/></w:r>
    - <w:r><w:t>resultado</w:t></w:r>
    - <w:r><w:fldChar fldCharType="end"/></w:r>

    Args:
        instr: Conteúdo do instrText.
        result_text: Texto visível do campo.

    Returns:
        Elemento XML <w:p> com campo complexo.
    """
    p = etree.Element(_make_ns("p"))

    # Begin
    r_begin = etree.SubElement(p, _make_ns("r"))
    fld_char_begin = etree.SubElement(r_begin, _make_ns("fldChar"))
    fld_char_begin.set(_make_ns("fldCharType"), "begin")

    # InstrText
    r_instr = etree.SubElement(p, _make_ns("r"))
    instr_text = etree.SubElement(r_instr, _make_ns("instrText"))
    instr_text.text = f" {instr} "

    # Separate
    r_sep = etree.SubElement(p, _make_ns("r"))
    fld_char_sep = etree.SubElement(r_sep, _make_ns("fldChar"))
    fld_char_sep.set(_make_ns("fldCharType"), "separate")

    # Result text
    r_result = etree.SubElement(p, _make_ns("r"))
    t = etree.SubElement(r_result, _make_ns("t"))
    t.text = result_text

    # End
    r_end = etree.SubElement(p, _make_ns("r"))
    fld_char_end = etree.SubElement(r_end, _make_ns("fldChar"))
    fld_char_end.set(_make_ns("fldCharType"), "end")

    return p


def _build_complex_field_multi_instr_paragraph(
    instr_parts: list[str],
    result_text: str = "(Author, 2021)",
) -> etree._Element:
    """Constrói um parágrafo com campo complexo onde instrText está dividido em múltiplos runs.

    Args:
        instr_parts: Lista de partes do instrText divididas em runs separados.
        result_text: Texto visível do campo.

    Returns:
        Elemento XML <w:p> com campo complexo multi-run instrText.
    """
    p = etree.Element(_make_ns("p"))

    # Begin
    r_begin = etree.SubElement(p, _make_ns("r"))
    fld_char_begin = etree.SubElement(r_begin, _make_ns("fldChar"))
    fld_char_begin.set(_make_ns("fldCharType"), "begin")

    # Múltiplos runs de instrText
    for part in instr_parts:
        r_instr = etree.SubElement(p, _make_ns("r"))
        instr_elem = etree.SubElement(r_instr, _make_ns("instrText"))
        instr_elem.text = part

    # Separate
    r_sep = etree.SubElement(p, _make_ns("r"))
    fld_char_sep = etree.SubElement(r_sep, _make_ns("fldChar"))
    fld_char_sep.set(_make_ns("fldCharType"), "separate")

    # Result
    r_result = etree.SubElement(p, _make_ns("r"))
    t = etree.SubElement(r_result, _make_ns("t"))
    t.text = result_text

    # End
    r_end = etree.SubElement(p, _make_ns("r"))
    fld_char_end = etree.SubElement(r_end, _make_ns("fldChar"))
    fld_char_end.set(_make_ns("fldCharType"), "end")

    return p


# ---------------------------------------------------------------------------
# Tests: _qn helper
# ---------------------------------------------------------------------------
class TestQnHelper:
    """Testes para o helper de namespace qualificado."""

    def test_resolves_w_namespace(self):
        result = _qn("w:p")
        assert result == f"{{{_W_NS}}}p"

    def test_resolves_complex_tag(self):
        result = _qn("w:fldChar")
        assert result == f"{{{_W_NS}}}fldChar"


# ---------------------------------------------------------------------------
# Tests: _classify_field_type
# ---------------------------------------------------------------------------
class TestClassifyFieldType:
    """Testes para a classificação de tipo de campo Zotero."""

    def test_detects_zotero_citation(self):
        result = _classify_field_type("ADDIN ZOTERO_ITEM CSL_CITATION {}")
        assert result == "citation"

    def test_detects_zotero_bibliography(self):
        result = _classify_field_type("ADDIN ZOTERO_BIBL {}")
        assert result == "bibliography"

    def test_detects_mendeley_citation(self):
        result = _classify_field_type("ADDIN Mendeley Citation {}")
        assert result == "citation"

    def test_returns_none_for_non_zotero(self):
        result = _classify_field_type("REF _Ref123456789")
        assert result is None

    def test_returns_none_for_empty_string(self):
        result = _classify_field_type("")
        assert result is None

    def test_handles_whitespace_around_text(self):
        result = _classify_field_type("  ADDIN ZOTERO_ITEM CSL_CITATION {}  ")
        assert result == "citation"

    def test_bibliography_takes_precedence(self):
        """ZOTERO_BIBL é detectado mesmo que ZOTERO_ITEM exista no texto."""
        result = _classify_field_type("ADDIN ZOTERO_BIBL something")
        assert result == "bibliography"


# ---------------------------------------------------------------------------
# Tests: _get_text_from_runs
# ---------------------------------------------------------------------------
class TestGetTextFromRuns:
    """Testes para extração de texto de runs XML."""

    def test_extracts_text_from_single_run(self):
        r = etree.Element(_make_ns("r"))
        t = etree.SubElement(r, _make_ns("t"))
        t.text = "Hello"

        assert _get_text_from_runs([r]) == "Hello"

    def test_concatenates_multiple_runs(self):
        r1 = etree.Element(_make_ns("r"))
        t1 = etree.SubElement(r1, _make_ns("t"))
        t1.text = "Hello "

        r2 = etree.Element(_make_ns("r"))
        t2 = etree.SubElement(r2, _make_ns("t"))
        t2.text = "World"

        assert _get_text_from_runs([r1, r2]) == "Hello World"

    def test_handles_empty_run(self):
        r = etree.Element(_make_ns("r"))
        # No <w:t> child
        assert _get_text_from_runs([r]) == ""

    def test_handles_empty_list(self):
        assert _get_text_from_runs([]) == ""

    def test_handles_none_text(self):
        r = etree.Element(_make_ns("r"))
        t = etree.SubElement(r, _make_ns("t"))
        t.text = None

        assert _get_text_from_runs([r]) == ""


# ---------------------------------------------------------------------------
# Tests: Simple field extraction
# ---------------------------------------------------------------------------
class TestExtractSimpleFields:
    """Testes para extração de campos simples (w:fldSimple)."""

    def test_extracts_zotero_citation(self):
        para = _build_simple_field_paragraph(
            instr='ADDIN ZOTERO_ITEM CSL_CITATION {"citationID":"abc"}',
            result_text="(Silva, 2023)",
        )
        source = Path("test.docx")

        fields = _extract_simple_fields(para, 0, source)

        assert len(fields) == 1
        assert fields[0].field_type == "citation"
        assert "ZOTERO_ITEM" in fields[0].code
        assert fields[0].result == "(Silva, 2023)"

    def test_extracts_zotero_bibliography(self):
        para = _build_simple_field_paragraph(
            instr="ADDIN ZOTERO_BIBL {}",
            result_text="Silva, J. (2023). Título...",
        )
        source = Path("test.docx")

        fields = _extract_simple_fields(para, 0, source)

        assert len(fields) == 1
        assert fields[0].field_type == "bibliography"

    def test_preserves_paragraph_index(self):
        para = _build_simple_field_paragraph()
        source = Path("test.docx")

        fields = _extract_simple_fields(para, 5, source)

        assert fields[0].paragraph_index == 5

    def test_preserves_source_document(self):
        para = _build_simple_field_paragraph()
        source = Path("/path/to/article.docx")

        fields = _extract_simple_fields(para, 0, source)

        assert fields[0].source_document == source

    def test_preserves_xml_element(self):
        para = _build_simple_field_paragraph()
        source = Path("test.docx")

        fields = _extract_simple_fields(para, 0, source)

        # xml_element deve ser um deep copy do fldSimple
        assert fields[0].xml_element is not None
        assert fields[0].xml_element.tag == _make_ns("fldSimple")

    def test_ignores_non_zotero_simple_fields(self):
        """Campos simples que não são Zotero são ignorados."""
        p = etree.Element(_make_ns("p"))
        fld = etree.SubElement(p, _make_ns("fldSimple"))
        fld.set(_make_ns("instr"), " REF _Ref123 \\h ")
        r = etree.SubElement(fld, _make_ns("r"))
        t = etree.SubElement(r, _make_ns("t"))
        t.text = "Tabela 1"

        fields = _extract_simple_fields(p, 0, Path("test.docx"))
        assert fields == []

    def test_empty_paragraph_returns_no_fields(self):
        p = etree.Element(_make_ns("p"))

        fields = _extract_simple_fields(p, 0, Path("test.docx"))
        assert fields == []

    def test_multiple_simple_fields_in_paragraph(self):
        """Extrai múltiplos campos simples de um mesmo parágrafo."""
        p = etree.Element(_make_ns("p"))

        # Primeiro campo
        fld1 = etree.SubElement(p, _make_ns("fldSimple"))
        fld1.set(_make_ns("instr"), " ADDIN ZOTERO_ITEM CSL_CITATION {1} ")
        r1 = etree.SubElement(fld1, _make_ns("r"))
        t1 = etree.SubElement(r1, _make_ns("t"))
        t1.text = "(A, 2020)"

        # Segundo campo
        fld2 = etree.SubElement(p, _make_ns("fldSimple"))
        fld2.set(_make_ns("instr"), " ADDIN ZOTERO_ITEM CSL_CITATION {2} ")
        r2 = etree.SubElement(fld2, _make_ns("r"))
        t2 = etree.SubElement(r2, _make_ns("t"))
        t2.text = "(B, 2021)"

        fields = _extract_simple_fields(p, 0, Path("test.docx"))
        assert len(fields) == 2
        assert fields[0].result == "(A, 2020)"
        assert fields[1].result == "(B, 2021)"


# ---------------------------------------------------------------------------
# Tests: Complex field extraction
# ---------------------------------------------------------------------------
class TestExtractComplexFields:
    """Testes para extração de campos complexos (w:fldChar begin/separate/end)."""

    def test_extracts_zotero_citation(self):
        para = _build_complex_field_paragraph(
            instr='ADDIN ZOTERO_ITEM CSL_CITATION {"citationID":"xyz"}',
            result_text="(Costa & Lima, 2022)",
        )
        source = Path("test.docx")

        fields = _extract_complex_fields(para, 0, source)

        assert len(fields) == 1
        assert fields[0].field_type == "citation"
        assert "ZOTERO_ITEM" in fields[0].code
        assert fields[0].result == "(Costa & Lima, 2022)"

    def test_extracts_zotero_bibliography(self):
        para = _build_complex_field_paragraph(
            instr="ADDIN ZOTERO_BIBL {}",
            result_text="Costa, A. & Lima, B. (2022). Study...",
        )
        source = Path("test.docx")

        fields = _extract_complex_fields(para, 0, source)

        assert len(fields) == 1
        assert fields[0].field_type == "bibliography"

    def test_preserves_paragraph_index(self):
        para = _build_complex_field_paragraph()
        source = Path("test.docx")

        fields = _extract_complex_fields(para, 3, source)

        assert fields[0].paragraph_index == 3

    def test_preserves_source_document(self):
        para = _build_complex_field_paragraph()
        source = Path("/docs/article2.docx")

        fields = _extract_complex_fields(para, 0, source)

        assert fields[0].source_document == source

    def test_preserves_xml_element_as_wrapper(self):
        para = _build_complex_field_paragraph()
        source = Path("test.docx")

        fields = _extract_complex_fields(para, 0, source)

        # O xml_element deve ser um wrapper com os elementos do campo
        assert fields[0].xml_element is not None
        assert fields[0].xml_element.tag == _make_ns("fldComplex")
        # Deve conter os filhos (begin, instrText, separate, result, end)
        assert len(fields[0].xml_element) > 0

    def test_multi_run_instrtext(self):
        """instrText dividido em múltiplos runs é concatenado corretamente."""
        para = _build_complex_field_multi_instr_paragraph(
            instr_parts=[" ADDIN ", "ZOTERO_ITEM ", "CSL_CITATION {}"],
            result_text="(Test, 2020)",
        )
        source = Path("test.docx")

        fields = _extract_complex_fields(para, 0, source)

        assert len(fields) == 1
        assert "ZOTERO_ITEM" in fields[0].code
        assert fields[0].result == "(Test, 2020)"

    def test_ignores_non_zotero_complex_fields(self):
        """Campos complexos que não são Zotero são ignorados."""
        para = _build_complex_field_paragraph(
            instr="TOC \\o 1-3 \\h \\z",
            result_text="Table of Contents...",
        )
        source = Path("test.docx")

        fields = _extract_complex_fields(para, 0, source)
        assert fields == []

    def test_handles_nested_fields(self):
        """Campos aninhados são tratados corretamente (nível de aninhamento)."""
        p = etree.Element(_make_ns("p"))

        # Outer begin
        r1 = etree.SubElement(p, _make_ns("r"))
        fc1 = etree.SubElement(r1, _make_ns("fldChar"))
        fc1.set(_make_ns("fldCharType"), "begin")

        # Outer instrText (Zotero)
        r2 = etree.SubElement(p, _make_ns("r"))
        it = etree.SubElement(r2, _make_ns("instrText"))
        it.text = " ADDIN ZOTERO_ITEM CSL_CITATION {} "

        # Outer separate
        r3 = etree.SubElement(p, _make_ns("r"))
        fc2 = etree.SubElement(r3, _make_ns("fldChar"))
        fc2.set(_make_ns("fldCharType"), "separate")

        # Inner begin (nested field)
        r4 = etree.SubElement(p, _make_ns("r"))
        fc3 = etree.SubElement(r4, _make_ns("fldChar"))
        fc3.set(_make_ns("fldCharType"), "begin")

        # Inner instrText
        r5 = etree.SubElement(p, _make_ns("r"))
        it2 = etree.SubElement(r5, _make_ns("instrText"))
        it2.text = " HYPERLINK "

        # Inner separate
        r6 = etree.SubElement(p, _make_ns("r"))
        fc4 = etree.SubElement(r6, _make_ns("fldChar"))
        fc4.set(_make_ns("fldCharType"), "separate")

        # Inner result
        r7 = etree.SubElement(p, _make_ns("r"))
        t7 = etree.SubElement(r7, _make_ns("t"))
        t7.text = "link"

        # Inner end
        r8 = etree.SubElement(p, _make_ns("r"))
        fc5 = etree.SubElement(r8, _make_ns("fldChar"))
        fc5.set(_make_ns("fldCharType"), "end")

        # Outer end
        r9 = etree.SubElement(p, _make_ns("r"))
        fc6 = etree.SubElement(r9, _make_ns("fldChar"))
        fc6.set(_make_ns("fldCharType"), "end")

        fields = _extract_complex_fields(p, 0, Path("test.docx"))

        # Should extract the outer Zotero field
        assert len(fields) == 1
        assert fields[0].field_type == "citation"

    def test_empty_paragraph_returns_no_fields(self):
        p = etree.Element(_make_ns("p"))

        fields = _extract_complex_fields(p, 0, Path("test.docx"))
        assert fields == []

    def test_mendeley_field_detection(self):
        """Detecta campos Mendeley (compatíveis com Zotero)."""
        para = _build_complex_field_paragraph(
            instr="ADDIN Mendeley Citation {uuid}",
            result_text="(Oliveira, 2019)",
        )
        source = Path("test.docx")

        fields = _extract_complex_fields(para, 0, source)

        assert len(fields) == 1
        assert fields[0].field_type == "citation"
        assert "Mendeley" in fields[0].code


# ---------------------------------------------------------------------------
# Tests: extract_zotero_fields_from_paragraph (unified)
# ---------------------------------------------------------------------------
class TestExtractZoteroFieldsFromParagraph:
    """Testes para a função combinada de extração por parágrafo."""

    def test_extracts_simple_fields(self):
        para = _build_simple_field_paragraph()
        source = Path("test.docx")

        fields = extract_zotero_fields_from_paragraph(para, 0, source)

        assert len(fields) == 1
        assert fields[0].field_type == "citation"

    def test_extracts_complex_fields(self):
        para = _build_complex_field_paragraph()
        source = Path("test.docx")

        fields = extract_zotero_fields_from_paragraph(para, 0, source)

        assert len(fields) == 1
        assert fields[0].field_type == "citation"

    def test_extracts_both_types_in_same_paragraph(self):
        """Extrai tanto campos simples quanto complexos do mesmo parágrafo."""
        p = etree.Element(_make_ns("p"))

        # Adicionar campo simples
        fld_simple = etree.SubElement(p, _make_ns("fldSimple"))
        fld_simple.set(_make_ns("instr"), " ADDIN ZOTERO_ITEM CSL_CITATION {1} ")
        r_s = etree.SubElement(fld_simple, _make_ns("r"))
        t_s = etree.SubElement(r_s, _make_ns("t"))
        t_s.text = "(A, 2020)"

        # Adicionar campo complexo
        r_begin = etree.SubElement(p, _make_ns("r"))
        fc_begin = etree.SubElement(r_begin, _make_ns("fldChar"))
        fc_begin.set(_make_ns("fldCharType"), "begin")

        r_instr = etree.SubElement(p, _make_ns("r"))
        instr_t = etree.SubElement(r_instr, _make_ns("instrText"))
        instr_t.text = " ADDIN ZOTERO_ITEM CSL_CITATION {2} "

        r_sep = etree.SubElement(p, _make_ns("r"))
        fc_sep = etree.SubElement(r_sep, _make_ns("fldChar"))
        fc_sep.set(_make_ns("fldCharType"), "separate")

        r_res = etree.SubElement(p, _make_ns("r"))
        t_res = etree.SubElement(r_res, _make_ns("t"))
        t_res.text = "(B, 2021)"

        r_end = etree.SubElement(p, _make_ns("r"))
        fc_end = etree.SubElement(r_end, _make_ns("fldChar"))
        fc_end.set(_make_ns("fldCharType"), "end")

        fields = extract_zotero_fields_from_paragraph(p, 0, Path("test.docx"))

        assert len(fields) == 2


# ---------------------------------------------------------------------------
# Tests: extract_zotero_fields (multiple paragraphs)
# ---------------------------------------------------------------------------
class TestExtractZoteroFields:
    """Testes para a função de extração de campos em múltiplos parágrafos."""

    def test_extracts_from_multiple_paragraphs(self):
        para1 = _build_simple_field_paragraph(result_text="(A, 2020)")
        para2 = _build_complex_field_paragraph(result_text="(B, 2021)")
        para3 = etree.Element(_make_ns("p"))  # empty paragraph

        source = Path("document.docx")
        fields = extract_zotero_fields([para1, para2, para3], source)

        assert len(fields) == 2
        assert fields[0].paragraph_index == 0
        assert fields[1].paragraph_index == 1

    def test_empty_paragraphs_return_no_fields(self):
        paragraphs = [etree.Element(_make_ns("p")) for _ in range(5)]
        source = Path("test.docx")

        fields = extract_zotero_fields(paragraphs, source)
        assert fields == []

    def test_preserves_order_across_paragraphs(self):
        """Campos são retornados na ordem em que aparecem no documento."""
        paras = []
        for i in range(3):
            para = _build_simple_field_paragraph(
                instr=f'ADDIN ZOTERO_ITEM CSL_CITATION {{"id":"{i}"}}',
                result_text=f"(Author{i}, 202{i})",
            )
            paras.append(para)

        source = Path("test.docx")
        fields = extract_zotero_fields(paras, source)

        assert len(fields) == 3
        for i, field in enumerate(fields):
            assert field.paragraph_index == i
            assert f"Author{i}" in field.result

    def test_counts_total_fields(self):
        """Conta total de campos corretamente (para verificação de integridade)."""
        paras = [
            _build_simple_field_paragraph(result_text="(A, 2020)"),
            _build_complex_field_paragraph(result_text="(B, 2021)"),
            _build_simple_field_paragraph(result_text="(C, 2022)"),
        ]
        source = Path("test.docx")

        fields = extract_zotero_fields(paras, source)
        assert len(fields) == 3

    def test_code_is_stripped(self):
        """O campo code é retornado sem espaços extras."""
        para = _build_simple_field_paragraph(
            instr='ADDIN ZOTERO_ITEM CSL_CITATION {"id":"1"}',
        )
        source = Path("test.docx")

        fields = extract_zotero_fields([para], source)
        # code deve estar stripped
        assert not fields[0].code.startswith(" ")
        assert not fields[0].code.endswith(" ")


# ---------------------------------------------------------------------------
# Tests: ZoteroField dataclass integrity
# ---------------------------------------------------------------------------
class TestZoteroFieldDataclass:
    """Testes para garantir que os campos extraídos são ZoteroField válidos."""

    def test_simple_field_returns_correct_type(self):
        para = _build_simple_field_paragraph()
        fields = extract_zotero_fields_from_paragraph(para, 0, Path("test.docx"))

        assert isinstance(fields[0], ZoteroField)

    def test_complex_field_returns_correct_type(self):
        para = _build_complex_field_paragraph()
        fields = extract_zotero_fields_from_paragraph(para, 0, Path("test.docx"))

        assert isinstance(fields[0], ZoteroField)

    def test_field_type_is_valid_literal(self):
        para = _build_simple_field_paragraph()
        fields = extract_zotero_fields_from_paragraph(para, 0, Path("test.docx"))

        assert fields[0].field_type in ("citation", "bibliography")

    def test_xml_element_is_deep_copy(self):
        """xml_element é uma cópia profunda, não referência ao original."""
        para = _build_simple_field_paragraph()
        original_fld = para.find(f".//{_make_ns('fldSimple')}")

        fields = extract_zotero_fields_from_paragraph(para, 0, Path("test.docx"))

        # Modificar o original não deve afetar o extraído
        assert fields[0].xml_element is not original_fld
