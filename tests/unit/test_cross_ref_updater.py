"""Testes unitários para CrossReferenceUpdater.

Valida a atualização de referências cruzadas no texto (Tabela N, Figura N,
Quadro N, Gráfico N), detecção de referências órfãs e tratamento de
bookmarks/REF fields do Word.

Requisitos: 20.1, 20.2, 20.3
"""

from __future__ import annotations

import pytest
from lxml import etree

from integratese.references.cross_ref_updater import (
    CROSS_REF_PATTERN,
    ELEMENT_TYPES,
    WORD_NS,
    BookmarkUpdate,
    CrossRefUpdateResult,
    CrossReferenceUpdater,
    NumberingMap,
    OrphanRef,
    UpdatedRef,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class FakeParagraph:
    """Parágrafo falso para testes sem python-docx."""

    def __init__(self, text: str) -> None:
        self.runs = [FakeRun(text)]

    @property
    def text(self) -> str:
        return "".join(r.text for r in self.runs)


class FakeRun:
    """Run falso para testes."""

    def __init__(self, text: str) -> None:
        self.text = text


class FakeMultiRunParagraph:
    """Parágrafo com múltiplos runs para testar redistribuição."""

    def __init__(self, run_texts: list[str]) -> None:
        self.runs = [FakeRun(t) for t in run_texts]

    @property
    def text(self) -> str:
        return "".join(r.text for r in self.runs)


def make_xml_body_with_bookmark(bookmark_name: str) -> etree._Element:
    """Cria um XML body mínimo com um bookmarkStart."""
    nsmap = {"w": WORD_NS}
    body = etree.Element(f"{{{WORD_NS}}}body", nsmap=nsmap)
    p = etree.SubElement(body, f"{{{WORD_NS}}}p")
    bookmark = etree.SubElement(p, f"{{{WORD_NS}}}bookmarkStart")
    bookmark.set(f"{{{WORD_NS}}}name", bookmark_name)
    bookmark.set(f"{{{WORD_NS}}}id", "1")
    return body


def make_xml_body_with_ref_field(ref_text: str) -> etree._Element:
    """Cria um XML body mínimo com um campo REF (instrText)."""
    nsmap = {"w": WORD_NS}
    body = etree.Element(f"{{{WORD_NS}}}body", nsmap=nsmap)
    p = etree.SubElement(body, f"{{{WORD_NS}}}p")
    r = etree.SubElement(p, f"{{{WORD_NS}}}r")
    instr = etree.SubElement(r, f"{{{WORD_NS}}}instrText")
    instr.text = ref_text
    return body


def make_xml_paragraph(text: str) -> etree._Element:
    """Cria elemento XML <w:p> com texto."""
    nsmap = {"w": WORD_NS}
    p = etree.Element(f"{{{WORD_NS}}}p", nsmap=nsmap)
    r = etree.SubElement(p, f"{{{WORD_NS}}}r")
    t = etree.SubElement(r, f"{{{WORD_NS}}}t")
    t.text = text
    return p


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def updater() -> CrossReferenceUpdater:
    """Instância padrão do CrossReferenceUpdater."""
    return CrossReferenceUpdater()


@pytest.fixture
def simple_numbering_map() -> NumberingMap:
    """Mapa de renumeração simples para testes."""
    return {
        "Tabela": {1: 3, 2: 4},
        "Figura": {1: 2, 2: 1},
        "Quadro": {1: 1},
        "Gráfico": {1: 5},
    }


# ---------------------------------------------------------------------------
# Testes: Regex Pattern
# ---------------------------------------------------------------------------


class TestCrossRefPattern:
    """Testes para o padrão regex de referências cruzadas."""

    def test_matches_tabela(self):
        """Deve capturar 'Tabela N'."""
        match = CROSS_REF_PATTERN.search("conforme Tabela 2")
        assert match is not None
        assert match.group(1) == "Tabela"
        assert match.group(2) == "2"

    def test_matches_figura(self):
        """Deve capturar 'Figura N'."""
        match = CROSS_REF_PATTERN.search("veja Figura 10")
        assert match is not None
        assert match.group(1) == "Figura"
        assert match.group(2) == "10"

    def test_matches_quadro(self):
        """Deve capturar 'Quadro N'."""
        match = CROSS_REF_PATTERN.search("no Quadro 3")
        assert match is not None
        assert match.group(1) == "Quadro"
        assert match.group(2) == "3"

    def test_matches_grafico(self):
        """Deve capturar 'Gráfico N'."""
        match = CROSS_REF_PATTERN.search("o Gráfico 1 mostra")
        assert match is not None
        assert match.group(1) == "Gráfico"
        assert match.group(2) == "1"

    def test_multiple_matches_in_text(self):
        """Deve capturar múltiplas referências no mesmo texto."""
        text = "A Tabela 1 e a Figura 2 mostram os resultados do Gráfico 3."
        matches = list(CROSS_REF_PATTERN.finditer(text))
        assert len(matches) == 3
        assert matches[0].group(0) == "Tabela 1"
        assert matches[1].group(0) == "Figura 2"
        assert matches[2].group(0) == "Gráfico 3"

    def test_no_match_lowercase(self):
        """Não deve capturar referências em minúsculas."""
        match = CROSS_REF_PATTERN.search("conforme tabela 2")
        assert match is None

    def test_no_match_without_number(self):
        """Não deve capturar sem número."""
        match = CROSS_REF_PATTERN.search("ver a Tabela abaixo")
        assert match is None

    def test_match_with_multidigit_number(self):
        """Deve capturar números com múltiplos dígitos."""
        match = CROSS_REF_PATTERN.search("Figura 123")
        assert match is not None
        assert match.group(2) == "123"


# ---------------------------------------------------------------------------
# Testes: update_text_references
# ---------------------------------------------------------------------------


class TestUpdateTextReferences:
    """Testes para atualização de referências textuais."""

    def test_updates_single_reference(
        self, updater: CrossReferenceUpdater, simple_numbering_map: NumberingMap
    ):
        """Deve atualizar uma referência simples."""
        paragraphs = [FakeParagraph("conforme Tabela 1")]
        result = updater.update_text_references(paragraphs, simple_numbering_map)

        assert len(result) == 1
        assert result[0].element_type == "Tabela"
        assert result[0].old_number == 1
        assert result[0].new_number == 3
        assert paragraphs[0].text == "conforme Tabela 3"

    def test_updates_multiple_references_same_paragraph(
        self, updater: CrossReferenceUpdater, simple_numbering_map: NumberingMap
    ):
        """Deve atualizar múltiplas referências no mesmo parágrafo."""
        paragraphs = [FakeParagraph("ver Tabela 1 e Tabela 2")]
        result = updater.update_text_references(paragraphs, simple_numbering_map)

        assert len(result) == 2
        assert paragraphs[0].text == "ver Tabela 3 e Tabela 4"

    def test_updates_different_types(
        self, updater: CrossReferenceUpdater, simple_numbering_map: NumberingMap
    ):
        """Deve atualizar referências de tipos diferentes."""
        paragraphs = [FakeParagraph("Tabela 1, Figura 1 e Gráfico 1")]
        result = updater.update_text_references(paragraphs, simple_numbering_map)

        assert len(result) == 3
        assert paragraphs[0].text == "Tabela 3, Figura 2 e Gráfico 5"

    def test_no_update_when_numbers_unchanged(
        self, updater: CrossReferenceUpdater
    ):
        """Não deve registrar atualização se número não muda."""
        numbering_map: NumberingMap = {"Quadro": {1: 1}}
        paragraphs = [FakeParagraph("ver Quadro 1")]
        result = updater.update_text_references(paragraphs, numbering_map)

        assert len(result) == 0
        assert paragraphs[0].text == "ver Quadro 1"

    def test_no_update_for_unknown_type(
        self, updater: CrossReferenceUpdater
    ):
        """Não deve alterar referências de tipos não mapeados."""
        numbering_map: NumberingMap = {"Tabela": {1: 2}}
        paragraphs = [FakeParagraph("ver Figura 1")]
        result = updater.update_text_references(paragraphs, numbering_map)

        assert len(result) == 0
        # Figura 1 permanece inalterada pois não há mapa para Figura
        assert paragraphs[0].text == "ver Figura 1"

    def test_empty_paragraphs(
        self, updater: CrossReferenceUpdater, simple_numbering_map: NumberingMap
    ):
        """Deve lidar com lista de parágrafos vazia."""
        result = updater.update_text_references([], simple_numbering_map)
        assert result == []

    def test_paragraphs_without_references(
        self, updater: CrossReferenceUpdater, simple_numbering_map: NumberingMap
    ):
        """Deve lidar com parágrafos sem referências."""
        paragraphs = [FakeParagraph("Texto normal sem referências.")]
        result = updater.update_text_references(paragraphs, simple_numbering_map)
        assert result == []

    def test_paragraph_index_tracking(
        self, updater: CrossReferenceUpdater, simple_numbering_map: NumberingMap
    ):
        """Deve rastrear índice do parágrafo corretamente."""
        paragraphs = [
            FakeParagraph("Sem referência"),
            FakeParagraph("ver Tabela 1"),
            FakeParagraph("ver Figura 2"),
        ]
        result = updater.update_text_references(
            paragraphs, simple_numbering_map, start_index=5
        )

        assert result[0].paragraph_index == 6  # 5 + 1
        assert result[1].paragraph_index == 7  # 5 + 2

    def test_multi_run_paragraph(
        self, updater: CrossReferenceUpdater, simple_numbering_map: NumberingMap
    ):
        """Deve funcionar com parágrafos de múltiplos runs."""
        paragraph = FakeMultiRunParagraph(["conforme ", "Tabela 1", " acima"])
        result = updater.update_text_references([paragraph], simple_numbering_map)

        assert len(result) == 1
        # Texto atualizado
        assert "Tabela 3" in paragraph.text

    def test_xml_paragraph(
        self, updater: CrossReferenceUpdater, simple_numbering_map: NumberingMap
    ):
        """Deve funcionar com elementos XML <w:p>."""
        xml_p = make_xml_paragraph("conforme Tabela 1")
        result = updater.update_text_references([xml_p], simple_numbering_map)

        assert len(result) == 1
        # Verificar que o XML foi atualizado
        t_elem = xml_p.find(f".//{{{WORD_NS}}}t")
        assert t_elem.text == "conforme Tabela 3"


# ---------------------------------------------------------------------------
# Testes: find_orphan_references
# ---------------------------------------------------------------------------


class TestFindOrphanReferences:
    """Testes para detecção de referências órfãs."""

    def test_detects_orphan_reference(
        self, updater: CrossReferenceUpdater
    ):
        """Deve detectar referência a elemento inexistente."""
        numbering_map: NumberingMap = {"Tabela": {1: 1}}
        paragraphs = [FakeParagraph("ver Tabela 5")]

        orphans = updater.find_orphan_references(paragraphs, numbering_map)

        assert len(orphans) == 1
        assert orphans[0].element_type == "Tabela"
        assert orphans[0].number == 5

    def test_no_orphans_when_reference_exists_as_old(
        self, updater: CrossReferenceUpdater
    ):
        """Não deve marcar como órfã se número está nas chaves do mapa."""
        numbering_map: NumberingMap = {"Tabela": {2: 3}}
        paragraphs = [FakeParagraph("ver Tabela 2")]

        orphans = updater.find_orphan_references(paragraphs, numbering_map)
        assert len(orphans) == 0

    def test_no_orphans_when_reference_exists_as_new(
        self, updater: CrossReferenceUpdater
    ):
        """Não deve marcar como órfã se número está nos valores do mapa."""
        numbering_map: NumberingMap = {"Tabela": {1: 3}}
        paragraphs = [FakeParagraph("ver Tabela 3")]

        orphans = updater.find_orphan_references(paragraphs, numbering_map)
        assert len(orphans) == 0

    def test_orphan_for_unmapped_type(
        self, updater: CrossReferenceUpdater
    ):
        """Deve detectar órfã quando tipo não tem mapeamento."""
        numbering_map: NumberingMap = {"Tabela": {1: 1}}
        paragraphs = [FakeParagraph("ver Gráfico 2")]

        orphans = updater.find_orphan_references(paragraphs, numbering_map)
        assert len(orphans) == 1
        assert orphans[0].element_type == "Gráfico"
        assert orphans[0].number == 2

    def test_multiple_orphans(
        self, updater: CrossReferenceUpdater
    ):
        """Deve detectar múltiplas órfãs."""
        numbering_map: NumberingMap = {"Tabela": {1: 1}, "Figura": {1: 1}}
        paragraphs = [FakeParagraph("ver Tabela 9 e Figura 7")]

        orphans = updater.find_orphan_references(paragraphs, numbering_map)
        assert len(orphans) == 2

    def test_no_orphans_empty_paragraphs(
        self, updater: CrossReferenceUpdater
    ):
        """Lista vazia não produz órfãs."""
        numbering_map: NumberingMap = {"Tabela": {1: 1}}
        orphans = updater.find_orphan_references([], numbering_map)
        assert orphans == []

    def test_orphan_paragraph_index(
        self, updater: CrossReferenceUpdater
    ):
        """Deve registrar índice correto do parágrafo."""
        numbering_map: NumberingMap = {"Figura": {1: 1}}
        paragraphs = [
            FakeParagraph("Texto normal"),
            FakeParagraph("ver Figura 99"),
        ]

        orphans = updater.find_orphan_references(
            paragraphs, numbering_map, start_index=10
        )
        assert orphans[0].paragraph_index == 11

    def test_orphan_context_included(
        self, updater: CrossReferenceUpdater
    ):
        """Deve incluir contexto na referência órfã."""
        numbering_map: NumberingMap = {"Tabela": {1: 1}}
        paragraphs = [FakeParagraph("Os resultados na Tabela 99 indicam...")]

        orphans = updater.find_orphan_references(paragraphs, numbering_map)
        assert "Tabela 99" in orphans[0].context


# ---------------------------------------------------------------------------
# Testes: update_bookmarks
# ---------------------------------------------------------------------------


class TestUpdateBookmarks:
    """Testes para atualização de bookmarks do Word."""

    def test_updates_tabela_bookmark(
        self, updater: CrossReferenceUpdater
    ):
        """Deve atualizar bookmark de Tabela."""
        numbering_map: NumberingMap = {"Tabela": {1: 3}}
        body = make_xml_body_with_bookmark("_Ref_Tabela_1")

        updates = updater.update_bookmarks(body, numbering_map)

        assert len(updates) == 1
        assert updates[0].old_name == "_Ref_Tabela_1"
        assert updates[0].new_name == "_Ref_Tabela_3"
        assert updates[0].old_number == 1
        assert updates[0].new_number == 3

    def test_updates_figura_bookmark(
        self, updater: CrossReferenceUpdater
    ):
        """Deve atualizar bookmark de Figura."""
        numbering_map: NumberingMap = {"Figura": {2: 5}}
        body = make_xml_body_with_bookmark("_Ref_Figura_2")

        updates = updater.update_bookmarks(body, numbering_map)

        assert len(updates) == 1
        assert updates[0].new_name == "_Ref_Figura_5"

    def test_updates_grafico_bookmark(
        self, updater: CrossReferenceUpdater
    ):
        """Deve atualizar bookmark de Gráfico."""
        numbering_map: NumberingMap = {"Gráfico": {1: 2}}
        body = make_xml_body_with_bookmark("_Ref_Grafico_1")

        updates = updater.update_bookmarks(body, numbering_map)

        assert len(updates) == 1
        assert updates[0].element_type == "Gráfico"
        assert updates[0].new_number == 2

    def test_no_update_when_number_unchanged(
        self, updater: CrossReferenceUpdater
    ):
        """Não deve atualizar bookmark se número não muda."""
        numbering_map: NumberingMap = {"Tabela": {1: 1}}
        body = make_xml_body_with_bookmark("_Ref_Tabela_1")

        updates = updater.update_bookmarks(body, numbering_map)
        assert len(updates) == 0

    def test_ignores_non_ref_bookmarks(
        self, updater: CrossReferenceUpdater
    ):
        """Deve ignorar bookmarks que não são referências cruzadas."""
        numbering_map: NumberingMap = {"Tabela": {1: 2}}
        body = make_xml_body_with_bookmark("_GoBack")

        updates = updater.update_bookmarks(body, numbering_map)
        assert len(updates) == 0

    def test_none_body_returns_empty(
        self, updater: CrossReferenceUpdater
    ):
        """Deve retornar lista vazia se body é None."""
        numbering_map: NumberingMap = {"Tabela": {1: 2}}
        updates = updater.update_bookmarks(None, numbering_map)
        assert updates == []

    def test_bookmark_xml_actually_updated(
        self, updater: CrossReferenceUpdater
    ):
        """O XML do bookmark deve ser efetivamente modificado."""
        numbering_map: NumberingMap = {"Figura": {3: 7}}
        body = make_xml_body_with_bookmark("_Ref_Figura_3")

        updater.update_bookmarks(body, numbering_map)

        bookmark = body.find(f".//{{{WORD_NS}}}bookmarkStart")
        assert bookmark.get(f"{{{WORD_NS}}}name") == "_Ref_Figura_7"


# ---------------------------------------------------------------------------
# Testes: update_ref_fields
# ---------------------------------------------------------------------------


class TestUpdateRefFields:
    """Testes para atualização de campos REF do Word."""

    def test_updates_ref_field(
        self, updater: CrossReferenceUpdater
    ):
        """Deve atualizar campo REF para Tabela."""
        numbering_map: NumberingMap = {"Tabela": {1: 4}}
        body = make_xml_body_with_ref_field(" REF _Ref_Tabela_1 \\h ")

        count = updater.update_ref_fields(body, numbering_map)

        assert count == 1
        instr = body.find(f".//{{{WORD_NS}}}instrText")
        assert "_Ref_Tabela_4" in instr.text

    def test_updates_ref_field_figura(
        self, updater: CrossReferenceUpdater
    ):
        """Deve atualizar campo REF para Figura."""
        numbering_map: NumberingMap = {"Figura": {2: 6}}
        body = make_xml_body_with_ref_field(" REF _Ref_Figura_2 \\h ")

        count = updater.update_ref_fields(body, numbering_map)

        assert count == 1
        instr = body.find(f".//{{{WORD_NS}}}instrText")
        assert "_Ref_Figura_6" in instr.text

    def test_no_update_when_unchanged(
        self, updater: CrossReferenceUpdater
    ):
        """Não deve contar atualização se número não muda."""
        numbering_map: NumberingMap = {"Tabela": {1: 1}}
        body = make_xml_body_with_ref_field(" REF _Ref_Tabela_1 \\h ")

        count = updater.update_ref_fields(body, numbering_map)
        assert count == 0

    def test_ignores_non_ref_instrtext(
        self, updater: CrossReferenceUpdater
    ):
        """Deve ignorar instrText que não é REF de elemento gráfico."""
        numbering_map: NumberingMap = {"Tabela": {1: 2}}
        body = make_xml_body_with_ref_field(" TOC \\o \\h \\z ")

        count = updater.update_ref_fields(body, numbering_map)
        assert count == 0

    def test_none_body_returns_zero(
        self, updater: CrossReferenceUpdater
    ):
        """Deve retornar 0 se body é None."""
        numbering_map: NumberingMap = {"Tabela": {1: 2}}
        count = updater.update_ref_fields(None, numbering_map)
        assert count == 0


# ---------------------------------------------------------------------------
# Testes: update_all
# ---------------------------------------------------------------------------


class TestUpdateAll:
    """Testes para atualização completa (update_all)."""

    def test_combines_all_operations(
        self, updater: CrossReferenceUpdater
    ):
        """Deve combinar atualização de texto, órfãs, bookmarks e REF."""
        numbering_map: NumberingMap = {"Tabela": {1: 3, 2: 4}}

        paragraphs = [
            FakeParagraph("ver Tabela 1"),
            FakeParagraph("ver Tabela 99"),  # órfã
        ]

        # XML com bookmark e REF field
        nsmap = {"w": WORD_NS}
        body = etree.Element(f"{{{WORD_NS}}}body", nsmap=nsmap)
        p = etree.SubElement(body, f"{{{WORD_NS}}}p")
        bookmark = etree.SubElement(p, f"{{{WORD_NS}}}bookmarkStart")
        bookmark.set(f"{{{WORD_NS}}}name", "_Ref_Tabela_1")
        bookmark.set(f"{{{WORD_NS}}}id", "1")
        r = etree.SubElement(p, f"{{{WORD_NS}}}r")
        instr = etree.SubElement(r, f"{{{WORD_NS}}}instrText")
        instr.text = " REF _Ref_Tabela_2 \\h "

        result = updater.update_all(paragraphs, numbering_map, xml_body=body)

        assert isinstance(result, CrossRefUpdateResult)
        assert len(result.updated_refs) == 1
        assert len(result.orphan_refs) == 1
        assert len(result.bookmark_updates) == 1
        assert result.ref_field_updates == 1

    def test_without_xml_body(
        self, updater: CrossReferenceUpdater, simple_numbering_map: NumberingMap
    ):
        """Deve funcionar sem XML body (apenas texto)."""
        paragraphs = [FakeParagraph("ver Tabela 1")]

        result = updater.update_all(paragraphs, simple_numbering_map, xml_body=None)

        assert len(result.updated_refs) == 1
        assert result.bookmark_updates == []
        assert result.ref_field_updates == 0

    def test_empty_numbering_map(
        self, updater: CrossReferenceUpdater
    ):
        """Deve funcionar com mapa vazio (nenhuma atualização)."""
        numbering_map: NumberingMap = {}
        paragraphs = [FakeParagraph("ver Tabela 1")]

        result = updater.update_all(paragraphs, numbering_map)

        # Tabela 1 é órfã pois não está no mapa
        assert len(result.orphan_refs) == 1
        assert len(result.updated_refs) == 0


# ---------------------------------------------------------------------------
# Testes: Casos de borda
# ---------------------------------------------------------------------------


class TestEdgeCases:
    """Testes para casos de borda."""

    def test_paragraph_with_empty_text(
        self, updater: CrossReferenceUpdater, simple_numbering_map: NumberingMap
    ):
        """Deve lidar com parágrafos de texto vazio."""
        paragraphs = [FakeParagraph("")]
        result = updater.update_text_references(paragraphs, simple_numbering_map)
        assert result == []

    def test_reference_at_start_of_text(
        self, updater: CrossReferenceUpdater
    ):
        """Deve atualizar referência no início do texto."""
        numbering_map: NumberingMap = {"Figura": {1: 3}}
        paragraphs = [FakeParagraph("Figura 1 mostra o resultado.")]

        result = updater.update_text_references(paragraphs, numbering_map)

        assert len(result) == 1
        assert paragraphs[0].text == "Figura 3 mostra o resultado."

    def test_reference_at_end_of_text(
        self, updater: CrossReferenceUpdater
    ):
        """Deve atualizar referência no final do texto."""
        numbering_map: NumberingMap = {"Quadro": {2: 5}}
        paragraphs = [FakeParagraph("conforme o Quadro 2")]

        result = updater.update_text_references(paragraphs, numbering_map)

        assert len(result) == 1
        assert paragraphs[0].text == "conforme o Quadro 5"

    def test_same_type_multiple_occurrences(
        self, updater: CrossReferenceUpdater
    ):
        """Deve atualizar todas as ocorrências do mesmo tipo."""
        numbering_map: NumberingMap = {"Tabela": {1: 10, 2: 20, 3: 30}}
        paragraphs = [
            FakeParagraph("Tabela 1, Tabela 2 e Tabela 3 resumem os dados.")
        ]

        result = updater.update_text_references(paragraphs, numbering_map)

        assert len(result) == 3
        assert paragraphs[0].text == "Tabela 10, Tabela 20 e Tabela 30 resumem os dados."

    def test_preserves_surrounding_text(
        self, updater: CrossReferenceUpdater
    ):
        """Deve preservar texto ao redor da referência."""
        numbering_map: NumberingMap = {"Figura": {1: 2}}
        paragraphs = [
            FakeParagraph(
                "Os resultados apresentados na Figura 1 confirmam a hipótese H1."
            )
        ]

        updater.update_text_references(paragraphs, numbering_map)

        expected = "Os resultados apresentados na Figura 2 confirmam a hipótese H1."
        assert paragraphs[0].text == expected

    def test_number_not_in_map_stays_unchanged(
        self, updater: CrossReferenceUpdater
    ):
        """Referência com número fora do mapa deve permanecer inalterada."""
        numbering_map: NumberingMap = {"Tabela": {1: 2}}
        paragraphs = [FakeParagraph("ver Tabela 5")]

        updater.update_text_references(paragraphs, numbering_map)

        # Tabela 5 não está no mapa (não é chave), então não é alterada
        assert paragraphs[0].text == "ver Tabela 5"
