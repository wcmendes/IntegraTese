"""Motor de sugestões automáticas de mapeamento.

Gera sugestões de mapeamento baseadas nos resultados da detecção de
estrutura (StyleDetector/HeuristicDetector). Analisa o tipo detectado
de cada documento e sugere a posição correspondente no template FUCAPE.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from integratese.detector.style_detector import DocumentStructure
from integratese.models.mapping import ArticleMapping, DocumentRef, ThesisMapping


# Seções válidas do template FUCAPE para mapeamento
VALID_SECTIONS: list[str] = [
    "introducao_geral",
    "artigo_1",
    "artigo_2",
    "artigo_3",
    "conclusao_geral",
    "agradecimentos",
    "resumo",
    "abstract",
    "epigrafe",
]


@dataclass
class MappingSuggestion:
    """Sugestão de mapeamento para um documento específico.

    Attributes:
        source_path: Caminho do documento fonte.
        suggested_section: Seção sugerida no template FUCAPE.
        confidence: Confiança na sugestão (0.0-1.0).
        reason: Justificativa legível para a sugestão.
    """

    source_path: str
    suggested_section: str
    confidence: float
    reason: str


@dataclass
class SuggestionResult:
    """Resultado completo de sugestões para múltiplos documentos.

    Attributes:
        suggestions: Lista de sugestões individuais.
        unmapped: Documentos sem sugestão confiável.
        mapping: ThesisMapping gerado a partir das sugestões.
    """

    suggestions: list[MappingSuggestion] = field(default_factory=list)
    unmapped: list[str] = field(default_factory=list)
    mapping: Optional[ThesisMapping] = None


class SuggestionEngine:
    """Motor de sugestão automática de mapeamento.

    Utiliza os resultados de detecção de estrutura para sugerir
    automaticamente o mapeamento de cada documento fonte para
    a seção correspondente no template FUCAPE.
    """

    def __init__(self, min_confidence: float = 0.5) -> None:
        """Inicializa o motor de sugestões.

        Args:
            min_confidence: Confiança mínima para aceitar uma sugestão.
        """
        self.min_confidence = min_confidence
        self._article_counter = 0

    def suggest(self, structures: list[DocumentStructure]) -> SuggestionResult:
        """Gera sugestões de mapeamento para uma lista de documentos.

        Analisa cada DocumentStructure e sugere a seção correspondente
        no template FUCAPE com base no tipo detectado e na confiança.

        Args:
            structures: Lista de DocumentStructure (resultado da detecção).

        Returns:
            SuggestionResult com sugestões, documentos não mapeados e mapping.
        """
        self._article_counter = 0
        suggestions: list[MappingSuggestion] = []
        unmapped: list[str] = []

        for structure in structures:
            suggestion = self._suggest_for_document(structure)
            if suggestion and suggestion.confidence >= self.min_confidence:
                suggestions.append(suggestion)
            else:
                unmapped.append(structure.source_path)

        mapping = self._build_mapping_from_suggestions(suggestions)

        return SuggestionResult(
            suggestions=suggestions,
            unmapped=unmapped,
            mapping=mapping,
        )

    def _suggest_for_document(
        self, structure: DocumentStructure
    ) -> Optional[MappingSuggestion]:
        """Gera sugestão para um documento individual.

        Args:
            structure: Estrutura detectada do documento.

        Returns:
            MappingSuggestion ou None se não houver sugestão confiável.
        """
        source_path = structure.source_path
        detected_type = structure.detected_type
        confidence = structure.confidence

        if detected_type == "article":
            self._article_counter += 1
            article_num = min(self._article_counter, 3)
            return MappingSuggestion(
                source_path=source_path,
                suggested_section=f"artigo_{article_num}",
                confidence=confidence,
                reason=f"Documento detectado como artigo acadêmico (seções típicas encontradas). "
                f"Atribuído como Artigo {article_num}.",
            )

        elif detected_type == "introduction":
            return MappingSuggestion(
                source_path=source_path,
                suggested_section="introducao_geral",
                confidence=confidence,
                reason="Documento detectado como introdução geral da tese "
                "(heading principal indica introdução sem seções de artigo).",
            )

        elif detected_type == "conclusion":
            return MappingSuggestion(
                source_path=source_path,
                suggested_section="conclusao_geral",
                confidence=confidence,
                reason="Documento detectado como conclusão geral da tese "
                "(heading indica conclusão/considerações finais gerais).",
            )

        else:
            # Tipo "unknown" — tentar inferir pelo título das seções
            return self._infer_from_sections(structure)

    def _infer_from_sections(
        self, structure: DocumentStructure
    ) -> Optional[MappingSuggestion]:
        """Tenta inferir a seção a partir do conteúdo das seções detectadas.

        Para documentos classificados como "unknown", tenta usar os
        títulos das seções para sugerir um mapeamento.

        Args:
            structure: Estrutura detectada do documento.

        Returns:
            MappingSuggestion ou None se não for possível inferir.
        """
        if not structure.sections:
            return None

        # Analisar títulos das seções para inferência
        titles_lower = [s.title.lower().strip() for s in structure.sections]

        # Verificar se contém padrões de resumo/abstract
        for title in titles_lower:
            if title in ("resumo", "resumo geral"):
                return MappingSuggestion(
                    source_path=structure.source_path,
                    suggested_section="resumo",
                    confidence=0.6,
                    reason="Documento contém seção 'Resumo' — pode ser o resumo geral da tese.",
                )
            if title in ("abstract",):
                return MappingSuggestion(
                    source_path=structure.source_path,
                    suggested_section="abstract",
                    confidence=0.6,
                    reason="Documento contém seção 'Abstract' — pode ser o abstract da tese.",
                )
            if title in ("agradecimentos", "agradecimento"):
                return MappingSuggestion(
                    source_path=structure.source_path,
                    suggested_section="agradecimentos",
                    confidence=0.7,
                    reason="Documento contém seção 'Agradecimentos'.",
                )
            if title in ("epígrafe", "epigrafe"):
                return MappingSuggestion(
                    source_path=structure.source_path,
                    suggested_section="epigrafe",
                    confidence=0.6,
                    reason="Documento contém seção 'Epígrafe'.",
                )

        return None

    def _build_mapping_from_suggestions(
        self, suggestions: list[MappingSuggestion]
    ) -> ThesisMapping:
        """Constrói um ThesisMapping a partir das sugestões aceitas.

        Args:
            suggestions: Lista de sugestões com confiança acima do mínimo.

        Returns:
            ThesisMapping preenchido com as associações sugeridas.
        """
        from pathlib import Path

        mapping = ThesisMapping()

        for suggestion in suggestions:
            doc_ref = DocumentRef(
                path=Path(suggestion.source_path),
                description=suggestion.reason,
            )

            section = suggestion.suggested_section

            if section == "introducao_geral":
                mapping.introduction = doc_ref
            elif section == "conclusao_geral":
                mapping.conclusion = doc_ref
            elif section == "agradecimentos":
                mapping.acknowledgments = doc_ref
            elif section == "resumo":
                mapping.abstract_doc = doc_ref
            elif section == "epigrafe":
                mapping.epigraph = doc_ref
            elif section.startswith("artigo_"):
                try:
                    article_num = int(section.split("_")[1])
                except (ValueError, IndexError):
                    continue

                article_mapping = ArticleMapping(
                    source=doc_ref,
                    order=article_num,
                )
                mapping.articles[article_num] = article_mapping

        return mapping
