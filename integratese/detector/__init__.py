"""Detector de estrutura de documentos Word do IntegraTese.

Módulo responsável pela identificação da hierarquia de seções nos
documentos fonte, com detecção baseada em estilos de heading,
heurísticas textuais (fallback) e classificação do tipo de documento.
"""

from integratese.detector.heuristic_detector import HeuristicDetector, HeuristicMatch
from integratese.detector.style_detector import (
    DocumentStructure,
    StyleDetector,
)

__all__ = [
    "DocumentStructure",
    "HeuristicDetector",
    "HeuristicMatch",
    "StyleDetector",
]
