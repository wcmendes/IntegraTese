"""Checker de resolução (DPI) de imagens embutidas no documento.

Verifica se as imagens possuem resolução mínima de 300 DPI
considerando o tamanho de impressão no documento, conforme exigido
para impressão acadêmica de qualidade.

Suporta imagens PNG, JPEG e TIFF.
"""

from __future__ import annotations

from integratese.models.document import EmbeddedImage
from integratese.models.validation import ValidationIssue

# Resolução mínima recomendada para impressão acadêmica
MIN_DPI = 300

# Tipos MIME suportados para verificação de DPI
_SUPPORTED_TYPES = {"image/png", "image/jpeg", "image/tiff"}


class ImageChecker:
    """Verifica resolução DPI de imagens embutidas no documento.

    Para cada imagem com DPI calculável, verifica se atende ao mínimo
    de 300 DPI considerando o tamanho de impressão no documento.
    """

    def __init__(self, min_dpi: int = MIN_DPI) -> None:
        """Inicializa o checker com o DPI mínimo configurável.

        Args:
            min_dpi: Resolução mínima em DPI. Default: 300.
        """
        self.min_dpi = min_dpi

    def check(self, images: list[EmbeddedImage]) -> list[ValidationIssue]:
        """Executa a verificação de DPI em todas as imagens.

        Args:
            images: Lista de EmbeddedImage extraídas do documento.

        Returns:
            Lista de ValidationIssue para imagens com DPI insuficiente.
        """
        issues: list[ValidationIssue] = []

        for image in images:
            issue = self._check_image_dpi(image)
            if issue is not None:
                issues.append(issue)

        return issues

    def _check_image_dpi(self, image: EmbeddedImage) -> ValidationIssue | None:
        """Verifica o DPI de uma única imagem.

        Args:
            image: Imagem embutida com metadados de resolução.

        Returns:
            ValidationIssue se DPI insuficiente, None se adequado ou não verificável.
        """
        # Verificar se o tipo é suportado
        if not self._is_supported_type(image.content_type):
            return None

        # Se DPI não pôde ser calculado, não reportar (sem dados suficientes)
        if image.dpi_x is None and image.dpi_y is None:
            return None

        # Usar o menor DPI entre x e y para a verificação
        effective_dpi = self._get_effective_dpi(image.dpi_x, image.dpi_y)
        if effective_dpi is None:
            return None

        if effective_dpi >= self.min_dpi:
            return None

        # Gerar issue para imagem com DPI insuficiente
        identifier = self._get_image_identifier(image)
        return ValidationIssue(
            severity="warning",
            category="image_dpi",
            message=(
                f"Imagem {identifier} possui resolução de {effective_dpi} DPI, "
                f"inferior ao mínimo recomendado de {self.min_dpi} DPI para impressão"
            ),
            location=f"Parágrafo {image.paragraph_index}",
            suggestion=(
                f"Substituir por imagem com resolução mínima de {self.min_dpi} DPI "
                f"no tamanho de impressão atual"
            ),
        )

    def _is_supported_type(self, content_type: str) -> bool:
        """Verifica se o tipo MIME da imagem é suportado para verificação.

        Verifica tipos exatos e variações comuns (e.g., image/jpg).
        """
        if content_type in _SUPPORTED_TYPES:
            return True
        # Verificar variações comuns
        normalized = content_type.lower().strip()
        if "png" in normalized or "jpeg" in normalized or "jpg" in normalized or "tiff" in normalized:
            return True
        return False

    def _get_effective_dpi(
        self, dpi_x: int | None, dpi_y: int | None
    ) -> int | None:
        """Obtém o DPI efetivo (menor entre x e y).

        Args:
            dpi_x: DPI horizontal.
            dpi_y: DPI vertical.

        Returns:
            Menor DPI ou None se ambos forem None.
        """
        if dpi_x is not None and dpi_y is not None:
            return min(dpi_x, dpi_y)
        if dpi_x is not None:
            return dpi_x
        if dpi_y is not None:
            return dpi_y
        return None

    def _get_image_identifier(self, image: EmbeddedImage) -> str:
        """Gera um identificador legível para a imagem.

        Usa description (alt text) se disponível, senão rel_id.
        """
        if image.description:
            return f"\"{image.description[:50]}\""
        return f"(rel_id: {image.rel_id})"
