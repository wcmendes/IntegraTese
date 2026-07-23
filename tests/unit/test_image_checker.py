"""Testes unitários para o módulo image_checker.

Valida a verificação de DPI de imagens embutidas no documento
conforme requisitos 39.1, 39.2, 39.3.
"""

from __future__ import annotations

import pytest

from integratese.models.document import EmbeddedImage
from integratese.validator.image_checker import ImageChecker, MIN_DPI


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_image(
    dpi_x: int | None = None,
    dpi_y: int | None = None,
    content_type: str = "image/png",
    rel_id: str = "rId1",
    paragraph_index: int = 0,
    description: str | None = None,
) -> EmbeddedImage:
    """Cria um EmbeddedImage para testes."""
    return EmbeddedImage(
        rel_id=rel_id,
        content_type=content_type,
        data=b"\x89PNG\r\n",  # placeholder
        width_emu=914400,  # 1 inch
        height_emu=914400,
        dpi_x=dpi_x,
        dpi_y=dpi_y,
        paragraph_index=paragraph_index,
        description=description,
    )


# ---------------------------------------------------------------------------
# Testes: ImageChecker básico
# ---------------------------------------------------------------------------


class TestImageCheckerBasic:
    """Testes básicos do ImageChecker."""

    @pytest.fixture
    def checker(self) -> ImageChecker:
        return ImageChecker()

    def test_image_above_min_dpi_no_issue(self, checker: ImageChecker):
        """Imagem com DPI >= 300 não deve gerar issues."""
        image = _make_image(dpi_x=300, dpi_y=300)
        issues = checker.check([image])
        assert len(issues) == 0

    def test_image_below_min_dpi_generates_issue(self, checker: ImageChecker):
        """Imagem com DPI < 300 deve gerar issue."""
        image = _make_image(dpi_x=150, dpi_y=150)
        issues = checker.check([image])
        assert len(issues) == 1
        assert issues[0].severity == "warning"
        assert issues[0].category == "image_dpi"
        assert "150" in issues[0].message
        assert "300" in issues[0].message

    def test_image_with_high_dpi_no_issue(self, checker: ImageChecker):
        """Imagem com DPI muito acima do mínimo não deve gerar issues."""
        image = _make_image(dpi_x=600, dpi_y=600)
        issues = checker.check([image])
        assert len(issues) == 0

    def test_image_exactly_300_dpi_no_issue(self, checker: ImageChecker):
        """Imagem com exatamente 300 DPI não deve gerar issues."""
        image = _make_image(dpi_x=300, dpi_y=300)
        issues = checker.check([image])
        assert len(issues) == 0

    def test_image_299_dpi_generates_issue(self, checker: ImageChecker):
        """Imagem com 299 DPI deve gerar issue."""
        image = _make_image(dpi_x=299, dpi_y=299)
        issues = checker.check([image])
        assert len(issues) == 1
        assert "299" in issues[0].message


# ---------------------------------------------------------------------------
# Testes: DPI efetivo (menor entre x e y)
# ---------------------------------------------------------------------------


class TestImageCheckerEffectiveDPI:
    """Testes para cálculo do DPI efetivo."""

    @pytest.fixture
    def checker(self) -> ImageChecker:
        return ImageChecker()

    def test_uses_minimum_of_x_and_y(self, checker: ImageChecker):
        """Deve usar o menor DPI entre x e y."""
        image = _make_image(dpi_x=400, dpi_y=200)
        issues = checker.check([image])
        assert len(issues) == 1
        assert "200" in issues[0].message

    def test_dpi_x_only(self, checker: ImageChecker):
        """Com apenas dpi_x definido, deve usar dpi_x."""
        image = _make_image(dpi_x=150, dpi_y=None)
        issues = checker.check([image])
        assert len(issues) == 1
        assert "150" in issues[0].message

    def test_dpi_y_only(self, checker: ImageChecker):
        """Com apenas dpi_y definido, deve usar dpi_y."""
        image = _make_image(dpi_x=None, dpi_y=200)
        issues = checker.check([image])
        assert len(issues) == 1
        assert "200" in issues[0].message

    def test_both_dpi_none_no_issue(self, checker: ImageChecker):
        """Sem DPI calculável não deve gerar issues."""
        image = _make_image(dpi_x=None, dpi_y=None)
        issues = checker.check([image])
        assert len(issues) == 0

    def test_dpi_x_high_dpi_y_low(self, checker: ImageChecker):
        """Quando dpi_y é baixo e dpi_x alto, deve reportar o menor (dpi_y)."""
        image = _make_image(dpi_x=600, dpi_y=100)
        issues = checker.check([image])
        assert len(issues) == 1
        assert "100" in issues[0].message


# ---------------------------------------------------------------------------
# Testes: Tipos MIME suportados
# ---------------------------------------------------------------------------


class TestImageCheckerContentType:
    """Testes para verificação de tipos MIME suportados."""

    @pytest.fixture
    def checker(self) -> ImageChecker:
        return ImageChecker()

    def test_png_supported(self, checker: ImageChecker):
        """Imagem PNG com DPI baixo deve gerar issue."""
        image = _make_image(dpi_x=72, dpi_y=72, content_type="image/png")
        issues = checker.check([image])
        assert len(issues) == 1

    def test_jpeg_supported(self, checker: ImageChecker):
        """Imagem JPEG com DPI baixo deve gerar issue."""
        image = _make_image(dpi_x=72, dpi_y=72, content_type="image/jpeg")
        issues = checker.check([image])
        assert len(issues) == 1

    def test_tiff_supported(self, checker: ImageChecker):
        """Imagem TIFF com DPI baixo deve gerar issue."""
        image = _make_image(dpi_x=72, dpi_y=72, content_type="image/tiff")
        issues = checker.check([image])
        assert len(issues) == 1

    def test_unsupported_type_ignored(self, checker: ImageChecker):
        """Tipo não suportado (ex: wmf) não deve gerar issues mesmo com DPI baixo."""
        image = _make_image(dpi_x=72, dpi_y=72, content_type="image/x-wmf")
        issues = checker.check([image])
        assert len(issues) == 0

    def test_svg_not_supported(self, checker: ImageChecker):
        """SVG não suportado não deve gerar issues."""
        image = _make_image(dpi_x=72, dpi_y=72, content_type="image/svg+xml")
        issues = checker.check([image])
        assert len(issues) == 0

    def test_jpg_variant_supported(self, checker: ImageChecker):
        """Variante image/jpg deve ser suportada."""
        image = _make_image(dpi_x=72, dpi_y=72, content_type="image/jpg")
        issues = checker.check([image])
        assert len(issues) == 1


# ---------------------------------------------------------------------------
# Testes: Múltiplas imagens
# ---------------------------------------------------------------------------


class TestImageCheckerMultipleImages:
    """Testes com múltiplas imagens."""

    @pytest.fixture
    def checker(self) -> ImageChecker:
        return ImageChecker()

    def test_multiple_images_all_ok(self, checker: ImageChecker):
        """Múltiplas imagens com DPI adequado não devem gerar issues."""
        images = [
            _make_image(dpi_x=300, dpi_y=300, rel_id="rId1", paragraph_index=0),
            _make_image(dpi_x=600, dpi_y=600, rel_id="rId2", paragraph_index=5),
            _make_image(dpi_x=350, dpi_y=350, rel_id="rId3", paragraph_index=10),
        ]
        issues = checker.check(images)
        assert len(issues) == 0

    def test_multiple_images_some_low_dpi(self, checker: ImageChecker):
        """Múltiplas imagens com algumas de DPI baixo devem gerar issues correspondentes."""
        images = [
            _make_image(dpi_x=300, dpi_y=300, rel_id="rId1", paragraph_index=0),
            _make_image(dpi_x=72, dpi_y=72, rel_id="rId2", paragraph_index=5),
            _make_image(dpi_x=150, dpi_y=150, rel_id="rId3", paragraph_index=10),
        ]
        issues = checker.check(images)
        assert len(issues) == 2

    def test_empty_image_list(self, checker: ImageChecker):
        """Lista vazia de imagens não deve gerar issues."""
        issues = checker.check([])
        assert len(issues) == 0


# ---------------------------------------------------------------------------
# Testes: Identificador de imagem na mensagem
# ---------------------------------------------------------------------------


class TestImageCheckerIdentifier:
    """Testes para identificação de imagens na mensagem de issue."""

    @pytest.fixture
    def checker(self) -> ImageChecker:
        return ImageChecker()

    def test_description_used_as_identifier(self, checker: ImageChecker):
        """Quando description existe, deve ser usada no identificador."""
        image = _make_image(dpi_x=72, dpi_y=72, description="Gráfico de resultados")
        issues = checker.check([image])
        assert len(issues) == 1
        assert "Gráfico de resultados" in issues[0].message

    def test_rel_id_used_when_no_description(self, checker: ImageChecker):
        """Quando sem description, deve usar rel_id."""
        image = _make_image(dpi_x=72, dpi_y=72, description=None, rel_id="rId5")
        issues = checker.check([image])
        assert len(issues) == 1
        assert "rId5" in issues[0].message

    def test_issue_location_has_paragraph_index(self, checker: ImageChecker):
        """Issue deve indicar o parágrafo na localização."""
        image = _make_image(dpi_x=72, dpi_y=72, paragraph_index=15)
        issues = checker.check([image])
        assert len(issues) == 1
        assert "Parágrafo 15" in issues[0].location


# ---------------------------------------------------------------------------
# Testes: DPI mínimo customizável
# ---------------------------------------------------------------------------


class TestImageCheckerCustomDPI:
    """Testes com DPI mínimo customizado."""

    def test_custom_min_dpi_lower(self):
        """Com min_dpi menor que default, imagens de DPI intermediário passam."""
        checker = ImageChecker(min_dpi=150)
        image = _make_image(dpi_x=200, dpi_y=200)
        issues = checker.check([image])
        assert len(issues) == 0

    def test_custom_min_dpi_higher(self):
        """Com min_dpi maior, imagens que passariam normalmente falham."""
        checker = ImageChecker(min_dpi=600)
        image = _make_image(dpi_x=400, dpi_y=400)
        issues = checker.check([image])
        assert len(issues) == 1
        assert "600" in issues[0].message

    def test_default_min_dpi_is_300(self):
        """O DPI mínimo default deve ser 300."""
        assert MIN_DPI == 300
        checker = ImageChecker()
        assert checker.min_dpi == 300
