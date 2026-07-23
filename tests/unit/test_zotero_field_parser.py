"""Testes unitários para o parser de campos Zotero.

Testa a detecção e parsing de campos simples (w:fldSimple) e
campos complexos (w:fldChar begin/separate/end), incluindo
classificação de campos Zotero e Mendeley.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from lxml import etree

from integratese.models.document import ZoteroField
from integratese.zotero.field_parser import (
    ParsedField,
    WORD_NAMESPACES,
    classify_field,
    extract_zotero_fields_from_element,
    is_zotero_field,
    parse_all_fields,
    parse_complex_fields,
    parse_simple_fields,
    parse_zotero_fields,
    parsed_field_to_zotero_field,
)

# Helpers para construção de XML de teste
_W = WORD_NAMESPACES["w"]


def _w(tag: str) -> str:
    """Cria tag com namespace w:."""
    return f"{{{_W}}}{tag}"


def _make_paragraph(*children: etree._Element) -> etree._Element:
    """Cria um elemento <w:p> com filhos fornecidos."""
    p = etree.Element(_w("p"))
    for child in children:
        p.append(child)
    return p


def _make_run(text: str) -> etree._Element:
    """Cria um <w:r> com <w:t> contendo o texto."""
    r = etree.Element(_w("r"))
    t = etree.SubElement(r, _w("t"))
    t.text = text
    return r


def _make_fld_simple(instr: str, result_text: str) -> etree._Element:
    """Cria um <w:fldSimple w:instr='...'> com run de resultado."""
    fld = etree.Element(_w("fldSimple"))
    fld.set(_w("instr"), instr)
    r = etree.SubElement(fld, _w("r"))
    t = etree.SubElement(r, _w("t"))
    t.text = result_text
    return fld


def _make_fld_char(fld_char_type: str) -> etree._Element:
    """Cria um <w:r> contendo <w:fldChar w:fldCharType='...'/>."""
    r = etree.Element(_w("r"))
    fld_char = etree.SubElement(r, _w("fldChar"))
    fld_char.set(_w("fldCharType"), fld_char_type)
    return r


def _make_instr_run(text: str) -> etree._Element:
    """Cria um <w:r> contendo <w:instrText> com texto."""
    r = etree.Element(_w("r"))
    instr = etree.SubElement(r, _w("instrText"))
    instr.text = text
    return r


def _make_complex_field(instr_text: str, result_text: str) -> list[etree._Element]:
    """Cria os elementos de um campo complexo completo (begin/instr/separate/result/end)."""
    return [
        _make_fld_char("begin"),
        _make_instr_run(instr_text),
        _make_fld_char("separate"),
        _make_run(result_text),
        _make_fld_char("end"),
    ]


class TestClassifyField:
    """Testes de classificação de campos pelo instrText."""

    def test_zotero_item_is_citation(self) -> None:
        """Campo 'ADDIN ZOTERO_ITEM' é classificado como citação."""
        assert classify_field("ADDIN ZOTERO_ITEM CSL_CITATION {}") == "citation"

    def test_mendeley_is_citation(self) -> None:
        """Campo 'ADDIN Mendeley' é classificado como citação."""
        assert classify_field("ADDIN Mendeley Citation{...}") == "citation"

    def test_zotero_bibl_is_bibliography(self) -> None:
        """Campo 'ADDIN ZOTERO_BIBL' é classificado como bibliografia."""
        assert classify_field("ADDIN ZOTERO_BIBL {...}") == "bibliography"

    def test_mendeley_bibliography_is_bibliography(self) -> None:
        """Campo 'ADDIN Mendeley Bibliography' é classificado como bibliografia."""
        assert classify_field("ADDIN Mendeley Bibliography CSL_BIBLIOGRAPHY") == "bibliography"

    def test_non_zotero_field_returns_none(self) -> None:
        """Campo não-Zotero retorna None."""
        assert classify_field("TOC \\o \"1-3\"") is None

    def test_empty_string_returns_none(self) -> None:
        """String vazia retorna None."""
        assert classify_field("") is None

    def test_whitespace_stripped(self) -> None:
        """Espaços extras no início e fim não afetam classificação."""
        assert classify_field("  ADDIN ZOTERO_ITEM CSL_CITATION  ") == "citation"

    def test_bibliography_takes_priority_over_citation(self) -> None:
        """Se ambos padrões estiverem presentes, bibliografia tem prioridade."""
        # Caso teórico improvável, mas garante ordem de verificação
        assert classify_field("ADDIN ZOTERO_BIBL ADDIN ZOTERO_ITEM") == "bibliography"


class TestIsZoteroField:
    """Testes da função is_zotero_field."""

    def test_zotero_item_is_true(self) -> None:
        assert is_zotero_field("ADDIN ZOTERO_ITEM CSL_CITATION") is True

    def test_mendeley_is_true(self) -> None:
        assert is_zotero_field("ADDIN Mendeley Citation") is True

    def test_zotero_bibl_is_true(self) -> None:
        assert is_zotero_field("ADDIN ZOTERO_BIBL") is True

    def test_toc_field_is_false(self) -> None:
        assert is_zotero_field("TOC \\o \"1-3\"") is False

    def test_hyperlink_field_is_false(self) -> None:
        assert is_zotero_field("HYPERLINK \"http://example.com\"") is False

    def test_page_field_is_false(self) -> None:
        assert is_zotero_field("PAGE") is False


class TestParseSimpleFields:
    """Testes de parsing de campos simples (w:fldSimple)."""

    def test_detects_zotero_simple_field(self) -> None:
        """Detecta campo Zotero no formato fldSimple."""
        fld = _make_fld_simple(
            "ADDIN ZOTERO_ITEM CSL_CITATION {\"citationID\":\"abc123\"}",
            "(Smith, 2020)",
        )
        para = _make_paragraph(fld)
        fields = parse_simple_fields(para)

        assert len(fields) == 1
        assert fields[0].field_format == "simple"
        assert fields[0].is_zotero is True
        assert fields[0].field_type == "citation"

    def test_extracts_instr_text(self) -> None:
        """Extrai corretamente o instrText do campo simples."""
        instr = "ADDIN ZOTERO_ITEM CSL_CITATION {\"citationID\":\"test\"}"
        fld = _make_fld_simple(instr, "(Author, 2021)")
        para = _make_paragraph(fld)
        fields = parse_simple_fields(para)

        assert fields[0].instr_text == instr

    def test_extracts_result_text(self) -> None:
        """Extrai corretamente o texto resultado do campo simples."""
        fld = _make_fld_simple("ADDIN ZOTERO_ITEM CSL_CITATION {}", "(Jones, 2019)")
        para = _make_paragraph(fld)
        fields = parse_simple_fields(para)

        assert fields[0].result_text == "(Jones, 2019)"

    def test_detects_mendeley_simple_field(self) -> None:
        """Detecta campo Mendeley no formato fldSimple."""
        fld = _make_fld_simple("ADDIN Mendeley Citation{uuid}", "(Lee, 2022)")
        para = _make_paragraph(fld)
        fields = parse_simple_fields(para)

        assert len(fields) == 1
        assert fields[0].is_zotero is True
        assert fields[0].field_type == "citation"

    def test_detects_bibliography_simple_field(self) -> None:
        """Detecta campo de bibliografia no formato fldSimple."""
        fld = _make_fld_simple(
            "ADDIN ZOTERO_BIBL {\"uncited\":[]}",
            "Smith, J. (2020). Title. Journal.",
        )
        para = _make_paragraph(fld)
        fields = parse_simple_fields(para)

        assert len(fields) == 1
        assert fields[0].field_type == "bibliography"

    def test_non_zotero_simple_field(self) -> None:
        """Campos não-Zotero são detectados mas marcados como não-Zotero."""
        fld = _make_fld_simple("TOC \\o \"1-3\"", "Table of Contents")
        para = _make_paragraph(fld)
        fields = parse_simple_fields(para)

        assert len(fields) == 1
        assert fields[0].is_zotero is False
        assert fields[0].field_type is None

    def test_empty_paragraph_returns_empty_list(self) -> None:
        """Parágrafo sem campos retorna lista vazia."""
        para = _make_paragraph(_make_run("texto normal"))
        fields = parse_simple_fields(para)

        assert fields == []

    def test_multiple_simple_fields(self) -> None:
        """Detecta múltiplos campos simples no mesmo parágrafo."""
        fld1 = _make_fld_simple("ADDIN ZOTERO_ITEM CSL_CITATION {}", "(A, 2020)")
        fld2 = _make_fld_simple("ADDIN ZOTERO_ITEM CSL_CITATION {}", "(B, 2021)")
        para = _make_paragraph(fld1, fld2)
        fields = parse_simple_fields(para)

        assert len(fields) == 2

    def test_preserves_xml_elements(self) -> None:
        """Preserva os elementos XML no ParsedField."""
        fld = _make_fld_simple("ADDIN ZOTERO_ITEM CSL_CITATION {}", "(Test, 2023)")
        para = _make_paragraph(fld)
        fields = parse_simple_fields(para)

        assert len(fields[0].xml_elements) == 1
        assert fields[0].xml_elements[0].tag == _w("fldSimple")


class TestParseComplexFields:
    """Testes de parsing de campos complexos (w:fldChar begin/separate/end)."""

    def test_detects_zotero_complex_field(self) -> None:
        """Detecta campo Zotero no formato complexo."""
        elements = _make_complex_field(
            "ADDIN ZOTERO_ITEM CSL_CITATION {\"citationID\":\"xyz\"}",
            "(Author, 2020)",
        )
        para = _make_paragraph(*elements)
        fields = parse_complex_fields(para)

        assert len(fields) == 1
        assert fields[0].field_format == "complex"
        assert fields[0].is_zotero is True
        assert fields[0].field_type == "citation"

    def test_extracts_instr_text_from_complex(self) -> None:
        """Extrai corretamente o instrText do campo complexo."""
        instr = "ADDIN ZOTERO_ITEM CSL_CITATION {\"citationID\":\"test\"}"
        elements = _make_complex_field(instr, "(Result, 2021)")
        para = _make_paragraph(*elements)
        fields = parse_complex_fields(para)

        assert fields[0].instr_text == instr

    def test_extracts_result_text_from_complex(self) -> None:
        """Extrai corretamente o texto resultado do campo complexo."""
        elements = _make_complex_field(
            "ADDIN ZOTERO_ITEM CSL_CITATION {}",
            "(Johnson & Lee, 2019)",
        )
        para = _make_paragraph(*elements)
        fields = parse_complex_fields(para)

        assert fields[0].result_text == "(Johnson & Lee, 2019)"

    def test_detects_mendeley_complex_field(self) -> None:
        """Detecta campo Mendeley no formato complexo."""
        elements = _make_complex_field(
            "ADDIN Mendeley Citation{uuid-123}",
            "(Silva, 2022)",
        )
        para = _make_paragraph(*elements)
        fields = parse_complex_fields(para)

        assert len(fields) == 1
        assert fields[0].is_zotero is True
        assert fields[0].field_type == "citation"

    def test_detects_bibliography_complex_field(self) -> None:
        """Detecta campo de bibliografia no formato complexo."""
        elements = _make_complex_field(
            "ADDIN ZOTERO_BIBL {\"uncited\":[]}",
            "References list here...",
        )
        para = _make_paragraph(*elements)
        fields = parse_complex_fields(para)

        assert len(fields) == 1
        assert fields[0].field_type == "bibliography"

    def test_non_zotero_complex_field(self) -> None:
        """Campos complexos não-Zotero são detectados mas não classificados."""
        elements = _make_complex_field("PAGE", "5")
        para = _make_paragraph(*elements)
        fields = parse_complex_fields(para)

        assert len(fields) == 1
        assert fields[0].is_zotero is False
        assert fields[0].field_type is None

    def test_empty_paragraph_returns_empty(self) -> None:
        """Parágrafo sem campos complexos retorna lista vazia."""
        para = _make_paragraph(_make_run("texto simples"))
        fields = parse_complex_fields(para)

        assert fields == []

    def test_multi_part_instr_text(self) -> None:
        """InstrText dividido em múltiplos runs é concatenado corretamente."""
        begin = _make_fld_char("begin")
        instr1 = _make_instr_run("ADDIN ZOTERO_ITEM ")
        instr2 = _make_instr_run("CSL_CITATION {\"id\":1}")
        separate = _make_fld_char("separate")
        result = _make_run("(Multi, 2023)")
        end = _make_fld_char("end")
        para = _make_paragraph(begin, instr1, instr2, separate, result, end)
        fields = parse_complex_fields(para)

        assert len(fields) == 1
        assert "ADDIN ZOTERO_ITEM" in fields[0].instr_text
        assert "CSL_CITATION" in fields[0].instr_text

    def test_nested_fields_handled(self) -> None:
        """Campos aninhados são tratados corretamente (apenas o externo é retornado)."""
        # Campo externo contém um campo interno
        begin_outer = _make_fld_char("begin")
        instr_outer = _make_instr_run("ADDIN ZOTERO_ITEM CSL_CITATION {}")
        separate_outer = _make_fld_char("separate")
        # Campo aninhado dentro do resultado
        begin_inner = _make_fld_char("begin")
        instr_inner = _make_instr_run("HYPERLINK \"url\"")
        separate_inner = _make_fld_char("separate")
        result_inner = _make_run("link text")
        end_inner = _make_fld_char("end")
        end_outer = _make_fld_char("end")

        para = _make_paragraph(
            begin_outer, instr_outer, separate_outer,
            begin_inner, instr_inner, separate_inner, result_inner, end_inner,
            end_outer,
        )
        fields = parse_complex_fields(para)

        # Deve retornar apenas o campo externo (Zotero)
        assert len(fields) == 1
        assert fields[0].is_zotero is True

    def test_preserves_all_xml_elements(self) -> None:
        """Preserva todos os elementos XML do campo complexo."""
        elements = _make_complex_field(
            "ADDIN ZOTERO_ITEM CSL_CITATION {}",
            "(Test, 2020)",
        )
        para = _make_paragraph(*elements)
        fields = parse_complex_fields(para)

        # begin + instr + separate + result + end = 5 elements
        assert len(fields[0].xml_elements) == 5

    def test_multiple_complex_fields_in_paragraph(self) -> None:
        """Detecta múltiplos campos complexos no mesmo parágrafo."""
        field1 = _make_complex_field("ADDIN ZOTERO_ITEM CSL_CITATION {}", "(A, 2020)")
        field2 = _make_complex_field("ADDIN ZOTERO_ITEM CSL_CITATION {}", "(B, 2021)")
        para = _make_paragraph(*field1, _make_run(" e "), *field2)
        fields = parse_complex_fields(para)

        assert len(fields) == 2


class TestParseAllFields:
    """Testes de parse_all_fields (combinação simples + complexo)."""

    def test_combines_simple_and_complex(self) -> None:
        """Retorna tanto campos simples quanto complexos."""
        fld_simple = _make_fld_simple("ADDIN ZOTERO_ITEM CSL_CITATION {}", "(A, 2020)")
        complex_elements = _make_complex_field(
            "ADDIN ZOTERO_ITEM CSL_CITATION {}",
            "(B, 2021)",
        )
        para = _make_paragraph(fld_simple, *complex_elements)
        fields = parse_all_fields(para)

        assert len(fields) == 2
        formats = {f.field_format for f in fields}
        assert formats == {"simple", "complex"}

    def test_empty_paragraph(self) -> None:
        """Parágrafo vazio retorna lista vazia."""
        para = _make_paragraph()
        fields = parse_all_fields(para)
        assert fields == []


class TestParseZoteroFields:
    """Testes de parse_zotero_fields (filtro apenas Zotero)."""

    def test_filters_only_zotero_fields(self) -> None:
        """Retorna apenas campos Zotero, excluindo outros tipos."""
        zotero_fld = _make_fld_simple("ADDIN ZOTERO_ITEM CSL_CITATION {}", "(Z, 2020)")
        toc_fld = _make_fld_simple("TOC \\o \"1-3\"", "Contents")
        para = _make_paragraph(zotero_fld, toc_fld)
        fields = parse_zotero_fields(para)

        assert len(fields) == 1
        assert fields[0].is_zotero is True

    def test_includes_mendeley_fields(self) -> None:
        """Inclui campos Mendeley no resultado filtrado."""
        mendeley_fld = _make_fld_simple("ADDIN Mendeley Citation{}", "(M, 2022)")
        para = _make_paragraph(mendeley_fld)
        fields = parse_zotero_fields(para)

        assert len(fields) == 1


class TestParsedFieldToZoteroField:
    """Testes de conversão ParsedField → ZoteroField."""

    def test_converts_simple_field(self) -> None:
        """Converte ParsedField simples para ZoteroField."""
        fld = _make_fld_simple("ADDIN ZOTERO_ITEM CSL_CITATION {}", "(Test, 2020)")
        para = _make_paragraph(fld)
        parsed = parse_simple_fields(para)[0]

        source = Path("/doc/test.docx")
        zf = parsed_field_to_zotero_field(parsed, paragraph_index=5, source_document=source)

        assert isinstance(zf, ZoteroField)
        assert zf.field_type == "citation"
        assert zf.code == "ADDIN ZOTERO_ITEM CSL_CITATION {}"
        assert zf.result == "(Test, 2020)"
        assert zf.paragraph_index == 5
        assert zf.source_document == source

    def test_converts_complex_field(self) -> None:
        """Converte ParsedField complexo para ZoteroField com wrapper XML."""
        elements = _make_complex_field(
            "ADDIN ZOTERO_BIBL {\"uncited\":[]}",
            "References...",
        )
        para = _make_paragraph(*elements)
        parsed = parse_complex_fields(para)[0]

        source = Path("/doc/article.docx")
        zf = parsed_field_to_zotero_field(parsed, paragraph_index=42, source_document=source)

        assert zf.field_type == "bibliography"
        assert zf.code == "ADDIN ZOTERO_BIBL {\"uncited\":[]}"
        assert zf.result == "References..."
        assert zf.paragraph_index == 42
        # Wrapper element deve ser criado para campos complexos
        assert zf.xml_element.tag == _w("fldComplex")

    def test_raises_for_non_zotero_field(self) -> None:
        """Levanta ValueError se o ParsedField não é Zotero."""
        fld = _make_fld_simple("PAGE", "3")
        para = _make_paragraph(fld)
        parsed = parse_simple_fields(para)[0]

        with pytest.raises(ValueError, match="não é um campo Zotero"):
            parsed_field_to_zotero_field(parsed, 0, Path("/doc/test.docx"))


class TestExtractZoteroFieldsFromElement:
    """Testes da função de conveniência extract_zotero_fields_from_element."""

    def test_extracts_and_converts_zotero_fields(self) -> None:
        """Extrai e converte campos Zotero em uma única chamada."""
        fld = _make_fld_simple(
            "ADDIN ZOTERO_ITEM CSL_CITATION {\"id\":\"abc\"}",
            "(Author, 2023)",
        )
        complex_elements = _make_complex_field(
            "ADDIN ZOTERO_BIBL {}",
            "Biblio text",
        )
        para = _make_paragraph(fld, *complex_elements)
        source = Path("/doc/source.docx")

        results = extract_zotero_fields_from_element(para, paragraph_index=10, source_document=source)

        assert len(results) == 2
        assert all(isinstance(r, ZoteroField) for r in results)
        assert results[0].field_type == "citation"
        assert results[1].field_type == "bibliography"
        assert all(r.paragraph_index == 10 for r in results)
        assert all(r.source_document == source for r in results)

    def test_ignores_non_zotero_fields(self) -> None:
        """Não retorna campos que não são Zotero/Mendeley."""
        toc_fld = _make_fld_simple("TOC \\o \"1-3\"", "Contents")
        page_elements = _make_complex_field("PAGE", "1")
        para = _make_paragraph(toc_fld, *page_elements)

        results = extract_zotero_fields_from_element(para, 0, Path("/doc/x.docx"))

        assert results == []

    def test_empty_paragraph(self) -> None:
        """Parágrafo sem campos retorna lista vazia."""
        para = _make_paragraph(_make_run("normal text"))
        results = extract_zotero_fields_from_element(para, 0, Path("/test.docx"))

        assert results == []
