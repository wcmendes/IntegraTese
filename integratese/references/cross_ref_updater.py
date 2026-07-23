"""Atualizador de referências cruzadas no texto do documento.

Atualiza referências textuais a elementos gráficos (Tabela N, Figura N,
Quadro N, Gráfico N) conforme mapa de renumeração, detecta referências
órfãs e atualiza bookmarks/REF fields do Word.

Requisitos atendidos: 20.1, 20.2, 20.3
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Optional

from lxml import etree

logger = logging.getLogger(__name__)

# Namespace do Word Open XML
WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NSMAP = {"w": WORD_NS}

# Tipos de elementos gráficos reconhecidos nas referências cruzadas
ELEMENT_TYPES = ("Tabela", "Figura", "Quadro", "Gráfico")

# Regex para detectar referências a elementos gráficos no texto
# Captura: "Tabela 1", "Figura 23", "Quadro 3", "Gráfico 10", etc.
CROSS_REF_PATTERN = re.compile(
    r"(Tabela|Figura|Quadro|Gráfico)\s+(\d+)",
    re.UNICODE,
)

# Mapa de renumeração: tipo -> {número_antigo: número_novo}
NumberingMap = dict[str, dict[int, int]]


@dataclass
class UpdatedRef:
    """Registro de uma referência cruzada atualizada no texto.

    Attributes:
        element_type: Tipo do elemento (Tabela, Figura, Quadro, Gráfico).
        old_number: Número original da referência.
        new_number: Número atualizado após renumeração.
        paragraph_index: Índice do parágrafo onde a referência foi encontrada.
        context: Trecho de texto ao redor da referência para contexto.
    """

    element_type: str
    old_number: int
    new_number: int
    paragraph_index: int
    context: str = ""


@dataclass
class OrphanRef:
    """Registro de uma referência cruzada órfã (sem elemento correspondente).

    Attributes:
        element_type: Tipo do elemento referenciado.
        number: Número referenciado que não existe no mapa de numeração.
        paragraph_index: Índice do parágrafo onde a referência órfã foi encontrada.
        context: Trecho de texto ao redor da referência para contexto.
    """

    element_type: str
    number: int
    paragraph_index: int
    context: str = ""


@dataclass
class BookmarkUpdate:
    """Registro de atualização de bookmark do Word.

    Attributes:
        old_name: Nome original do bookmark.
        new_name: Nome atualizado do bookmark.
        element_type: Tipo do elemento referenciado.
        old_number: Número original.
        new_number: Número atualizado.
    """

    old_name: str
    new_name: str
    element_type: str
    old_number: int
    new_number: int


@dataclass
class CrossRefUpdateResult:
    """Resultado completo da atualização de referências cruzadas.

    Attributes:
        updated_refs: Lista de referências atualizadas no texto.
        orphan_refs: Lista de referências órfãs detectadas.
        bookmark_updates: Lista de bookmarks atualizados.
        ref_field_updates: Quantidade de campos REF atualizados.
    """

    updated_refs: list[UpdatedRef] = field(default_factory=list)
    orphan_refs: list[OrphanRef] = field(default_factory=list)
    bookmark_updates: list[BookmarkUpdate] = field(default_factory=list)
    ref_field_updates: int = 0


class CrossReferenceUpdater:
    """Atualiza referências cruzadas em parágrafos conforme mapa de renumeração.

    Processa referências textuais (regex), bookmarks do Word e campos REF,
    atualizando números de acordo com a renumeração de elementos gráficos
    realizada por artigo.

    Uso típico:
        updater = CrossReferenceUpdater()
        numbering_map = {"Tabela": {1: 3, 2: 4}, "Figura": {1: 1}}
        result = updater.update_all(paragraphs, numbering_map)
    """

    def __init__(self) -> None:
        self._pattern = CROSS_REF_PATTERN

    def update_text_references(
        self,
        paragraphs: list[Any],
        numbering_map: NumberingMap,
        *,
        start_index: int = 0,
    ) -> list[UpdatedRef]:
        """Atualiza referências cruzadas textuais nos parágrafos.

        Busca padrões como "Tabela 2", "Figura 3" no texto de cada parágrafo
        e substitui o número conforme o numbering_map.

        Args:
            paragraphs: Lista de parágrafos (objetos com atributo .text ou
                        elementos XML <w:p>).
            numbering_map: Mapa tipo -> {old_num: new_num}.
            start_index: Índice base para numerar parágrafos no resultado.

        Returns:
            Lista de UpdatedRef com as referências que foram atualizadas.
        """
        updated: list[UpdatedRef] = []

        for i, paragraph in enumerate(paragraphs):
            para_index = start_index + i
            text = self._get_paragraph_text(paragraph)
            if not text:
                continue

            matches = list(self._pattern.finditer(text))
            if not matches:
                continue

            for match in matches:
                element_type = match.group(1)
                old_number = int(match.group(2))

                type_map = numbering_map.get(element_type, {})
                if old_number in type_map:
                    new_number = type_map[old_number]
                    if old_number != new_number:
                        updated.append(
                            UpdatedRef(
                                element_type=element_type,
                                old_number=old_number,
                                new_number=new_number,
                                paragraph_index=para_index,
                                context=self._get_context(text, match),
                            )
                        )

            # Aplicar substituições no texto do parágrafo
            self._apply_text_replacements(paragraph, numbering_map)

        if updated:
            logger.info(
                "Atualizadas %d referências cruzadas textuais.",
                len(updated),
            )

        return updated

    def find_orphan_references(
        self,
        paragraphs: list[Any],
        numbering_map: NumberingMap,
        *,
        start_index: int = 0,
    ) -> list[OrphanRef]:
        """Detecta referências cruzadas que apontam para elementos inexistentes.

        Uma referência é considerada órfã quando menciona um tipo e número
        que não existe no numbering_map (nem como chave old nem como valor new).

        Args:
            paragraphs: Lista de parágrafos a analisar.
            numbering_map: Mapa de numeração com todos os elementos existentes.
            start_index: Índice base para numerar parágrafos no resultado.

        Returns:
            Lista de OrphanRef com referências que não correspondem a nenhum
            elemento gráfico existente.
        """
        orphans: list[OrphanRef] = []

        # Construir conjunto de números válidos por tipo (old keys + new values)
        valid_numbers: dict[str, set[int]] = {}
        for element_type in ELEMENT_TYPES:
            type_map = numbering_map.get(element_type, {})
            # Números válidos são os valores (novos números) do mapa
            valid_numbers[element_type] = set(type_map.values()) if type_map else set()

        for i, paragraph in enumerate(paragraphs):
            para_index = start_index + i
            text = self._get_paragraph_text(paragraph)
            if not text:
                continue

            for match in self._pattern.finditer(text):
                element_type = match.group(1)
                number = int(match.group(2))

                type_map = numbering_map.get(element_type, {})
                # Órfã se o número não está nas chaves (referência antiga)
                # e também não está nos valores (referência já atualizada)
                is_known_old = number in type_map
                is_known_new = number in valid_numbers.get(element_type, set())

                if not is_known_old and not is_known_new:
                    orphans.append(
                        OrphanRef(
                            element_type=element_type,
                            number=number,
                            paragraph_index=para_index,
                            context=self._get_context(text, match),
                        )
                    )

        if orphans:
            logger.warning(
                "Detectadas %d referências cruzadas órfãs.",
                len(orphans),
            )

        return orphans

    def update_bookmarks(
        self,
        xml_body: Any,
        numbering_map: NumberingMap,
    ) -> list[BookmarkUpdate]:
        """Atualiza bookmarks do Word que referenciam elementos gráficos.

        Bookmarks de referências cruzadas no Word tipicamente seguem o padrão:
        _Ref_Tabela_1, _Ref_Figura_2, etc. Atualiza o nome do bookmark
        conforme a nova numeração.

        Args:
            xml_body: Elemento XML <w:body> do documento (lxml.etree.Element).
            numbering_map: Mapa tipo -> {old_num: new_num}.

        Returns:
            Lista de BookmarkUpdate com os bookmarks atualizados.
        """
        updates: list[BookmarkUpdate] = []

        if xml_body is None:
            return updates

        # Padrão de bookmark para elementos gráficos
        bookmark_pattern = re.compile(
            r"_Ref_(Tabela|Figura|Quadro|Gr[aá]fico)_(\d+)",
            re.UNICODE,
        )

        # Buscar todos os bookmarkStart no XML
        bookmark_starts = xml_body.findall(
            f".//{{{WORD_NS}}}bookmarkStart"
        )

        for bookmark in bookmark_starts:
            name = bookmark.get(f"{{{WORD_NS}}}name", "")
            match = bookmark_pattern.match(name)
            if not match:
                continue

            element_type = match.group(1)
            # Normalizar "Grafico" -> "Gráfico"
            if element_type in ("Grafico", "Gráfico"):
                element_type = "Gráfico"

            old_number = int(match.group(2))
            type_map = numbering_map.get(element_type, {})

            if old_number in type_map:
                new_number = type_map[old_number]
                if old_number != new_number:
                    # Construir novo nome preservando o formato
                    type_for_name = element_type.replace("á", "a")
                    new_name = f"_Ref_{type_for_name}_{new_number}"

                    bookmark.set(f"{{{WORD_NS}}}name", new_name)

                    updates.append(
                        BookmarkUpdate(
                            old_name=name,
                            new_name=new_name,
                            element_type=element_type,
                            old_number=old_number,
                            new_number=new_number,
                        )
                    )

        # Atualizar bookmarkEnd correspondentes (se necessário, eles usam ID)
        # Os bookmarkEnd são vinculados por w:id, não por nome, então não
        # precisam de atualização de nome.

        if updates:
            logger.info("Atualizados %d bookmarks de referência.", len(updates))

        return updates

    def update_ref_fields(
        self,
        xml_body: Any,
        numbering_map: NumberingMap,
    ) -> int:
        """Atualiza campos REF do Word que referenciam bookmarks de elementos.

        Campos REF no Word (instrText contendo "REF _Ref_Tabela_1") são
        atualizados para refletir a nova numeração.

        Args:
            xml_body: Elemento XML <w:body> do documento (lxml.etree.Element).
            numbering_map: Mapa tipo -> {old_num: new_num}.

        Returns:
            Quantidade de campos REF atualizados.
        """
        if xml_body is None:
            return 0

        count = 0

        # Padrão para instrText de campos REF
        ref_pattern = re.compile(
            r"(REF\s+_Ref_)(Tabela|Figura|Quadro|Gr[aá]fico)_(\d+)",
            re.UNICODE,
        )

        # Buscar todos os elementos instrText
        instr_texts = xml_body.findall(
            f".//{{{WORD_NS}}}instrText"
        )

        for instr_text in instr_texts:
            text = instr_text.text or ""
            match = ref_pattern.search(text)
            if not match:
                continue

            prefix = match.group(1)
            element_type = match.group(2)
            # Normalizar
            if element_type in ("Grafico", "Gráfico"):
                element_type_key = "Gráfico"
            else:
                element_type_key = element_type

            old_number = int(match.group(3))
            type_map = numbering_map.get(element_type_key, {})

            if old_number in type_map:
                new_number = type_map[old_number]
                if old_number != new_number:
                    # Substituir no texto do instrText
                    type_for_ref = element_type.replace("á", "a")
                    new_ref = f"{prefix}{type_for_ref}_{new_number}"
                    instr_text.text = ref_pattern.sub(new_ref, text)
                    count += 1

        if count:
            logger.info("Atualizados %d campos REF.", count)

        return count

    def update_all(
        self,
        paragraphs: list[Any],
        numbering_map: NumberingMap,
        xml_body: Optional[Any] = None,
        *,
        start_index: int = 0,
    ) -> CrossRefUpdateResult:
        """Executa atualização completa de referências cruzadas.

        Combina atualização de texto, detecção de órfãs, bookmarks e
        campos REF em uma única operação.

        Args:
            paragraphs: Lista de parágrafos a processar.
            numbering_map: Mapa de renumeração tipo -> {old: new}.
            xml_body: Elemento XML body para atualização de bookmarks/REF fields.
                     Se None, apenas referências textuais são processadas.
            start_index: Índice base para parágrafos.

        Returns:
            CrossRefUpdateResult com todos os resultados da atualização.
        """
        result = CrossRefUpdateResult()

        # 1. Detectar órfãs ANTES de atualizar (usa números originais)
        result.orphan_refs = self.find_orphan_references(
            paragraphs, numbering_map, start_index=start_index
        )

        # 2. Atualizar referências textuais
        result.updated_refs = self.update_text_references(
            paragraphs, numbering_map, start_index=start_index
        )

        # 3. Atualizar bookmarks e REF fields (se XML body fornecido)
        if xml_body is not None:
            result.bookmark_updates = self.update_bookmarks(xml_body, numbering_map)
            result.ref_field_updates = self.update_ref_fields(xml_body, numbering_map)

        logger.info(
            "Atualização de referências cruzadas concluída: "
            "%d atualizadas, %d órfãs, %d bookmarks, %d REF fields.",
            len(result.updated_refs),
            len(result.orphan_refs),
            len(result.bookmark_updates),
            result.ref_field_updates,
        )

        return result

    # -----------------------------------------------------------------------
    # Métodos internos
    # -----------------------------------------------------------------------

    def _get_paragraph_text(self, paragraph: Any) -> str:
        """Extrai texto de um parágrafo (suporta python-docx e modelos internos).

        Args:
            paragraph: Objeto parágrafo (python-docx Paragraph, modelo Paragraph,
                      ou elemento XML <w:p>).

        Returns:
            Texto do parágrafo como string.
        """
        # Elemento XML lxml (check first — lxml elements also have .text)
        if hasattr(paragraph, "tag") and hasattr(paragraph, "findall"):
            texts = paragraph.findall(
                f".//{{{WORD_NS}}}t"
            )
            return "".join(t.text or "" for t in texts)

        # python-docx Paragraph ou modelo interno com .text
        if hasattr(paragraph, "text"):
            return paragraph.text

        return ""

    def _apply_text_replacements(
        self,
        paragraph: Any,
        numbering_map: NumberingMap,
    ) -> None:
        """Aplica substituições de números no texto do parágrafo.

        Suporta:
        - python-docx Paragraph (modifica runs)
        - Modelo interno Paragraph (modifica .text e runs)
        - Elemento XML <w:p> (modifica w:t elements)

        Args:
            paragraph: Parágrafo onde aplicar substituições.
            numbering_map: Mapa de renumeração.
        """
        # Elemento XML direto (check first — lxml elements also have .text)
        if hasattr(paragraph, "tag") and hasattr(paragraph, "findall"):
            self._replace_in_xml_paragraph(paragraph, numbering_map)
            return

        # python-docx Paragraph ou modelo interno (com .runs)
        if hasattr(paragraph, "runs") and hasattr(paragraph, "text"):
            self._replace_in_runs(paragraph, numbering_map)
            return

    def _replace_in_runs(self, paragraph: Any, numbering_map: NumberingMap) -> None:
        """Substitui referências nos runs de um parágrafo python-docx ou modelo.

        Abordagem: reconstrói o texto completo, aplica substituições via regex,
        e redistribui o texto atualizado nos runs existentes.
        """
        runs = paragraph.runs
        if not runs:
            return

        # Montar texto completo a partir dos runs
        full_text = "".join(
            r.text if hasattr(r, "text") and r.text else "" for r in runs
        )

        if not self._pattern.search(full_text):
            return

        # Aplicar substituições
        new_text = self._substitute_references(full_text, numbering_map)

        if new_text == full_text:
            return

        # Redistribuir texto nos runs mantendo fronteiras
        self._redistribute_text(runs, new_text)

    def _replace_in_xml_paragraph(
        self, paragraph: Any, numbering_map: NumberingMap
    ) -> None:
        """Substitui referências diretamente nos elementos w:t do XML."""
        t_elements = paragraph.findall(f".//{{{WORD_NS}}}t")
        for t_elem in t_elements:
            text = t_elem.text or ""
            if self._pattern.search(text):
                t_elem.text = self._substitute_references(text, numbering_map)

    def _substitute_references(self, text: str, numbering_map: NumberingMap) -> str:
        """Aplica substituições de referências cruzadas em uma string.

        Args:
            text: Texto original.
            numbering_map: Mapa de renumeração.

        Returns:
            Texto com números atualizados.
        """

        def replacer(match: re.Match) -> str:
            element_type = match.group(1)
            old_number = int(match.group(2))
            type_map = numbering_map.get(element_type, {})
            new_number = type_map.get(old_number, old_number)
            return f"{element_type} {new_number}"

        return self._pattern.sub(replacer, text)

    def _redistribute_text(self, runs: list[Any], new_text: str) -> None:
        """Redistribui texto atualizado nos runs existentes.

        Mantém a proporção de caracteres por run sempre que possível.
        Se o tamanho muda, ajusta o último run.
        """
        if not runs:
            return

        # Calcular tamanhos originais dos runs
        original_lengths = []
        for r in runs:
            r_text = r.text if hasattr(r, "text") and r.text else ""
            original_lengths.append(len(r_text))

        total_original = sum(original_lengths)
        if total_original == 0:
            # Colocar todo o texto no primeiro run
            if hasattr(runs[0], "text"):
                runs[0].text = new_text
            return

        # Distribuir novo texto proporcionalmente
        pos = 0
        for i, run in enumerate(runs):
            if i == len(runs) - 1:
                # Último run recebe o resto
                if hasattr(run, "text"):
                    run.text = new_text[pos:]
            else:
                # Calcular proporção
                proportion = original_lengths[i] / total_original
                chars = max(1, round(proportion * len(new_text)))
                if hasattr(run, "text"):
                    run.text = new_text[pos : pos + chars]
                pos += chars

    def _get_context(self, text: str, match: re.Match, window: int = 30) -> str:
        """Extrai trecho de contexto ao redor de um match.

        Args:
            text: Texto completo.
            match: Match da regex.
            window: Quantidade de caracteres ao redor.

        Returns:
            Trecho com reticências se truncado.
        """
        start = max(0, match.start() - window)
        end = min(len(text), match.end() + window)

        context = text[start:end]
        if start > 0:
            context = "..." + context
        if end < len(text):
            context = context + "..."

        return context
