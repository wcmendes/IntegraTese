"""Extrator de campos Zotero de documentos Word (.docx).

Detecta e extrai campos de citação e bibliografia do Zotero embutidos
no XML do documento Word, tanto no formato simples (w:fldSimple) quanto
no formato complexo (w:fldChar begin/separate/end).
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Optional

from lxml import etree

from integratese.models.document import ZoteroField

# Namespaces XML do WordprocessingML
_NAMESPACES = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
}

# Padrões que identificam campos Zotero/Mendeley
_ZOTERO_PATTERNS = ("ADDIN ZOTERO_ITEM", "ADDIN Mendeley")
_ZOTERO_BIBL_PATTERNS = ("ADDIN ZOTERO_BIBL",)


def _qn(tag: str) -> str:
    """Resolve um nome qualificado XML com namespace 'w:'.

    Args:
        tag: Tag no formato 'w:tagName'.

    Returns:
        Tag completa com namespace expandido.
    """
    prefix, local = tag.split(":")
    return f"{{{_NAMESPACES[prefix]}}}{local}"


def _get_text_from_runs(elements: list[etree._Element]) -> str:
    """Extrai texto de uma sequência de elementos XML (runs).

    Concatena o texto de todos os elementos <w:t> encontrados
    dentro dos runs fornecidos.

    Args:
        elements: Lista de elementos XML (tipicamente <w:r>).

    Returns:
        Texto concatenado de todos os runs.
    """
    texts: list[str] = []
    for elem in elements:
        for t_elem in elem.iter(_qn("w:t")):
            if t_elem.text:
                texts.append(t_elem.text)
    return "".join(texts)


def _classify_field_type(instr_text: str) -> Optional[str]:
    """Classifica o tipo de campo Zotero baseado no instrText.

    Args:
        instr_text: Conteúdo do campo instrText.

    Returns:
        "citation" para campos de citação, "bibliography" para bibliografia,
        ou None se não é um campo Zotero reconhecido.
    """
    stripped = instr_text.strip()
    for pattern in _ZOTERO_BIBL_PATTERNS:
        if pattern in stripped:
            return "bibliography"
    for pattern in _ZOTERO_PATTERNS:
        if pattern in stripped:
            return "citation"
    return None


def _extract_simple_fields(
    paragraph_element: etree._Element,
    paragraph_index: int,
    source_document: Path,
) -> list[ZoteroField]:
    """Extrai campos Zotero no formato simples (w:fldSimple).

    Campos simples são representados por um único elemento <w:fldSimple>
    com o atributo w:instr contendo o código do campo e runs filhos
    contendo o texto visível.

    Args:
        paragraph_element: Elemento XML do parágrafo (<w:p>).
        paragraph_index: Índice do parágrafo no documento.
        source_document: Caminho do documento fonte.

    Returns:
        Lista de ZoteroField encontrados.
    """
    fields: list[ZoteroField] = []

    for fld_simple in paragraph_element.iter(_qn("w:fldSimple")):
        instr = fld_simple.get(_qn("w:instr"), "")
        field_type = _classify_field_type(instr)

        if field_type is None:
            continue

        # O texto resultado está nos runs filhos do fldSimple
        result_runs = list(fld_simple.iter(_qn("w:r")))
        result_text = _get_text_from_runs(result_runs)

        fields.append(
            ZoteroField(
                field_type=field_type,
                code=instr.strip(),
                result=result_text,
                xml_element=copy.deepcopy(fld_simple),
                paragraph_index=paragraph_index,
                source_document=source_document,
            )
        )

    return fields


def _extract_complex_fields(
    paragraph_element: etree._Element,
    paragraph_index: int,
    source_document: Path,
) -> list[ZoteroField]:
    """Extrai campos Zotero no formato complexo (w:fldChar begin/separate/end).

    Campos complexos são delimitados por:
    - <w:fldChar w:fldCharType="begin"/> — início do campo
    - <w:instrText> — código do campo (pode ser múltiplos runs)
    - <w:fldChar w:fldCharType="separate"/> — separador
    - runs de resultado — texto visível
    - <w:fldChar w:fldCharType="end"/> — fim do campo

    O algoritmo percorre os filhos diretos do parágrafo coletando
    elementos entre begin e end, depois classifica o campo.

    Args:
        paragraph_element: Elemento XML do parágrafo (<w:p>).
        paragraph_index: Índice do parágrafo no documento.
        source_document: Caminho do documento fonte.

    Returns:
        Lista de ZoteroField encontrados.
    """
    fields: list[ZoteroField] = []

    # Estado da máquina de estados para parsing de campos complexos
    children = list(paragraph_element)
    i = 0
    while i < len(children):
        child = children[i]

        # Procurar fldChar begin em runs
        fld_char = child.find(f".//{_qn('w:fldChar')}")
        if fld_char is not None and fld_char.get(_qn("w:fldCharType")) == "begin":
            # Encontrou begin — coletar tudo até end
            field_elements: list[etree._Element] = [child]
            instr_parts: list[str] = []
            result_elements: list[etree._Element] = []
            found_separate = False
            found_end = False
            nesting_level = 1  # Para tratar campos aninhados

            j = i + 1
            while j < len(children) and not found_end:
                elem = children[j]
                field_elements.append(elem)

                # Verificar fldChar neste elemento
                inner_fld_char = elem.find(f".//{_qn('w:fldChar')}")
                if inner_fld_char is not None:
                    char_type = inner_fld_char.get(_qn("w:fldCharType"))
                    if char_type == "begin":
                        nesting_level += 1
                    elif char_type == "separate":
                        if nesting_level == 1:
                            found_separate = True
                    elif char_type == "end":
                        nesting_level -= 1
                        if nesting_level == 0:
                            found_end = True
                            j += 1
                            break

                # Coletar instrText (antes do separate, no nível correto)
                if not found_separate and nesting_level == 1:
                    for instr_elem in elem.iter(_qn("w:instrText")):
                        if instr_elem.text:
                            instr_parts.append(instr_elem.text)

                # Coletar runs de resultado (após separate, antes do end)
                if found_separate and nesting_level == 1:
                    # Verificar se este elemento não contém o end
                    has_end = (
                        inner_fld_char is not None
                        and inner_fld_char.get(_qn("w:fldCharType")) == "end"
                    )
                    if not has_end:
                        result_elements.append(elem)

                j += 1

            # Classificar o campo
            instr_text = "".join(instr_parts)
            field_type = _classify_field_type(instr_text)

            if field_type is not None and found_end:
                result_text = _get_text_from_runs(result_elements)

                # Criar wrapper element para preservar a estrutura completa
                wrapper = etree.Element(_qn("w:fldComplex"))
                for fe in field_elements:
                    wrapper.append(copy.deepcopy(fe))

                fields.append(
                    ZoteroField(
                        field_type=field_type,
                        code=instr_text.strip(),
                        result=result_text,
                        xml_element=wrapper,
                        paragraph_index=paragraph_index,
                        source_document=source_document,
                    )
                )

            i = j
        else:
            i += 1

    return fields


def extract_zotero_fields_from_paragraph(
    paragraph_element: etree._Element,
    paragraph_index: int,
    source_document: Path,
) -> list[ZoteroField]:
    """Extrai todos os campos Zotero de um parágrafo.

    Detecta tanto campos simples (w:fldSimple) quanto campos complexos
    (w:fldChar begin/separate/end) em um único parágrafo.

    Args:
        paragraph_element: Elemento XML do parágrafo (<w:p>).
        paragraph_index: Índice do parágrafo no documento.
        source_document: Caminho do documento fonte.

    Returns:
        Lista de ZoteroField encontrados no parágrafo.
    """
    fields: list[ZoteroField] = []
    fields.extend(
        _extract_simple_fields(paragraph_element, paragraph_index, source_document)
    )
    fields.extend(
        _extract_complex_fields(paragraph_element, paragraph_index, source_document)
    )
    return fields


def extract_zotero_fields(
    paragraphs: list[etree._Element],
    source_document: Path,
) -> list[ZoteroField]:
    """Extrai todos os campos Zotero de uma lista de parágrafos.

    Percorre todos os parágrafos do documento buscando campos Zotero
    em ambos os formatos (simples e complexo).

    Args:
        paragraphs: Lista de elementos XML de parágrafos (<w:p>).
        source_document: Caminho do documento fonte.

    Returns:
        Lista de ZoteroField encontrados em todos os parágrafos.
    """
    all_fields: list[ZoteroField] = []

    for index, para_elem in enumerate(paragraphs):
        fields = extract_zotero_fields_from_paragraph(
            para_elem, index, source_document
        )
        all_fields.extend(fields)

    return all_fields
