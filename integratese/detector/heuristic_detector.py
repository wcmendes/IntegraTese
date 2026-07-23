"""Detector heurístico de estrutura por padrões textuais.

Fallback para quando o documento não possui estilos de Heading reconhecíveis.
Detecta seções acadêmicas por padrões textuais comuns em documentos de tese
em português (INTRODUÇÃO, METODOLOGIA, RESULTADOS, REFERÊNCIAS, etc.).

Implementa confidence score para cada sugestão de seção detectada.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal, Optional

from integratese.detector.style_detector import DocumentStructure
from integratese.models.document import Paragraph, ParsedDocument, Section


@dataclass
class HeuristicMatch:
    """Representa uma correspondência heurística de seção detectada.

    Attributes:
        paragraph_index: Índice do parágrafo que contém o título detectado.
        matched_text: Texto original do parágrafo que correspondeu ao padrão.
        section_name: Nome normalizado da seção detectada.
        level: Nível hierárquico sugerido (1-4).
        confidence: Confiança na detecção (0.0-1.0).
        pattern_type: Tipo de padrão que gerou o match.
    """

    paragraph_index: int
    matched_text: str
    section_name: str
    level: int
    confidence: float
    pattern_type: str


# Padrões de seções acadêmicas em português (nível 1 - seções primárias)
_LEVEL_1_PATTERNS: list[tuple[re.Pattern, str, float]] = [
    # Seções mais comuns e reconhecíveis de artigos/teses
    (re.compile(r"^\s*(?:\d+[\.\s]*)?INTRODU[CÇ][AÃ]O\s*$", re.IGNORECASE), "INTRODUÇÃO", 0.95),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?REFERENCIAL\s+TE[OÓ]RICO\s*$", re.IGNORECASE), "REFERENCIAL TEÓRICO", 0.90),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?REVIS[AÃ]O\s+(?:DA\s+)?LITERATURA\s*$", re.IGNORECASE), "REVISÃO DA LITERATURA", 0.90),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?FUNDAMENTA[CÇ][AÃ]O\s+TE[OÓ]RICA\s*$", re.IGNORECASE), "FUNDAMENTAÇÃO TEÓRICA", 0.90),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?METODOLOGIA\s*$", re.IGNORECASE), "METODOLOGIA", 0.95),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?M[EÉ]TODO(?:S)?\s*$", re.IGNORECASE), "MÉTODOS", 0.90),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?PROCEDIMENTOS?\s+METODOL[OÓ]GICOS?\s*$", re.IGNORECASE), "PROCEDIMENTOS METODOLÓGICOS", 0.90),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?RESULTADOS?\s*$", re.IGNORECASE), "RESULTADOS", 0.95),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?RESULTADOS?\s+E\s+DISCUSS[AÃ]O\s*$", re.IGNORECASE), "RESULTADOS E DISCUSSÃO", 0.93),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?DISCUSS[AÃ]O\s*$", re.IGNORECASE), "DISCUSSÃO", 0.90),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?CONCLUS[AÃ]O\s*$", re.IGNORECASE), "CONCLUSÃO", 0.95),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?CONCLUS[OÕ]ES\s*$", re.IGNORECASE), "CONCLUSÕES", 0.95),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?CONSIDERA[CÇ][OÕ]ES\s+FINAIS\s*$", re.IGNORECASE), "CONSIDERAÇÕES FINAIS", 0.93),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?REFER[EÊ]NCIAS?\s*(?:BIBLIOGR[AÁ]FICAS?)?\s*$", re.IGNORECASE), "REFERÊNCIAS", 0.95),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?RESUMO\s*$", re.IGNORECASE), "RESUMO", 0.90),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?ABSTRACT\s*$", re.IGNORECASE), "ABSTRACT", 0.90),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?INTRODU[CÇ][AÃ]O\s+GERAL\s*$", re.IGNORECASE), "INTRODUÇÃO GERAL", 0.95),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?CONCLUS[AÃ]O\s+GERAL\s*$", re.IGNORECASE), "CONCLUSÃO GERAL", 0.95),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?AP[EÊ]NDICE(?:S)?\s*(?:[A-Z])?\s*$", re.IGNORECASE), "APÊNDICE", 0.85),
    (re.compile(r"^\s*(?:\d+[\.\s]*)?ANEXO(?:S)?\s*(?:[A-Z])?\s*$", re.IGNORECASE), "ANEXO", 0.85),
]

# Padrões de seções de nível 2 (subseções comuns)
_LEVEL_2_PATTERNS: list[tuple[re.Pattern, str, float]] = [
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?COLETA\s+DE\s+DADOS\s*$", re.IGNORECASE), "Coleta de Dados", 0.80),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?AN[AÁ]LISE\s+(?:DE|DOS)\s+DADOS\s*$", re.IGNORECASE), "Análise de Dados", 0.80),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?AMOSTRA\s*$", re.IGNORECASE), "Amostra", 0.80),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?POPULA[CÇ][AÃ]O\s+E\s+AMOSTRA\s*$", re.IGNORECASE), "População e Amostra", 0.80),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?VARI[AÁ]VEIS\s*$", re.IGNORECASE), "Variáveis", 0.75),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?MODELO\s+ECONOM[EÉ]TRICO\s*$", re.IGNORECASE), "Modelo Econométrico", 0.80),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?HIP[OÓ]TESES?\s*$", re.IGNORECASE), "Hipóteses", 0.80),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?OBJETIVOS?\s*$", re.IGNORECASE), "Objetivos", 0.75),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?OBJETIVO\s+GERAL\s*$", re.IGNORECASE), "Objetivo Geral", 0.80),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?OBJETIVOS?\s+ESPEC[IÍ]FICOS?\s*$", re.IGNORECASE), "Objetivos Específicos", 0.80),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?JUSTIFICATIVA\s*$", re.IGNORECASE), "Justificativa", 0.75),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?DELIMITA[CÇ][AÃ]O\s*$", re.IGNORECASE), "Delimitação", 0.70),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?LIMITA[CÇ][OÕ]ES\s*$", re.IGNORECASE), "Limitações", 0.75),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?CONTRIBUI[CÇ][OÕ]ES\s*$", re.IGNORECASE), "Contribuições", 0.75),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?PALAVRAS[- ]CHAVE\s*$", re.IGNORECASE), "Palavras-chave", 0.85),
    (re.compile(r"^\s*(?:\d+\.\d+[\.\s]*)?KEYWORDS?\s*$", re.IGNORECASE), "Keywords", 0.85),
]

# Heurísticas de formato para detectar títulos sem padrão textual específico
_NUMBERING_PATTERN = re.compile(r"^\s*(\d+)(?:\.(\d+)(?:\.(\d+)(?:\.(\d+))?)?)?\s+(.+)$")

# Comprimento máximo de texto para ser considerado um título
_MAX_TITLE_LENGTH = 120

# Comprimento mínimo de parágrafo para NÃO ser título
_MIN_BODY_LENGTH = 200


class HeuristicDetector:
    """Detector heurístico de estrutura por padrões textuais.

    Utilizado como fallback quando o documento não possui estilos de
    Heading reconhecíveis. Analisa o texto dos parágrafos buscando
    padrões comuns de títulos acadêmicos em português.
    """

    def detect(self, doc: ParsedDocument) -> DocumentStructure:
        """Detecta a estrutura do documento usando heurísticas textuais.

        Args:
            doc: Documento parsed (geralmente sem headings via estilos).

        Returns:
            DocumentStructure com seções detectadas heuristicamente.
        """
        matches = self._find_all_matches(doc.paragraphs)

        if not matches:
            return DocumentStructure(
                sections=[],
                detected_type="unknown",
                confidence=0.0,
                source_path=str(doc.path),
            )

        sections = self._build_sections_from_matches(matches, doc.paragraphs)
        doc_type = self._classify_document(matches)
        overall_confidence = self._calculate_overall_confidence(matches)

        return DocumentStructure(
            sections=sections,
            detected_type=doc_type,
            confidence=overall_confidence,
            source_path=str(doc.path),
        )

    def detect_matches(self, doc: ParsedDocument) -> list[HeuristicMatch]:
        """Retorna as correspondências heurísticas encontradas no documento.

        Útil para apresentar sugestões ao usuário antes da confirmação.

        Args:
            doc: Documento parsed.

        Returns:
            Lista de HeuristicMatch com todas as detecções.
        """
        return self._find_all_matches(doc.paragraphs)

    def _find_all_matches(self, paragraphs: list[Paragraph]) -> list[HeuristicMatch]:
        """Busca correspondências heurísticas em todos os parágrafos.

        Args:
            paragraphs: Lista de parágrafos do documento.

        Returns:
            Lista de matches ordenada por índice do parágrafo.
        """
        matches: list[HeuristicMatch] = []

        for idx, para in enumerate(paragraphs):
            text = para.text.strip()

            # Pular parágrafos vazios ou muito longos para serem títulos
            if not text or len(text) > _MAX_TITLE_LENGTH:
                continue

            # Pular parágrafos que parecem corpo de texto (muito longos)
            if len(text) > _MIN_BODY_LENGTH:
                continue

            # Tentar match com padrões de nível 1
            match = self._try_pattern_match(idx, text, _LEVEL_1_PATTERNS, level=1)
            if match:
                matches.append(match)
                continue

            # Tentar match com padrões de nível 2
            match = self._try_pattern_match(idx, text, _LEVEL_2_PATTERNS, level=2)
            if match:
                matches.append(match)
                continue

            # Tentar detecção por numeração (ex: "1 INTRODUÇÃO", "2.1 Amostra")
            match = self._try_numbering_match(idx, text, para)
            if match:
                matches.append(match)

        return matches

    def _try_pattern_match(
        self,
        paragraph_index: int,
        text: str,
        patterns: list[tuple[re.Pattern, str, float]],
        level: int,
    ) -> Optional[HeuristicMatch]:
        """Tenta corresponder o texto a um padrão da lista.

        Args:
            paragraph_index: Índice do parágrafo.
            text: Texto do parágrafo (já stripped).
            patterns: Lista de tuplas (regex, nome, confiança).
            level: Nível hierárquico do padrão.

        Returns:
            HeuristicMatch se houve correspondência, None caso contrário.
        """
        for pattern, section_name, base_confidence in patterns:
            if pattern.match(text):
                # Ajustar confiança com base em características adicionais
                confidence = self._adjust_confidence(text, base_confidence)

                return HeuristicMatch(
                    paragraph_index=paragraph_index,
                    matched_text=text,
                    section_name=section_name,
                    level=level,
                    confidence=confidence,
                    pattern_type="textual",
                )

        return None

    def _try_numbering_match(
        self, paragraph_index: int, text: str, para: Paragraph
    ) -> Optional[HeuristicMatch]:
        """Tenta detectar títulos baseados em numeração (ex: "1.2 Amostra").

        Args:
            paragraph_index: Índice do parágrafo.
            text: Texto do parágrafo (já stripped).
            para: Objeto Paragraph com propriedades de formatação.

        Returns:
            HeuristicMatch se a numeração foi detectada, None caso contrário.
        """
        match = _NUMBERING_PATTERN.match(text)
        if not match:
            return None

        # Determinar nível pela numeração
        groups = match.groups()
        # groups: (n1, n2, n3, n4, title_text)
        # Nível = número de componentes numéricos
        level = 1
        if groups[1] is not None:
            level = 2
        if groups[2] is not None:
            level = 3
        if groups[3] is not None:
            level = 4

        title_text = groups[4].strip()

        # Verificar se parece um título (curto, possivelmente maiúsculas)
        if len(title_text) > _MAX_TITLE_LENGTH:
            return None

        # Calcular confiança com base em indicadores
        confidence = 0.60  # Base para detecção por numeração

        # Maiúsculas completas aumentam confiança
        if title_text.isupper():
            confidence += 0.15

        # Negrito aumenta confiança
        if para.runs and all(r.bold for r in para.runs if r.text.strip()):
            confidence += 0.10

        # Texto curto (título típico) aumenta confiança
        if len(title_text) < 50:
            confidence += 0.05

        confidence = min(confidence, 0.95)

        return HeuristicMatch(
            paragraph_index=paragraph_index,
            matched_text=text,
            section_name=title_text,
            level=level,
            confidence=confidence,
            pattern_type="numbering",
        )

    def _adjust_confidence(self, text: str, base_confidence: float) -> float:
        """Ajusta a confiança com base em características do texto.

        Args:
            text: Texto do parágrafo.
            base_confidence: Confiança base do padrão.

        Returns:
            Confiança ajustada (0.0-1.0).
        """
        adjustment = 0.0

        # Texto todo em maiúsculas é forte indicador de título de nível 1
        if text.isupper():
            adjustment += 0.03

        # Texto muito curto (1-3 palavras) é mais provável ser título
        word_count = len(text.split())
        if word_count <= 3:
            adjustment += 0.02

        return min(base_confidence + adjustment, 1.0)

    def _build_sections_from_matches(
        self, matches: list[HeuristicMatch], paragraphs: list[Paragraph]
    ) -> list[Section]:
        """Constrói a hierarquia de seções a partir dos matches heurísticos.

        Args:
            matches: Lista de HeuristicMatch detectados.
            paragraphs: Lista completa de parágrafos do documento.

        Returns:
            Lista de seções de nível 1 com subseções aninhadas.
        """
        if not matches:
            return []

        sections: list[Section] = []

        for i, match in enumerate(matches):
            # Determinar fim da seção
            if i + 1 < len(matches):
                end_index = matches[i + 1].paragraph_index
            else:
                end_index = len(paragraphs)

            # Extrair parágrafos da seção (excluindo o título)
            section_paragraphs = paragraphs[match.paragraph_index + 1 : end_index]

            section = Section(
                title=match.section_name,
                level=match.level,
                paragraphs=section_paragraphs,
                subsections=[],
                start_index=match.paragraph_index,
                end_index=end_index,
            )

            if match.level == 1:
                sections.append(section)
            else:
                # Tentar aninhar em seção pai
                self._nest_section(sections, section)

        return sections

    def _nest_section(self, sections: list[Section], section: Section) -> None:
        """Aninha uma seção dentro da última seção pai compatível.

        Args:
            sections: Lista de seções existentes.
            section: Seção a ser aninhada.
        """
        if not sections:
            # Sem pai disponível, promover para nível raiz
            sections.append(section)
            return

        parent = sections[-1]

        if section.level == parent.level + 1:
            parent.subsections.append(section)
        elif section.level > parent.level + 1 and parent.subsections:
            self._nest_section(parent.subsections, section)
        else:
            sections.append(section)

    def _classify_document(
        self, matches: list[HeuristicMatch]
    ) -> Literal["article", "introduction", "conclusion", "unknown"]:
        """Classifica o tipo de documento com base nos matches encontrados.

        Args:
            matches: Lista de matches heurísticos.

        Returns:
            Tipo classificado do documento.
        """
        section_names = {m.section_name.upper() for m in matches}

        # Indicadores de artigo completo
        article_indicators = {
            "INTRODUÇÃO",
            "METODOLOGIA",
            "MÉTODOS",
            "PROCEDIMENTOS METODOLÓGICOS",
            "RESULTADOS",
            "RESULTADOS E DISCUSSÃO",
            "CONCLUSÃO",
            "CONCLUSÕES",
            "REFERÊNCIAS",
        }

        article_matches = section_names & article_indicators
        if len(article_matches) >= 3:
            return "article"

        # Indicadores de introdução geral
        if "INTRODUÇÃO GERAL" in section_names:
            return "introduction"

        # Indicadores de conclusão geral
        if "CONCLUSÃO GERAL" in section_names or "CONSIDERAÇÕES FINAIS" in section_names:
            return "conclusion"

        return "unknown"

    def _calculate_overall_confidence(self, matches: list[HeuristicMatch]) -> float:
        """Calcula a confiança geral da detecção heurística.

        A confiança geral é uma combinação da média das confianças
        individuais e da quantidade de seções detectadas. Documentos
        com poucas seções têm confiança penalizada adicionalmente.

        Args:
            matches: Lista de matches heurísticos.

        Returns:
            Score de confiança entre 0.0 e 1.0.
        """
        if not matches:
            return 0.0

        # Média ponderada das confianças individuais
        avg_confidence = sum(m.confidence for m in matches) / len(matches)

        # Fator de quantidade: documentos com poucas seções são menos confiáveis
        # Escala: 1 seção → 0.5, 2 → 0.65, 3 → 0.75, 5+ → 0.9+
        quantity_factor = min(len(matches) / 6.0, 1.0)

        # Penalidade por ser heurístico (sempre menor que detecção por estilo)
        heuristic_penalty = 0.10

        overall = avg_confidence * quantity_factor - heuristic_penalty

        return max(0.0, min(overall, 0.95))
