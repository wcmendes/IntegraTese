"""Carregamento e validação de templates .docx customizados.

Permite que o usuário forneça um arquivo .docx de template base
com estilos personalizados, em vez de usar o template padrão FUCAPE.

Requirements: 44.1, 44.2, 44.3, 44.4
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from docx import Document
from docx.shared import Pt, Cm, Emu

from integratese.models.config import TemplateConfig

logger = logging.getLogger(__name__)

# Estilos obrigatórios que devem existir no template customizado
REQUIRED_HEADING_STYLES = {"Heading 1", "Heading 2", "Heading 3"}


class TemplateValidationError(Exception):
    """Erro de validação do template customizado."""

    def __init__(self, message: str, missing_styles: Optional[list[str]] = None):
        self.missing_styles = missing_styles or []
        super().__init__(message)


def validate_custom_template(template_path: Path) -> list[str]:
    """Valida que o template customizado contém os estilos obrigatórios.

    Verifica a presença de Heading 1, Heading 2 e Heading 3 definidos
    no documento .docx fornecido.

    Args:
        template_path: Caminho para o arquivo .docx do template.

    Returns:
        Lista de erros encontrados. Vazia se o template é válido.

    Raises:
        FileNotFoundError: Se o arquivo não existe.
        TemplateValidationError: Se o template não contém os estilos obrigatórios.
    """
    errors: list[str] = []

    if not template_path.exists():
        errors.append(f"Template não encontrado: {template_path}")
        return errors

    if not template_path.suffix.lower() == ".docx":
        errors.append(
            f"Template deve ser um arquivo .docx, recebido: {template_path.suffix}"
        )
        return errors

    try:
        doc = Document(str(template_path))
    except Exception as e:
        errors.append(f"Erro ao abrir template: {e}")
        return errors

    # Verificar estilos de Heading disponíveis
    available_styles = _get_available_styles(doc)
    missing_styles = REQUIRED_HEADING_STYLES - available_styles

    if missing_styles:
        errors.append(
            f"Template não contém os estilos obrigatórios: "
            f"{', '.join(sorted(missing_styles))}. "
            f"Estilos disponíveis: {', '.join(sorted(available_styles))}"
        )

    return errors


def load_custom_template(template_path: Path) -> TemplateConfig:
    """Carrega um template customizado e extrai suas configurações de estilo.

    Lê o arquivo .docx fornecido e extrai as configurações de margens,
    fontes e espaçamentos definidos para uso pelo assembler.

    Args:
        template_path: Caminho para o arquivo .docx do template.

    Returns:
        TemplateConfig com os valores extraídos do template.

    Raises:
        TemplateValidationError: Se o template não é válido.
        FileNotFoundError: Se o arquivo não existe.
    """
    # Validar primeiro
    errors = validate_custom_template(template_path)
    if errors:
        raise TemplateValidationError(
            f"Template inválido: {'; '.join(errors)}",
            missing_styles=[
                s for s in REQUIRED_HEADING_STYLES
                if s in "; ".join(errors)
            ],
        )

    doc = Document(str(template_path))

    # Extrair configurações de margens
    config = _extract_margins(doc)

    # Extrair configurações de fontes dos estilos
    config = _extract_style_config(doc, config)

    logger.info(
        "Template customizado carregado: %s (margens: %.1f/%.1f/%.1f/%.1f cm, "
        "fonte: %s %spt)",
        template_path.name,
        config.margin_top,
        config.margin_bottom,
        config.margin_left,
        config.margin_right,
        config.body_font,
        config.body_size,
    )

    return config


def _get_available_styles(doc: Document) -> set[str]:
    """Retorna os nomes de estilos de parágrafo disponíveis no documento.

    Args:
        doc: Documento python-docx.

    Returns:
        Conjunto de nomes de estilos encontrados.
    """
    styles = set()
    for style in doc.styles:
        if style.type is not None and style.type.name == "PARAGRAPH":
            styles.add(style.name)
    return styles


def _extract_margins(doc: Document) -> TemplateConfig:
    """Extrai configurações de margem da primeira seção do documento.

    Args:
        doc: Documento python-docx.

    Returns:
        TemplateConfig com margens extraídas.
    """
    config = TemplateConfig()

    if doc.sections:
        section = doc.sections[0]

        if section.top_margin is not None:
            config.margin_top = _emu_to_cm(section.top_margin)
        if section.bottom_margin is not None:
            config.margin_bottom = _emu_to_cm(section.bottom_margin)
        if section.left_margin is not None:
            config.margin_left = _emu_to_cm(section.left_margin)
        if section.right_margin is not None:
            config.margin_right = _emu_to_cm(section.right_margin)

    return config


def _extract_style_config(doc: Document, config: TemplateConfig) -> TemplateConfig:
    """Extrai configurações de fonte e espaçamento dos estilos do documento.

    Tenta extrair:
    - Fonte e tamanho do estilo Normal (corpo do texto)
    - Fonte e tamanho dos estilos Heading 1/2/3

    Args:
        doc: Documento python-docx.
        config: TemplateConfig base a ser atualizada.

    Returns:
        TemplateConfig atualizada com configurações extraídas.
    """
    # Extrair do estilo Normal (corpo)
    normal_style = _find_style(doc, "Normal")
    if normal_style and normal_style.font:
        if normal_style.font.name:
            config.body_font = normal_style.font.name
        if normal_style.font.size:
            config.body_size = normal_style.font.size.pt

    # Extrair do estilo Heading 1 (para headings)
    h1_style = _find_style(doc, "Heading 1")
    if h1_style and h1_style.font:
        if h1_style.font.name:
            config.heading_font = h1_style.font.name
        if h1_style.font.size:
            config.heading_size = h1_style.font.size.pt

    # Tentar extrair espaçamento do parágrafo do estilo Normal
    if normal_style and normal_style.paragraph_format:
        pf = normal_style.paragraph_format
        if pf.space_before is not None:
            config.body_spacing_before = pf.space_before.pt
        if pf.space_after is not None:
            config.body_spacing_after = pf.space_after.pt
        if pf.line_spacing is not None:
            config.body_line_spacing = pf.line_spacing
        if pf.first_line_indent is not None:
            config.body_paragraph_indent = _emu_to_cm(pf.first_line_indent)

    # Extrair espaçamento dos headings
    if h1_style and h1_style.paragraph_format:
        pf = h1_style.paragraph_format
        if pf.space_before is not None:
            config.heading_spacing_before = pf.space_before.pt
        if pf.space_after is not None:
            config.heading_spacing_after = pf.space_after.pt
        if pf.line_spacing is not None:
            config.heading_line_spacing = pf.line_spacing

    return config


def _find_style(doc: Document, style_name: str):
    """Encontra um estilo pelo nome no documento.

    Args:
        doc: Documento python-docx.
        style_name: Nome do estilo a buscar.

    Returns:
        O objeto de estilo encontrado, ou None se não existe.
    """
    try:
        return doc.styles[style_name]
    except KeyError:
        return None


def _emu_to_cm(emu_value) -> float:
    """Converte EMU (English Metric Units) para centímetros.

    Args:
        emu_value: Valor em EMU (int ou Emu).

    Returns:
        Valor em centímetros.
    """
    if emu_value is None:
        return 0.0
    # 1 cm = 360000 EMU
    emu_int = int(emu_value)
    return round(emu_int / 360000.0, 2)
