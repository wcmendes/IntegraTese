"""Testes para carregamento de template customizado (Task 17.3).

Verifica validação de templates customizados, extração de estilos e
tratamento de erros quando o template é inválido.

Requirements: 44.1, 44.2, 44.3, 44.4
"""

from __future__ import annotations

from pathlib import Path

import pytest
from docx import Document
from docx.shared import Pt, Cm

from integratese.assembler.template_loader import (
    TemplateValidationError,
    load_custom_template,
    validate_custom_template,
)
from integratese.models.config import TemplateConfig


@pytest.fixture
def valid_template(tmp_path) -> Path:
    """Cria um template .docx válido com Heading 1/2/3."""
    doc = Document()

    # Configurar margens customizadas
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3.5)
        section.right_margin = Cm(2.5)

    # Configurar estilo Normal
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Times New Roman"
    normal_style.font.size = Pt(11)

    # Configurar Heading 1
    h1 = doc.styles["Heading 1"]
    h1.font.name = "Times New Roman"
    h1.font.size = Pt(14)

    # Configurar Heading 2
    h2 = doc.styles["Heading 2"]
    h2.font.name = "Times New Roman"
    h2.font.size = Pt(12)

    # Heading 3 já existe por padrão no python-docx

    # Adicionar conteúdo para não ficar vazio
    doc.add_paragraph("Template Test", style="Heading 1")
    doc.add_paragraph("Sub-section", style="Heading 2")
    doc.add_paragraph("Sub-sub-section", style="Heading 3")
    doc.add_paragraph("Body text content.")

    path = tmp_path / "custom_template.docx"
    doc.save(str(path))
    return path


@pytest.fixture
def template_without_headings(tmp_path) -> Path:
    """Cria um template .docx sem os estilos de Heading necessários."""
    doc = Document()
    # Apenas texto normal, sem headings utilizados
    # (python-docx inclui todos estilos padrão, mas vamos testar
    # que a validação funciona com o arquivo)
    doc.add_paragraph("Only plain text here.")
    path = tmp_path / "no_headings.docx"
    doc.save(str(path))
    return path


class TestValidateCustomTemplate:
    """Testes de validação de template."""

    def test_valid_template_no_errors(self, valid_template):
        """Verifica que template válido não retorna erros."""
        errors = validate_custom_template(valid_template)
        assert errors == []

    def test_nonexistent_file_returns_error(self, tmp_path):
        """Verifica que arquivo inexistente retorna erro."""
        path = tmp_path / "nao_existe.docx"
        errors = validate_custom_template(path)
        assert len(errors) == 1
        assert "não encontrado" in errors[0]

    def test_non_docx_file_returns_error(self, tmp_path):
        """Verifica que arquivo não-.docx retorna erro."""
        path = tmp_path / "template.pdf"
        path.write_text("fake pdf content")
        errors = validate_custom_template(path)
        assert len(errors) == 1
        assert ".docx" in errors[0]

    def test_corrupted_file_returns_error(self, tmp_path):
        """Verifica que arquivo corrompido retorna erro."""
        path = tmp_path / "corrupted.docx"
        path.write_bytes(b"not a real docx file")
        errors = validate_custom_template(path)
        assert len(errors) == 1
        assert "Erro ao abrir" in errors[0]


class TestLoadCustomTemplate:
    """Testes de carregamento de template."""

    def test_extracts_margins(self, valid_template):
        """Verifica que margens são extraídas corretamente."""
        config = load_custom_template(valid_template)
        # Template tem margens 2.5/2.5/3.5/2.5
        assert abs(config.margin_top - 2.5) < 0.1
        assert abs(config.margin_bottom - 2.5) < 0.1
        assert abs(config.margin_left - 3.5) < 0.1
        assert abs(config.margin_right - 2.5) < 0.1

    def test_extracts_body_font(self, valid_template):
        """Verifica que fonte do corpo é extraída."""
        config = load_custom_template(valid_template)
        assert config.body_font == "Times New Roman"

    def test_extracts_body_size(self, valid_template):
        """Verifica que tamanho da fonte do corpo é extraído."""
        config = load_custom_template(valid_template)
        assert config.body_size == 11.0

    def test_extracts_heading_font(self, valid_template):
        """Verifica que fonte dos headings é extraída."""
        config = load_custom_template(valid_template)
        assert config.heading_font == "Times New Roman"

    def test_returns_template_config_instance(self, valid_template):
        """Verifica que retorna uma instância de TemplateConfig."""
        config = load_custom_template(valid_template)
        assert isinstance(config, TemplateConfig)

    def test_raises_error_for_nonexistent_file(self, tmp_path):
        """Verifica que levanta exceção para arquivo inexistente."""
        path = tmp_path / "nao_existe.docx"
        with pytest.raises(TemplateValidationError):
            load_custom_template(path)

    def test_raises_error_for_corrupted_file(self, tmp_path):
        """Verifica que levanta exceção para arquivo corrompido."""
        path = tmp_path / "corrupted.docx"
        path.write_bytes(b"not a real docx")
        with pytest.raises(TemplateValidationError):
            load_custom_template(path)


class TestDefaultTemplate:
    """Testes para o template padrão FUCAPE."""

    def test_default_config_values(self):
        """Verifica que TemplateConfig padrão tem valores FUCAPE."""
        config = TemplateConfig()
        assert config.body_font == "Arial"
        assert config.body_size == 12.0
        assert config.margin_top == 3.0
        assert config.margin_bottom == 2.0
        assert config.margin_left == 3.0
        assert config.margin_right == 2.0
        assert config.heading_font == "Arial"
        assert config.heading_size == 12.0

    def test_fucape_template_file_exists(self):
        """Verifica que o arquivo fucape_template.docx existe nos recursos."""
        from integratese.resources import FUCAPE_TEMPLATE_PATH
        assert FUCAPE_TEMPLATE_PATH.exists()

    def test_fucape_template_is_valid(self):
        """Verifica que o template FUCAPE embutido passa na validação."""
        from integratese.resources import FUCAPE_TEMPLATE_PATH
        errors = validate_custom_template(FUCAPE_TEMPLATE_PATH)
        assert errors == []
