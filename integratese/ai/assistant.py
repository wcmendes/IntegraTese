"""AI Assistant — wrapper com fallback para regras determinísticas.

O AIAssistant encapsula a interação com provedores de IA (Gemini Flash, Groq)
e fornece fallback automático para regras determinísticas quando a IA não está
disponível ou retorna erro. Garante que o sistema funcione integralmente
sem dependência de serviços externos.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Literal, Optional

from integratese.ai.client import (
    AIClient,
    CitationClassification,
    InferredSection,
    StructureSuggestion,
)
from integratese.exceptions import AIProviderError

logger = logging.getLogger(__name__)

# Padrões de seções típicas de artigo acadêmico (português)
_SECTION_PATTERNS: list[tuple[re.Pattern[str], str, int]] = [
    (re.compile(r"^resumo$", re.IGNORECASE), "abstract", 1),
    (re.compile(r"^abstract$", re.IGNORECASE), "abstract", 1),
    (re.compile(r"^introdu[cç][aã]o", re.IGNORECASE), "introduction", 1),
    (re.compile(r"^referencial\s+te[oó]rico", re.IGNORECASE), "theoretical_framework", 1),
    (re.compile(r"^revis[aã]o\s+(da\s+)?literatura", re.IGNORECASE), "theoretical_framework", 1),
    (re.compile(r"^fundamenta[cç][aã]o\s+te[oó]rica", re.IGNORECASE), "theoretical_framework", 1),
    (re.compile(r"^metodologia", re.IGNORECASE), "methodology", 1),
    (re.compile(r"^m[eé]todo(s)?$", re.IGNORECASE), "methodology", 1),
    (re.compile(r"^procedimentos?\s+metodol[oó]gico", re.IGNORECASE), "methodology", 1),
    (re.compile(r"^resultado(s)?", re.IGNORECASE), "results", 1),
    (re.compile(r"^an[aá]lise\s+(dos\s+)?resultado", re.IGNORECASE), "results", 1),
    (re.compile(r"^discuss[aã]o", re.IGNORECASE), "discussion", 1),
    (re.compile(r"^conclus[aãõ]", re.IGNORECASE), "conclusion", 1),
    (re.compile(r"^considera[cç][oõ]es\s+finais", re.IGNORECASE), "conclusion", 1),
    (re.compile(r"^refer[eê]ncias", re.IGNORECASE), "references", 1),
]


@dataclass
class QuoteClassification:
    """Resultado da classificação de citação.

    Attributes:
        quote_type: Tipo da citação determinado.
        source: Fonte da classificação ("ai" ou "rules").
        confidence: Confiança na classificação (0.0-1.0).
    """

    quote_type: Literal["direta_curta", "direta_longa", "indireta"]
    source: Literal["ai", "rules"] = "rules"
    confidence: float = 1.0


@dataclass
class SectionInference:
    """Resultado da inferência de seções.

    Attributes:
        sections: Lista de seções inferidas.
        source: Fonte da inferência ("ai" ou "rules").
        confidence: Confiança geral na inferência (0.0-1.0).
    """

    sections: list[InferredSection] = field(default_factory=list)
    source: Literal["ai", "rules"] = "rules"
    confidence: float = 0.0


class AIAssistant:
    """Assistente de IA com fallback para regras determinísticas.

    Encapsula a lógica de interação com provedores de IA e garante
    que o sistema funcione integralmente mesmo sem IA disponível.
    Quando a IA não está disponível ou retorna erro, utiliza regras
    determinísticas baseadas em padrões de texto.

    Attributes:
        client: Cliente de IA opcional (Gemini ou Groq).
    """

    def __init__(self, client: Optional[AIClient] = None) -> None:
        """Inicializa o AIAssistant.

        Args:
            client: Cliente de IA opcional. Se None, apenas regras
                determinísticas serão utilizadas.
        """
        self._client = client

    def is_available(self) -> bool:
        """Verifica se a funcionalidade de IA está disponível.

        Checa se há um cliente configurado e se ele está conectável.

        Returns:
            True se a IA pode ser utilizada, False caso contrário.
        """
        if self._client is None:
            return False
        try:
            return self._client.is_available()
        except Exception as e:
            logger.warning("Erro ao verificar disponibilidade do cliente IA: %s", e)
            return False

    def infer_sections(self, text: str) -> SectionInference:
        """Infere a estrutura de seções de um texto acadêmico.

        Tenta usar IA para análise semântica. Se a IA não está disponível
        ou falha, aplica regras determinísticas baseadas em padrões textuais.

        Args:
            text: Conteúdo textual do documento a analisar.

        Returns:
            SectionInference com seções detectadas, fonte e confiança.
        """
        # Tentar IA primeiro se disponível
        if self.is_available():
            try:
                result = self._client.analyze_structure(text)  # type: ignore[union-attr]
                if result.sections:
                    return SectionInference(
                        sections=result.sections,
                        source="ai",
                        confidence=result.confidence,
                    )
            except AIProviderError as e:
                logger.warning(
                    "IA indisponível para inferência de seções, usando regras: %s", e
                )
            except Exception as e:
                logger.warning(
                    "Erro inesperado na IA, usando fallback de regras: %s", e
                )

        # Fallback: regras determinísticas
        return self._infer_sections_by_rules(text)

    def classify_quote(
        self, text: str, word_count: int | None = None
    ) -> QuoteClassification:
        """Classifica um trecho de texto quanto ao tipo de citação.

        Tenta usar IA para classificação semântica. Se a IA não está
        disponível ou falha, aplica regras determinísticas baseadas
        na contagem de palavras e presença de aspas.

        Args:
            text: Trecho de texto contendo a citação.
            word_count: Contagem de palavras da citação. Se None, calcula
                automaticamente.

        Returns:
            QuoteClassification com tipo, fonte e confiança.
        """
        if word_count is None:
            word_count = len(text.split())

        # Tentar IA primeiro se disponível
        if self.is_available():
            try:
                result = self._client.classify_citation(text)  # type: ignore[union-attr]
                if result.confidence > 0.5:
                    return QuoteClassification(
                        quote_type=result.citation_type,
                        source="ai",
                        confidence=result.confidence,
                    )
            except AIProviderError as e:
                logger.warning(
                    "IA indisponível para classificação de citação, usando regras: %s", e
                )
            except Exception as e:
                logger.warning(
                    "Erro inesperado na IA, usando fallback de regras: %s", e
                )

        # Fallback: regras determinísticas
        return self._classify_quote_by_rules(text, word_count)

    def _infer_sections_by_rules(self, text: str) -> SectionInference:
        """Infere seções usando regras determinísticas baseadas em padrões.

        Analisa o texto linha a linha procurando padrões de títulos
        de seções acadêmicas conhecidas.

        Args:
            text: Conteúdo textual a analisar.

        Returns:
            SectionInference com seções detectadas via regras.
        """
        sections: list[InferredSection] = []
        lines = text.split("\n")
        current_pos = 0

        for line in lines:
            stripped = line.strip()
            if not stripped:
                current_pos += len(line) + 1
                continue

            # Verificar se a linha corresponde a um padrão de seção
            for pattern, section_type, level in _SECTION_PATTERNS:
                if pattern.match(stripped):
                    sections.append(
                        InferredSection(
                            title=stripped,
                            level=level,
                            start_position=current_pos,
                            section_type=section_type,
                            confidence=0.7,
                        )
                    )
                    break

            current_pos += len(line) + 1

        # Confiança baseada em quantas seções foram encontradas
        confidence = min(len(sections) / 5.0, 1.0) * 0.7 if sections else 0.0

        return SectionInference(
            sections=sections,
            source="rules",
            confidence=confidence,
        )

    def _classify_quote_by_rules(
        self, text: str, word_count: int
    ) -> QuoteClassification:
        """Classifica citação usando regras determinísticas.

        Regras:
        - Se o texto contém aspas duplas e tem < 40 palavras → direta_curta
        - Se tem ≥ 40 palavras com indicadores de citação → direta_longa
        - Caso contrário → indireta

        Args:
            text: Trecho de texto.
            word_count: Contagem de palavras.

        Returns:
            QuoteClassification via regras.
        """
        # Indicadores de citação direta
        has_quotes = '"' in text or "\u201c" in text or "\u201d" in text
        has_author_year = bool(
            re.search(r"\(\s*[A-Z][a-záàâãéêíóôõúü]+.*\d{4}\s*\)", text)
        )
        has_page_ref = bool(re.search(r"p\.\s*\d+", text, re.IGNORECASE))

        # Heurística: presença de aspas ou referência de página sugere citação direta
        is_direct = has_quotes or has_page_ref

        if is_direct:
            if word_count < 40:
                return QuoteClassification(
                    quote_type="direta_curta",
                    source="rules",
                    confidence=0.8 if has_quotes else 0.6,
                )
            else:
                return QuoteClassification(
                    quote_type="direta_longa",
                    source="rules",
                    confidence=0.8 if has_quotes else 0.6,
                )

        # Sem indicadores claros de citação direta
        if has_author_year:
            return QuoteClassification(
                quote_type="indireta",
                source="rules",
                confidence=0.7,
            )

        # Default: indireta com baixa confiança
        return QuoteClassification(
            quote_type="indireta",
            source="rules",
            confidence=0.5,
        )
