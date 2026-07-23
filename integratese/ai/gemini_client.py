"""Cliente Gemini Flash para o módulo de IA do IntegraTese.

Implementa o protocolo AIClient usando a API Google Generative AI
(Gemini Flash) para análise semântica de documentos acadêmicos.
A API key deve ser fornecida via variável de ambiente GEMINI_API_KEY.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from integratese.ai.client import (
    AIClient,
    CitationClassification,
    InferredSection,
    MappingSuggestion,
    StructureSuggestion,
)
from integratese.ai.prompts import (
    CITATION_CLASSIFICATION_PROMPT,
    MAPPING_SUGGESTION_PROMPT,
    STRUCTURE_ANALYSIS_PROMPT,
)
from integratese.exceptions import AIProviderError

logger = logging.getLogger(__name__)

# Maximum text length to send to the API (characters)
_MAX_TEXT_LENGTH = 15000


class GeminiFlashClient:
    """Cliente para Google Gemini Flash API.

    Implementa o protocolo AIClient para análise semântica de documentos.
    Requer a variável de ambiente GEMINI_API_KEY configurada.

    Attributes:
        model_name: Nome do modelo Gemini a utilizar.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str = "gemini-2.0-flash",
    ) -> None:
        """Inicializa o cliente Gemini.

        Args:
            api_key: Chave de API Google. Se None, lê de GEMINI_API_KEY env var.
            model_name: Modelo a utilizar (default: gemini-2.0-flash).
        """
        self._api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        self.model_name = model_name
        self._model: Any = None

    def _get_model(self) -> Any:
        """Obtém ou inicializa a instância do modelo generativo.

        Returns:
            Instância do GenerativeModel configurada.

        Raises:
            AIProviderError: Se a biblioteca google-generativeai não está instalada
                ou a API key não está configurada.
        """
        if self._model is not None:
            return self._model

        if not self._api_key:
            raise AIProviderError(
                "GEMINI_API_KEY não configurada. Defina a variável de ambiente.",
                severity="warning",
                suggestion="Configure GEMINI_API_KEY ou desabilite a funcionalidade de IA.",
            )

        try:
            import google.generativeai as genai  # type: ignore[import-untyped]
        except ImportError as e:
            raise AIProviderError(
                "Biblioteca google-generativeai não instalada. "
                "Instale com: pip install 'integratese[ai]'",
                severity="warning",
                suggestion="pip install google-generativeai",
            ) from e

        genai.configure(api_key=self._api_key)
        self._model = genai.GenerativeModel(self.model_name)
        return self._model

    def _truncate_text(self, text: str) -> str:
        """Trunca texto para não exceder o limite da API."""
        if len(text) > _MAX_TEXT_LENGTH:
            return text[:_MAX_TEXT_LENGTH] + "\n[...texto truncado...]"
        return text

    def _parse_json_response(self, response_text: str) -> dict:
        """Extrai JSON de uma resposta que pode conter markdown code blocks."""
        text = response_text.strip()
        # Remove markdown code block markers if present
        if text.startswith("```"):
            lines = text.split("\n")
            # Remove first line (```json or ```) and last line (```)
            lines = [l for l in lines if not l.strip().startswith("```")]
            text = "\n".join(lines)
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            logger.warning("Falha ao parsear resposta JSON da IA: %s", e)
            return {}

    def analyze_structure(self, text: str) -> StructureSuggestion:
        """Analisa o conteúdo textual e infere a estrutura de seções.

        Args:
            text: Conteúdo textual do documento.

        Returns:
            StructureSuggestion com seções inferidas e confiança.
        """
        try:
            model = self._get_model()
            prompt = STRUCTURE_ANALYSIS_PROMPT.format(text=self._truncate_text(text))
            response = model.generate_content(prompt)
            data = self._parse_json_response(response.text)

            sections = []
            for s in data.get("sections", []):
                sections.append(
                    InferredSection(
                        title=s.get("title", ""),
                        level=s.get("level", 1),
                        start_position=s.get("start_position", 0),
                        section_type=s.get("section_type", "unknown"),
                        confidence=s.get("confidence", 0.0),
                    )
                )

            return StructureSuggestion(
                sections=sections,
                confidence=data.get("overall_confidence", 0.0),
            )
        except AIProviderError:
            raise
        except Exception as e:
            logger.warning("Erro ao analisar estrutura via Gemini: %s", e)
            raise AIProviderError(
                f"Erro na comunicação com Gemini: {e}",
                severity="warning",
            ) from e

    def classify_citation(self, text: str) -> CitationClassification:
        """Classifica um trecho como citação direta curta, longa ou indireta.

        Args:
            text: Trecho de texto contendo a citação.

        Returns:
            CitationClassification com tipo e confiança.
        """
        try:
            model = self._get_model()
            word_count = len(text.split())
            prompt = CITATION_CLASSIFICATION_PROMPT.format(
                text=self._truncate_text(text),
                word_count=word_count,
            )
            response = model.generate_content(prompt)
            data = self._parse_json_response(response.text)

            citation_type = data.get("citation_type", "indireta")
            if citation_type not in ("direta_curta", "direta_longa", "indireta"):
                citation_type = "indireta"

            return CitationClassification(
                citation_type=citation_type,  # type: ignore[arg-type]
                confidence=data.get("confidence", 0.0),
                reasoning=data.get("reasoning", ""),
            )
        except AIProviderError:
            raise
        except Exception as e:
            logger.warning("Erro ao classificar citação via Gemini: %s", e)
            raise AIProviderError(
                f"Erro na comunicação com Gemini: {e}",
                severity="warning",
            ) from e

    def suggest_mapping(
        self, doc_summary: str, available_sections: list[str]
    ) -> MappingSuggestion:
        """Sugere mapeamento de documento para seção do template.

        Args:
            doc_summary: Resumo ou primeiros parágrafos do documento.
            available_sections: Lista de seções disponíveis no template.

        Returns:
            MappingSuggestion com seção sugerida e confiança.
        """
        try:
            model = self._get_model()
            sections_text = "\n".join(f"- {s}" for s in available_sections)
            prompt = MAPPING_SUGGESTION_PROMPT.format(
                doc_summary=self._truncate_text(doc_summary),
                available_sections=sections_text,
            )
            response = model.generate_content(prompt)
            data = self._parse_json_response(response.text)

            return MappingSuggestion(
                suggested_section=data.get("suggested_section", ""),
                confidence=data.get("confidence", 0.0),
                reasoning=data.get("reasoning", ""),
            )
        except AIProviderError:
            raise
        except Exception as e:
            logger.warning("Erro ao sugerir mapeamento via Gemini: %s", e)
            raise AIProviderError(
                f"Erro na comunicação com Gemini: {e}",
                severity="warning",
            ) from e

    def is_available(self) -> bool:
        """Verifica se o cliente está configurado e utilizável.

        Returns:
            True se a API key está configurada e a biblioteca disponível.
        """
        if not self._api_key:
            return False
        try:
            import google.generativeai  # type: ignore[import-untyped]  # noqa: F401

            return True
        except ImportError:
            return False
