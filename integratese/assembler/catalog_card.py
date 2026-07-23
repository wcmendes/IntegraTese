"""Gerador de ficha catalográfica para teses de doutorado.

Gera automaticamente a ficha catalográfica no formato padrão de
bibliotecas universitárias brasileiras, posicionada no verso da
folha de rosto.

Requirements: 36.1, 36.2, 36.3, 36.4
"""

from __future__ import annotations

from typing import Optional

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from integratese.exceptions import ValidationError
from integratese.models.metadata import Metadata


# Campos obrigatórios para a ficha catalográfica
CATALOG_REQUIRED_FIELDS = ["titulo", "autor", "orientador", "palavras_chave"]


def _format_author_entry(full_name: str) -> str:
    """Formata o nome do autor para entrada catalográfica (sobrenome primeiro).

    Converte "João da Silva" para "Silva, João da".
    Trata partículas de ligação (de, da, do, das, dos, e).

    Args:
        full_name: Nome completo do autor.

    Returns:
        Nome formatado com sobrenome primeiro.
    """
    particles = {"de", "da", "do", "das", "dos", "e", "del", "di"}
    parts = full_name.strip().split()

    if len(parts) <= 1:
        return full_name.strip()

    # Encontrar o último sobrenome (ignorando partículas no final)
    surname_index = len(parts) - 1
    surname = parts[surname_index]

    # Coletar partículas que antecedem o sobrenome
    prefix_parts: list[str] = []
    i = surname_index - 1
    while i >= 0 and parts[i].lower() in particles:
        prefix_parts.insert(0, parts[i])
        i -= 1

    # Primeiros nomes são do início até antes das partículas do sobrenome
    first_names = parts[: i + 1]

    # Montar: Sobrenome, Nomes partículas
    if prefix_parts:
        remaining = first_names + prefix_parts
    else:
        remaining = first_names

    if remaining:
        return f"{surname}, {' '.join(remaining)}"
    return surname


def _format_work_nature(metadata: Metadata) -> str:
    """Formata a natureza do trabalho para a ficha catalográfica.

    Args:
        metadata: Metadados da tese.

    Returns:
        Texto descrevendo a natureza do trabalho.
    """
    if metadata.perfil == "qualificacao":
        nature = "Projeto de qualificação"
    else:
        nature = "Tese (Doutorado)"

    return f"{nature} – {metadata.programa}, {metadata.unidade}, {metadata.ano}."


def _format_title_entry(metadata: Metadata) -> str:
    """Formata título e subtítulo para a ficha catalográfica.

    Args:
        metadata: Metadados da tese.

    Returns:
        Título formatado, com subtítulo se houver.
    """
    title = metadata.titulo
    if metadata.subtitulo:
        title = f"{title}: {metadata.subtitulo}"
    return title


def validate_catalog_metadata(metadata: Metadata) -> list[str]:
    """Valida se os metadados contêm os campos obrigatórios para ficha catalográfica.

    Args:
        metadata: Metadados da tese.

    Returns:
        Lista de campos ausentes. Vazia se todos os campos estão presentes.
    """
    missing: list[str] = []

    if not metadata.titulo or not metadata.titulo.strip():
        missing.append("titulo")
    if not metadata.autor or not metadata.autor.strip():
        missing.append("autor")
    if not metadata.orientador or not metadata.orientador.strip():
        missing.append("orientador")
    if not metadata.palavras_chave:
        missing.append("palavras_chave")

    return missing


def generate_catalog_card(
    doc: Document,
    metadata: Metadata,
    num_pages: Optional[int] = None,
    classification: Optional[str] = None,
) -> None:
    """Gera a ficha catalográfica e a insere no documento.

    A ficha é posicionada no verso da folha de rosto (após quebra de página).
    Formato padrão de bibliotecas universitárias brasileiras.

    Args:
        doc: Documento python-docx onde a ficha será inserida.
        metadata: Metadados da tese.
        num_pages: Número de páginas/folhas do trabalho (opcional).
        classification: Classificação temática CDD (opcional).

    Raises:
        ValidationError: Se campos obrigatórios estão ausentes nos metadados.
    """
    missing = validate_catalog_metadata(metadata)
    if missing:
        missing_str = ", ".join(missing)
        raise ValidationError(
            f"Campos obrigatórios ausentes para ficha catalográfica: {missing_str}",
            severity="error",
            location="Ficha catalográfica",
            suggestion=(
                f"Preencha os campos {missing_str} no arquivo de metadados "
                "para gerar a ficha catalográfica."
            ),
        )

    # Adicionar quebra de página para verso da folha de rosto
    doc.add_page_break()

    # Adicionar espaço superior para centralizar verticalmente
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(0)

    # Criar tabela com borda para a ficha catalográfica
    # A ficha catalográfica é tipicamente apresentada dentro de uma caixa
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Configurar largura da tabela (aproximadamente 12,5 cm)
    table.columns[0].width = Cm(12.5)

    # Obter a célula única
    cell = table.cell(0, 0)
    cell.width = Cm(12.5)

    # Montar conteúdo da ficha catalográfica
    _build_catalog_content(cell, metadata, num_pages, classification)


def _build_catalog_content(
    cell,
    metadata: Metadata,
    num_pages: Optional[int],
    classification: Optional[str],
) -> None:
    """Constrói o conteúdo textual da ficha catalográfica dentro da célula.

    Args:
        cell: Célula da tabela onde o conteúdo será inserido.
        metadata: Metadados da tese.
        num_pages: Número de páginas/folhas.
        classification: Classificação CDD.
    """
    # Limpar parágrafo padrão da célula
    cell.paragraphs[0].clear()

    # Linha 1: Entrada pelo sobrenome do autor
    author_entry = _format_author_entry(metadata.autor)
    _add_catalog_paragraph(cell, author_entry, first=True, indent_first=False)

    # Linha 2: Título / Autor. — Cidade, Ano.
    title_text = _format_title_entry(metadata)
    title_line = (
        f"        {title_text} / {metadata.autor}. "
        f"— {metadata.cidade}, {metadata.ano}."
    )
    _add_catalog_paragraph(cell, title_line)

    # Linha 3: Número de folhas (se fornecido)
    if num_pages:
        pages_line = f"        {num_pages} f."
        _add_catalog_paragraph(cell, pages_line)

    # Linha em branco
    _add_catalog_paragraph(cell, "")

    # Linha 4: Natureza do trabalho
    work_nature = _format_work_nature(metadata)
    _add_catalog_paragraph(cell, f"        {work_nature}")

    # Linha 5: Orientador
    _add_catalog_paragraph(cell, f"        Orientador: {metadata.orientador}.")

    # Linha em branco
    _add_catalog_paragraph(cell, "")

    # Palavras-chave numeradas
    keywords_parts: list[str] = []
    for i, kw in enumerate(metadata.palavras_chave, start=1):
        keywords_parts.append(f"{i}. {kw.capitalize()}")
    keywords_line = "        " + ". ".join(keywords_parts) + "."
    # Adicionar título e orientador nas palavras-chave (padrão brasileiro)
    extra_index = len(metadata.palavras_chave) + 1
    keywords_line += f" {extra_index}. {metadata.orientador}."

    _add_catalog_paragraph(cell, keywords_line)

    # Classificação temática (se fornecida)
    if classification:
        _add_catalog_paragraph(cell, "")
        _add_catalog_paragraph(cell, f"        CDD: {classification}")


def _add_catalog_paragraph(
    cell,
    text: str,
    first: bool = False,
    indent_first: bool = True,
) -> None:
    """Adiciona um parágrafo à célula da ficha catalográfica.

    Args:
        cell: Célula da tabela.
        text: Texto do parágrafo.
        first: Se True, usa o parágrafo existente (primeiro da célula).
        indent_first: Se True, aplica recuo na primeira linha.
    """
    if first:
        paragraph = cell.paragraphs[0]
        paragraph.text = text
    else:
        paragraph = cell.add_paragraph(text)

    # Formatação: fonte Arial 10, espaçamento simples
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.line_spacing = 1.0
    paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    for run in paragraph.runs:
        run.font.name = "Arial"
        run.font.size = Pt(10)

    # Se o texto foi definido diretamente (não via runs), formatar
    if not paragraph.runs and text:
        run = paragraph.clear()
        run = paragraph.add_run(text)
        run.font.name = "Arial"
        run.font.size = Pt(10)
