"""Módulo de assistência por IA do IntegraTese.

Integração opcional com LLMs (Gemini Flash, Groq) para análise semântica
de documentos. O sistema funciona integralmente sem IA habilitada,
utilizando regras determinísticas como fallback.
"""

from __future__ import annotations

from integratese.ai.assistant import AIAssistant
from integratese.ai.client import AIClient
from integratese.ai.gemini_client import GeminiFlashClient
from integratese.ai.groq_client import GroqClient

__all__ = [
    "AIAssistant",
    "AIClient",
    "GeminiFlashClient",
    "GroqClient",
]
