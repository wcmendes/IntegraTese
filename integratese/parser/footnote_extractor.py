"""Extrator de notas de rodapé de documentos Word (.docx).

Extrai notas de rodapé do arquivo word/footnotes.xml, incluindo
ID, texto, runs formatados e mapeamento para o parágrafo de referência
no documento principal.
"""

from __future__ import annotations

from typing import Any, Optional

from docx import Document
from docx.oxml.ns import qn
from lxml import etree

from integratese.models.document import Footnote, Run

# Relationship type for footnotes in OOXML
_FOOTNOTES_REL_TYPE = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes"
)


class FootnoteExtractor:
    """Extrator de notas de rodapé de documentos Word.

    Acessa o XML subjacente do .docx para extrair notas de rodapé
    armazenadas em word/footnotes.xml e mapeia cada nota ao parágrafo
    que a referencia no documento principal.
    """

    def extract(self, doc: Document) -> list[Footnote]:
        """Extrai todas as notas de rodapé do documento.

        Args:
            doc: Objeto Document do python-docx.

        Returns:
            Lista de objetos Footnote com ID, texto, runs e
            referência ao parágrafo que contém a nota.
        """
        footnotes_xml = self._get_footnotes_xml(doc)
        if footnotes_xml is None:
            return []

        reference_map = self._build_reference_map(doc)
        footnotes = self._parse_footnotes(footnotes_xml, reference_map)
        return footnotes

    def _get_footnotes_xml(self, doc: Document) -> Optional[Any]:
        """Obtém o elemento raiz do XML de footnotes.

        Acessa o footnotes.xml via o mecanismo de relacionamentos
        OPC do pacote .docx. Tenta primeiro via atributo direto
        (versões futuras do python-docx), depois via busca de
        relacionamento por tipo.

        Args:
            doc: Objeto Document do python-docx.

        Returns:
            Elemento XML raiz de word/footnotes.xml ou None se não existir.
        """
        doc_part = doc.part

        # Tentar acesso direto via footnotes_part (versões futuras do python-docx)
        try:
            footnotes_part = doc_part.footnotes_part
            if footnotes_part is not None:
                return footnotes_part.element
        except (AttributeError, KeyError):
            pass

        # Buscar via relacionamentos OPC (approach universal)
        try:
            for _rel_key, rel in doc_part.rels.items():
                if rel.reltype == _FOOTNOTES_REL_TYPE:
                    target_part = rel.target_part
                    blob = target_part.blob
                    return etree.fromstring(blob)
        except (AttributeError, KeyError, etree.XMLSyntaxError):
            pass

        return None

    def _build_reference_map(self, doc: Document) -> dict[int, int]:
        """Constrói mapa de footnote_id -> paragraph_index.

        Percorre todos os parágrafos do documento principal procurando
        por elementos <w:footnoteReference w:id="N"/>, mapeando cada
        footnote ID ao índice do parágrafo que o contém.

        Args:
            doc: Objeto Document do python-docx.

        Returns:
            Dicionário {footnote_id: paragraph_index}.
        """
        reference_map: dict[int, int] = {}

        for idx, paragraph in enumerate(doc.paragraphs):
            # Procurar por footnoteReference no XML do parágrafo
            footnote_refs = paragraph._element.findall(
                f".//{qn('w:footnoteReference')}"
            )
            for ref in footnote_refs:
                footnote_id = ref.get(qn("w:id"))
                if footnote_id is not None:
                    reference_map[int(footnote_id)] = idx

        return reference_map

    def _parse_footnotes(
        self,
        footnotes_xml: Any,
        reference_map: dict[int, int],
    ) -> list[Footnote]:
        """Faz parsing das notas de rodapé do XML.

        Percorre os elementos <w:footnote> no XML, extraindo texto e
        runs de cada nota. Ignora notas com ID 0 e -1 que são
        separadores/continuação padrão do Word.

        Args:
            footnotes_xml: Elemento XML raiz das footnotes.
            reference_map: Mapeamento footnote_id -> paragraph_index.

        Returns:
            Lista de objetos Footnote.
        """
        footnotes: list[Footnote] = []

        # Buscar todos os elementos w:footnote
        footnote_elements = footnotes_xml.findall(qn("w:footnote"))

        for fn_element in footnote_elements:
            footnote_id_str = fn_element.get(qn("w:id"))
            if footnote_id_str is None:
                continue

            footnote_id = int(footnote_id_str)

            # IDs 0 e -1 são separadores internos do Word, ignorar
            if footnote_id <= 0:
                continue

            text = self._extract_footnote_text(fn_element)
            runs = self._extract_footnote_runs(fn_element)
            ref_paragraph_index = reference_map.get(footnote_id, -1)

            footnotes.append(
                Footnote(
                    footnote_id=footnote_id,
                    text=text,
                    runs=runs,
                    reference_paragraph_index=ref_paragraph_index,
                )
            )

        return footnotes

    def _extract_footnote_text(self, fn_element: Any) -> str:
        """Extrai o texto completo de uma nota de rodapé.

        Concatena o texto de todos os parágrafos e runs dentro
        do elemento <w:footnote>.

        Args:
            fn_element: Elemento XML <w:footnote>.

        Returns:
            Texto completo da nota de rodapé.
        """
        texts: list[str] = []

        # Percorrer todos os parágrafos (<w:p>) dentro da footnote
        for para_elem in fn_element.findall(qn("w:p")):
            para_texts: list[str] = []
            for run_elem in para_elem.findall(f".//{qn('w:r')}"):
                for t_elem in run_elem.findall(qn("w:t")):
                    if t_elem.text:
                        para_texts.append(t_elem.text)
            if para_texts:
                texts.append("".join(para_texts))

        return " ".join(texts)

    def _extract_footnote_runs(self, fn_element: Any) -> list[Run]:
        """Extrai os runs formatados de uma nota de rodapé.

        Args:
            fn_element: Elemento XML <w:footnote>.

        Returns:
            Lista de objetos Run com texto e formatação.
        """
        runs: list[Run] = []

        for para_elem in fn_element.findall(qn("w:p")):
            for run_elem in para_elem.findall(f".//{qn('w:r')}"):
                text = self._get_run_text(run_elem)
                if not text:
                    continue

                bold = self._is_bold(run_elem)
                italic = self._is_italic(run_elem)
                font_name = self._get_font_name(run_elem)
                font_size = self._get_font_size(run_elem)

                runs.append(
                    Run(
                        text=text,
                        bold=bold,
                        italic=italic,
                        font_name=font_name,
                        font_size=font_size,
                        xml_element=run_elem,
                    )
                )

        return runs

    def _get_run_text(self, run_elem: Any) -> str:
        """Extrai texto de um elemento <w:r>.

        Args:
            run_elem: Elemento XML <w:r>.

        Returns:
            Texto concatenado de todos os <w:t> filhos.
        """
        texts: list[str] = []
        for t_elem in run_elem.findall(qn("w:t")):
            if t_elem.text:
                texts.append(t_elem.text)
        return "".join(texts)

    def _is_bold(self, run_elem: Any) -> bool:
        """Verifica se o run está em negrito.

        Args:
            run_elem: Elemento XML <w:r>.

        Returns:
            True se o run tem formatação bold.
        """
        rpr = run_elem.find(qn("w:rPr"))
        if rpr is None:
            return False

        bold_elem = rpr.find(qn("w:b"))
        if bold_elem is None:
            return False

        # Se o elemento <w:b/> existe sem atributo val, está ativo
        val = bold_elem.get(qn("w:val"))
        if val is None:
            return True
        return val.lower() in ("true", "1", "on")

    def _is_italic(self, run_elem: Any) -> bool:
        """Verifica se o run está em itálico.

        Args:
            run_elem: Elemento XML <w:r>.

        Returns:
            True se o run tem formatação italic.
        """
        rpr = run_elem.find(qn("w:rPr"))
        if rpr is None:
            return False

        italic_elem = rpr.find(qn("w:i"))
        if italic_elem is None:
            return False

        val = italic_elem.get(qn("w:val"))
        if val is None:
            return True
        return val.lower() in ("true", "1", "on")

    def _get_font_name(self, run_elem: Any) -> Optional[str]:
        """Extrai o nome da fonte do run.

        Args:
            run_elem: Elemento XML <w:r>.

        Returns:
            Nome da fonte ou None se não especificado.
        """
        rpr = run_elem.find(qn("w:rPr"))
        if rpr is None:
            return None

        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            return None

        # Tentar ascii, depois hAnsi, depois cs
        for attr in (qn("w:ascii"), qn("w:hAnsi"), qn("w:cs")):
            name = rfonts.get(attr)
            if name:
                return name

        return None

    def _get_font_size(self, run_elem: Any) -> Optional[float]:
        """Extrai o tamanho da fonte do run em pontos.

        O tamanho no XML é armazenado em half-points (1 pt = 2 half-points).

        Args:
            run_elem: Elemento XML <w:r>.

        Returns:
            Tamanho da fonte em pt ou None se não especificado.
        """
        rpr = run_elem.find(qn("w:rPr"))
        if rpr is None:
            return None

        sz = rpr.find(qn("w:sz"))
        if sz is None:
            return None

        val = sz.get(qn("w:val"))
        if val is None:
            return None

        try:
            # Half-points -> points
            return int(val) / 2.0
        except (ValueError, TypeError):
            return None
