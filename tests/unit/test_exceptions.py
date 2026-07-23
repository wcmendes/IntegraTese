"""Testes unitários para a hierarquia de exceções do IntegraTese."""

import pytest

from integratese.exceptions import (
    AIProviderError,
    DocumentParseError,
    ExportError,
    IntegradorError,
    ValidationError,
    ZoteroTransferError,
)


class TestIntegradorError:
    """Testes para a classe base IntegradorError."""

    def test_basic_creation(self):
        err = IntegradorError("algo deu errado")
        assert str(err) == "algo deu errado"
        assert err.severity == "error"
        assert err.location is None
        assert err.suggestion is None

    def test_severity_fatal(self):
        err = IntegradorError("falha crítica", severity="fatal")
        assert err.severity == "fatal"
        assert err.is_fatal is True

    def test_severity_error(self):
        err = IntegradorError("erro padrão", severity="error")
        assert err.severity == "error"
        assert err.is_fatal is False

    def test_severity_warning(self):
        err = IntegradorError("aviso", severity="warning")
        assert err.severity == "warning"
        assert err.is_fatal is False

    def test_with_location(self):
        err = IntegradorError("erro", location="Artigo 2, parágrafo 15")
        assert err.location == "Artigo 2, parágrafo 15"
        assert "[Artigo 2, parágrafo 15]" in str(err)

    def test_with_suggestion(self):
        err = IntegradorError("erro", suggestion="Verifique o formato do arquivo")
        assert err.suggestion == "Verifique o formato do arquivo"
        assert "Sugestão: Verifique o formato do arquivo" in str(err)

    def test_full_str_representation(self):
        err = IntegradorError(
            "campo ausente",
            severity="error",
            location="capa",
            suggestion="Adicione o campo 'autor' no metadados",
        )
        result = str(err)
        assert "campo ausente" in result
        assert "[capa]" in result
        assert "Sugestão: Adicione o campo 'autor' no metadados" in result

    def test_is_exception(self):
        err = IntegradorError("teste")
        assert isinstance(err, Exception)

    def test_can_be_raised_and_caught(self):
        with pytest.raises(IntegradorError) as exc_info:
            raise IntegradorError("erro teste", severity="fatal")
        assert exc_info.value.severity == "fatal"


class TestDocumentParseError:
    """Testes para DocumentParseError."""

    def test_inherits_from_integrador_error(self):
        err = DocumentParseError("arquivo corrompido")
        assert isinstance(err, IntegradorError)
        assert isinstance(err, Exception)

    def test_default_severity(self):
        err = DocumentParseError("parse falhou")
        assert err.severity == "error"

    def test_fatal_parse_error(self):
        err = DocumentParseError(
            "Nenhum arquivo .docx válido encontrado",
            severity="fatal",
            suggestion="Forneça pelo menos um arquivo .docx válido",
        )
        assert err.is_fatal is True
        assert err.suggestion == "Forneça pelo menos um arquivo .docx válido"

    def test_with_location(self):
        err = DocumentParseError(
            "Arquivo corrompido",
            location="artigo_1.docx",
        )
        assert err.location == "artigo_1.docx"


class TestZoteroTransferError:
    """Testes para ZoteroTransferError."""

    def test_inherits_from_integrador_error(self):
        err = ZoteroTransferError("campo não transferível")
        assert isinstance(err, IntegradorError)

    def test_warning_severity(self):
        err = ZoteroTransferError(
            "Campo Zotero não preservável",
            severity="warning",
            location="Artigo 1, citação 'Smith (2020)'",
        )
        assert err.severity == "warning"
        assert err.is_fatal is False


class TestValidationError:
    """Testes para ValidationError."""

    def test_inherits_from_integrador_error(self):
        err = ValidationError("resumo excede 250 palavras")
        assert isinstance(err, IntegradorError)

    def test_fatal_missing_metadata(self):
        err = ValidationError(
            "Campo obrigatório 'autor' ausente no metadados",
            severity="fatal",
            location="metadata.yaml",
            suggestion="Adicione o campo 'autor' ao arquivo de metadados",
        )
        assert err.is_fatal is True
        assert err.location == "metadata.yaml"


class TestExportError:
    """Testes para ExportError."""

    def test_inherits_from_integrador_error(self):
        err = ExportError("falha na exportação PDF")
        assert isinstance(err, IntegradorError)

    def test_libreoffice_missing(self):
        err = ExportError(
            "LibreOffice não encontrado",
            severity="error",
            suggestion="Instale o LibreOffice para habilitar exportação PDF",
        )
        assert err.severity == "error"
        assert "LibreOffice" in err.suggestion


class TestAIProviderError:
    """Testes para AIProviderError."""

    def test_inherits_from_integrador_error(self):
        err = AIProviderError("provedor indisponível")
        assert isinstance(err, IntegradorError)

    def test_warning_when_optional(self):
        err = AIProviderError(
            "Gemini API timeout",
            severity="warning",
            suggestion="O sistema continuará com detecção por regras",
        )
        assert err.severity == "warning"
        assert err.is_fatal is False


class TestExceptionHierarchyCatching:
    """Testa que todas as exceções podem ser capturadas como IntegradorError."""

    @pytest.mark.parametrize(
        "exc_class",
        [
            DocumentParseError,
            ZoteroTransferError,
            ValidationError,
            ExportError,
            AIProviderError,
        ],
    )
    def test_catch_as_base(self, exc_class):
        with pytest.raises(IntegradorError):
            raise exc_class("teste")

    @pytest.mark.parametrize(
        "exc_class",
        [
            DocumentParseError,
            ZoteroTransferError,
            ValidationError,
            ExportError,
            AIProviderError,
        ],
    )
    def test_catch_as_exception(self, exc_class):
        with pytest.raises(Exception):
            raise exc_class("teste")
