"""Extrator de equações e fórmulas matemáticas de documentos Word (.docx).

Extrai equações nos formatos:
- OMML (Office Math Markup Language): elementos <m:oMath> e <m:oMathPara>
- OLE (Object Linking and Embedding): objetos de equação embutidos
- MathType: equações inseridas via plugin MathType
"""

from __future__ import annotations

import re
from typing import Optional

from docx import Document
from lxml import etree

from integratese.models.document import Equation


# Namespaces XML usados para equações em documentos Word
_NSMAP = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "o": "urn:schemas-microsoft-com:office:office",
    "v": "urn:schemas-microsoft-com:vml",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

# Regex para detectar numeração de equação: "(1)", "(2.1)", etc.
_EQUATION_NUMBER_PATTERN = re.compile(r"\((\d+(?:\.\d+)?)\)\s*$")


class EquationExtractor:
    """Extrai equações de um documento Word (.docx).

    Suporta os três formatos de equação encontrados em documentos Word:
    - OMML: formato nativo do Word 2007+
    - OLE: objetos embutidos (Microsoft Equation 3.0)
    - MathType: objetos embutidos via plugin MathType
    """

    def extract(self, doc: Document) -> list[Equation]:
        """Extrai todas as equações do documento.

        Args:
            doc: Objeto Document do python-docx.

        Returns:
            Lista de Equation com tipo, elemento XML e índice do parágrafo.
        """
        equations: list[Equation] = []
        body = doc.element.body

        paragraphs = body.findall(".//w:p", namespaces=_NSMAP)

        for para_index, para_elem in enumerate(paragraphs):
            # 1. Buscar equações OMML (formato nativo Word 2007+)
            omml_equations = self._extract_omml(para_elem, para_index)
            equations.extend(omml_equations)

            # 2. Buscar equações OLE/MathType em <w:object>
            ole_equations = self._extract_ole(para_elem, para_index)
            equations.extend(ole_equations)

        return equations

    def _extract_omml(
        self, para_elem: etree._Element, para_index: int
    ) -> list[Equation]:
        """Extrai equações OMML de um parágrafo.

        OMML usa <m:oMathPara> para equações em bloco (display)
        e <m:oMath> para equações inline.

        Args:
            para_elem: Elemento XML do parágrafo.
            para_index: Índice do parágrafo no documento.

        Returns:
            Lista de equações OMML encontradas.
        """
        equations: list[Equation] = []

        # Equações em bloco: <m:oMathPara>
        omath_paras = para_elem.findall(".//" + self._qn("m:oMathPara"))
        for omath_para in omath_paras:
            number = self._detect_equation_number(para_elem)
            equations.append(
                Equation(
                    equation_type="omml",
                    xml_element=omath_para,
                    paragraph_index=para_index,
                    number=number,
                )
            )

        # Equações inline: <m:oMath> (não dentro de um <m:oMathPara>)
        omaths = para_elem.findall(".//" + self._qn("m:oMath"))
        for omath in omaths:
            # Verificar se não é filho de <m:oMathPara> (já processado acima)
            parent = omath.getparent()
            if parent is not None and parent.tag == self._qn("m:oMathPara"):
                continue

            number = self._detect_equation_number(para_elem)
            equations.append(
                Equation(
                    equation_type="omml",
                    xml_element=omath,
                    paragraph_index=para_index,
                    number=number,
                )
            )

        return equations

    def _extract_ole(
        self, para_elem: etree._Element, para_index: int
    ) -> list[Equation]:
        """Extrai equações OLE e MathType de um parágrafo.

        Equações OLE aparecem como <w:object> contendo <o:OLEObject>
        com ProgID indicando o tipo (Equation.3, MathType, etc.).

        Args:
            para_elem: Elemento XML do parágrafo.
            para_index: Índice do parágrafo no documento.

        Returns:
            Lista de equações OLE/MathType encontradas.
        """
        equations: list[Equation] = []

        # Buscar <w:object> no parágrafo
        objects = para_elem.findall(".//" + self._qn("w:object"))
        for obj in objects:
            equation = self._classify_ole_object(obj, para_index, para_elem)
            if equation is not None:
                equations.append(equation)

        return equations

    def _classify_ole_object(
        self,
        obj: etree._Element,
        para_index: int,
        para_elem: etree._Element,
    ) -> Optional[Equation]:
        """Classifica um objeto OLE como equação OLE ou MathType.

        Args:
            obj: Elemento XML <w:object>.
            para_index: Índice do parágrafo.
            para_elem: Elemento do parágrafo (para detecção de numeração).

        Returns:
            Equation se for equação, None caso contrário.
        """
        # Buscar <o:OLEObject> dentro do <w:object>
        ole_object = obj.find(".//" + self._qn("o:OLEObject"))
        if ole_object is None:
            return None

        prog_id = ole_object.get("ProgID", "")

        # Classificar pelo ProgID
        equation_type: Optional[str] = None

        if "Equation" in prog_id:
            # Microsoft Equation 3.0: "Equation.3" ou "Equation.DSMT4"
            if "DSMT" in prog_id or "MathType" in prog_id.lower():
                equation_type = "mathtype"
            else:
                equation_type = "ole"
        elif "MathType" in prog_id:
            equation_type = "mathtype"
        elif "DSMT" in prog_id:
            equation_type = "mathtype"

        if equation_type is None:
            return None

        number = self._detect_equation_number(para_elem)

        return Equation(
            equation_type=equation_type,
            xml_element=obj,
            paragraph_index=para_index,
            number=number,
        )

    def _detect_equation_number(self, para_elem: etree._Element) -> Optional[str]:
        """Detecta a numeração de uma equação no parágrafo.

        Busca padrões como "(1)", "(2.1)" no texto do parágrafo,
        tipicamente alinhado à direita.

        Args:
            para_elem: Elemento XML do parágrafo.

        Returns:
            String com a numeração (ex: "1", "2.1") ou None.
        """
        # Extrair todo o texto do parágrafo
        text_parts = []
        for t_elem in para_elem.iter(self._qn("w:t")):
            if t_elem.text:
                text_parts.append(t_elem.text)

        full_text = "".join(text_parts).strip()

        # Buscar numeração no final do texto
        match = _EQUATION_NUMBER_PATTERN.search(full_text)
        if match:
            return match.group(1)

        return None

    @staticmethod
    def _qn(tag: str) -> str:
        """Constrói um qualified name com namespace.

        Args:
            tag: Tag no formato "prefix:local" (ex: "m:oMath").

        Returns:
            Tag com namespace expandido.
        """
        prefix, local = tag.split(":")
        ns = _NSMAP[prefix]
        return f"{{{ns}}}{local}"
