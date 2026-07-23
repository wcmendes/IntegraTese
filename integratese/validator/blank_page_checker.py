"""Checker de páginas em branco indesejadas no documento.

Detecta páginas em branco entre seções que não são exigidas pelo template FUCAPE.
Páginas em branco intencionais incluem:
- Verso da folha de rosto (para ficha catalográfica)
- Separações obrigatórias entre elementos pré-textuais

A detecção é feita analisando parágrafos vazios consecutivos com quebras de página,
já que documentos Word não possuem o conceito explícito de "página" no XML —
páginas são determinadas pelo fluxo de texto e quebras.
"""

from __future__ import annotations

from integratese.models.document import Heading, Paragraph
from integratese.models.validation import ValidationIssue

# Seções cujas quebras de página antes são consideradas intencionais
_INTENTIONAL_BLANK_CONTEXTS = {
    "ficha catalográfica",
    "folha de aprovação",
    "dedicatória",
    "agradecimentos",
    "epígrafe",
    "resumo",
    "abstract",
    "lista de ilustrações",
    "lista de tabelas",
    "lista de abreviaturas",
    "sumário",
}


def _is_paragraph_empty(paragraph: Paragraph) -> bool:
    """Verifica se um parágrafo está vazio (sem texto significativo)."""
    return not paragraph.text.strip()


def _has_page_break_in_xml(paragraph: Paragraph) -> bool:
    """Verifica se o parágrafo contém uma quebra de página no XML.

    Detecta tanto quebras de parágrafo (w:pageBreakBefore) quanto
    quebras inline (w:br w:type="page").
    """
    xml_elem = paragraph.xml_element
    if xml_elem is None:
        return False

    # Converter para string para busca simplificada
    # (evita problemas de namespace em diferentes documentos)
    try:
        from lxml import etree
        xml_str = etree.tostring(xml_elem, encoding="unicode")
    except (ImportError, TypeError):
        return False

    # Verificar pageBreakBefore nas propriedades do parágrafo
    if "pageBreakBefore" in xml_str or "w:pageBreakBefore" in xml_str:
        return True

    # Verificar quebra de página inline: <w:br w:type="page"/>
    if 'w:type="page"' in xml_str or "type=\"page\"" in xml_str:
        return True

    return False


def _get_surrounding_headings(
    paragraph_index: int, headings: list[Heading]
) -> tuple[str | None, str | None]:
    """Obtém os headings mais próximos antes e depois de um dado parágrafo.

    Returns:
        Tuple (heading_before_text, heading_after_text).
    """
    before: str | None = None
    after: str | None = None

    for heading in headings:
        if heading.paragraph_index < paragraph_index:
            before = heading.text
        elif heading.paragraph_index > paragraph_index and after is None:
            after = heading.text
            break

    return before, after


def _is_intentional_blank(before: str | None, after: str | None) -> bool:
    """Verifica se a página em branco é intencional com base nas seções adjacentes."""
    for context in _INTENTIONAL_BLANK_CONTEXTS:
        if before and context in before.lower():
            return True
        if after and context in after.lower():
            return True

    # Verso da folha de rosto é intencional
    if before and "folha de rosto" in before.lower():
        return True
    if before and "rosto" in before.lower() and after and "ficha" in after.lower():
        return True

    return False


class BlankPageChecker:
    """Detecta páginas em branco indesejadas no documento.

    Analisa sequências de parágrafos vazios com quebras de página
    para identificar possíveis páginas em branco não intencionais.
    """

    def __init__(self, min_empty_paragraphs: int = 2) -> None:
        """Inicializa o checker.

        Args:
            min_empty_paragraphs: Número mínimo de parágrafos vazios consecutivos
                com quebra de página para considerar como possível página em branco.
                Default: 2.
        """
        self.min_empty_paragraphs = min_empty_paragraphs

    def check(
        self,
        paragraphs: list[Paragraph],
        headings: list[Heading],
    ) -> list[ValidationIssue]:
        """Executa a detecção de páginas em branco indesejadas.

        Args:
            paragraphs: Lista de parágrafos do documento.
            headings: Lista de headings para contexto de localização.

        Returns:
            Lista de ValidationIssue para páginas em branco suspeitas.
        """
        issues: list[ValidationIssue] = []
        blank_regions = self._find_blank_regions(paragraphs)

        for region_start, region_end in blank_regions:
            before, after = _get_surrounding_headings(region_start, headings)

            # Ignorar páginas em branco intencionais
            if _is_intentional_blank(before, after):
                continue

            # Estimar posição da página (aproximação)
            estimated_page = self._estimate_page_number(region_start, paragraphs, headings)

            location_parts: list[str] = []
            if estimated_page:
                location_parts.append(f"Página ~{estimated_page}")
            location_parts.append(f"parágrafos {region_start}-{region_end}")
            location = ", ".join(location_parts)

            context_msg = self._build_context_message(before, after)

            issues.append(ValidationIssue(
                severity="warning",
                category="blank_page",
                message=(
                    f"Possível página em branco não intencional detectada{context_msg}"
                ),
                location=location,
                suggestion=(
                    "Verificar se a página em branco é necessária. "
                    "Caso não seja, remover quebras de página ou parágrafos vazios extras"
                ),
            ))

        return issues

    def _find_blank_regions(
        self, paragraphs: list[Paragraph]
    ) -> list[tuple[int, int]]:
        """Identifica regiões de parágrafos vazios consecutivos com quebra de página.

        Uma região é considerada candidata a "página em branco" quando:
        1. Há parágrafos vazios consecutivos com quebra de página, OU
        2. Há um parágrafo com quebra de página seguido apenas de parágrafos vazios
           antes do próximo parágrafo com conteúdo.

        Returns:
            Lista de tuplas (start_index, end_index) das regiões.
        """
        regions: list[tuple[int, int]] = []
        i = 0

        while i < len(paragraphs):
            para = paragraphs[i]

            # Detectar parágrafo com quebra de página
            if _has_page_break_in_xml(para) and _is_paragraph_empty(para):
                # Contar parágrafos vazios consecutivos
                region_start = i
                j = i + 1
                while j < len(paragraphs) and _is_paragraph_empty(paragraphs[j]):
                    j += 1
                region_end = j - 1

                # Se há parágrafos vazios suficientes, considerar como região em branco
                empty_count = region_end - region_start + 1
                if empty_count >= self.min_empty_paragraphs:
                    regions.append((region_start, region_end))

                i = j
            else:
                i += 1

        return regions

    def _estimate_page_number(
        self,
        paragraph_index: int,
        paragraphs: list[Paragraph],
        headings: list[Heading],
    ) -> int | None:
        """Estima o número de página baseado em quebras de página anteriores.

        Esta é uma estimativa grosseira — o número real depende do
        layout/renderização do Word.

        Returns:
            Número de página estimado ou None se não puder estimar.
        """
        page_breaks = 0
        for i in range(min(paragraph_index, len(paragraphs))):
            if _has_page_break_in_xml(paragraphs[i]):
                page_breaks += 1

        # Contar headings nível 1 antes (cada um tem pageBreakBefore)
        level1_before = sum(
            1 for h in headings
            if h.level == 1 and h.paragraph_index < paragraph_index
        )

        # Estimativa: quebras de página + seções primárias + 1 (página inicial)
        estimated = page_breaks + level1_before + 1
        return estimated if estimated > 0 else None

    def _build_context_message(
        self, before: str | None, after: str | None
    ) -> str:
        """Constrói mensagem de contexto com seções adjacentes."""
        parts: list[str] = []
        if before:
            parts.append(f"após \"{before[:40]}\"")
        if after:
            parts.append(f"antes de \"{after[:40]}\"")

        if parts:
            return " " + " e ".join(parts)
        return ""
