"""Cliente Groq para o módulo de IA do IntegraTese.

Implementa o protocolo AIClient usando a API Groq para análise
semântica de documentos acadêmicos. A API key deve ser fornecida
via variável de ambiente GROQ_API_KEY.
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


class GroqClient:
    """Cliente para Groq API.

    Implementa o protocolo AIClient para análise semântica de documentos.
    Requer a variável de ambiente GROQ_API_KEY configurada.

    Attributes:
        model_name: Nome do modelo a utilizar no Groq.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str = "llama-3.1-8b-instant",
    ) -> None:
        """Inicializa o cliente Groq.

        Args:
            api_key: Chave de API Groq. Se None, lê de GROQ_API_KEY env var.
            model_name: Modelo a utilizar (default: llama-3.1-8b-instant).
        """
        self._api_key = api_key or os.environ.get("GROQ_API_KEY", "")
        self.model_name = model_name
        self._client: Any = None

    def _get_client(self) -> Any:
        """Obtém ou inicializa a instância do cliente Groq.

        Returns:
            Instância do cliente Groq configurada.

        Raises:
            AIProviderError: Se a biblioteca groq não está instalada
                ou a API key não está configurada.
        """
        if self._client is not None:
            return self._client

        if not self._api_key:
            raise AIProviderError(
                "GROQ_API_KEY não configurada. Defina a variável de ambiente.",
                severity="warning",
                suggestion="Configure GROQ_API_KEY ou desabilite a funcionalidade de IA.",
            )

        try:
            from groq import Groq  # type: ignore[import-untyped]
        except ImportError as e:
            raise AIProviderError(
                "Biblioteca groq não instalada. "
                "Instale com: pip install 'integratese[ai]'",
                severity="warning",
                suggestion="pip install groq",
            ) from e

        self._client = Groq(api_key=self._api_key)
        return self._client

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
            lines = [l for l in lines if not l.strip().startswith("```")]
            text = "\n".join(lines)
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            logger.warning("Falha ao parsear resposta JSON da IA: %s", e)
            return {}

    def _generate(self, prompt: str) -> str:
        """Envia prompt ao Groq e retorna o texto da resposta.

        Args:
            prompt: Prompt completo a enviar.

        Returns:
            Texto da resposta gerada.

        Raises:
            AIProviderError: Em caso de erro de comunicação.
        """
        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model_name,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Você é um assistente especializado em análise de documentos "
                        "acadêmicos brasileiros. Responda sempre em formato JSON válido."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=2000,
        )
        return response.choices[0].message.content or ""

    def analyze_structure(self, text: str) -> StructureSuggestion:
        """Analisa o conteúdo textual e infere a estrutura de seções.

        Args:
            text: Conteúdo textual do documento.

        Returns:
            StructureSuggestion com seções inferidas e confiança.
        """
        try:
            prompt = STRUCTURE_ANALYSIS_PROMPT.format(text=self._truncate_text(text))
            response_text = self._generate(prompt)
            data = self._parse_json_response(response_text)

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
            logger.warning("Erro ao analisar estrutura via Groq: %s", e)
            raise AIProviderError(
                f"Erro na comunicação com Groq: {e}",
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
            word_count = len(text.split())
            prompt = CITATION_CLASSIFICATION_PROMPT.format(
                text=self._truncate_text(text),
                word_count=word_count,
            )
            response_text = self._generate(prompt)
            data = self._parse_json_response(response_text)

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
            logger.warning("Erro ao classificar citação via Groq: %s", e)
            raise AIProviderError(
                f"Erro na comunicação com Groq: {e}",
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
            sections_text = "\n".join(f"- {s}" for s in available_sections)
            prompt = MAPPING_SUGGESTION_PROMPT.format(
                doc_summary=self._truncate_text(doc_summary),
                available_sections=sections_text,
            )
            response_text = self._generate(prompt)
            data = self._parse_json_response(response_text)

            return MappingSuggestion(
                suggested_section=data.get("suggested_section", ""),
                confidence=data.get("confidence", 0.0),
                reasoning=data.get("reasoning", ""),
            )
        except AIProviderError:
            raise
        except Exception as e:
            logger.warning("Erro ao sugerir mapeamento via Groq: %s", e)
            raise AIProviderError(
                f"Erro na comunicação com Groq: {e}",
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
            from groq import Groq  # type: ignore[import-untyped]  # noqa: F401

            return True
        except ImportError:
            return False
