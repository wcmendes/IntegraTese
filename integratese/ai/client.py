"""Protocolo (interface) para clientes de IA do IntegraTese.

Define o contrato que implementações concretas (Gemini, Groq) devem seguir.
Utiliza typing.Protocol para tipagem estrutural sem herança.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Protocol, runtime_checkable


@dataclass
class StructureSuggestion:
    """Sugestão de estrutura de seções inferida pela IA.

    Attributes:
        sections: Lista de seções inferidas com nome e nível.
        confidence: Confiança geral da análise (0.0-1.0).
    """

    sections: list[InferredSection] = field(default_factory=list)
    confidence: float = 0.0


@dataclass
class InferredSection:
    """Seção inferida pela IA a partir do conteúdo textual.

    Attributes:
        title: Título/nome da seção detectada.
        level: Nível hierárquico sugerido (1-4).
        start_position: Posição aproximada no texto (caracteres).
        section_type: Tipo semântico da seção.
        confidence: Confiança na inferência (0.0-1.0).
    """

    title: str
    level: int
    start_position: int = 0
    section_type: str = "unknown"
    confidence: float = 0.0


@dataclass
class CitationClassification:
    """Resultado da classificação de citação pela IA.

    Attributes:
        citation_type: Tipo da citação (direta_curta, direta_longa, indireta).
        confidence: Confiança na classificação (0.0-1.0).
        reasoning: Razão da classificação para auditoria.
    """

    citation_type: Literal["direta_curta", "direta_longa", "indireta"]
    confidence: float = 0.0
    reasoning: str = ""


@dataclass
class MappingSuggestion:
    """Sugestão de mapeamento de documento para seção do template.

    Attributes:
        suggested_section: Seção sugerida no template FUCAPE.
        confidence: Confiança na sugestão (0.0-1.0).
        reasoning: Razão da sugestão para auditoria.
    """

    suggested_section: str
    confidence: float = 0.0
    reasoning: str = ""


@runtime_checkable
class AIClient(Protocol):
    """Protocolo para clientes de IA.

    Define os métodos que implementações concretas devem fornecer
    para integração com o sistema de assistência por IA.
    """

    def analyze_structure(self, text: str) -> StructureSuggestion:
        """Analisa o conteúdo textual e infere a estrutura de seções.

        Args:
            text: Conteúdo textual do documento (ou trecho relevante).

        Returns:
            StructureSuggestion com seções inferidas e confiança.
        """
        ...

    def classify_citation(self, text: str) -> CitationClassification:
        """Classifica um trecho ambíguo como citação direta curta, longa ou indireta.

        Args:
            text: Trecho de texto contendo a citação a classificar.

        Returns:
            CitationClassification com tipo e confiança.
        """
        ...

    def suggest_mapping(
        self, doc_summary: str, available_sections: list[str]
    ) -> MappingSuggestion:
        """Sugere o mapeamento de um documento para uma seção do template.

        Args:
            doc_summary: Resumo ou primeiros parágrafos do documento.
            available_sections: Lista de seções disponíveis no template FUCAPE.

        Returns:
            MappingSuggestion com seção sugerida e confiança.
        """
        ...

    def is_available(self) -> bool:
        """Verifica se o cliente está configurado e conectável.

        Returns:
            True se o cliente pode ser usado, False caso contrário.
        """
        ...
