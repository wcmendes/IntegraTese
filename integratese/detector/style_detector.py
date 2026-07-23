"""Detector de estrutura baseado em estilos de heading do Word.

Identifica a hierarquia de seções a partir dos estilos Heading 1/2/3/4
presentes no documento, classificando o tipo do documento (artigo,
introdução, conclusão ou desconhecido).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from integratese.models.document import Heading, ParsedDocument, Section


@dataclass
class DocumentStructure:
    """Resultado da detecção de estrutura de um documento.

    Attributes:
        sections: Lista de seções detectadas na hierarquia do documento.
        detected_type: Classificação do tipo de documento.
        confidence: Nível de confiança na detecção (0.0-1.0).
        source_path: Caminho do documento analisado.
    """

    sections: list[Section] = field(default_factory=list)
    detected_type: Literal["article", "introduction", "conclusion", "unknown"] = "unknown"
    confidence: float = 0.0
    source_path: str = ""


class StyleDetector:
    """Detector de estrutura baseado em estilos de heading do Word.

    Utiliza os estilos Heading 1, Heading 2, Heading 3 e Heading 4
    para construir a hierarquia de seções do documento e classifica
    o tipo do documento com base nos títulos encontrados.
    """

    def detect(self, doc: ParsedDocument) -> DocumentStructure:
        """Detecta a estrutura do documento a partir dos estilos de heading.

        Args:
            doc: Documento parsed com headings extraídos.

        Returns:
            DocumentStructure com seções e classificação do tipo.
        """
        if not doc.headings:
            return DocumentStructure(
                sections=[],
                detected_type="unknown",
                confidence=0.0,
                source_path=str(doc.path),
            )

        sections = self._build_sections(doc)
        doc_type = self._classify_document(doc.headings)
        confidence = self._calculate_confidence(doc.headings)

        return DocumentStructure(
            sections=sections,
            detected_type=doc_type,
            confidence=confidence,
            source_path=str(doc.path),
        )

    def _build_sections(self, doc: ParsedDocument) -> list[Section]:
        """Constrói a hierarquia de seções a partir dos headings.

        Args:
            doc: Documento parsed.

        Returns:
            Lista de seções de nível 1 com subseções aninhadas.
        """
        sections: list[Section] = []
        headings = doc.headings
        paragraphs = doc.paragraphs

        for i, heading in enumerate(headings):
            # Determinar fim da seção (início do próximo heading do mesmo nível ou superior)
            end_index = self._find_section_end(headings, i, len(paragraphs))

            # Extrair parágrafos da seção (excluindo o heading em si)
            section_paragraphs = paragraphs[heading.paragraph_index + 1 : end_index]

            section = Section(
                title=heading.text,
                level=heading.level,
                paragraphs=section_paragraphs,
                subsections=[],
                start_index=heading.paragraph_index,
                end_index=end_index,
            )

            if heading.level == 1:
                sections.append(section)
            else:
                # Tentar aninhar em seção pai
                self._nest_section(sections, section)

        return sections

    def _find_section_end(
        self, headings: list[Heading], current_idx: int, total_paragraphs: int
    ) -> int:
        """Encontra o índice final de uma seção.

        Args:
            headings: Lista de todos os headings.
            current_idx: Índice do heading atual na lista.
            total_paragraphs: Total de parágrafos no documento.

        Returns:
            Índice do parágrafo que encerra a seção.
        """
        current_level = headings[current_idx].level

        for i in range(current_idx + 1, len(headings)):
            if headings[i].level <= current_level:
                return headings[i].paragraph_index

        return total_paragraphs

    def _nest_section(self, sections: list[Section], section: Section) -> None:
        """Aninha uma seção dentro da última seção pai compatível.

        Args:
            sections: Lista de seções de nível 1.
            section: Seção a ser aninhada.
        """
        if not sections:
            sections.append(section)
            return

        parent = sections[-1]

        if section.level == parent.level + 1:
            parent.subsections.append(section)
        elif section.level > parent.level + 1 and parent.subsections:
            # Tentar aninhar mais profundo
            self._nest_section(parent.subsections, section)
        else:
            # Não encontrou pai, adicionar ao nível raiz
            sections.append(section)

    def _classify_document(
        self, headings: list[Heading]
    ) -> Literal["article", "introduction", "conclusion", "unknown"]:
        """Classifica o tipo de documento com base nos headings.

        Lógica de classificação:
        1. Verifica se é uma conclusão geral (padrões de conclusão/considerações finais gerais)
        2. Verifica se é uma introdução geral (single heading "introdução" ou "introdução geral"
           sem seções típicas de artigo)
        3. Verifica se é um artigo acadêmico (3+ seções típicas: introdução, metodologia, etc.)
        4. Caso contrário, classifica como unknown

        Args:
            headings: Lista de headings detectados.

        Returns:
            Tipo classificado do documento.
        """
        titles_lower = [h.text.lower().strip() for h in headings]
        h1_titles = [h.text.lower().strip() for h in headings if h.level == 1]

        # Padrões de conclusão geral (checar primeiro)
        conclusion_patterns = (
            "conclusão geral",
            "conclusões gerais",
            "conclusao geral",
            "conclusoes gerais",
            "considerações finais gerais",
            "consideracoes finais gerais",
        )
        for t in titles_lower:
            if any(t == pattern or t.startswith(pattern) for pattern in conclusion_patterns):
                return "conclusion"

        # Padrões de artigo: contém múltiplas seções acadêmicas típicas
        article_indicators = {
            "introdução", "introducao", "metodologia", "método", "metodo",
            "resultados", "conclusão", "conclusao", "conclusões", "conclusoes",
            "referências", "referencias", "referencial teórico", "referencial teorico",
            "revisão de literatura", "revisao de literatura", "discussão", "discussao",
            "resumo", "abstract", "considerações finais", "consideracoes finais",
        }
        matches = sum(1 for t in titles_lower if t in article_indicators)

        if matches >= 3:
            return "article"

        # Padrões de introdução geral: único H1 que é "introdução" ou "introdução geral"
        # e não contém muitas seções típicas de artigo
        introduction_patterns = ("introdução geral", "introducao geral", "introdução", "introducao")
        if h1_titles and len(h1_titles) == 1:
            if any(h1_titles[0] == pattern for pattern in introduction_patterns):
                # Verificar que não tem muitas seções de artigo
                article_subsections = sum(
                    1 for t in titles_lower
                    if t in article_indicators and t not in ("introdução", "introducao", "introdução geral")
                )
                if article_subsections < 2:
                    return "introduction"

        return "unknown"

    def _calculate_confidence(self, headings: list[Heading]) -> float:
        """Calcula a confiança da detecção baseada na qualidade dos headings.

        Args:
            headings: Lista de headings detectados.

        Returns:
            Score de confiança entre 0.0 e 1.0.
        """
        if not headings:
            return 0.0

        # Mais headings = mais confiança (até um limite)
        heading_score = min(len(headings) / 5.0, 1.0)

        # Headings com hierarquia consistente aumentam confiança
        has_h1 = any(h.level == 1 for h in headings)
        has_h2 = any(h.level == 2 for h in headings)

        hierarchy_score = 0.5 if has_h1 else 0.0
        hierarchy_score += 0.3 if has_h2 else 0.0

        return min((heading_score * 0.5 + hierarchy_score * 0.5 + 0.2), 1.0)
