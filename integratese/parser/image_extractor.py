"""Extrator de imagens embutidas em documentos Word (.docx).

Extrai imagens referenciadas por elementos <w:drawing> e <w:pict>,
preservando dados binários, dimensões EMU, content_type e calculando DPI.
"""

from __future__ import annotations

from typing import Optional

from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from lxml import etree

from integratese.config import CM_TO_EMU
from integratese.models.document import EmbeddedImage


# Namespaces XML usados em documentos Word
_NSMAP = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "v": "urn:schemas-microsoft-com:vml",
}

# EMU por polegada (1 inch = 914400 EMU)
_EMU_PER_INCH = 914400


class ImageExtractor:
    """Extrai imagens embutidas de um documento Word (.docx).

    Percorre os parágrafos do documento buscando elementos <w:drawing>
    e <w:pict> que referenciam imagens via relationships.
    """

    def extract(self, doc: Document) -> list[EmbeddedImage]:
        """Extrai todas as imagens embutidas do documento.

        Args:
            doc: Objeto Document do python-docx.

        Returns:
            Lista de EmbeddedImage com dados, dimensões e DPI.
        """
        images: list[EmbeddedImage] = []
        body = doc.element.body

        paragraphs = body.findall(".//w:p", namespaces=_NSMAP)

        for para_index, para_elem in enumerate(paragraphs):
            # Buscar imagens em <w:drawing> (DrawingML)
            drawings = para_elem.findall(".//w:drawing", namespaces=_NSMAP)
            for drawing in drawings:
                image = self._extract_from_drawing(drawing, para_index, doc)
                if image is not None:
                    images.append(image)

            # Buscar imagens em <w:pict> (VML / legado)
            picts = para_elem.findall(".//w:pict", namespaces=_NSMAP)
            for pict in picts:
                image = self._extract_from_pict(pict, para_index, doc)
                if image is not None:
                    images.append(image)

        return images

    def _extract_from_drawing(
        self, drawing: etree._Element, para_index: int, doc: Document
    ) -> Optional[EmbeddedImage]:
        """Extrai imagem de um elemento <w:drawing>.

        Args:
            drawing: Elemento XML <w:drawing>.
            para_index: Índice do parágrafo que contém a imagem.
            doc: Documento para acesso às relationships.

        Returns:
            EmbeddedImage ou None se não encontrar imagem válida.
        """
        # Buscar blip reference (a:blip r:embed="rIdX")
        blip = drawing.find(".//" + self._qn("a:blip"))
        if blip is None:
            return None

        rel_id = blip.get(self._qn("r:embed"))
        if not rel_id:
            return None

        # Extrair dimensões EMU de <wp:extent> ou <a:ext>
        width_emu, height_emu = self._get_drawing_dimensions(drawing)

        # Extrair descrição (alt text) de <wp:docPr>
        description = self._get_description(drawing)

        # Obter dados da imagem via relationship
        image_data, content_type = self._get_image_data(doc, rel_id)
        if image_data is None:
            return None

        # Calcular DPI
        dpi_x, dpi_y = self._calculate_dpi(image_data, width_emu, height_emu, content_type)

        return EmbeddedImage(
            rel_id=rel_id,
            content_type=content_type,
            data=image_data,
            width_emu=width_emu,
            height_emu=height_emu,
            dpi_x=dpi_x,
            dpi_y=dpi_y,
            paragraph_index=para_index,
            description=description,
        )

    def _extract_from_pict(
        self, pict: etree._Element, para_index: int, doc: Document
    ) -> Optional[EmbeddedImage]:
        """Extrai imagem de um elemento <w:pict> (VML legado).

        Args:
            pict: Elemento XML <w:pict>.
            para_index: Índice do parágrafo.
            doc: Documento para acesso às relationships.

        Returns:
            EmbeddedImage ou None se não encontrar imagem válida.
        """
        # VML usa <v:imagedata r:id="rIdX"/>
        imagedata = pict.find(".//" + self._qn("v:imagedata"))
        if imagedata is None:
            return None

        rel_id = imagedata.get(self._qn("r:id"))
        if not rel_id:
            return None

        # Dimensões VML ficam em <v:shape style="width:XXpt;height:YYpt">
        width_emu, height_emu = self._get_vml_dimensions(pict)

        # Obter dados da imagem
        image_data, content_type = self._get_image_data(doc, rel_id)
        if image_data is None:
            return None

        # Calcular DPI
        dpi_x, dpi_y = self._calculate_dpi(image_data, width_emu, height_emu, content_type)

        return EmbeddedImage(
            rel_id=rel_id,
            content_type=content_type,
            data=image_data,
            width_emu=width_emu,
            height_emu=height_emu,
            dpi_x=dpi_x,
            dpi_y=dpi_y,
            paragraph_index=para_index,
            description=None,
        )

    def _get_drawing_dimensions(self, drawing: etree._Element) -> tuple[int, int]:
        """Obtém dimensões EMU de um drawing element.

        Busca primeiro em <wp:extent>, depois em <a:ext>.

        Returns:
            Tuple (width_emu, height_emu). Retorna (0, 0) se não encontrar.
        """
        # Tentar <wp:extent cx="..." cy="...">
        extent = drawing.find(".//" + self._qn("wp:extent"))
        if extent is not None:
            cx = extent.get("cx")
            cy = extent.get("cy")
            if cx and cy:
                return int(cx), int(cy)

        # Fallback: <a:ext cx="..." cy="..."> dentro de <a:xfrm>
        ext = drawing.find(".//" + self._qn("a:ext"))
        if ext is not None:
            cx = ext.get("cx")
            cy = ext.get("cy")
            if cx and cy:
                return int(cx), int(cy)

        return 0, 0

    def _get_vml_dimensions(self, pict: etree._Element) -> tuple[int, int]:
        """Obtém dimensões EMU de um VML <v:shape>.

        Parseia o atributo style="width:XXpt;height:YYpt" e converte para EMU.

        Returns:
            Tuple (width_emu, height_emu). Retorna (0, 0) se não encontrar.
        """
        import re

        shape = pict.find(".//" + self._qn("v:shape"))
        if shape is None:
            # Pode ser v:rect ou outro
            shape = pict.find(".//{urn:schemas-microsoft-com:vml}rect")

        if shape is None:
            return 0, 0

        style = shape.get("style", "")

        width_emu = 0
        height_emu = 0

        # Parsear width
        width_match = re.search(r"width:\s*([\d.]+)(pt|in|cm|px)", style)
        if width_match:
            value = float(width_match.group(1))
            unit = width_match.group(2)
            width_emu = self._unit_to_emu(value, unit)

        # Parsear height
        height_match = re.search(r"height:\s*([\d.]+)(pt|in|cm|px)", style)
        if height_match:
            value = float(height_match.group(1))
            unit = height_match.group(2)
            height_emu = self._unit_to_emu(value, unit)

        return width_emu, height_emu

    def _unit_to_emu(self, value: float, unit: str) -> int:
        """Converte um valor com unidade para EMU.

        Args:
            value: Valor numérico.
            unit: Unidade ('pt', 'in', 'cm', 'px').

        Returns:
            Valor em EMU.
        """
        if unit == "pt":
            return int(value * 12700)  # 1pt = 12700 EMU
        elif unit == "in":
            return int(value * _EMU_PER_INCH)
        elif unit == "cm":
            return int(value * CM_TO_EMU)
        elif unit == "px":
            # Assumir 96 DPI para conversão de pixels
            return int(value / 96.0 * _EMU_PER_INCH)
        return 0

    def _get_description(self, drawing: etree._Element) -> Optional[str]:
        """Extrai o alt text (descrição) de um drawing.

        Busca em <wp:docPr descr="...">.

        Returns:
            Texto de descrição ou None.
        """
        doc_pr = drawing.find(".//" + self._qn("wp:docPr"))
        if doc_pr is not None:
            descr = doc_pr.get("descr")
            if descr:
                return descr
        return None

    def _get_image_data(
        self, doc: Document, rel_id: str
    ) -> tuple[Optional[bytes], str]:
        """Obtém dados binários e content_type de uma imagem por rel_id.

        Args:
            doc: Documento python-docx.
            rel_id: ID da relationship (ex: "rId5").

        Returns:
            Tuple (dados_bytes, content_type). (None, "") se não encontrar.
        """
        try:
            rel = doc.part.rels[rel_id]
            image_part = rel.target_part
            return image_part.blob, image_part.content_type
        except (KeyError, AttributeError):
            return None, ""

    def _calculate_dpi(
        self,
        image_data: bytes,
        width_emu: int,
        height_emu: int,
        content_type: str,
    ) -> tuple[Optional[int], Optional[int]]:
        """Calcula DPI da imagem a partir de pixels e dimensões EMU.

        DPI = pixels / (emu / 914400)

        Args:
            image_data: Dados binários da imagem.
            width_emu: Largura de impressão em EMU.
            height_emu: Altura de impressão em EMU.
            content_type: Tipo MIME (ex: "image/png").

        Returns:
            Tuple (dpi_x, dpi_y). (None, None) se não puder calcular.
        """
        if width_emu <= 0 or height_emu <= 0:
            return None, None

        # Tentar obter dimensões em pixels da imagem
        pixel_width, pixel_height = self._get_pixel_dimensions(image_data, content_type)
        if pixel_width is None or pixel_height is None:
            return None, None

        # DPI = pixels / (emu / 914400)
        width_inches = width_emu / _EMU_PER_INCH
        height_inches = height_emu / _EMU_PER_INCH

        if width_inches <= 0 or height_inches <= 0:
            return None, None

        dpi_x = int(round(pixel_width / width_inches))
        dpi_y = int(round(pixel_height / height_inches))

        return dpi_x, dpi_y

    def _get_pixel_dimensions(
        self, image_data: bytes, content_type: str
    ) -> tuple[Optional[int], Optional[int]]:
        """Obtém dimensões em pixels de uma imagem a partir dos dados binários.

        Suporta PNG e JPEG sem dependências externas (leitura do header).

        Args:
            image_data: Dados binários da imagem.
            content_type: Tipo MIME da imagem.

        Returns:
            Tuple (width_px, height_px). (None, None) se não suportado.
        """
        if not image_data:
            return None, None

        if "png" in content_type:
            return self._get_png_dimensions(image_data)
        elif "jpeg" in content_type or "jpg" in content_type:
            return self._get_jpeg_dimensions(image_data)

        # Fallback: tentar detectar pelo header
        if image_data[:8] == b"\x89PNG\r\n\x1a\n":
            return self._get_png_dimensions(image_data)
        elif image_data[:2] == b"\xff\xd8":
            return self._get_jpeg_dimensions(image_data)

        return None, None

    def _get_png_dimensions(self, data: bytes) -> tuple[Optional[int], Optional[int]]:
        """Lê dimensões de um PNG do IHDR chunk.

        PNG format: 8-byte signature + IHDR chunk com width/height em bytes 16-23.
        """
        if len(data) < 24:
            return None, None

        # IHDR: bytes 16-19 = width, 20-23 = height (big-endian)
        width = int.from_bytes(data[16:20], byteorder="big")
        height = int.from_bytes(data[20:24], byteorder="big")
        return width, height

    def _get_jpeg_dimensions(self, data: bytes) -> tuple[Optional[int], Optional[int]]:
        """Lê dimensões de um JPEG buscando o marker SOF0/SOF2.

        Percorre os markers JPEG procurando Start of Frame.
        """
        if len(data) < 4:
            return None, None

        offset = 2  # Skip SOI marker (FFD8)

        while offset < len(data) - 1:
            if data[offset] != 0xFF:
                offset += 1
                continue

            marker = data[offset + 1]

            # SOF markers: C0, C1, C2, C3 (baseline, extended, progressive, lossless)
            if marker in (0xC0, 0xC1, 0xC2, 0xC3):
                if offset + 9 < len(data):
                    height = int.from_bytes(data[offset + 5 : offset + 7], byteorder="big")
                    width = int.from_bytes(data[offset + 7 : offset + 9], byteorder="big")
                    return width, height
                return None, None

            # Skip to next marker
            if offset + 3 < len(data):
                length = int.from_bytes(data[offset + 2 : offset + 4], byteorder="big")
                offset += 2 + length
            else:
                break

        return None, None

    @staticmethod
    def _qn(tag: str) -> str:
        """Constrói um qualified name com namespace.

        Args:
            tag: Tag no formato "prefix:local" (ex: "a:blip").

        Returns:
            Tag com namespace expandido (ex: "{http://...}blip").
        """
        prefix, local = tag.split(":")
        ns = _NSMAP[prefix]
        return f"{{{ns}}}{local}"
