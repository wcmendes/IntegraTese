"""Constantes e configurações padrão do IntegraTese conforme template FUCAPE."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final


# ---------------------------------------------------------------------------
# Constantes de página (cm)
# ---------------------------------------------------------------------------
PAGE_WIDTH_CM: Final[float] = 21.0  # A4
PAGE_HEIGHT_CM: Final[float] = 29.7  # A4

MARGIN_TOP_CM: Final[float] = 3.0
MARGIN_BOTTOM_CM: Final[float] = 2.0
MARGIN_LEFT_CM: Final[float] = 3.0
MARGIN_RIGHT_CM: Final[float] = 2.0

# ---------------------------------------------------------------------------
# Constantes de fonte
# ---------------------------------------------------------------------------
BODY_FONT: Final[str] = "Arial"
BODY_FONT_SIZE_PT: Final[float] = 12.0
CAPTION_FONT_SIZE_PT: Final[float] = 10.0
FOOTNOTE_FONT_SIZE_PT: Final[float] = 10.0

# ---------------------------------------------------------------------------
# Espaçamento de corpo de texto
# ---------------------------------------------------------------------------
BODY_LINE_SPACING: Final[float] = 2.0  # duplo
BODY_PARAGRAPH_INDENT_CM: Final[float] = 1.25
BODY_SPACING_BEFORE_PT: Final[float] = 6.0
BODY_SPACING_AFTER_PT: Final[float] = 6.0
BODY_ALIGNMENT: Final[str] = "justify"

# ---------------------------------------------------------------------------
# Espaçamento de títulos (headings)
# ---------------------------------------------------------------------------
HEADING_FONT: Final[str] = "Arial"
HEADING_FONT_SIZE_PT: Final[float] = 12.0
HEADING_SPACING_BEFORE_PT: Final[float] = 24.0
HEADING_SPACING_AFTER_PT: Final[float] = 24.0
HEADING_LINE_SPACING: Final[float] = 1.0  # simples

# ---------------------------------------------------------------------------
# Citação em bloco
# ---------------------------------------------------------------------------
BLOCK_QUOTE_INDENT_CM: Final[float] = 1.25
BLOCK_QUOTE_LINE_SPACING: Final[float] = 1.0
BLOCK_QUOTE_MIN_WORDS: Final[int] = 40

# ---------------------------------------------------------------------------
# Notas de rodapé
# ---------------------------------------------------------------------------
FOOTNOTE_LINE_SPACING: Final[float] = 1.0

# ---------------------------------------------------------------------------
# Referências
# ---------------------------------------------------------------------------
REFERENCE_LINE_SPACING: Final[float] = 1.0
REFERENCE_HANGING_INDENT_CM: Final[float] = 1.25

# ---------------------------------------------------------------------------
# Limites de validação
# ---------------------------------------------------------------------------
RESUMO_GERAL_MIN_WORDS: Final[int] = 150
RESUMO_GERAL_MAX_WORDS: Final[int] = 500
RESUMO_ARTIGO_MAX_WORDS: Final[int] = 250
MIN_SOURCES: Final[int] = 1
MAX_SOURCES: Final[int] = 10
LIST_GENERATION_THRESHOLD: Final[int] = 5  # mínimo de itens para gerar lista

# ---------------------------------------------------------------------------
# Backup
# ---------------------------------------------------------------------------
MAX_BACKUPS: Final[int] = 5

# ---------------------------------------------------------------------------
# Histórico
# ---------------------------------------------------------------------------
MAX_HISTORY_ENTRIES: Final[int] = 50
HISTORY_FILENAME: Final[str] = ".integrador_historico.json"

# ---------------------------------------------------------------------------
# Imagens
# ---------------------------------------------------------------------------
MIN_IMAGE_DPI: Final[int] = 300

# ---------------------------------------------------------------------------
# URL checker
# ---------------------------------------------------------------------------
URL_CHECK_TIMEOUT_SECONDS: Final[int] = 10

# ---------------------------------------------------------------------------
# Dedicatória e Epígrafe (posicionamento em cm)
# ---------------------------------------------------------------------------
DEDICATORIA_TOP_MARGIN_CM: Final[float] = 15.0
DEDICATORIA_LEFT_INDENT_CM: Final[float] = 10.0
EPIGRAFE_BOTTOM_MARGIN_CM: Final[float] = 2.0
EPIGRAFE_LEFT_INDENT_CM: Final[float] = 7.0

# ---------------------------------------------------------------------------
# Conversão de unidades
# ---------------------------------------------------------------------------
CM_TO_EMU: Final[int] = 914400  # 1 cm = 914400 EMU (English Metric Units)
PT_TO_EMU: Final[int] = 12700  # 1 pt = 12700 EMU
CM_TO_TWIPS: Final[int] = 567  # 1 cm ≈ 567 twips
PT_TO_TWIPS: Final[int] = 20  # 1 pt = 20 twips
INCH_TO_CM: Final[float] = 2.54

# ---------------------------------------------------------------------------
# Caminhos padrão
# ---------------------------------------------------------------------------
DEFAULT_OUTPUT_FILENAME: Final[str] = "tese_final.docx"
DEFAULT_LOG_DIR: Final[str] = ".integratese_logs"
RESOURCES_DIR: Final[Path] = Path(__file__).parent / "resources"

# ---------------------------------------------------------------------------
# Modos de operação
# ---------------------------------------------------------------------------
MODE_THESIS: Final[str] = "tese"
MODE_ARTICLE: Final[str] = "artigo"
MODE_DRY_RUN: Final[str] = "dry_run"
MODE_PREVIEW: Final[str] = "preview"

# ---------------------------------------------------------------------------
# Perfis de formatação
# ---------------------------------------------------------------------------
PROFILE_DEFENSE: Final[str] = "defesa"
PROFILE_QUALIFICATION: Final[str] = "qualificacao"

# ---------------------------------------------------------------------------
# Artigo isolado — espaçamento específico
# ---------------------------------------------------------------------------
ARTICLE_MODE_LINE_SPACING: Final[float] = 1.0  # simples
ARTICLE_MODE_SPACING_BEFORE_PT: Final[float] = 0.0
ARTICLE_MODE_SPACING_AFTER_PT: Final[float] = 0.0
