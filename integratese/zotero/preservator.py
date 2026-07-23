"""Preservador de campos Zotero para transferência entre documentos Word.

Implementa a lógica de transferência de campos de citação e bibliografia
do Zotero no nível XML, preservando namespaces, estrutura completa e
referências internas (rIds) entre documentos.

O principal desafio é manter as referências internas (rIds) válidas ao
mover campos entre documentos diferentes, já que cada documento .docx
possui seu próprio arquivo de relacionamentos (_rels/document.xml.rels).
"""

from __future__ import annotations

import copy
import logging
from dataclasses import dataclass, field
from typing import Optional

from lxml import etree

from integratese.exceptions import ZoteroTransferError
from integratese.models.document import ZoteroField

logger = logging.getLogger(__name__)

# Namespaces XML do WordprocessingML
WORD_NAMESPACES = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
}

# Padrões que identificam campos Zotero/Mendeley
_ZOTERO_PATTERNS = ("ADDIN ZOTERO_ITEM", "ADDIN Mendeley")
_ZOTERO_BIBL_PATTERNS = ("ADDIN ZOTERO_BIBL",)


def _qn(tag: str) -> str:
    """Resolve um nome qualificado XML com namespace.

    Args:
        tag: Tag no formato 'prefix:tagName' (ex: 'w:fldChar').

    Returns:
        Tag completa com namespace expandido.
    """
    prefix, local = tag.split(":")
    return f"{{{WORD_NAMESPACES[prefix]}}}{local}"


@dataclass
class TransferResult:
    """Resultado da transferência de campos Zotero entre documentos.

    Attributes:
        transferred: Número de campos transferidos com sucesso.
        failed: Número de campos que falharam na transferência.
        warnings: Lista de avisos gerados durante a transferência.
        rids_mapped: Mapeamento de rIds antigos para novos (source_rid -> target_rid).
    """

    transferred: int = 0
    failed: int = 0
    warnings: list[str] = field(default_factory=list)
    rids_mapped: dict[str, str] = field(default_factory=dict)


class ZoteroPreservator:
    """Preservador de campos Zotero para transferência entre documentos Word.

    Responsável por extrair campos Zotero do documento fonte, transferi-los
    para o documento alvo preservando a estrutura XML completa, e gerenciar
    os mapeamentos de relationship IDs (rIds) entre documentos.

    Uso típico:
        preservator = ZoteroPreservator()
        result = preservator.transfer_fields(source_doc, target_doc, paragraph_map)
    """

    def __init__(self) -> None:
        """Inicializa o preservador."""
        self._rid_counter: int = 0

    def transfer_fields(
        self,
        source_body: etree._Element,
        target_body: etree._Element,
        paragraph_map: dict[int, int],
        source_rels: Optional[dict[str, str]] = None,
        target_rels: Optional[dict[str, str]] = None,
    ) -> TransferResult:
        """Transfere campos Zotero do documento fonte para o documento alvo.

        Para cada campo Zotero encontrado nos parágrafos mapeados do documento
        fonte, realiza deep clone do XML completo e insere no parágrafo
        correspondente do documento alvo, preservando namespaces e gerenciando
        rIds.

        Args:
            source_body: Elemento XML do body do documento fonte (<w:body>).
            target_body: Elemento XML do body do documento alvo (<w:body>).
            paragraph_map: Mapeamento de índice de parágrafo fonte -> alvo.
                Exemplo: {0: 5, 1: 6} significa que o parágrafo 0 do fonte
                vai para o parágrafo 5 do alvo.
            source_rels: Dicionário de relacionamentos do documento fonte
                (rId -> target path). Usado para gerenciar referências.
            target_rels: Dicionário de relacionamentos do documento alvo.
                Será atualizado com novos rIds se necessário.

        Returns:
            TransferResult com contagens e avisos.

        Raises:
            ZoteroTransferError: Se a transferência falhar de forma irrecuperável.
        """
        result = TransferResult()

        source_paragraphs = source_body.findall(_qn("w:p"))
        target_paragraphs = target_body.findall(_qn("w:p"))

        for source_idx, target_idx in paragraph_map.items():
            if source_idx >= len(source_paragraphs):
                result.warnings.append(
                    f"Índice de parágrafo fonte {source_idx} fora do alcance "
                    f"(total: {len(source_paragraphs)})"
                )
                continue

            if target_idx >= len(target_paragraphs):
                result.warnings.append(
                    f"Índice de parágrafo alvo {target_idx} fora do alcance "
                    f"(total: {len(target_paragraphs)})"
                )
                continue

            source_para = source_paragraphs[source_idx]
            target_para = target_paragraphs[target_idx]

            # Transferir campos simples (w:fldSimple)
            simple_result = self._transfer_simple_fields(
                source_para, target_para, source_rels, target_rels
            )
            result.transferred += simple_result.transferred
            result.failed += simple_result.failed
            result.warnings.extend(simple_result.warnings)
            result.rids_mapped.update(simple_result.rids_mapped)

            # Transferir campos complexos (w:fldChar begin/separate/end)
            complex_result = self._transfer_complex_fields(
                source_para, target_para, source_rels, target_rels
            )
            result.transferred += complex_result.transferred
            result.failed += complex_result.failed
            result.warnings.extend(complex_result.warnings)
            result.rids_mapped.update(complex_result.rids_mapped)

        logger.info(
            "Transferência de campos Zotero concluída: "
            f"{result.transferred} transferidos, {result.failed} falharam"
        )

        return result

    def extract_field_xml(self, field: ZoteroField) -> etree._Element:
        """Extrai o XML completo de um campo Zotero com deep clone.

        Realiza cópia profunda do elemento XML do campo, preservando
        todos os namespaces, atributos e elementos filhos.

        Args:
            field: Campo Zotero do qual extrair o XML.

        Returns:
            Cópia profunda do elemento XML do campo.

        Raises:
            ZoteroTransferError: Se o campo não possui XML válido.
        """
        if field.xml_element is None:
            raise ZoteroTransferError(
                f"Campo Zotero sem elemento XML: {field.code[:50]}",
                severity="error",
                location=f"parágrafo {field.paragraph_index}",
                suggestion="Verifique se o campo foi extraído corretamente do documento fonte.",
            )

        # Deep clone preservando namespaces
        cloned = copy.deepcopy(field.xml_element)
        return cloned

    def insert_field_xml(
        self,
        target_paragraph: etree._Element,
        field_xml: etree._Element,
        position: Optional[int] = None,
    ) -> bool:
        """Insere XML de um campo Zotero em um parágrafo alvo.

        Insere os elementos XML do campo na posição especificada do
        parágrafo alvo. Para campos simples (w:fldSimple), insere o
        elemento diretamente. Para campos complexos (wrapper w:fldComplex),
        insere cada elemento filho individualmente.

        Args:
            target_paragraph: Elemento XML do parágrafo alvo (<w:p>).
            field_xml: Elemento XML do campo a inserir (deep clone).
            position: Posição de inserção no parágrafo (índice entre
                filhos). Se None, insere no final.

        Returns:
            True se a inserção foi bem-sucedida, False caso contrário.
        """
        try:
            # Determinar se é campo simples ou complexo
            tag_local = etree.QName(field_xml.tag).localname

            if tag_local == "fldSimple":
                # Campo simples: inserir diretamente
                if position is not None:
                    target_paragraph.insert(position, field_xml)
                else:
                    target_paragraph.append(field_xml)

            elif tag_local == "fldComplex":
                # Campo complexo: inserir cada elemento filho
                children = list(field_xml)
                if position is not None:
                    for i, child in enumerate(children):
                        target_paragraph.insert(position + i, child)
                else:
                    for child in children:
                        target_paragraph.append(child)
            else:
                # Elemento genérico — inserir diretamente
                if position is not None:
                    target_paragraph.insert(position, field_xml)
                else:
                    target_paragraph.append(field_xml)

            return True

        except Exception as e:
            logger.warning(f"Falha ao inserir campo XML no parágrafo: {e}")
            return False

    def map_relationship_ids(
        self,
        field_xml: etree._Element,
        source_rels: dict[str, str],
        target_rels: dict[str, str],
        rid_mapping: Optional[dict[str, str]] = None,
    ) -> dict[str, str]:
        """Mapeia e atualiza relationship IDs (rIds) em um campo XML.

        Cada documento .docx possui seus próprios relacionamentos
        (_rels/document.xml.rels). Quando um campo é transferido,
        os rIds referenciados precisam ser mapeados para IDs válidos
        no documento alvo.

        Args:
            field_xml: Elemento XML do campo (será modificado in-place).
            source_rels: Relacionamentos do documento fonte {rId: target_path}.
            target_rels: Relacionamentos do documento alvo {rId: target_path}.
                Será atualizado com novos relacionamentos se necessário.
            rid_mapping: Mapeamento existente de rIds (para reuso).
                Se None, cria novo mapeamento.

        Returns:
            Mapeamento de rIds aplicado {source_rid: target_rid}.
        """
        if rid_mapping is None:
            rid_mapping = {}

        # Encontrar todos os atributos r:id ou r:embed no campo
        r_id_attr = _qn("r:id")
        r_embed_attr = _qn("r:embed")

        for elem in field_xml.iter():
            for attr_name in (r_id_attr, r_embed_attr):
                old_rid = elem.get(attr_name)
                if old_rid is None:
                    continue

                if old_rid in rid_mapping:
                    # Já mapeado, reutilizar
                    elem.set(attr_name, rid_mapping[old_rid])
                elif old_rid in source_rels:
                    # Precisa criar novo mapeamento
                    target_path = source_rels[old_rid]
                    new_rid = self._find_or_create_rid(
                        target_rels, target_path
                    )
                    rid_mapping[old_rid] = new_rid
                    elem.set(attr_name, new_rid)

            # Também verificar atributo 'id' em elementos r:*
            plain_id = elem.get("id")
            if plain_id and plain_id.startswith("rId"):
                if plain_id in rid_mapping:
                    elem.set("id", rid_mapping[plain_id])
                elif plain_id in source_rels:
                    target_path = source_rels[plain_id]
                    new_rid = self._find_or_create_rid(
                        target_rels, target_path
                    )
                    rid_mapping[plain_id] = new_rid
                    elem.set("id", new_rid)

        return rid_mapping

    def _find_or_create_rid(
        self, target_rels: dict[str, str], target_path: str
    ) -> str:
        """Encontra ou cria um rId no documento alvo para o recurso dado.

        Se o recurso já existe nos relacionamentos do alvo (mesmo path),
        retorna o rId existente. Caso contrário, gera um novo rId.

        Args:
            target_rels: Relacionamentos do documento alvo.
            target_path: Caminho do recurso a ser referenciado.

        Returns:
            rId existente ou recém-criado.
        """
        # Verificar se o recurso já existe no alvo
        for rid, path in target_rels.items():
            if path == target_path:
                return rid

        # Gerar novo rId
        self._rid_counter += 1
        existing_ids = set(target_rels.keys())

        # Encontrar o próximo rId disponível
        new_id_num = self._rid_counter
        while f"rId{new_id_num}" in existing_ids:
            new_id_num += 1
            self._rid_counter = new_id_num

        new_rid = f"rId{new_id_num}"
        target_rels[new_rid] = target_path

        return new_rid

    def _transfer_simple_fields(
        self,
        source_para: etree._Element,
        target_para: etree._Element,
        source_rels: Optional[dict[str, str]],
        target_rels: Optional[dict[str, str]],
    ) -> TransferResult:
        """Transfere campos simples (w:fldSimple) de um parágrafo.

        Args:
            source_para: Parágrafo fonte.
            target_para: Parágrafo alvo.
            source_rels: Relacionamentos do documento fonte.
            target_rels: Relacionamentos do documento alvo.

        Returns:
            TransferResult para campos simples deste parágrafo.
        """
        result = TransferResult()

        for fld_simple in source_para.findall(f".//{_qn('w:fldSimple')}"):
            instr = fld_simple.get(_qn("w:instr"), "")

            if not self._is_zotero_field(instr):
                continue

            try:
                # Deep clone preservando namespaces
                cloned = copy.deepcopy(fld_simple)

                # Mapear rIds se necessário
                if source_rels is not None and target_rels is not None:
                    rids = self.map_relationship_ids(
                        cloned, source_rels, target_rels, result.rids_mapped
                    )
                    result.rids_mapped.update(rids)

                # Inserir no parágrafo alvo
                target_para.append(cloned)
                result.transferred += 1

            except Exception as e:
                result.failed += 1
                result.warnings.append(
                    f"Falha ao transferir campo simples Zotero: {e}. "
                    f"instrText: {instr[:80]}"
                )
                logger.warning(
                    f"Falha ao transferir campo simples: {e}"
                )

        return result

    def _transfer_complex_fields(
        self,
        source_para: etree._Element,
        target_para: etree._Element,
        source_rels: Optional[dict[str, str]],
        target_rels: Optional[dict[str, str]],
    ) -> TransferResult:
        """Transfere campos complexos (w:fldChar begin/separate/end) de um parágrafo.

        Percorre os filhos diretos do parágrafo fonte, identifica sequências
        de campos complexos Zotero (begin → instrText → separate → result → end)
        e transfere cada sequência completa para o parágrafo alvo.

        Args:
            source_para: Parágrafo fonte.
            target_para: Parágrafo alvo.
            source_rels: Relacionamentos do documento fonte.
            target_rels: Relacionamentos do documento alvo.

        Returns:
            TransferResult para campos complexos deste parágrafo.
        """
        result = TransferResult()

        children = list(source_para)
        i = 0

        while i < len(children):
            child = children[i]

            # Procurar fldChar begin
            fld_char = child.find(f".//{_qn('w:fldChar')}")
            if fld_char is not None and fld_char.get(_qn("w:fldCharType")) == "begin":
                # Coletar todos os elementos do campo (begin → end)
                field_elements: list[etree._Element] = [child]
                instr_parts: list[str] = []
                found_end = False
                nesting_level = 1

                j = i + 1
                while j < len(children) and not found_end:
                    elem = children[j]
                    field_elements.append(elem)

                    inner_fld_char = elem.find(f".//{_qn('w:fldChar')}")
                    if inner_fld_char is not None:
                        char_type = inner_fld_char.get(_qn("w:fldCharType"))
                        if char_type == "begin":
                            nesting_level += 1
                        elif char_type == "end":
                            nesting_level -= 1
                            if nesting_level == 0:
                                found_end = True
                                j += 1
                                break

                    # Coletar instrText (no nível raiz)
                    if nesting_level == 1:
                        for instr_elem in elem.iter(_qn("w:instrText")):
                            if instr_elem.text:
                                instr_parts.append(instr_elem.text)

                    j += 1

                instr_text = "".join(instr_parts)

                if self._is_zotero_field(instr_text) and found_end:
                    try:
                        # Deep clone de todos os elementos do campo
                        cloned_elements = [
                            copy.deepcopy(fe) for fe in field_elements
                        ]

                        # Mapear rIds em cada elemento clonado
                        if source_rels is not None and target_rels is not None:
                            for cloned_elem in cloned_elements:
                                rids = self.map_relationship_ids(
                                    cloned_elem,
                                    source_rels,
                                    target_rels,
                                    result.rids_mapped,
                                )
                                result.rids_mapped.update(rids)

                        # Inserir todos os elementos no parágrafo alvo
                        for cloned_elem in cloned_elements:
                            target_para.append(cloned_elem)

                        result.transferred += 1

                    except Exception as e:
                        result.failed += 1
                        result.warnings.append(
                            f"Falha ao transferir campo complexo Zotero: {e}. "
                            f"instrText: {instr_text[:80]}"
                        )
                        logger.warning(
                            f"Falha ao transferir campo complexo: {e}"
                        )

                i = j
            else:
                i += 1

        return result

    @staticmethod
    def _is_zotero_field(instr_text: str) -> bool:
        """Verifica se um texto instrText pertence a um campo Zotero.

        Args:
            instr_text: Conteúdo do instrText do campo.

        Returns:
            True se é um campo Zotero ou Mendeley.
        """
        stripped = instr_text.strip()
        for pattern in _ZOTERO_PATTERNS:
            if pattern in stripped:
                return True
        for pattern in _ZOTERO_BIBL_PATTERNS:
            if pattern in stripped:
                return True
        return False

    def verify_integrity(
        self,
        source_fields: list[ZoteroField],
        target_fields: list[ZoteroField],
    ) -> dict[str, int | list[str]]:
        """Verifica integridade da transferência comparando campos fonte e alvo.

        Compara a contagem e conteúdo dos campos Zotero entre os documentos
        fonte e alvo para detectar perdas durante a transferência.

        Args:
            source_fields: Lista de campos Zotero do documento fonte.
            target_fields: Lista de campos Zotero do documento alvo.

        Returns:
            Dicionário com informações de integridade:
                - source_count: Total de campos no fonte.
                - target_count: Total de campos no alvo.
                - lost_count: Campos perdidos.
                - lost_fields: Descrições dos campos perdidos.
        """
        source_count = len(source_fields)
        target_count = len(target_fields)
        lost_count = max(0, source_count - target_count)

        lost_fields: list[str] = []
        if lost_count > 0:
            # Tentar identificar quais campos foram perdidos
            target_codes = {f.code for f in target_fields}
            for sf in source_fields:
                if sf.code not in target_codes:
                    location = f"parágrafo {sf.paragraph_index}"
                    desc = (
                        f"Campo {sf.field_type} em {location}: "
                        f"{sf.result[:50]}..."
                        if len(sf.result) > 50
                        else f"Campo {sf.field_type} em {location}: {sf.result}"
                    )
                    lost_fields.append(desc)

        return {
            "source_count": source_count,
            "target_count": target_count,
            "lost_count": lost_count,
            "lost_fields": lost_fields,
        }
