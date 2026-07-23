"""Testes unitários para o ZoteroPreservator.

Testa a extração, transferência e inserção de campos Zotero entre
documentos, incluindo gestão de relationship IDs e verificação de
integridade.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from lxml import etree

from integratese.exceptions import ZoteroTransferError
from integratese.models.document import ZoteroField
from integratese.zotero.preservator import (
    TransferResult,
    ZoteroPreservator,
    WORD_NAMESPACES,
    _qn,
)


# Helpers para construir XML de teste

def _make_body(*paragraphs: etree._Element) -> etree._Element:
    """Cria um elemento <w:body> com parágrafos filhos."""
    body = etree.Element(_qn("w:body"))
    for p in paragraphs:
        body.append(p)
    return body


def _make_paragraph(*children: etree._Element) -> etree._Element:
    """Cria um elemento <w:p> com filhos."""
    para = etree.Element(_qn("w:p"))
    for child in children:
        para.append(child)
    return para


def _make_run(text: str) -> etree._Element:
    """Cria um elemento <w:r> com texto."""
    run = etree.Element(_qn("w:r"))
    t = etree.SubElement(run, _qn("w:t"))
    t.text = text
    return run


def _make_simple_zotero_field(
    instr: str = "ADDIN ZOTERO_ITEM CSL_CITATION {...}",
    result_text: str = "(Author, 2023)",
) -> etree._Element:
    """Cria um campo Zotero simples (w:fldSimple)."""
    fld = etree.Element(_qn("w:fldSimple"))
    fld.set(_qn("w:instr"), f" {instr} ")
    run = _make_run(result_text)
    fld.append(run)
    return fld


def _make_complex_zotero_field(
    instr: str = "ADDIN ZOTERO_ITEM CSL_CITATION {...}",
    result_text: str = "(Author, 2023)",
) -> list[etree._Element]:
    """Cria elementos de um campo Zotero complexo (begin/separate/end).

    Returns:
        Lista de 4 elementos: begin_run, instr_run, separate_run, result+end.
    """
    # Run com fldChar begin
    begin_run = etree.Element(_qn("w:r"))
    begin_char = etree.SubElement(begin_run, _qn("w:fldChar"))
    begin_char.set(_qn("w:fldCharType"), "begin")

    # Run com instrText
    instr_run = etree.Element(_qn("w:r"))
    instr_elem = etree.SubElement(instr_run, _qn("w:instrText"))
    instr_elem.text = f" {instr} "

    # Run com fldChar separate
    sep_run = etree.Element(_qn("w:r"))
    sep_char = etree.SubElement(sep_run, _qn("w:fldChar"))
    sep_char.set(_qn("w:fldCharType"), "separate")

    # Run com resultado
    result_run = _make_run(result_text)

    # Run com fldChar end
    end_run = etree.Element(_qn("w:r"))
    end_char = etree.SubElement(end_run, _qn("w:fldChar"))
    end_char.set(_qn("w:fldCharType"), "end")

    return [begin_run, instr_run, sep_run, result_run, end_run]


@pytest.fixture
def preservator() -> ZoteroPreservator:
    """Instância do ZoteroPreservator para testes."""
    return ZoteroPreservator()


@pytest.fixture
def simple_field_zotero() -> ZoteroField:
    """Campo Zotero simples para testes."""
    xml = _make_simple_zotero_field()
    return ZoteroField(
        field_type="citation",
        code="ADDIN ZOTERO_ITEM CSL_CITATION {...}",
        result="(Author, 2023)",
        xml_element=xml,
        paragraph_index=0,
        source_document=Path("source.docx"),
    )


@pytest.fixture
def source_body_with_simple_field() -> etree._Element:
    """Body do documento fonte com campo Zotero simples."""
    fld = _make_simple_zotero_field()
    para = _make_paragraph(fld)
    return _make_body(para)


@pytest.fixture
def source_body_with_complex_field() -> etree._Element:
    """Body do documento fonte com campo Zotero complexo."""
    elements = _make_complex_zotero_field()
    para = _make_paragraph(*elements)
    return _make_body(para)


@pytest.fixture
def empty_target_body() -> etree._Element:
    """Body do documento alvo com um parágrafo vazio."""
    para = _make_paragraph()
    return _make_body(para)


class TestExtractFieldXml:
    """Testes para extract_field_xml."""

    def test_extracts_simple_field_xml(
        self, preservator: ZoteroPreservator, simple_field_zotero: ZoteroField
    ) -> None:
        """Extrai XML de campo simples com deep clone."""
        xml = preservator.extract_field_xml(simple_field_zotero)

        assert xml is not None
        assert xml is not simple_field_zotero.xml_element  # É um clone

    def test_preserves_instr_attribute(
        self, preservator: ZoteroPreservator, simple_field_zotero: ZoteroField
    ) -> None:
        """Deep clone preserva o atributo w:instr."""
        xml = preservator.extract_field_xml(simple_field_zotero)

        instr = xml.get(_qn("w:instr"))
        assert "ADDIN ZOTERO_ITEM" in instr

    def test_preserves_child_elements(
        self, preservator: ZoteroPreservator, simple_field_zotero: ZoteroField
    ) -> None:
        """Deep clone preserva elementos filhos (runs)."""
        xml = preservator.extract_field_xml(simple_field_zotero)

        runs = xml.findall(f".//{_qn('w:r')}")
        assert len(runs) >= 1

    def test_raises_on_none_xml_element(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Levanta ZoteroTransferError se xml_element é None."""
        field = ZoteroField(
            field_type="citation",
            code="ADDIN ZOTERO_ITEM",
            result="(Test, 2023)",
            xml_element=None,
            paragraph_index=0,
            source_document=Path("test.docx"),
        )
        with pytest.raises(ZoteroTransferError):
            preservator.extract_field_xml(field)


class TestInsertFieldXml:
    """Testes para insert_field_xml."""

    def test_inserts_simple_field_at_end(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Insere campo simples no final do parágrafo."""
        target_para = _make_paragraph(_make_run("Texto existente"))
        field_xml = _make_simple_zotero_field()

        success = preservator.insert_field_xml(target_para, field_xml)

        assert success is True
        # O campo deve ser o último filho
        children = list(target_para)
        assert len(children) == 2
        assert etree.QName(children[-1].tag).localname == "fldSimple"

    def test_inserts_simple_field_at_position(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Insere campo simples na posição especificada."""
        run1 = _make_run("Antes")
        run2 = _make_run("Depois")
        target_para = _make_paragraph(run1, run2)
        field_xml = _make_simple_zotero_field()

        success = preservator.insert_field_xml(target_para, field_xml, position=1)

        assert success is True
        children = list(target_para)
        assert len(children) == 3
        assert etree.QName(children[1].tag).localname == "fldSimple"

    def test_inserts_complex_field_elements(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Insere campo complexo expandindo elementos filhos."""
        target_para = _make_paragraph()

        # Criar wrapper fldComplex com filhos
        wrapper = etree.Element(_qn("w:fldComplex"))
        elements = _make_complex_zotero_field()
        for elem in elements:
            wrapper.append(elem)

        success = preservator.insert_field_xml(target_para, wrapper)

        assert success is True
        # 5 elementos: begin, instr, separate, result, end
        children = list(target_para)
        assert len(children) == 5

    def test_returns_false_on_invalid_operation(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Retorna False quando inserção falha."""
        # Passar None como parágrafo (vai causar AttributeError)
        field_xml = _make_simple_zotero_field()
        success = preservator.insert_field_xml(None, field_xml)  # type: ignore

        assert success is False


class TestTransferFieldsSimple:
    """Testes para transfer_fields com campos simples."""

    def test_transfers_simple_field(
        self,
        preservator: ZoteroPreservator,
        source_body_with_simple_field: etree._Element,
        empty_target_body: etree._Element,
    ) -> None:
        """Transfere campo simples do fonte para o alvo."""
        result = preservator.transfer_fields(
            source_body_with_simple_field,
            empty_target_body,
            paragraph_map={0: 0},
        )

        assert result.transferred == 1
        assert result.failed == 0

    def test_transferred_field_preserves_instr(
        self,
        preservator: ZoteroPreservator,
        source_body_with_simple_field: etree._Element,
        empty_target_body: etree._Element,
    ) -> None:
        """Campo transferido preserva o instrText."""
        preservator.transfer_fields(
            source_body_with_simple_field,
            empty_target_body,
            paragraph_map={0: 0},
        )

        target_para = empty_target_body.find(_qn("w:p"))
        fld = target_para.find(f".//{_qn('w:fldSimple')}")
        assert fld is not None
        instr = fld.get(_qn("w:instr"))
        assert "ADDIN ZOTERO_ITEM" in instr

    def test_transferred_field_preserves_result_text(
        self,
        preservator: ZoteroPreservator,
        source_body_with_simple_field: etree._Element,
        empty_target_body: etree._Element,
    ) -> None:
        """Campo transferido preserva o texto resultado."""
        preservator.transfer_fields(
            source_body_with_simple_field,
            empty_target_body,
            paragraph_map={0: 0},
        )

        target_para = empty_target_body.find(_qn("w:p"))
        fld = target_para.find(f".//{_qn('w:fldSimple')}")
        t_elements = fld.findall(f".//{_qn('w:t')}")
        text = "".join(t.text or "" for t in t_elements)
        assert text == "(Author, 2023)"

    def test_ignores_non_zotero_simple_fields(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Não transfere campos simples que não são Zotero."""
        # Campo PAGE (não Zotero)
        fld = etree.Element(_qn("w:fldSimple"))
        fld.set(_qn("w:instr"), " PAGE ")
        run = _make_run("1")
        fld.append(run)

        source_para = _make_paragraph(fld)
        source_body = _make_body(source_para)
        target_para = _make_paragraph()
        target_body = _make_body(target_para)

        result = preservator.transfer_fields(
            source_body, target_body, paragraph_map={0: 0}
        )

        assert result.transferred == 0


class TestTransferFieldsComplex:
    """Testes para transfer_fields com campos complexos."""

    def test_transfers_complex_field(
        self,
        preservator: ZoteroPreservator,
        source_body_with_complex_field: etree._Element,
        empty_target_body: etree._Element,
    ) -> None:
        """Transfere campo complexo do fonte para o alvo."""
        result = preservator.transfer_fields(
            source_body_with_complex_field,
            empty_target_body,
            paragraph_map={0: 0},
        )

        assert result.transferred == 1
        assert result.failed == 0

    def test_complex_field_preserves_structure(
        self,
        preservator: ZoteroPreservator,
        source_body_with_complex_field: etree._Element,
        empty_target_body: etree._Element,
    ) -> None:
        """Campo complexo transferido preserva begin/separate/end."""
        preservator.transfer_fields(
            source_body_with_complex_field,
            empty_target_body,
            paragraph_map={0: 0},
        )

        target_para = empty_target_body.find(_qn("w:p"))
        children = list(target_para)

        # Deve ter 5 elementos: begin, instr, separate, result, end
        assert len(children) == 5

    def test_complex_field_preserves_instr_text(
        self,
        preservator: ZoteroPreservator,
        source_body_with_complex_field: etree._Element,
        empty_target_body: etree._Element,
    ) -> None:
        """Campo complexo transferido preserva instrText."""
        preservator.transfer_fields(
            source_body_with_complex_field,
            empty_target_body,
            paragraph_map={0: 0},
        )

        target_para = empty_target_body.find(_qn("w:p"))
        instr_texts = target_para.findall(f".//{_qn('w:instrText')}")
        instr_content = "".join(
            it.text or "" for it in instr_texts
        )
        assert "ADDIN ZOTERO_ITEM" in instr_content

    def test_ignores_non_zotero_complex_fields(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Não transfere campos complexos que não são Zotero."""
        # Campo TOC (não Zotero)
        begin_run = etree.Element(_qn("w:r"))
        begin_char = etree.SubElement(begin_run, _qn("w:fldChar"))
        begin_char.set(_qn("w:fldCharType"), "begin")

        instr_run = etree.Element(_qn("w:r"))
        instr_elem = etree.SubElement(instr_run, _qn("w:instrText"))
        instr_elem.text = " TOC \\o \"1-3\" "

        sep_run = etree.Element(_qn("w:r"))
        sep_char = etree.SubElement(sep_run, _qn("w:fldChar"))
        sep_char.set(_qn("w:fldCharType"), "separate")

        end_run = etree.Element(_qn("w:r"))
        end_char = etree.SubElement(end_run, _qn("w:fldChar"))
        end_char.set(_qn("w:fldCharType"), "end")

        source_para = _make_paragraph(begin_run, instr_run, sep_run, end_run)
        source_body = _make_body(source_para)
        target_para = _make_paragraph()
        target_body = _make_body(target_para)

        result = preservator.transfer_fields(
            source_body, target_body, paragraph_map={0: 0}
        )

        assert result.transferred == 0


class TestTransferFieldsEdgeCases:
    """Testes para casos extremos da transferência."""

    def test_warns_on_source_index_out_of_range(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Gera warning quando índice fonte está fora do alcance."""
        source_body = _make_body(_make_paragraph())
        target_body = _make_body(_make_paragraph())

        result = preservator.transfer_fields(
            source_body, target_body, paragraph_map={5: 0}
        )

        assert result.transferred == 0
        assert len(result.warnings) == 1
        assert "fonte" in result.warnings[0].lower()

    def test_warns_on_target_index_out_of_range(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Gera warning quando índice alvo está fora do alcance."""
        fld = _make_simple_zotero_field()
        source_para = _make_paragraph(fld)
        source_body = _make_body(source_para)
        target_body = _make_body(_make_paragraph())

        result = preservator.transfer_fields(
            source_body, target_body, paragraph_map={0: 5}
        )

        assert result.transferred == 0
        assert len(result.warnings) == 1
        assert "alvo" in result.warnings[0].lower()

    def test_empty_paragraph_map(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Mapa vazio retorna resultado zerado sem erro."""
        source_body = _make_body(_make_paragraph())
        target_body = _make_body(_make_paragraph())

        result = preservator.transfer_fields(
            source_body, target_body, paragraph_map={}
        )

        assert result.transferred == 0
        assert result.failed == 0
        assert result.warnings == []

    def test_transfers_multiple_fields_in_paragraph(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Transfere múltiplos campos Zotero no mesmo parágrafo."""
        fld1 = _make_simple_zotero_field(
            result_text="(Smith, 2020)"
        )
        fld2 = _make_simple_zotero_field(
            result_text="(Jones, 2021)"
        )
        source_para = _make_paragraph(fld1, fld2)
        source_body = _make_body(source_para)
        target_body = _make_body(_make_paragraph())

        result = preservator.transfer_fields(
            source_body, target_body, paragraph_map={0: 0}
        )

        assert result.transferred == 2
        assert result.failed == 0

    def test_transfer_with_mendeley_pattern(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Transfere campos com padrão Mendeley."""
        fld = _make_simple_zotero_field(
            instr="ADDIN Mendeley Citation{...}"
        )
        source_para = _make_paragraph(fld)
        source_body = _make_body(source_para)
        target_body = _make_body(_make_paragraph())

        result = preservator.transfer_fields(
            source_body, target_body, paragraph_map={0: 0}
        )

        assert result.transferred == 1


class TestMapRelationshipIds:
    """Testes para gestão de relationship IDs."""

    def test_maps_rid_to_existing_target(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Mapeia rId para alvo existente quando path coincide."""
        # Campo com atributo r:id
        elem = etree.Element(_qn("w:r"))
        drawing = etree.SubElement(elem, _qn("wp:inline"))
        drawing.set(_qn("r:embed"), "rId5")

        source_rels = {"rId5": "media/image1.png"}
        target_rels = {"rId10": "media/image1.png"}

        mapping = preservator.map_relationship_ids(
            elem, source_rels, target_rels
        )

        assert mapping == {"rId5": "rId10"}
        assert drawing.get(_qn("r:embed")) == "rId10"

    def test_creates_new_rid_when_not_in_target(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Cria novo rId quando recurso não existe no alvo."""
        elem = etree.Element(_qn("w:r"))
        drawing = etree.SubElement(elem, _qn("wp:inline"))
        drawing.set(_qn("r:embed"), "rId3")

        source_rels = {"rId3": "media/image_new.png"}
        target_rels = {"rId1": "styles.xml", "rId2": "settings.xml"}

        mapping = preservator.map_relationship_ids(
            elem, source_rels, target_rels
        )

        # Deve ter criado um novo rId
        assert "rId3" in mapping
        new_rid = mapping["rId3"]
        assert new_rid not in ("rId1", "rId2")
        assert target_rels[new_rid] == "media/image_new.png"
        assert drawing.get(_qn("r:embed")) == new_rid

    def test_reuses_existing_mapping(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Reutiliza mapeamento existente para mesmo rId."""
        elem = etree.Element(_qn("w:r"))
        drawing = etree.SubElement(elem, _qn("wp:inline"))
        drawing.set(_qn("r:embed"), "rId5")

        source_rels = {"rId5": "media/image1.png"}
        target_rels = {"rId1": "styles.xml"}
        existing_mapping = {"rId5": "rId99"}

        mapping = preservator.map_relationship_ids(
            elem, source_rels, target_rels, rid_mapping=existing_mapping
        )

        assert mapping["rId5"] == "rId99"
        assert drawing.get(_qn("r:embed")) == "rId99"

    def test_handles_element_without_rids(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Não modifica elementos sem atributos rId."""
        elem = etree.Element(_qn("w:r"))
        t = etree.SubElement(elem, _qn("w:t"))
        t.text = "Texto simples"

        source_rels = {"rId1": "styles.xml"}
        target_rels = {"rId1": "styles.xml"}

        mapping = preservator.map_relationship_ids(
            elem, source_rels, target_rels
        )

        assert mapping == {}


class TestTransferWithRids:
    """Testes de transferência com gestão de rIds."""

    def test_transfer_maps_rids(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Transferência com rIds mapeia corretamente."""
        # Campo simples com um elemento que tem r:embed
        fld = etree.Element(_qn("w:fldSimple"))
        fld.set(_qn("w:instr"), " ADDIN ZOTERO_ITEM CSL {...} ")
        run = etree.Element(_qn("w:r"))
        drawing = etree.SubElement(run, _qn("wp:inline"))
        drawing.set(_qn("r:embed"), "rId5")
        t = etree.SubElement(run, _qn("w:t"))
        t.text = "(Author, 2023)"
        fld.append(run)

        source_para = _make_paragraph(fld)
        source_body = _make_body(source_para)
        target_body = _make_body(_make_paragraph())

        source_rels = {"rId5": "media/citation_data.xml"}
        target_rels = {"rId1": "styles.xml"}

        result = preservator.transfer_fields(
            source_body,
            target_body,
            paragraph_map={0: 0},
            source_rels=source_rels,
            target_rels=target_rels,
        )

        assert result.transferred == 1
        assert len(result.rids_mapped) > 0
        # O target_rels deve ter sido atualizado
        assert "media/citation_data.xml" in target_rels.values()


class TestVerifyIntegrity:
    """Testes para verificação de integridade."""

    def test_all_fields_transferred(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Integridade OK quando todos os campos foram transferidos."""
        source_fields = [
            ZoteroField(
                field_type="citation",
                code="ADDIN ZOTERO_ITEM A",
                result="(A, 2020)",
                xml_element=None,
                paragraph_index=0,
                source_document=Path("s.docx"),
            ),
            ZoteroField(
                field_type="citation",
                code="ADDIN ZOTERO_ITEM B",
                result="(B, 2021)",
                xml_element=None,
                paragraph_index=1,
                source_document=Path("s.docx"),
            ),
        ]
        target_fields = [
            ZoteroField(
                field_type="citation",
                code="ADDIN ZOTERO_ITEM A",
                result="(A, 2020)",
                xml_element=None,
                paragraph_index=5,
                source_document=Path("t.docx"),
            ),
            ZoteroField(
                field_type="citation",
                code="ADDIN ZOTERO_ITEM B",
                result="(B, 2021)",
                xml_element=None,
                paragraph_index=6,
                source_document=Path("t.docx"),
            ),
        ]

        report = preservator.verify_integrity(source_fields, target_fields)

        assert report["source_count"] == 2
        assert report["target_count"] == 2
        assert report["lost_count"] == 0
        assert report["lost_fields"] == []

    def test_detects_lost_fields(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Detecta campos perdidos durante transferência."""
        source_fields = [
            ZoteroField(
                field_type="citation",
                code="ADDIN ZOTERO_ITEM A",
                result="(A, 2020)",
                xml_element=None,
                paragraph_index=0,
                source_document=Path("s.docx"),
            ),
            ZoteroField(
                field_type="citation",
                code="ADDIN ZOTERO_ITEM B",
                result="(B, 2021)",
                xml_element=None,
                paragraph_index=1,
                source_document=Path("s.docx"),
            ),
        ]
        target_fields = [
            ZoteroField(
                field_type="citation",
                code="ADDIN ZOTERO_ITEM A",
                result="(A, 2020)",
                xml_element=None,
                paragraph_index=5,
                source_document=Path("t.docx"),
            ),
        ]

        report = preservator.verify_integrity(source_fields, target_fields)

        assert report["source_count"] == 2
        assert report["target_count"] == 1
        assert report["lost_count"] == 1
        assert len(report["lost_fields"]) == 1
        assert "(B, 2021)" in report["lost_fields"][0]

    def test_empty_source_and_target(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Sem campos fonte e alvo, integridade OK."""
        report = preservator.verify_integrity([], [])

        assert report["source_count"] == 0
        assert report["target_count"] == 0
        assert report["lost_count"] == 0


class TestTransferResultDataclass:
    """Testes para o dataclass TransferResult."""

    def test_default_values(self) -> None:
        """Valores padrão estão corretos."""
        result = TransferResult()

        assert result.transferred == 0
        assert result.failed == 0
        assert result.warnings == []
        assert result.rids_mapped == {}

    def test_mutability(self) -> None:
        """Campos são mutáveis."""
        result = TransferResult()
        result.transferred = 5
        result.failed = 2
        result.warnings.append("test warning")
        result.rids_mapped["rId1"] = "rId10"

        assert result.transferred == 5
        assert result.failed == 2
        assert len(result.warnings) == 1
        assert result.rids_mapped["rId1"] == "rId10"


class TestZoteroFieldBibliography:
    """Testes para transferência de campos de bibliografia."""

    def test_transfers_bibliography_field(
        self, preservator: ZoteroPreservator
    ) -> None:
        """Transfere campo de bibliografia do Zotero."""
        fld = _make_simple_zotero_field(
            instr="ADDIN ZOTERO_BIBL {...}",
            result_text="References list..."
        )
        source_para = _make_paragraph(fld)
        source_body = _make_body(source_para)
        target_body = _make_body(_make_paragraph())

        result = preservator.transfer_fields(
            source_body, target_body, paragraph_map={0: 0}
        )

        assert result.transferred == 1
