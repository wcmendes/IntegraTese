"""Tests for integratese.config module."""

from integratese import __version__, __app_name__
from integratese.config import (
    BODY_FONT,
    BODY_FONT_SIZE_PT,
    BODY_LINE_SPACING,
    BODY_PARAGRAPH_INDENT_CM,
    BODY_SPACING_BEFORE_PT,
    BODY_SPACING_AFTER_PT,
    BODY_ALIGNMENT,
    MARGIN_TOP_CM,
    MARGIN_BOTTOM_CM,
    MARGIN_LEFT_CM,
    MARGIN_RIGHT_CM,
    PAGE_WIDTH_CM,
    PAGE_HEIGHT_CM,
    HEADING_FONT,
    HEADING_FONT_SIZE_PT,
    HEADING_SPACING_BEFORE_PT,
    HEADING_SPACING_AFTER_PT,
    HEADING_LINE_SPACING,
    CAPTION_FONT_SIZE_PT,
    BLOCK_QUOTE_INDENT_CM,
    BLOCK_QUOTE_LINE_SPACING,
    BLOCK_QUOTE_MIN_WORDS,
    FOOTNOTE_FONT_SIZE_PT,
    FOOTNOTE_LINE_SPACING,
    REFERENCE_LINE_SPACING,
    REFERENCE_HANGING_INDENT_CM,
    RESUMO_GERAL_MIN_WORDS,
    RESUMO_GERAL_MAX_WORDS,
    RESUMO_ARTIGO_MAX_WORDS,
    MIN_SOURCES,
    MAX_SOURCES,
    LIST_GENERATION_THRESHOLD,
    MAX_BACKUPS,
    MIN_IMAGE_DPI,
    CM_TO_EMU,
    PT_TO_EMU,
    MODE_THESIS,
    MODE_ARTICLE,
    PROFILE_DEFENSE,
    PROFILE_QUALIFICATION,
)


class TestPackageMetadata:
    """Test package-level metadata."""

    def test_version_defined(self):
        assert __version__ == "0.1.0"

    def test_app_name_defined(self):
        assert __app_name__ == "integratese"


class TestPageConstants:
    """Test page dimension constants match FUCAPE template."""

    def test_page_a4_dimensions(self):
        assert PAGE_WIDTH_CM == 21.0
        assert PAGE_HEIGHT_CM == 29.7

    def test_margins(self):
        assert MARGIN_TOP_CM == 3.0
        assert MARGIN_BOTTOM_CM == 2.0
        assert MARGIN_LEFT_CM == 3.0
        assert MARGIN_RIGHT_CM == 2.0


class TestBodyTextConstants:
    """Test body text formatting constants."""

    def test_body_font(self):
        assert BODY_FONT == "Arial"
        assert BODY_FONT_SIZE_PT == 12.0

    def test_body_spacing(self):
        assert BODY_LINE_SPACING == 2.0  # duplo
        assert BODY_PARAGRAPH_INDENT_CM == 1.25
        assert BODY_SPACING_BEFORE_PT == 6.0
        assert BODY_SPACING_AFTER_PT == 6.0

    def test_body_alignment(self):
        assert BODY_ALIGNMENT == "justify"


class TestHeadingConstants:
    """Test heading formatting constants."""

    def test_heading_font(self):
        assert HEADING_FONT == "Arial"
        assert HEADING_FONT_SIZE_PT == 12.0

    def test_heading_spacing(self):
        assert HEADING_SPACING_BEFORE_PT == 24.0
        assert HEADING_SPACING_AFTER_PT == 24.0
        assert HEADING_LINE_SPACING == 1.0


class TestCaptionAndFootnoteConstants:
    """Test caption and footnote sizing."""

    def test_caption_size(self):
        assert CAPTION_FONT_SIZE_PT == 10.0

    def test_footnote(self):
        assert FOOTNOTE_FONT_SIZE_PT == 10.0
        assert FOOTNOTE_LINE_SPACING == 1.0


class TestBlockQuoteConstants:
    """Test block quote formatting constants."""

    def test_block_quote_indent(self):
        assert BLOCK_QUOTE_INDENT_CM == 1.25

    def test_block_quote_spacing(self):
        assert BLOCK_QUOTE_LINE_SPACING == 1.0

    def test_block_quote_threshold(self):
        assert BLOCK_QUOTE_MIN_WORDS == 40


class TestValidationLimits:
    """Test validation threshold constants."""

    def test_resumo_limits(self):
        assert RESUMO_GERAL_MIN_WORDS == 150
        assert RESUMO_GERAL_MAX_WORDS == 500
        assert RESUMO_ARTIGO_MAX_WORDS == 250

    def test_source_limits(self):
        assert MIN_SOURCES == 1
        assert MAX_SOURCES == 10

    def test_list_threshold(self):
        assert LIST_GENERATION_THRESHOLD == 5

    def test_image_dpi(self):
        assert MIN_IMAGE_DPI == 300


class TestConversionConstants:
    """Test unit conversion constants."""

    def test_cm_to_emu(self):
        assert CM_TO_EMU == 914400

    def test_pt_to_emu(self):
        assert PT_TO_EMU == 12700


class TestModeConstants:
    """Test operation mode constants."""

    def test_modes(self):
        assert MODE_THESIS == "tese"
        assert MODE_ARTICLE == "artigo"

    def test_profiles(self):
        assert PROFILE_DEFENSE == "defesa"
        assert PROFILE_QUALIFICATION == "qualificacao"
