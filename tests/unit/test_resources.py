"""Testes para recursos embutidos (Task 17.5).

Verifica que os arquivos de recursos existem, são válidos e podem ser carregados.

Requirements: 21.4, 48.2
"""

from __future__ import annotations

import json

import pytest
import yaml

from integratese.resources import (
    FOREIGN_WORDS_PATH,
    FUCAPE_TEMPLATE_PATH,
    METADATA_TEMPLATE_PATH,
    RESOURCES_DIR,
)


class TestForeignWordsJson:
    """Testes para foreign_words.json."""

    def test_file_exists(self):
        """Verifica que o arquivo existe."""
        assert FOREIGN_WORDS_PATH.exists()

    def test_file_is_valid_json(self):
        """Verifica que o arquivo é JSON válido."""
        data = json.loads(FOREIGN_WORDS_PATH.read_text(encoding="utf-8"))
        assert isinstance(data, dict)

    def test_has_description(self):
        """Verifica que contém campo de descrição."""
        data = json.loads(FOREIGN_WORDS_PATH.read_text(encoding="utf-8"))
        assert "description" in data
        assert len(data["description"]) > 10

    def test_has_terms_by_language(self):
        """Verifica que contém termos organizados por idioma."""
        data = json.loads(FOREIGN_WORDS_PATH.read_text(encoding="utf-8"))
        assert "terms" in data
        terms = data["terms"]
        assert "latin" in terms
        assert "english" in terms

    def test_latin_terms_include_common_academic_terms(self):
        """Verifica presença de termos latinos comuns em teses."""
        data = json.loads(FOREIGN_WORDS_PATH.read_text(encoding="utf-8"))
        latin_terms = data["terms"]["latin"]
        expected = ["et al.", "a priori", "in vitro", "ad hoc", "per se"]
        for term in expected:
            assert term in latin_terms, f"Termo '{term}' ausente no dicionário"

    def test_english_terms_include_common_academic_terms(self):
        """Verifica presença de termos ingleses comuns em teses."""
        data = json.loads(FOREIGN_WORDS_PATH.read_text(encoding="utf-8"))
        english_terms = data["terms"]["english"]
        expected = ["stakeholders", "framework", "feedback", "benchmarking", "software"]
        for term in expected:
            assert term in english_terms, f"Termo '{term}' ausente no dicionário"

    def test_terms_are_non_empty_lists(self):
        """Verifica que cada categoria tem ao menos um termo."""
        data = json.loads(FOREIGN_WORDS_PATH.read_text(encoding="utf-8"))
        for category, terms in data["terms"].items():
            assert isinstance(terms, list), f"'{category}' não é lista"
            assert len(terms) > 0, f"'{category}' está vazio"

    def test_has_version_field(self):
        """Verifica que contém campo de versão."""
        data = json.loads(FOREIGN_WORDS_PATH.read_text(encoding="utf-8"))
        assert "version" in data


class TestMetadataTemplate:
    """Testes para metadata_template.yaml."""

    def test_file_exists(self):
        """Verifica que o arquivo existe."""
        assert METADATA_TEMPLATE_PATH.exists()

    def test_file_is_valid_yaml(self):
        """Verifica que o arquivo é YAML válido."""
        data = yaml.safe_load(METADATA_TEMPLATE_PATH.read_text(encoding="utf-8"))
        assert isinstance(data, dict)

    def test_has_all_required_fields(self):
        """Verifica que contém todos os campos obrigatórios."""
        data = yaml.safe_load(METADATA_TEMPLATE_PATH.read_text(encoding="utf-8"))
        required_fields = ["autor", "titulo", "orientador", "programa",
                          "unidade", "cidade", "ano"]
        for field in required_fields:
            assert field in data, f"Campo obrigatório '{field}' ausente no template"

    def test_has_banca_structure(self):
        """Verifica que contém estrutura de banca."""
        data = yaml.safe_load(METADATA_TEMPLATE_PATH.read_text(encoding="utf-8"))
        assert "banca" in data
        assert isinstance(data["banca"], list)
        assert len(data["banca"]) >= 2
        member = data["banca"][0]
        assert "nome" in member
        assert "titulacao" in member
        assert "instituicao" in member

    def test_has_resumo_and_abstract(self):
        """Verifica que contém resumo e abstract."""
        data = yaml.safe_load(METADATA_TEMPLATE_PATH.read_text(encoding="utf-8"))
        assert "resumo" in data
        assert "abstract" in data
        assert "palavras_chave" in data
        assert "keywords" in data

    def test_has_optional_configuration_fields(self):
        """Verifica presença de campos opcionais de configuração."""
        data = yaml.safe_load(METADATA_TEMPLATE_PATH.read_text(encoding="utf-8"))
        assert "perfil" in data
        assert "num_artigos" in data
        assert data["perfil"] in ("defesa", "qualificacao")

    def test_default_perfil_is_defesa(self):
        """Verifica que perfil padrão no template é 'defesa'."""
        data = yaml.safe_load(METADATA_TEMPLATE_PATH.read_text(encoding="utf-8"))
        assert data["perfil"] == "defesa"

    def test_num_artigos_default_is_3(self):
        """Verifica que número padrão de artigos é 3."""
        data = yaml.safe_load(METADATA_TEMPLATE_PATH.read_text(encoding="utf-8"))
        assert data["num_artigos"] == 3


class TestFucapeTemplate:
    """Testes para fucape_template.docx."""

    def test_file_exists(self):
        """Verifica que o arquivo existe."""
        assert FUCAPE_TEMPLATE_PATH.exists()

    def test_file_is_valid_docx(self):
        """Verifica que o arquivo é um .docx válido."""
        from docx import Document
        doc = Document(str(FUCAPE_TEMPLATE_PATH))
        assert doc is not None
        assert len(doc.paragraphs) > 0

    def test_template_has_heading_styles(self):
        """Verifica que o template contém estilos Heading 1/2/3."""
        from docx import Document
        doc = Document(str(FUCAPE_TEMPLATE_PATH))
        style_names = {s.name for s in doc.styles}
        assert "Heading 1" in style_names
        assert "Heading 2" in style_names
        assert "Heading 3" in style_names

    def test_template_has_correct_margins(self):
        """Verifica que o template tem margens FUCAPE."""
        from docx import Document
        from docx.shared import Cm
        doc = Document(str(FUCAPE_TEMPLATE_PATH))
        section = doc.sections[0]
        # Tolerância de 1000 EMU (~0.03 cm)
        assert abs(section.top_margin - Cm(3.0)) < 1000
        assert abs(section.bottom_margin - Cm(2.0)) < 1000
        assert abs(section.left_margin - Cm(3.0)) < 1000
        assert abs(section.right_margin - Cm(2.0)) < 1000

    def test_template_normal_style_is_arial(self):
        """Verifica que o estilo Normal usa Arial."""
        from docx import Document
        doc = Document(str(FUCAPE_TEMPLATE_PATH))
        normal_style = doc.styles["Normal"]
        assert normal_style.font.name == "Arial"


class TestResourcesDir:
    """Testes para o diretório de recursos."""

    def test_resources_dir_exists(self):
        """Verifica que o diretório de recursos existe."""
        assert RESOURCES_DIR.exists()
        assert RESOURCES_DIR.is_dir()

    def test_all_expected_files_present(self):
        """Verifica que todos os arquivos esperados existem."""
        expected_files = [
            "foreign_words.json",
            "metadata_template.yaml",
            "fucape_template.docx",
            "__init__.py",
        ]
        for filename in expected_files:
            filepath = RESOURCES_DIR / filename
            assert filepath.exists(), f"Arquivo '{filename}' ausente em resources/"
