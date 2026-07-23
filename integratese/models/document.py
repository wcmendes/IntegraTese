"""Modelos de representação interna de documentos Word (.docx).

Contém as dataclasses que representam parágrafos, runs, headings,
campos Zotero, imagens, equações, notas de rodapé, seções e conteúdo
de artigos extraídos dos documentos fonte.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Optional


@dataclass
class Run:
    """Representa um trecho contínuo de texto com formatação uniforme dentro de um parágrafo.

    Corresponde ao elemento <w:r> no XML do documento Word.
    """

    text: str
    bold: bool
    italic: bool
    font_name: Optional[str]
    font_size: Optional[float]  # em pt
    xml_element: Any  # lxml.etree.Element — referência ao XML original


@dataclass
class ParagraphProperties:
    """Propriedades de formatação de um parágrafo.

    Armazena alinhamento, espaçamento e recuos conforme extraídos
    do documento Word.
    """

    alignment: Literal["left", "center", "right", "justify"]
    spacing_before: float  # em pt
    spacing_after: float  # em pt
    line_spacing: float  # multiplicador (1.0 = simples, 2.0 = duplo)
    first_line_indent: Optional[float] = None  # em cm
    left_indent: Optional[float] = None  # em cm


@dataclass
class Paragraph:
    """Representa um parágrafo completo do documento Word.

    Inclui o texto agregado, estilo aplicado, lista de runs com
    formatação individual e referência ao elemento XML original.
    """

    text: str
    style_name: str
    runs: list[Run]
    xml_element: Any  # lxml.etree.Element — referência ao XML original
    properties: ParagraphProperties


@dataclass
class Heading:
    """Representa um título/heading detectado no documento.

    Armazena o texto, nível hierárquico (1-4), índice do parágrafo
    correspondente e o nome do estilo Word utilizado.
    """

    text: str
    level: int  # 1-4
    paragraph_index: int
    style_name: str


@dataclass
class ZoteroField:
    """Representa um campo de citação ou bibliografia do Zotero embutido no documento.

    Preserva a estrutura XML completa para permitir transferência
    entre documentos sem perda de funcionalidade.
    """

    field_type: Literal["citation", "bibliography"]
    code: str  # Conteúdo do campo instrText
    result: str  # Texto visível da citação
    xml_element: Any  # lxml.etree.Element — elemento XML completo do campo
    paragraph_index: int
    source_document: Path


@dataclass
class EmbeddedImage:
    """Representa uma imagem embutida no documento Word.

    Armazena os dados binários da imagem, dimensões em EMU
    (English Metric Units), resolução DPI e metadados associados.
    """

    rel_id: str
    content_type: str  # image/png, image/jpeg, etc.
    data: bytes
    width_emu: int  # English Metric Units
    height_emu: int
    dpi_x: Optional[int]
    dpi_y: Optional[int]
    paragraph_index: int
    description: Optional[str] = None


@dataclass
class Equation:
    """Representa uma equação ou fórmula matemática no documento.

    Suporta equações OMML (Office Math Markup Language), OLE
    (Object Linking and Embedding) e MathType.
    """

    equation_type: Literal["omml", "ole", "mathtype"]
    xml_element: Any  # lxml.etree.Element
    paragraph_index: int
    number: Optional[str] = None  # Numeração "(1)", "(2)", etc.


@dataclass
class Footnote:
    """Representa uma nota de rodapé do documento.

    Armazena o ID, texto completo, runs formatados e o índice
    do parágrafo que contém a referência à nota.
    """

    footnote_id: int
    text: str
    runs: list[Run]
    reference_paragraph_index: int


@dataclass
class Section:
    """Representa uma seção hierárquica do documento.

    Pode conter subseções aninhadas, formando a árvore de
    estrutura do documento.
    """

    title: str
    level: int
    paragraphs: list[Paragraph]
    subsections: list[Section]
    start_index: int
    end_index: int


@dataclass
class Style:
    """Representa um estilo de parágrafo do documento Word.

    Armazena o nome e as propriedades de formatação associadas.
    """

    name: str
    font_name: Optional[str] = None
    font_size: Optional[float] = None
    bold: Optional[bool] = None
    italic: Optional[bool] = None
    alignment: Optional[str] = None


@dataclass
class ParsedDocument:
    """Representa um documento Word (.docx) completamente parsed.

    Agrupa todos os elementos extraídos do documento: parágrafos,
    campos Zotero, imagens, equações, notas de rodapé, estilos
    detectados e headings.
    """

    path: Path
    paragraphs: list[Paragraph]
    zotero_fields: list[ZoteroField] = field(default_factory=list)
    images: list[EmbeddedImage] = field(default_factory=list)
    equations: list[Equation] = field(default_factory=list)
    footnotes: list[Footnote] = field(default_factory=list)
    styles: dict[str, Style] = field(default_factory=dict)
    headings: list[Heading] = field(default_factory=list)


@dataclass
class ArticleContent:
    """Representa o conteúdo completo de um artigo acadêmico extraído.

    Agrupa todas as seções, referências, elementos gráficos,
    equações, notas e campos Zotero de um artigo individual.
    """

    title: str
    resumo: Optional[str] = None
    palavras_chave: Optional[list[str]] = None
    sections: list[Section] = field(default_factory=list)
    references: list[Paragraph] = field(default_factory=list)
    appendices: list[Section] = field(default_factory=list)
    annexes: list[Section] = field(default_factory=list)
    figures: list[EmbeddedImage] = field(default_factory=list)
    tables: list[Paragraph] = field(default_factory=list)  # Placeholder — Table model TBD
    equations: list[Equation] = field(default_factory=list)
    footnotes: list[Footnote] = field(default_factory=list)
    zotero_fields: list[ZoteroField] = field(default_factory=list)
