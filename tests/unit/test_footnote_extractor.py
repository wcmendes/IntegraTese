"""Testes unitários para o FootnoteExtractor.

Testa a extração de notas de rodapé de documentos Word (.docx),
incluindo ID, texto, runs formatados e mapeamento para parágrafos.
"""

from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any

import pytest
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

from integratese.models.document import Footnote, Run
from integratese.parser.footnote_extractor import FootnoteExtractor


# Namespaces usados no XML de documentos Word
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
FOOTNOTES_REL_TYPE = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes"
)


def _inject_footnotes(
    docx_path: Path,
    footnotes: list[dict],
    output_path: Path,
) -> None:
    """Injeta notas de rodapé em um arquivo .docx manipulando o ZIP.

    Cria o arquivo word/footnotes.xml, adiciona referências nos parágrafos,
    e atualiza os relacionamentos e content types.

    Args:
        docx_path: Caminho do .docx base (sem footnotes).
        footnotes: Lista de dicts com keys: id, text, paragraph_index, bold, italic, font_name, font_size.
        output_path: Caminho do .docx resultante com footnotes.
    """
    # Read the base docx
    with zipfile.ZipFile(docx_path, "r") as zin:
        parts = {}
        for name in zin.namelist():
            parts[name] = zin.read(name)

    # Build footnotes.xml
    footnotes_xml = _build_footnotes_xml(footnotes)
    parts["word/footnotes.xml"] = etree.tostring(
        footnotes_xml, xml_declaration=True, encoding="UTF-8", standalone=True
    )

    # Update document.xml to add footnoteReference elements in paragraphs
    doc_xml = etree.fromstring(parts["word/document.xml"])
    body = doc_xml.find(qn("w:body"))
    paragraphs = body.findall(qn("w:p"))

    for fn in footnotes:
        para_idx = fn["paragraph_index"]
        if para_idx < len(paragraphs):
            _add_footnote_reference(paragraphs[para_idx], fn["id"])

    parts["word/document.xml"] = etree.tostring(
        doc_xml, xml_declaration=True, encoding="UTF-8", standalone=True
    )

    # Update relationships - add footnotes relationship
    rels_path = "word/_rels/document.xml.rels"
    if rels_path in parts:
        rels_xml = etree.fromstring(parts[rels_path])
    else:
        rels_xml = etree.Element(
            "Relationships",
            xmlns="http://schemas.openxmlformats.org/package/2006/relationships",
        )

    # Find the max rId
    existing_ids = []
    for rel in rels_xml:
        rid = rel.get("Id", "")
        if rid.startswith("rId"):
            try:
                existing_ids.append(int(rid[3:]))
            except ValueError:
                pass
    next_id = max(existing_ids, default=0) + 1

    new_rel = etree.SubElement(rels_xml, "Relationship")
    new_rel.set("Id", f"rId{next_id}")
    new_rel.set("Type", FOOTNOTES_REL_TYPE)
    new_rel.set("Target", "footnotes.xml")

    parts[rels_path] = etree.tostring(
        rels_xml, xml_declaration=True, encoding="UTF-8", standalone=True
    )

    # Update [Content_Types].xml to include footnotes content type
    ct_xml = etree.fromstring(parts["[Content_Types].xml"])
    # Determine the namespace used in the root element
    ns = ct_xml.tag.split("}")[0] + "}" if "}" in ct_xml.tag else ""
    override_elem = etree.SubElement(ct_xml, f"{ns}Override")
    override_elem.set("PartName", "/word/footnotes.xml")
    override_elem.set(
        "ContentType",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml",
    )

    parts["[Content_Types].xml"] = etree.tostring(
        ct_xml, xml_declaration=True, encoding="UTF-8", standalone=True
    )

    # Write the new docx
    with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, data in parts.items():
            zout.writestr(name, data)


def _build_footnotes_xml(footnotes: list[dict]) -> Any:
    """Constrói o XML de word/footnotes.xml.

    Inclui os separadores padrão (ids -1 e 0) e as notas reais.
    """
    nsmap = {"w": W_NS, "r": R_NS}
    root = etree.Element(qn("w:footnotes"), nsmap=nsmap)

    # Separador padrão (id=-1)
    sep_fn = etree.SubElement(root, qn("w:footnote"))
    sep_fn.set(qn("w:id"), "-1")
    sep_fn.set(qn("w:type"), "separator")
    sep_p = etree.SubElement(sep_fn, qn("w:p"))
    sep_r = etree.SubElement(sep_p, qn("w:r"))
    sep_sep = etree.SubElement(sep_r, qn("w:separator"))

    # Continuação (id=0)
    cont_fn = etree.SubElement(root, qn("w:footnote"))
    cont_fn.set(qn("w:id"), "0")
    cont_fn.set(qn("w:type"), "continuationSeparator")
    cont_p = etree.SubElement(cont_fn, qn("w:p"))
    cont_r = etree.SubElement(cont_p, qn("w:r"))
    cont_sep = etree.SubElement(cont_r, qn("w:continuationSeparator"))

    # Notas reais
    for fn in footnotes:
        fn_elem = etree.SubElement(root, qn("w:footnote"))
        fn_elem.set(qn("w:id"), str(fn["id"]))

        p_elem = etree.SubElement(fn_elem, qn("w:p"))

        # Run com o texto da nota
        r_elem = etree.SubElement(p_elem, qn("w:r"))

        # Propriedades do run (rPr)
        if fn.get("bold") or fn.get("italic") or fn.get("font_name") or fn.get("font_size"):
            rpr = etree.SubElement(r_elem, qn("w:rPr"))
            if fn.get("bold"):
                etree.SubElement(rpr, qn("w:b"))
            if fn.get("italic"):
                etree.SubElement(rpr, qn("w:i"))
            if fn.get("font_name"):
                rfonts = etree.SubElement(rpr, qn("w:rFonts"))
                rfonts.set(qn("w:ascii"), fn["font_name"])
                rfonts.set(qn("w:hAnsi"), fn["font_name"])
            if fn.get("font_size"):
                sz = etree.SubElement(rpr, qn("w:sz"))
                # font_size in pt, stored as half-points
                sz.set(qn("w:val"), str(int(fn["font_size"] * 2)))

        t_elem = etree.SubElement(r_elem, qn("w:t"))
        t_elem.text = fn["text"]

    return root


def _add_footnote_reference(paragraph_elem: Any, footnote_id: int) -> None:
    """Adiciona um <w:footnoteReference> ao parágrafo."""
    r_elem = etree.SubElement(paragraph_elem, qn("w:r"))
    rpr = etree.SubElement(r_elem, qn("w:rPr"))
    rstyle = etree.SubElement(rpr, qn("w:rStyle"))
    rstyle.set(qn("w:val"), "FootnoteReference")
    fn_ref = etree.SubElement(r_elem, qn("w:footnoteReference"))
    fn_ref.set(qn("w:id"), str(footnote_id))


@pytest.fixture
def extractor() -> FootnoteExtractor:
    """Instância do FootnoteExtractor para testes."""
    return FootnoteExtractor()


@pytest.fixture
def simple_docx(tmp_path: Path) -> Path:
    """Cria um .docx simples sem notas de rodapé."""
    doc = Document()
    doc.add_paragraph("Primeiro parágrafo sem notas.")
    doc.add_paragraph("Segundo parágrafo.")
    filepath = tmp_path / "no_footnotes.docx"
    doc.save(str(filepath))
    return filepath


@pytest.fixture
def docx_with_one_footnote(tmp_path: Path) -> Path:
    """Cria um .docx com uma nota de rodapé."""
    # Create base document
    doc = Document()
    doc.add_paragraph("Parágrafo com nota de rodapé.")
    doc.add_paragraph("Segundo parágrafo sem nota.")
    base_path = tmp_path / "base.docx"
    doc.save(str(base_path))

    # Inject footnote
    output_path = tmp_path / "one_footnote.docx"
    _inject_footnotes(
        base_path,
        [
            {
                "id": 1,
                "text": "Esta é a primeira nota de rodapé.",
                "paragraph_index": 0,
            }
        ],
        output_path,
    )
    return output_path


@pytest.fixture
def docx_with_multiple_footnotes(tmp_path: Path) -> Path:
    """Cria um .docx com múltiplas notas de rodapé."""
    doc = Document()
    doc.add_paragraph("Primeiro parágrafo com nota.")
    doc.add_paragraph("Segundo parágrafo com nota.")
    doc.add_paragraph("Terceiro parágrafo sem nota.")
    doc.add_paragraph("Quarto parágrafo com nota.")
    base_path = tmp_path / "base_multi.docx"
    doc.save(str(base_path))

    output_path = tmp_path / "multi_footnotes.docx"
    _inject_footnotes(
        base_path,
        [
            {
                "id": 1,
                "text": "Primeira nota.",
                "paragraph_index": 0,
            },
            {
                "id": 2,
                "text": "Segunda nota com mais conteúdo.",
                "paragraph_index": 1,
            },
            {
                "id": 3,
                "text": "Terceira nota referenciada no quarto parágrafo.",
                "paragraph_index": 3,
            },
        ],
        output_path,
    )
    return output_path


@pytest.fixture
def docx_with_formatted_footnote(tmp_path: Path) -> Path:
    """Cria um .docx com nota de rodapé formatada (bold, italic, fonte)."""
    doc = Document()
    doc.add_paragraph("Texto com nota formatada.")
    base_path = tmp_path / "base_fmt.docx"
    doc.save(str(base_path))

    output_path = tmp_path / "formatted_footnote.docx"
    _inject_footnotes(
        base_path,
        [
            {
                "id": 1,
                "text": "Nota com negrito.",
                "paragraph_index": 0,
                "bold": True,
                "italic": False,
                "font_name": "Arial",
                "font_size": 10.0,
            }
        ],
        output_path,
    )
    return output_path


class TestFootnoteExtractorNoFootnotes:
    """Testes para documentos sem notas de rodapé."""

    def test_returns_empty_list_for_doc_without_footnotes(
        self, extractor: FootnoteExtractor, simple_docx: Path
    ) -> None:
        """Documento sem footnotes retorna lista vazia."""
        doc = Document(str(simple_docx))
        result = extractor.extract(doc)
        assert result == []

    def test_returns_empty_list_for_new_document(
        self, extractor: FootnoteExtractor
    ) -> None:
        """Documento novo (in-memory) retorna lista vazia."""
        doc = Document()
        doc.add_paragraph("Parágrafo sem nota.")
        result = extractor.extract(doc)
        assert result == []


class TestFootnoteExtractorSingleFootnote:
    """Testes para documento com uma nota de rodapé."""

    def test_extracts_one_footnote(
        self, extractor: FootnoteExtractor, docx_with_one_footnote: Path
    ) -> None:
        """Extrai uma nota de rodapé do documento."""
        doc = Document(str(docx_with_one_footnote))
        result = extractor.extract(doc)
        assert len(result) == 1

    def test_footnote_has_correct_id(
        self, extractor: FootnoteExtractor, docx_with_one_footnote: Path
    ) -> None:
        """A nota extraída tem o ID correto."""
        doc = Document(str(docx_with_one_footnote))
        result = extractor.extract(doc)
        assert result[0].footnote_id == 1

    def test_footnote_has_correct_text(
        self, extractor: FootnoteExtractor, docx_with_one_footnote: Path
    ) -> None:
        """A nota extraída tem o texto correto."""
        doc = Document(str(docx_with_one_footnote))
        result = extractor.extract(doc)
        assert result[0].text == "Esta é a primeira nota de rodapé."

    def test_footnote_has_runs(
        self, extractor: FootnoteExtractor, docx_with_one_footnote: Path
    ) -> None:
        """A nota extraída contém runs."""
        doc = Document(str(docx_with_one_footnote))
        result = extractor.extract(doc)
        assert len(result[0].runs) >= 1

    def test_footnote_references_correct_paragraph(
        self, extractor: FootnoteExtractor, docx_with_one_footnote: Path
    ) -> None:
        """A nota está associada ao parágrafo correto."""
        doc = Document(str(docx_with_one_footnote))
        result = extractor.extract(doc)
        assert result[0].reference_paragraph_index == 0


class TestFootnoteExtractorMultipleFootnotes:
    """Testes para documento com múltiplas notas de rodapé."""

    def test_extracts_all_footnotes(
        self, extractor: FootnoteExtractor, docx_with_multiple_footnotes: Path
    ) -> None:
        """Extrai todas as notas de rodapé do documento."""
        doc = Document(str(docx_with_multiple_footnotes))
        result = extractor.extract(doc)
        assert len(result) == 3

    def test_footnotes_have_sequential_ids(
        self, extractor: FootnoteExtractor, docx_with_multiple_footnotes: Path
    ) -> None:
        """As notas extraídas possuem IDs sequenciais."""
        doc = Document(str(docx_with_multiple_footnotes))
        result = extractor.extract(doc)
        ids = [fn.footnote_id for fn in result]
        assert ids == [1, 2, 3]

    def test_footnotes_reference_correct_paragraphs(
        self, extractor: FootnoteExtractor, docx_with_multiple_footnotes: Path
    ) -> None:
        """Cada nota referencia o parágrafo correto."""
        doc = Document(str(docx_with_multiple_footnotes))
        result = extractor.extract(doc)
        assert result[0].reference_paragraph_index == 0
        assert result[1].reference_paragraph_index == 1
        assert result[2].reference_paragraph_index == 3

    def test_footnotes_have_correct_texts(
        self, extractor: FootnoteExtractor, docx_with_multiple_footnotes: Path
    ) -> None:
        """Cada nota contém o texto correto."""
        doc = Document(str(docx_with_multiple_footnotes))
        result = extractor.extract(doc)
        assert result[0].text == "Primeira nota."
        assert result[1].text == "Segunda nota com mais conteúdo."
        assert result[2].text == "Terceira nota referenciada no quarto parágrafo."


class TestFootnoteExtractorFormattedRuns:
    """Testes para extração de formatação dos runs."""

    def test_detects_bold_in_footnote_run(
        self, extractor: FootnoteExtractor, docx_with_formatted_footnote: Path
    ) -> None:
        """Detecta formatação bold nos runs da nota."""
        doc = Document(str(docx_with_formatted_footnote))
        result = extractor.extract(doc)
        assert len(result) == 1
        assert any(run.bold for run in result[0].runs)

    def test_detects_font_name_in_footnote_run(
        self, extractor: FootnoteExtractor, docx_with_formatted_footnote: Path
    ) -> None:
        """Extrai nome da fonte dos runs da nota."""
        doc = Document(str(docx_with_formatted_footnote))
        result = extractor.extract(doc)
        assert any(run.font_name == "Arial" for run in result[0].runs)

    def test_detects_font_size_in_footnote_run(
        self, extractor: FootnoteExtractor, docx_with_formatted_footnote: Path
    ) -> None:
        """Extrai tamanho da fonte dos runs da nota."""
        doc = Document(str(docx_with_formatted_footnote))
        result = extractor.extract(doc)
        assert any(run.font_size == 10.0 for run in result[0].runs)

    def test_run_has_xml_element(
        self, extractor: FootnoteExtractor, docx_with_formatted_footnote: Path
    ) -> None:
        """Runs mantêm referência ao elemento XML."""
        doc = Document(str(docx_with_formatted_footnote))
        result = extractor.extract(doc)
        for run in result[0].runs:
            assert run.xml_element is not None


class TestFootnoteExtractorEdgeCases:
    """Testes para casos extremos e de borda."""

    def test_ignores_separator_footnotes(
        self, extractor: FootnoteExtractor, docx_with_one_footnote: Path
    ) -> None:
        """Ignora notas com ID 0 e -1 (separadores internos do Word)."""
        doc = Document(str(docx_with_one_footnote))
        result = extractor.extract(doc)
        # Deve ter apenas a nota com ID 1, não os separadores
        assert all(fn.footnote_id > 0 for fn in result)

    def test_footnote_returns_type_footnote(
        self, extractor: FootnoteExtractor, docx_with_one_footnote: Path
    ) -> None:
        """Resultado é uma lista de objetos Footnote."""
        doc = Document(str(docx_with_one_footnote))
        result = extractor.extract(doc)
        assert all(isinstance(fn, Footnote) for fn in result)

    def test_runs_are_run_type(
        self, extractor: FootnoteExtractor, docx_with_one_footnote: Path
    ) -> None:
        """Runs são objetos do tipo Run."""
        doc = Document(str(docx_with_one_footnote))
        result = extractor.extract(doc)
        for fn in result:
            for run in fn.runs:
                assert isinstance(run, Run)
