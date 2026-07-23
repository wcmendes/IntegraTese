"""Testes unitários para o módulo de carregamento de metadados.

Testa:
- Carregamento de arquivos YAML e JSON
- Validação de campos obrigatórios
- Tratamento de erros (arquivo inexistente, formato inválido, etc.)
- Geração de template de metadados
"""

import json
from pathlib import Path

import pytest
import yaml

from integratese.exceptions import ValidationError
from integratese.models.metadata import Metadata
from integratese.models.metadata_loader import (
    _validate_required_fields,
    generate_metadata_template,
    load_metadata,
)


# --- Fixtures ---


def _valid_metadata_dict() -> dict:
    """Retorna um dicionário de metadados válido e completo."""
    return {
        "autor": "João da Silva",
        "titulo": "Título da Tese",
        "orientador": "Prof. Dr. Orientador",
        "programa": "Programa de Pós-Graduação em Administração",
        "unidade": "FUCAPE Business School",
        "cidade": "Vitória",
        "ano": 2025,
        "banca": [
            {
                "nome": "Prof. Dr. Membro Um",
                "titulacao": "Doutor",
                "instituicao": "FUCAPE",
            },
            {
                "nome": "Prof. Dr. Membro Dois",
                "titulacao": "Doutor",
                "instituicao": "USP",
            },
        ],
        "resumo": "Resumo da tese com conteúdo adequado para validação.",
        "palavras_chave": ["palavra1", "palavra2", "palavra3"],
        "abstract": "Abstract of the thesis with adequate content for validation.",
        "keywords": ["keyword1", "keyword2", "keyword3"],
    }


@pytest.fixture
def valid_yaml_file(tmp_path: Path) -> Path:
    """Cria um arquivo YAML de metadados válido."""
    file_path = tmp_path / "metadata.yaml"
    file_path.write_text(
        yaml.dump(_valid_metadata_dict(), allow_unicode=True, default_flow_style=False),
        encoding="utf-8",
    )
    return file_path


@pytest.fixture
def valid_yml_file(tmp_path: Path) -> Path:
    """Cria um arquivo .yml de metadados válido."""
    file_path = tmp_path / "metadata.yml"
    file_path.write_text(
        yaml.dump(_valid_metadata_dict(), allow_unicode=True, default_flow_style=False),
        encoding="utf-8",
    )
    return file_path


@pytest.fixture
def valid_json_file(tmp_path: Path) -> Path:
    """Cria um arquivo JSON de metadados válido."""
    file_path = tmp_path / "metadata.json"
    file_path.write_text(
        json.dumps(_valid_metadata_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return file_path


# --- Testes de carregamento bem-sucedido ---


class TestLoadMetadataSuccess:
    """Testes de carregamento bem-sucedido de metadados."""

    def test_load_yaml_file(self, valid_yaml_file: Path):
        """Carrega metadados de arquivo .yaml com sucesso."""
        metadata = load_metadata(valid_yaml_file)
        assert isinstance(metadata, Metadata)
        assert metadata.autor == "João da Silva"
        assert metadata.titulo == "Título da Tese"
        assert metadata.ano == 2025

    def test_load_yml_file(self, valid_yml_file: Path):
        """Carrega metadados de arquivo .yml com sucesso."""
        metadata = load_metadata(valid_yml_file)
        assert isinstance(metadata, Metadata)
        assert metadata.autor == "João da Silva"

    def test_load_json_file(self, valid_json_file: Path):
        """Carrega metadados de arquivo .json com sucesso."""
        metadata = load_metadata(valid_json_file)
        assert isinstance(metadata, Metadata)
        assert metadata.autor == "João da Silva"
        assert metadata.cidade == "Vitória"

    def test_loads_banca_members(self, valid_yaml_file: Path):
        """Converte membros da banca corretamente."""
        metadata = load_metadata(valid_yaml_file)
        assert len(metadata.banca) == 2
        assert metadata.banca[0].nome == "Prof. Dr. Membro Um"
        assert metadata.banca[1].instituicao == "USP"

    def test_loads_optional_fields_with_defaults(self, tmp_path: Path):
        """Campos opcionais recebem valores padrão quando ausentes."""
        data = _valid_metadata_dict()
        # Não inclui campos opcionais
        file_path = tmp_path / "meta.yaml"
        file_path.write_text(
            yaml.dump(data, allow_unicode=True), encoding="utf-8"
        )
        metadata = load_metadata(file_path)
        assert metadata.subtitulo is None
        assert metadata.perfil == "defesa"
        assert metadata.num_artigos == 3
        assert metadata.ordem_artigos is None


# --- Testes de erro: arquivo inexistente ---


class TestLoadMetadataFileNotFound:
    """Testes para arquivo não encontrado."""

    def test_file_not_found_raises_validation_error(self, tmp_path: Path):
        """Levanta ValidationError quando arquivo não existe."""
        missing_path = tmp_path / "inexistente.yaml"
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(missing_path)
        assert "não encontrado" in str(exc_info.value)
        assert exc_info.value.severity == "fatal"

    def test_file_not_found_has_suggestion(self, tmp_path: Path):
        """Erro de arquivo não encontrado inclui sugestão."""
        missing_path = tmp_path / "inexistente.yaml"
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(missing_path)
        assert exc_info.value.suggestion is not None


# --- Testes de erro: formato inválido ---


class TestLoadMetadataInvalidFormat:
    """Testes para formatos de arquivo não suportados."""

    def test_unsupported_extension_raises_error(self, tmp_path: Path):
        """Levanta ValidationError para extensão não suportada (.txt)."""
        file_path = tmp_path / "metadata.txt"
        file_path.write_text("dados", encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "não suportado" in str(exc_info.value)

    def test_invalid_yaml_syntax(self, tmp_path: Path):
        """Levanta ValidationError para YAML com sintaxe inválida."""
        file_path = tmp_path / "bad.yaml"
        file_path.write_text(":\n  - [invalid: yaml: content", encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "parsear" in str(exc_info.value).lower() or "YAML" in str(exc_info.value)

    def test_invalid_json_syntax(self, tmp_path: Path):
        """Levanta ValidationError para JSON com sintaxe inválida."""
        file_path = tmp_path / "bad.json"
        file_path.write_text("{invalid json", encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "parsear" in str(exc_info.value).lower() or "JSON" in str(exc_info.value)

    def test_yaml_with_list_root(self, tmp_path: Path):
        """Levanta ValidationError quando YAML contém lista no nível raiz."""
        file_path = tmp_path / "list.yaml"
        file_path.write_text("- item1\n- item2\n", encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "mapeamento" in str(exc_info.value).lower() or "dicionário" in str(exc_info.value).lower()

    def test_json_with_array_root(self, tmp_path: Path):
        """Levanta ValidationError quando JSON contém array no nível raiz."""
        file_path = tmp_path / "array.json"
        file_path.write_text('[{"key": "value"}]', encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "objeto" in str(exc_info.value).lower()


# --- Testes de validação de campos obrigatórios ---


class TestRequiredFieldsValidation:
    """Testes de validação de campos obrigatórios."""

    def test_missing_autor_raises_error(self, tmp_path: Path):
        """Levanta ValidationError quando 'autor' está ausente."""
        data = _valid_metadata_dict()
        del data["autor"]
        file_path = tmp_path / "meta.yaml"
        file_path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "autor" in str(exc_info.value)

    def test_missing_titulo_raises_error(self, tmp_path: Path):
        """Levanta ValidationError quando 'titulo' está ausente."""
        data = _valid_metadata_dict()
        del data["titulo"]
        file_path = tmp_path / "meta.yaml"
        file_path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "titulo" in str(exc_info.value)

    def test_missing_orientador_raises_error(self, tmp_path: Path):
        """Levanta ValidationError quando 'orientador' está ausente."""
        data = _valid_metadata_dict()
        del data["orientador"]
        file_path = tmp_path / "meta.yaml"
        file_path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "orientador" in str(exc_info.value)

    def test_missing_cidade_raises_error(self, tmp_path: Path):
        """Levanta ValidationError quando 'cidade' está ausente."""
        data = _valid_metadata_dict()
        del data["cidade"]
        file_path = tmp_path / "meta.yaml"
        file_path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "cidade" in str(exc_info.value)

    def test_missing_ano_raises_error(self, tmp_path: Path):
        """Levanta ValidationError quando 'ano' está ausente."""
        data = _valid_metadata_dict()
        del data["ano"]
        file_path = tmp_path / "meta.yaml"
        file_path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "ano" in str(exc_info.value)

    def test_empty_string_field_raises_error(self, tmp_path: Path):
        """Levanta ValidationError quando campo obrigatório é string vazia."""
        data = _valid_metadata_dict()
        data["autor"] = "   "
        file_path = tmp_path / "meta.yaml"
        file_path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "autor" in str(exc_info.value)

    def test_multiple_missing_fields_reported(self, tmp_path: Path):
        """Reporta todos os campos ausentes de uma vez."""
        data = _valid_metadata_dict()
        del data["autor"]
        del data["titulo"]
        del data["orientador"]
        file_path = tmp_path / "meta.yaml"
        file_path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        error_msg = str(exc_info.value)
        assert "autor" in error_msg
        assert "titulo" in error_msg
        assert "orientador" in error_msg

    def test_validate_required_fields_function(self):
        """Função _validate_required_fields levanta erro para campos ausentes."""
        data = {"autor": "João", "titulo": "Tese"}
        with pytest.raises(ValidationError) as exc_info:
            _validate_required_fields(data)
        assert "orientador" in str(exc_info.value)


# --- Testes de validação semântica (Metadata.validate) ---


class TestSemanticValidation:
    """Testes para validação semântica feita pelo Metadata.validate()."""

    def test_invalid_year_raises_error(self, tmp_path: Path):
        """Ano inválido (< 1900) causa erro de validação."""
        data = _valid_metadata_dict()
        data["ano"] = 1800
        file_path = tmp_path / "meta.yaml"
        file_path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "ano" in str(exc_info.value).lower()

    def test_insufficient_banca_for_defesa(self, tmp_path: Path):
        """Banca com menos de 2 membros causa erro no perfil 'defesa'."""
        data = _valid_metadata_dict()
        data["banca"] = [
            {"nome": "Membro", "titulacao": "Dr.", "instituicao": "FUCAPE"}
        ]
        file_path = tmp_path / "meta.yaml"
        file_path.write_text(yaml.dump(data, allow_unicode=True), encoding="utf-8")
        with pytest.raises(ValidationError) as exc_info:
            load_metadata(file_path)
        assert "banca" in str(exc_info.value).lower()


# --- Testes de geração de template ---


class TestGenerateMetadataTemplate:
    """Testes para geração do template de metadados."""

    def test_generates_file(self, tmp_path: Path):
        """Gera o arquivo de template no caminho especificado."""
        output = tmp_path / "template" / "metadata_template.yaml"
        result = generate_metadata_template(output)
        assert result == output
        assert output.exists()

    def test_template_is_valid_yaml(self, tmp_path: Path):
        """Template gerado é YAML válido (pode ser parseado)."""
        output = tmp_path / "metadata_template.yaml"
        generate_metadata_template(output)
        content = output.read_text(encoding="utf-8")
        data = yaml.safe_load(content)
        assert isinstance(data, dict)

    def test_template_contains_required_fields(self, tmp_path: Path):
        """Template contém todos os campos obrigatórios."""
        output = tmp_path / "metadata_template.yaml"
        generate_metadata_template(output)
        content = output.read_text(encoding="utf-8")
        data = yaml.safe_load(content)
        assert "autor" in data
        assert "titulo" in data
        assert "orientador" in data
        assert "programa" in data
        assert "unidade" in data
        assert "cidade" in data
        assert "ano" in data

    def test_template_contains_comments(self, tmp_path: Path):
        """Template contém comentários explicativos."""
        output = tmp_path / "metadata_template.yaml"
        generate_metadata_template(output)
        content = output.read_text(encoding="utf-8")
        # Deve conter linhas de comentário
        comment_lines = [line for line in content.splitlines() if line.strip().startswith("#")]
        assert len(comment_lines) > 10

    def test_template_creates_parent_directories(self, tmp_path: Path):
        """Cria diretórios intermediários automaticamente."""
        output = tmp_path / "deep" / "nested" / "dir" / "template.yaml"
        generate_metadata_template(output)
        assert output.exists()

    def test_template_contains_banca_example(self, tmp_path: Path):
        """Template contém exemplo de banca examinadora."""
        output = tmp_path / "metadata_template.yaml"
        generate_metadata_template(output)
        content = output.read_text(encoding="utf-8")
        data = yaml.safe_load(content)
        assert "banca" in data
        assert isinstance(data["banca"], list)
        assert len(data["banca"]) >= 2
