"""Testes unitários para o ImageExtractor.

Testa a extração de imagens embutidas em documentos Word (.docx),
incluindo imagens DrawingML (<w:drawing>) e VML (<w:pict>),
cálculo de DPI e tratamento de formatos PNG/JPEG.
"""

from __future__ import annotations

import struct
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from docx import Document
from docx.shared import Inches, Cm, Emu

from integratese.parser.image_extractor import ImageExtractor


@pytest.fixture
def extractor() -> ImageExtractor:
    """Instância do ImageExtractor para testes."""
    return ImageExtractor()


@pytest.fixture
def docx_with_image(tmp_path: Path) -> Path:
    """Cria um .docx com uma imagem embutida via DrawingML."""
    doc = Document()
    doc.add_paragraph("Texto antes da imagem.")

    # Adicionar imagem usando python-docx (DrawingML)
    # Criar uma imagem PNG mínima para inserir
    png_data = _create_minimal_png(100, 80)
    img_path = tmp_path / "test_image.png"
    img_path.write_bytes(png_data)

    doc.add_picture(str(img_path), width=Inches(2.0))
    doc.add_paragraph("Texto depois da imagem.")

    filepath = tmp_path / "with_image.docx"
    doc.save(str(filepath))
    return filepath


@pytest.fixture
def docx_with_multiple_images(tmp_path: Path) -> Path:
    """Cria um .docx com múltiplas imagens."""
    doc = Document()

    # Primeira imagem PNG
    png_data = _create_minimal_png(200, 150)
    img_path1 = tmp_path / "img1.png"
    img_path1.write_bytes(png_data)
    doc.add_picture(str(img_path1), width=Inches(3.0))

    doc.add_paragraph("Texto entre imagens.")

    # Segunda imagem PNG
    png_data2 = _create_minimal_png(50, 50)
    img_path2 = tmp_path / "img2.png"
    img_path2.write_bytes(png_data2)
    doc.add_picture(str(img_path2), width=Inches(1.0))

    filepath = tmp_path / "multiple_images.docx"
    doc.save(str(filepath))
    return filepath


@pytest.fixture
def docx_without_images(tmp_path: Path) -> Path:
    """Cria um .docx sem imagens."""
    doc = Document()
    doc.add_paragraph("Documento sem nenhuma imagem.")
    doc.add_paragraph("Apenas texto simples.")

    filepath = tmp_path / "no_images.docx"
    doc.save(str(filepath))
    return filepath


@pytest.fixture
def docx_with_jpeg(tmp_path: Path) -> Path:
    """Cria um .docx com uma imagem JPEG."""
    doc = Document()

    # Criar JPEG mínimo
    jpeg_data = _create_minimal_jpeg(120, 90)
    img_path = tmp_path / "test_image.jpg"
    img_path.write_bytes(jpeg_data)

    doc.add_picture(str(img_path), width=Cm(5.0))

    filepath = tmp_path / "with_jpeg.docx"
    doc.save(str(filepath))
    return filepath


class TestImageExtractorBasic:
    """Testes básicos de extração de imagens."""

    def test_extracts_image_from_document(
        self, extractor: ImageExtractor, docx_with_image: Path
    ) -> None:
        """Extrai imagem de um documento com uma imagem."""
        doc = Document(str(docx_with_image))
        images = extractor.extract(doc)

        assert len(images) == 1

    def test_returns_empty_for_no_images(
        self, extractor: ImageExtractor, docx_without_images: Path
    ) -> None:
        """Retorna lista vazia para documento sem imagens."""
        doc = Document(str(docx_without_images))
        images = extractor.extract(doc)

        assert images == []

    def test_extracts_multiple_images(
        self, extractor: ImageExtractor, docx_with_multiple_images: Path
    ) -> None:
        """Extrai múltiplas imagens de um documento."""
        doc = Document(str(docx_with_multiple_images))
        images = extractor.extract(doc)

        assert len(images) == 2


class TestImageExtractorAttributes:
    """Testes dos atributos extraídos de imagens."""

    def test_image_has_rel_id(
        self, extractor: ImageExtractor, docx_with_image: Path
    ) -> None:
        """Imagem extraída tem rel_id não-vazio."""
        doc = Document(str(docx_with_image))
        images = extractor.extract(doc)

        assert images[0].rel_id
        assert images[0].rel_id.startswith("rId")

    def test_image_has_content_type(
        self, extractor: ImageExtractor, docx_with_image: Path
    ) -> None:
        """Imagem extraída tem content_type correto para PNG."""
        doc = Document(str(docx_with_image))
        images = extractor.extract(doc)

        assert "png" in images[0].content_type.lower()

    def test_image_has_data(
        self, extractor: ImageExtractor, docx_with_image: Path
    ) -> None:
        """Imagem extraída contém dados binários."""
        doc = Document(str(docx_with_image))
        images = extractor.extract(doc)

        assert images[0].data is not None
        assert len(images[0].data) > 0

    def test_image_has_dimensions_emu(
        self, extractor: ImageExtractor, docx_with_image: Path
    ) -> None:
        """Imagem extraída tem dimensões em EMU maiores que zero."""
        doc = Document(str(docx_with_image))
        images = extractor.extract(doc)

        assert images[0].width_emu > 0
        assert images[0].height_emu > 0

    def test_image_has_paragraph_index(
        self, extractor: ImageExtractor, docx_with_image: Path
    ) -> None:
        """Imagem extraída tem índice de parágrafo válido."""
        doc = Document(str(docx_with_image))
        images = extractor.extract(doc)

        # A imagem está no segundo parágrafo (índice >= 0)
        assert images[0].paragraph_index >= 0

    def test_jpeg_has_correct_content_type(
        self, extractor: ImageExtractor, docx_with_jpeg: Path
    ) -> None:
        """Imagem JPEG tem content_type correto."""
        doc = Document(str(docx_with_jpeg))
        images = extractor.extract(doc)

        assert len(images) == 1
        assert "jpeg" in images[0].content_type.lower() or "jpg" in images[0].content_type.lower()


class TestImageExtractorDPI:
    """Testes do cálculo de DPI."""

    def test_calculates_dpi_for_png(
        self, extractor: ImageExtractor, docx_with_image: Path
    ) -> None:
        """Calcula DPI para imagem PNG com dimensões conhecidas."""
        doc = Document(str(docx_with_image))
        images = extractor.extract(doc)

        # Se o pixel é 100x80 e o width é 2 inches, DPI_x = 100/2 = 50
        assert images[0].dpi_x is not None
        assert images[0].dpi_y is not None
        assert images[0].dpi_x > 0
        assert images[0].dpi_y > 0

    def test_dpi_calculation_formula(self, extractor: ImageExtractor) -> None:
        """Verifica a fórmula de DPI: pixels / (emu / 914400)."""
        # Simular: 300 pixels, 1 inch = 914400 EMU -> DPI = 300
        png_data = _create_minimal_png(300, 200)

        dpi_x, dpi_y = extractor._calculate_dpi(
            png_data, 914400, 914400, "image/png"
        )

        # 300 pixels / 1 inch = 300 DPI para x
        assert dpi_x == 300
        # 200 pixels / 1 inch = 200 DPI para y
        assert dpi_y == 200

    def test_dpi_none_when_no_dimensions(self, extractor: ImageExtractor) -> None:
        """DPI é None quando dimensões EMU são zero."""
        png_data = _create_minimal_png(100, 100)

        dpi_x, dpi_y = extractor._calculate_dpi(png_data, 0, 0, "image/png")

        assert dpi_x is None
        assert dpi_y is None


class TestImageExtractorPixelDimensions:
    """Testes de leitura de dimensões em pixels."""

    def test_reads_png_dimensions(self, extractor: ImageExtractor) -> None:
        """Lê dimensões corretas de um PNG."""
        png_data = _create_minimal_png(640, 480)

        width, height = extractor._get_pixel_dimensions(png_data, "image/png")

        assert width == 640
        assert height == 480

    def test_reads_jpeg_dimensions(self, extractor: ImageExtractor) -> None:
        """Lê dimensões corretas de um JPEG."""
        jpeg_data = _create_minimal_jpeg(320, 240)

        width, height = extractor._get_pixel_dimensions(jpeg_data, "image/jpeg")

        assert width == 320
        assert height == 240

    def test_returns_none_for_empty_data(self, extractor: ImageExtractor) -> None:
        """Retorna None para dados vazios."""
        width, height = extractor._get_pixel_dimensions(b"", "image/png")

        assert width is None
        assert height is None

    def test_returns_none_for_unsupported_format(self, extractor: ImageExtractor) -> None:
        """Retorna None para formato não suportado."""
        width, height = extractor._get_pixel_dimensions(b"fake data", "image/bmp")

        assert width is None
        assert height is None


class TestImageExtractorUnitConversion:
    """Testes de conversão de unidades."""

    def test_pt_to_emu(self, extractor: ImageExtractor) -> None:
        """Converte pontos para EMU corretamente."""
        # 1 pt = 12700 EMU
        emu = extractor._unit_to_emu(72.0, "pt")
        assert emu == 72 * 12700

    def test_inch_to_emu(self, extractor: ImageExtractor) -> None:
        """Converte polegadas para EMU corretamente."""
        # 1 inch = 914400 EMU
        emu = extractor._unit_to_emu(1.0, "in")
        assert emu == 914400

    def test_cm_to_emu(self, extractor: ImageExtractor) -> None:
        """Converte centímetros para EMU corretamente."""
        # 1 cm = 914400 EMU (conforme config.CM_TO_EMU)
        emu = extractor._unit_to_emu(1.0, "cm")
        assert emu == 914400

    def test_px_to_emu(self, extractor: ImageExtractor) -> None:
        """Converte pixels para EMU (assumindo 96 DPI)."""
        # 96 pixels = 1 inch = 914400 EMU
        emu = extractor._unit_to_emu(96.0, "px")
        assert emu == 914400


# ---------------------------------------------------------------------------
# Helpers para criação de imagens minimais
# ---------------------------------------------------------------------------

def _create_minimal_png(width: int, height: int) -> bytes:
    """Cria um PNG mínimo válido com as dimensões especificadas.

    Gera um PNG 1-bit (preto e branco) com um IDAT chunk mínimo.
    """
    import zlib

    def _chunk(chunk_type: bytes, data: bytes) -> bytes:
        """Cria um chunk PNG com CRC."""
        chunk_data = chunk_type + data
        crc = zlib.crc32(chunk_data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk_data + struct.pack(">I", crc)

    # Signature
    signature = b"\x89PNG\r\n\x1a\n"

    # IHDR: width, height, bit_depth=8, color_type=2 (RGB)
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    ihdr = _chunk(b"IHDR", ihdr_data)

    # IDAT: minimal image data (all black)
    raw_data = b""
    for _ in range(height):
        raw_data += b"\x00" + b"\x00" * (width * 3)  # filter byte + RGB

    compressed = zlib.compress(raw_data)
    idat = _chunk(b"IDAT", compressed)

    # IEND
    iend = _chunk(b"IEND", b"")

    return signature + ihdr + idat + iend


def _create_minimal_jpeg(width: int, height: int) -> bytes:
    """Cria um JPEG mínimo válido com as dimensões especificadas.

    Gera um arquivo JPEG com SOI, SOF0 (com dimensões) e EOI markers.
    Este não é um JPEG completamente válido para renderização,
    mas contém os markers necessários para leitura de dimensões.
    """
    # SOI (Start of Image)
    soi = b"\xff\xd8"

    # APP0 (JFIF marker) - mínimo
    app0_data = b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    app0_length = struct.pack(">H", len(app0_data) + 2)
    app0 = b"\xff\xe0" + app0_length + app0_data

    # SOF0 (Start of Frame, baseline)
    # Length (2) + precision (1) + height (2) + width (2) + components (1) + component data (3*num_components)
    num_components = 3  # YCbCr
    sof0_data = struct.pack(">BHH", 8, height, width)  # precision, height, width
    sof0_data += struct.pack(">B", num_components)
    # Component data: id, sampling, quant_table
    for i in range(1, num_components + 1):
        sof0_data += struct.pack(">BBB", i, 0x11, 0)

    sof0_length = struct.pack(">H", len(sof0_data) + 2)
    sof0 = b"\xff\xc0" + sof0_length + sof0_data

    # EOI (End of Image)
    eoi = b"\xff\xd9"

    return soi + app0 + sof0 + eoi
