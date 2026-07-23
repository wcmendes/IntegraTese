"""Content Mapper do IntegraTese.

Módulo responsável pela associação de conteúdo dos documentos fonte
às seções do template FUCAPE. Suporta três modos de mapeamento:
interativo (prompts ao usuário), batch (via Arquivo_Metadados) e
sugestão automática (baseada na detecção de estrutura).
"""

from integratese.mapper.content_mapper import ContentMapper
from integratese.mapper.suggestions import SuggestionEngine

__all__ = [
    "ContentMapper",
    "SuggestionEngine",
]
