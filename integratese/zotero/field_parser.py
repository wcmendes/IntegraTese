"""Parser de campos complexos Zotero em documentos Word (.docx).

Fornece parsing de baixo nível para campos simples (w:fldSimple) e
complexos (w:fldChar begin/separate/end) utilizados pelo Zotero e
Mendeley para armazenar citações e bibliografias no XML do documento.

Este módulo é utilizado pelo ZoteroPreservator para localizar e
extrair campos de citação antes da transferência entre documentos.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Optional

from lxml import etree

from integratese.models.document import ZoteroField

# Namespaces XML do WordprocessingML
WORD_NAMESPACES = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

# Padrões que identificam campos Zotero/Mendeley
ZOTERO_CITATION_PATTERNS = ("ADDIN ZOTERO_ITEM", "ADDIN Mendeley")
ZOTERO_BIBLIOGRAPHY_PATTERNS = ("ADDIN ZOTERO_BIBL", "ADDIN Mendeley Bibliography")


def _qn(tag: str) -> str:
    """Resolve um nome qualificado XML com namespace.

    Suporta prefixos 'w:' e 'r:' conforme definido em WORD_NAMESPACES.

    Args:
        tag: Tag no formato 'prefix:tagName' (ex: 'w:fldChar').

    Returns:
        Tag completa com namespace expandido.
    """
    prefix, local = tag.split(":")
    return f"{{{WORD_NAMESPACES[prefix]}}}{local}"


@dataclass
class ParsedField:
    """Resultado intermediário do parsing de um campo Word.

    Representa um campo detectado no XML antes de ser classificado
    como Zotero ou não. Contém todos os elementos necessários para
    reconstruir o campo no documento destino.
    """

    field_format: Literal["simple", "complex"]
    instr_text: str
    result_text: str
    xml_elements: list  # lxml.etree._Element
    is_zotero: bool
    field_type: Optional[Literal["citation", "bibliography"]] = None


def classify_field(instr_text: str) -> Optional[Literal["citation", "bibliography"]]:
    """Classifica um campo Word como citação Zotero, bibliografia, ou não-Zotero.

    Analisa o conteúdo do instrText para determinar se o campo é
    gerenciado pelo Zotero ou Mendeley.

    Args:
        instr_text: Conteúdo do campo instrText (pode conter espaços extras).

    Returns:
        "citation" para citações, "bibliography" para bibliografia,
        ou None se não é um campo Zotero/Mendeley.
    """
    stripped = instr_text.strip()

    for pattern in ZOTERO_BIBLIOGRAPHY_PATTERNS:
        if pattern in stripped:
            return "bibliography"

    for pattern in ZOTERO_CITATION_PATTERNS:
        if pattern in stripped:
            return "citation"

    return None


def is_zotero_field(instr_text: str) -> bool:
    """Verifica se um instrText corresponde a um campo Zotero ou Mendeley.

    Args:
        instr_text: Conteúdo do campo instrText.

    Returns:
        True se o campo é gerenciado por Zotero ou Mendeley.
    """
    return classify_field(instr_text) is not None


def _extract_text_from_runs(elements: list) -> str:
    """Extrai texto concatenado de uma lista de elementos XML (runs).

    Percorre todos os elementos <w:t> dentro dos runs fornecidos
    e concatena o texto encontrado.

    Args:
        elements: Lista de elementos lxml (tipicamente <w:r>).

    Returns:
        Texto concatenado de todos os runs.
    """
    texts: list[str] = []
    for elem in elements:
        for t_elem in elem.iter(_qn("w:t")):
            if t_elem.text:
                texts.append(t_elem.text)
    return "".join(texts)


def parse_simple_fields(
    paragraph_element: etree._Element,
) -> list[ParsedField]:
    """Faz parsing de campos simples (w:fldSimple) em um parágrafo.

    Campos simples são representados por um único elemento <w:fldSimple>
    com o atributo w:instr contendo o código do campo. Os runs filhos
    contêm o texto visível (resultado) do campo.

    Args:
        paragraph_element: Elemento XML do parágrafo (<w:p>).

    Returns:
        Lista de ParsedField para cada campo simples encontrado.
    """
    fields: list[ParsedField] = []

    for fld_simple in paragraph_element.iter(_qn("w:fldSimple")):
        instr = fld_simple.get(_qn("w:instr"), "")

        # Extrair resultado dos runs filhos
        result_runs = list(fld_simple.iter(_qn("w:r")))
        result_text = _extract_text_from_runs(result_runs)

        field_type = classify_field(instr)

        fields.append(
            ParsedField(
                field_format="simple",
                instr_text=instr.strip(),
                result_text=result_text,
                xml_elements=[copy.deepcopy(fld_simple)],
                is_zotero=field_type is not None,
                field_type=field_type,
            )
        )

    return fields


def parse_complex_fields(
    paragraph_element: etree._Element,
) -> list[ParsedField]:
    """Faz parsing de campos complexos (w:fldChar begin/separate/end) em um parágrafo.

    Campos complexos são delimitados por uma sequência de elementos:
    - <w:fldChar w:fldCharType="begin"/> — início do campo
    - <w:instrText> — código do campo (pode estar em múltiplos runs)
    - <w:fldChar w:fldCharType="separate"/> — separador entre código e resultado
    - runs de resultado — texto visível da citação
    - <w:fldChar w:fldCharType="end"/> — fim do campo

    O parser implementa uma máquina de estados que trata corretamente
    campos aninhados (nesting), coletando instrText e resultado apenas
    do nível externo.

    Args:
        paragraph_element: Elemento XML do parágrafo (<w:p>).

    Returns:
        Lista de ParsedField para cada campo complexo encontrado.
    """
    fields: list[ParsedField] = []
    children = list(paragraph_element)
    i = 0

    while i < len(children):
        child = children[i]

        # Procurar fldChar begin em runs
        fld_char = child.find(f".//{_qn('w:fldChar')}")
        if fld_char is not None and fld_char.get(_qn("w:fldCharType")) == "begin":
            # Encontrou begin — iniciar coleta do campo
            field_elements: list = [child]
            instr_parts: list[str] = []
            result_elements: list = []
            found_separate = False
            found_end = False
            nesting_level = 1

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
                    has_end = (
                        inner_fld_char is not None
                        and inner_fld_char.get(_qn("w:fldCharType")) == "end"
                    )
                    if not has_end:
                        result_elements.append(elem)

                j += 1

            if found_end:
                instr_text = "".join(instr_parts)
                result_text = _extract_text_from_runs(result_elements)
                field_type = classify_field(instr_text)

                fields.append(
                    ParsedField(
                        field_format="complex",
                        instr_text=instr_text.strip(),
                        result_text=result_text,
                        xml_elements=[copy.deepcopy(el) for el in field_elements],
                        is_zotero=field_type is not None,
                        field_type=field_type,
                    )
                )

            i = j
        else:
            i += 1

    return fields


def parse_all_fields(
    paragraph_element: etree._Element,
) -> list[ParsedField]:
    """Faz parsing de todos os campos (simples e complexos) de um parágrafo.

    Combina os resultados de parse_simple_fields e parse_complex_fields,
    retornando todos os campos encontrados no parágrafo independentemente
    de serem Zotero ou não.

    Args:
        paragraph_element: Elemento XML do parágrafo (<w:p>).

    Returns:
        Lista completa de ParsedField (simples + complexos).
    """
    fields: list[ParsedField] = []
    fields.extend(parse_simple_fields(paragraph_element))
    fields.extend(parse_complex_fields(paragraph_element))
    return fields


def parse_zotero_fields(
    paragraph_element: etree._Element,
) -> list[ParsedField]:
    """Faz parsing e filtra apenas campos Zotero/Mendeley de um parágrafo.

    Conveniência que chama parse_all_fields e retorna somente os campos
    identificados como Zotero ou Mendeley.

    Args:
        paragraph_element: Elemento XML do parágrafo (<w:p>).

    Returns:
        Lista de ParsedField que são campos Zotero/Mendeley.
    """
    return [f for f in parse_all_fields(paragraph_element) if f.is_zotero]


def parsed_field_to_zotero_field(
    parsed: ParsedField,
    paragraph_index: int,
    source_document: Path,
) -> ZoteroField:
    """Converte um ParsedField em um ZoteroField do modelo de dados.

    Transforma o resultado intermediário do parsing no dataclass
    ZoteroField utilizado pelo restante do sistema.

    Args:
        parsed: Campo parseado (deve ter is_zotero=True e field_type definido).
        paragraph_index: Índice do parágrafo no documento.
        source_document: Caminho do documento fonte.

    Returns:
        ZoteroField pronto para uso pelo sistema.

    Raises:
        ValueError: Se o ParsedField não é um campo Zotero válido.
    """
    if not parsed.is_zotero or parsed.field_type is None:
        raise ValueError(
            f"ParsedField não é um campo Zotero válido: instr='{parsed.instr_text}'"
        )

    # Para campos simples, o xml_element é o próprio fldSimple
    # Para campos complexos, criar wrapper com todos os elementos
    if parsed.field_format == "simple":
        xml_element = parsed.xml_elements[0]
    else:
        # Criar wrapper element para preservar a estrutura completa
        wrapper = etree.Element(_qn("w:fldComplex"))
        for elem in parsed.xml_elements:
            wrapper.append(copy.deepcopy(elem))
        xml_element = wrapper

    return ZoteroField(
        field_type=parsed.field_type,
        code=parsed.instr_text,
        result=parsed.result_text,
        xml_element=xml_element,
        paragraph_index=paragraph_index,
        source_document=source_document,
    )


def extract_zotero_fields_from_element(
    paragraph_element: etree._Element,
    paragraph_index: int,
    source_document: Path,
) -> list[ZoteroField]:
    """Extrai campos Zotero de um parágrafo, retornando ZoteroField models.

    Função de conveniência que combina parsing e conversão para o modelo
    de dados. Utilizada pelo preservator para obter campos prontos para
    transferência.

    Args:
        paragraph_element: Elemento XML do parágrafo (<w:p>).
        paragraph_index: Índice do parágrafo no documento.
        source_document: Caminho do documento fonte.

    Returns:
        Lista de ZoteroField encontrados no parágrafo.
    """
    parsed_fields = parse_zotero_fields(paragraph_element)
    return [
        parsed_field_to_zotero_field(pf, paragraph_index, source_document)
        for pf in parsed_fields
    ]
