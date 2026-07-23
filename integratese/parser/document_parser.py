"""Parser principal de documentos Word (.docx).

Extrai parágrafos, estilos, runs, propriedades e headings de arquivos .docx
usando python-docx para acesso de alto nível e lxml para o XML subjacente.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from typing import Optional

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Emu, Pt

from integratese.config import MAX_SOURCES, MIN_SOURCES
from integratese.exceptions import DocumentParseError
from integratese.models.document import (
    Heading,
    Paragraph,
    ParagraphProperties,
    ParsedDocument,
    Run,
    Style,
)


# Mapeamento de valores de alinhamento do python-docx para strings
_ALIGNMENT_MAP = {
    WD_ALIGN_PARAGRAPH.LEFT: "left",
    WD_ALIGN_PARAGRAPH.CENTER: "center",
    WD_ALIGN_PARAGRAPH.RIGHT: "right",
    WD_ALIGN_PARAGRAPH.JUSTIFY: "justify",
    None: "left",  # default quando não especificado
}

# Regex para detectar estilos de heading (Heading 1, Heading 2, etc.)
_HEADING_PATTERN = re.compile(r"^Heading\s+(\d+)$", re.IGNORECASE)

# Conversão de twips para pt (1 pt = 20 twips)
_TWIPS_TO_PT = 20.0

# Conversão de EMU para cm (1 cm = 914400 EMU)
_EMU_TO_CM = 914400.0


class DocumentParser:
    """Parser de documentos Word (.docx).

    Responsável pela leitura e extração estruturada de arquivos .docx,
    incluindo validação de formato, tratamento de arquivos corrompidos
    e extração de parágrafos com estilos, runs e propriedades.
    """

    def parse(self, path: Path) -> ParsedDocument:
        """Parse um arquivo .docx e retorna um ParsedDocument.

        Args:
            path: Caminho para o arquivo .docx.

        Returns:
            ParsedDocument com parágrafos, estilos, headings extraídos.

        Raises:
            DocumentParseError: Se o arquivo não é .docx, não existe,
                ou está corrompido.
        """
        self._validate_path(path)
        doc = self._open_document(path)
        paragraphs = self._extract_paragraphs(doc)
        headings = self._detect_headings(paragraphs)
        styles = self._extract_styles(doc)

        return ParsedDocument(
            path=path,
            paragraphs=paragraphs,
            headings=headings,
            styles=styles,
        )

    def parse_multiple(self, paths: list[Path]) -> list[ParsedDocument]:
        """Parse múltiplos arquivos .docx.

        Valida a quantidade de documentos (1-10) e processa cada um,
        reportando erros individuais sem interromper o processamento.

        Args:
            paths: Lista de caminhos para arquivos .docx.

        Returns:
            Lista de ParsedDocuments dos arquivos processados com sucesso.

        Raises:
            DocumentParseError: Se nenhum arquivo é fornecido ou se
                a quantidade excede o máximo permitido.
        """
        if not paths:
            raise DocumentParseError(
                "Nenhum arquivo fonte fornecido.",
                severity="fatal",
                suggestion="Forneça pelo menos 1 arquivo .docx como entrada.",
            )

        if len(paths) > MAX_SOURCES:
            raise DocumentParseError(
                f"Número de arquivos ({len(paths)}) excede o máximo permitido ({MAX_SOURCES}).",
                severity="fatal",
                suggestion=f"Forneça no máximo {MAX_SOURCES} arquivos .docx por execução.",
            )

        results: list[ParsedDocument] = []
        errors: list[str] = []

        for p in paths:
            try:
                parsed = self.parse(p)
                results.append(parsed)
            except DocumentParseError as e:
                errors.append(f"{p.name}: {e}")

        if not results and errors:
            raise DocumentParseError(
                f"Nenhum arquivo fonte válido. Erros: {'; '.join(errors)}",
                severity="fatal",
                suggestion="Verifique se os arquivos são .docx válidos.",
            )

        return results

    def _validate_path(self, path: Path) -> None:
        """Valida que o arquivo existe e tem extensão .docx.

        Args:
            path: Caminho do arquivo a validar.

        Raises:
            DocumentParseError: Se o arquivo não existe ou não é .docx.
        """
        if not path.exists():
            raise DocumentParseError(
                f"Arquivo não encontrado: {path}",
                severity="error",
                location=str(path),
                suggestion="Verifique se o caminho está correto.",
            )

        if path.suffix.lower() != ".docx":
            raise DocumentParseError(
                f"Formato inválido: '{path.suffix}'. Apenas arquivos .docx são aceitos.",
                severity="error",
                location=str(path),
                suggestion=f"Converta o arquivo '{path.name}' para o formato .docx antes de processá-lo.",
            )

    def _open_document(self, path: Path) -> Document:
        """Abre um arquivo .docx com tratamento de corrupção.

        Args:
            path: Caminho do arquivo .docx.

        Returns:
            Objeto Document do python-docx.

        Raises:
            DocumentParseError: Se o arquivo está corrompido ou não pode ser lido.
        """
        # Verificar se é um ZIP válido (docx é um arquivo ZIP)
        if not zipfile.is_zipfile(path):
            raise DocumentParseError(
                f"Arquivo corrompido ou não é um .docx válido: {path.name}",
                severity="error",
                location=str(path),
                suggestion="O arquivo pode estar corrompido. Tente abri-lo no Microsoft Word para verificar.",
            )

        try:
            return Document(str(path))
        except Exception as e:
            raise DocumentParseError(
                f"Erro ao abrir documento '{path.name}': {e}",
                severity="error",
                location=str(path),
                suggestion="O arquivo pode estar corrompido. Tente abri-lo no Microsoft Word para verificar.",
            ) from e

    def _extract_paragraphs(self, doc: Document) -> list[Paragraph]:
        """Extrai todos os parágrafos do documento com runs e propriedades.

        Args:
            doc: Objeto Document do python-docx.

        Returns:
            Lista de objetos Paragraph com texto, estilo, runs e propriedades.
        """
        paragraphs: list[Paragraph] = []

        for para in doc.paragraphs:
            runs = self._extract_runs(para)
            properties = self._extract_paragraph_properties(para)
            style_name = para.style.name if para.style else "Normal"

            paragraphs.append(
                Paragraph(
                    text=para.text,
                    style_name=style_name,
                    runs=runs,
                    xml_element=para._element,
                    properties=properties,
                )
            )

        return paragraphs

    def _extract_runs(self, para) -> list[Run]:
        """Extrai runs de um parágrafo com formatação.

        Args:
            para: Parágrafo do python-docx.

        Returns:
            Lista de objetos Run com texto, bold, italic, fonte e tamanho.
        """
        runs: list[Run] = []

        for run in para.runs:
            font = run.font
            font_name = font.name if font.name else None
            font_size = font.size.pt if font.size else None

            runs.append(
                Run(
                    text=run.text,
                    bold=bool(run.bold),
                    italic=bool(run.italic),
                    font_name=font_name,
                    font_size=font_size,
                    xml_element=run._element,
                )
            )

        return runs

    def _extract_paragraph_properties(self, para) -> ParagraphProperties:
        """Extrai propriedades de formatação de um parágrafo.

        Args:
            para: Parágrafo do python-docx.

        Returns:
            Objeto ParagraphProperties com alinhamento, espaçamento e recuos.
        """
        pf = para.paragraph_format

        # Alinhamento
        alignment = _ALIGNMENT_MAP.get(pf.alignment, "left")

        # Espaçamento antes e depois (em pt)
        spacing_before = self._spacing_to_pt(pf.space_before)
        spacing_after = self._spacing_to_pt(pf.space_after)

        # Espaçamento entre linhas
        line_spacing = self._get_line_spacing(pf)

        # Recuos
        first_line_indent = self._length_to_cm(pf.first_line_indent)
        left_indent = self._length_to_cm(pf.left_indent)

        return ParagraphProperties(
            alignment=alignment,
            spacing_before=spacing_before,
            spacing_after=spacing_after,
            line_spacing=line_spacing,
            first_line_indent=first_line_indent,
            left_indent=left_indent,
        )

    def _detect_headings(self, paragraphs: list[Paragraph]) -> list[Heading]:
        """Detecta headings a partir dos nomes de estilo dos parágrafos.

        Args:
            paragraphs: Lista de parágrafos já extraídos.

        Returns:
            Lista de objetos Heading com texto, nível, índice e estilo.
        """
        headings: list[Heading] = []

        for index, para in enumerate(paragraphs):
            match = _HEADING_PATTERN.match(para.style_name)
            if match:
                level = int(match.group(1))
                if 1 <= level <= 4:
                    headings.append(
                        Heading(
                            text=para.text,
                            level=level,
                            paragraph_index=index,
                            style_name=para.style_name,
                        )
                    )

        return headings

    def _extract_styles(self, doc: Document) -> dict[str, Style]:
        """Extrai estilos definidos no documento.

        Args:
            doc: Objeto Document do python-docx.

        Returns:
            Dicionário de estilos {nome: Style}.
        """
        styles: dict[str, Style] = {}

        for style in doc.styles:
            if style.type.name == "PARAGRAPH":
                font = style.font if hasattr(style, "font") else None
                style_obj = Style(
                    name=style.name,
                    font_name=font.name if font and font.name else None,
                    font_size=font.size.pt if font and font.size else None,
                    bold=font.bold if font else None,
                    italic=font.italic if font else None,
                )
                styles[style.name] = style_obj

        return styles

    @staticmethod
    def _spacing_to_pt(spacing) -> float:
        """Converte espaçamento (Length ou None) para pontos.

        Args:
            spacing: Valor de espaçamento do python-docx (Length ou None).

        Returns:
            Valor em pontos (float). Retorna 0.0 se None.
        """
        if spacing is None:
            return 0.0
        return spacing.pt

    @staticmethod
    def _get_line_spacing(pf) -> float:
        """Extrai o multiplicador de espaçamento entre linhas.

        Args:
            pf: ParagraphFormat do python-docx.

        Returns:
            Multiplicador de espaçamento (1.0 = simples, 2.0 = duplo).
            Retorna 1.0 como default.
        """
        if pf.line_spacing is None:
            return 1.0

        # Se line_spacing_rule indica multiplicador
        if pf.line_spacing_rule is not None:
            from docx.enum.text import WD_LINE_SPACING

            if pf.line_spacing_rule in (
                WD_LINE_SPACING.MULTIPLE,
                WD_LINE_SPACING.SINGLE,
                WD_LINE_SPACING.DOUBLE,
                WD_LINE_SPACING.ONE_POINT_FIVE,
            ):
                return float(pf.line_spacing)

        # Fallback: se é um float, assumir multiplicador
        if isinstance(pf.line_spacing, (int, float)):
            return float(pf.line_spacing)

        # Se é um Length (pt), converter para multiplicador aproximado
        # (12pt font * multiplicador = line_spacing em pt)
        try:
            return pf.line_spacing.pt / 12.0
        except (AttributeError, TypeError):
            return 1.0

    @staticmethod
    def _length_to_cm(length) -> Optional[float]:
        """Converte Length para centímetros.

        Args:
            length: Valor Length do python-docx ou None.

        Returns:
            Valor em centímetros ou None se não especificado.
        """
        if length is None:
            return None
        return length.cm
