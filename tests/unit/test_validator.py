"""Testes unitários para o orquestrador de validações.

Testa as funcionalidades de:
- Registro de checkers
- Orquestração de chamadas a múltiplos checkers
- Agregação de resultados em ValidationReport
- Classificação de issues por severidade (error, warning)
- Tratamento de erros em checkers individuais sem interromper os demais
- Ordenação de issues (errors antes de warnings)

Requisitos validados: 14.1, 14.7
"""

from __future__ import annotations

from typing import Any, Optional

import pytest

from integratese.models.metadata import BancaMember, Metadata
from integratese.models.validation import ValidationIssue, ValidationReport
from integratese.validator.validator import BaseChecker, Validator


# ---------------------------------------------------------------------------
# Helpers — Checkers concretos de teste
# ---------------------------------------------------------------------------


class DummyChecker(BaseChecker):
    """Checker que retorna issues pré-definidas para teste."""

    def __init__(
        self,
        checker_name: str = "dummy",
        issues: Optional[list[ValidationIssue]] = None,
    ) -> None:
        self._name = checker_name
        self._issues = issues or []

    @property
    def name(self) -> str:
        return self._name

    def check(self, doc: Any, metadata: Optional[Metadata] = None) -> list[ValidationIssue]:
        return self._issues


class FailingChecker(BaseChecker):
    """Checker que levanta exceção durante check()."""

    def __init__(self, checker_name: str = "failing", error: Exception = None) -> None:
        self._name = checker_name
        self._error = error or RuntimeError("Checker internal error")

    @property
    def name(self) -> str:
        return self._name

    def check(self, doc: Any, metadata: Optional[Metadata] = None) -> list[ValidationIssue]:
        raise self._error


class MetadataAwareChecker(BaseChecker):
    """Checker que usa metadados na validação."""

    @property
    def name(self) -> str:
        return "metadata_aware"

    def check(self, doc: Any, metadata: Optional[Metadata] = None) -> list[ValidationIssue]:
        issues = []
        if metadata and not metadata.resumo.strip():
            issues.append(
                ValidationIssue(
                    severity="error",
                    category="word_count",
                    message="Resumo geral está vazio",
                    location="Resumo",
                )
            )
        return issues


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def validator() -> Validator:
    """Instância do Validator sem checkers registrados."""
    return Validator()


@pytest.fixture
def sample_metadata() -> Metadata:
    """Metadados de exemplo para testes."""
    return Metadata(
        autor="João Silva",
        titulo="Título da Tese",
        orientador="Prof. Dr. Carlos",
        programa="Doutorado em Ciências Contábeis",
        unidade="FUCAPE Business School",
        cidade="Vitória",
        ano=2025,
        banca=[
            BancaMember(nome="Membro 1", titulacao="Dr.", instituicao="FUCAPE"),
            BancaMember(nome="Membro 2", titulacao="Dr.", instituicao="USP"),
        ],
        resumo="Este é o resumo geral da tese com conteúdo suficiente para validação.",
        palavras_chave=["contabilidade", "finanças"],
        abstract="This is the general abstract of the thesis.",
        keywords=["accounting", "finance"],
    )


# ---------------------------------------------------------------------------
# Tests: Inicialização do Validator
# ---------------------------------------------------------------------------


class TestValidatorInit:
    def test_init_sem_checkers(self, validator: Validator):
        assert validator.checkers == []

    def test_init_com_checkers(self):
        checker1 = DummyChecker("c1")
        checker2 = DummyChecker("c2")
        v = Validator(checkers=[checker1, checker2])
        assert len(v.checkers) == 2

    def test_checkers_retorna_copia(self, validator: Validator):
        checker = DummyChecker("test")
        validator.register_checker(checker)
        lista = validator.checkers
        lista.append(DummyChecker("extra"))
        # Lista original não deve ser afetada
        assert len(validator.checkers) == 1


# ---------------------------------------------------------------------------
# Tests: Registro de checkers
# ---------------------------------------------------------------------------


class TestRegisterChecker:
    def test_registrar_checker_valido(self, validator: Validator):
        checker = DummyChecker("word_count")
        validator.register_checker(checker)
        assert len(validator.checkers) == 1
        assert validator.checkers[0].name == "word_count"

    def test_registrar_multiplos_checkers(self, validator: Validator):
        validator.register_checker(DummyChecker("c1"))
        validator.register_checker(DummyChecker("c2"))
        validator.register_checker(DummyChecker("c3"))
        assert len(validator.checkers) == 3

    def test_registrar_objeto_invalido_levanta_type_error(self, validator: Validator):
        with pytest.raises(TypeError, match="Checker deve ser instância de BaseChecker"):
            validator.register_checker("not_a_checker")  # type: ignore

    def test_registrar_none_levanta_type_error(self, validator: Validator):
        with pytest.raises(TypeError):
            validator.register_checker(None)  # type: ignore


# ---------------------------------------------------------------------------
# Tests: Validação sem checkers
# ---------------------------------------------------------------------------


class TestValidateSemCheckers:
    def test_retorna_report_vazio(self, validator: Validator):
        report = validator.validate(doc=None)
        assert isinstance(report, ValidationReport)
        assert report.issues == []
        assert not report.has_errors()

    def test_report_inclui_tempo_de_processamento(self, validator: Validator):
        report = validator.validate(doc=None)
        assert report.statistics.processing_time_seconds >= 0


# ---------------------------------------------------------------------------
# Tests: Validação com checkers que retornam issues
# ---------------------------------------------------------------------------


class TestValidateComCheckers:
    def test_um_checker_com_errors(self, validator: Validator):
        issues = [
            ValidationIssue(
                severity="error",
                category="word_count",
                message="Resumo excede 500 palavras",
                location="Resumo Geral",
            ),
        ]
        validator.register_checker(DummyChecker("word_count", issues))
        report = validator.validate(doc=None)
        assert len(report.issues) == 1
        assert report.has_errors()
        assert report.critical_errors()[0].category == "word_count"

    def test_um_checker_com_warnings(self, validator: Validator):
        issues = [
            ValidationIssue(
                severity="warning",
                category="image_dpi",
                message="Imagem com resolução abaixo de 300 DPI",
                location="Artigo 1, Figura 2",
            ),
        ]
        validator.register_checker(DummyChecker("image_checker", issues))
        report = validator.validate(doc=None)
        assert len(report.issues) == 1
        assert not report.has_errors()
        assert len(report.warnings()) == 1

    def test_multiplos_checkers_agrega_resultados(self, validator: Validator):
        issues_a = [
            ValidationIssue(severity="error", category="word_count", message="Erro A"),
        ]
        issues_b = [
            ValidationIssue(severity="warning", category="heading_case", message="Aviso B"),
            ValidationIssue(severity="error", category="missing_source", message="Erro C"),
        ]
        validator.register_checker(DummyChecker("checker_a", issues_a))
        validator.register_checker(DummyChecker("checker_b", issues_b))
        report = validator.validate(doc=None)
        assert len(report.issues) == 3
        assert len(report.critical_errors()) == 2
        assert len(report.warnings()) == 1

    def test_checker_sem_issues_nao_afeta_report(self, validator: Validator):
        validator.register_checker(DummyChecker("empty", []))
        validator.register_checker(
            DummyChecker(
                "has_issues",
                [ValidationIssue(severity="warning", category="test", message="X")],
            )
        )
        report = validator.validate(doc=None)
        assert len(report.issues) == 1


# ---------------------------------------------------------------------------
# Tests: Classificação e ordenação por severidade
# ---------------------------------------------------------------------------


class TestClassificacaoSeveridade:
    def test_errors_antes_de_warnings(self, validator: Validator):
        issues = [
            ValidationIssue(severity="warning", category="a", message="Aviso 1"),
            ValidationIssue(severity="error", category="b", message="Erro 1"),
            ValidationIssue(severity="warning", category="c", message="Aviso 2"),
            ValidationIssue(severity="error", category="d", message="Erro 2"),
        ]
        validator.register_checker(DummyChecker("mixed", issues))
        report = validator.validate(doc=None)
        assert report.issues[0].severity == "error"
        assert report.issues[1].severity == "error"
        assert report.issues[2].severity == "warning"
        assert report.issues[3].severity == "warning"

    def test_errors_multiplos_checkers_ordenados(self, validator: Validator):
        validator.register_checker(
            DummyChecker(
                "c1",
                [ValidationIssue(severity="warning", category="c1", message="W1")],
            )
        )
        validator.register_checker(
            DummyChecker(
                "c2",
                [ValidationIssue(severity="error", category="c2", message="E1")],
            )
        )
        report = validator.validate(doc=None)
        assert report.issues[0].severity == "error"
        assert report.issues[1].severity == "warning"


# ---------------------------------------------------------------------------
# Tests: Tratamento de falha em checkers
# ---------------------------------------------------------------------------


class TestCheckerFailure:
    def test_checker_com_excecao_gera_warning(self, validator: Validator):
        validator.register_checker(FailingChecker("bad_checker"))
        report = validator.validate(doc=None)
        assert len(report.issues) == 1
        issue = report.issues[0]
        assert issue.severity == "warning"
        assert issue.category == "validator_error"
        assert "bad_checker" in issue.message
        assert "RuntimeError" in issue.message

    def test_falha_em_checker_nao_interrompe_demais(self, validator: Validator):
        good_issues = [
            ValidationIssue(severity="error", category="real", message="Real error"),
        ]
        validator.register_checker(DummyChecker("before", good_issues))
        validator.register_checker(FailingChecker("broken"))
        validator.register_checker(
            DummyChecker(
                "after",
                [ValidationIssue(severity="warning", category="after", message="After")],
            )
        )
        report = validator.validate(doc=None)
        # 1 from "before" + 1 error from "broken" failure + 1 from "after"
        assert len(report.issues) == 3
        categories = [i.category for i in report.issues]
        assert "real" in categories
        assert "validator_error" in categories
        assert "after" in categories

    def test_excecao_customizada_preserva_tipo(self, validator: Validator):
        validator.register_checker(
            FailingChecker("custom", ValueError("invalid value"))
        )
        report = validator.validate(doc=None)
        assert "ValueError" in report.issues[0].message
        assert "invalid value" in report.issues[0].message


# ---------------------------------------------------------------------------
# Tests: Passagem de metadados para checkers
# ---------------------------------------------------------------------------


class TestMetadataPassagem:
    def test_metadata_passada_ao_checker(self, validator: Validator, sample_metadata: Metadata):
        validator.register_checker(MetadataAwareChecker())
        report = validator.validate(doc=None, metadata=sample_metadata)
        # Resumo não vazio, logo sem issues
        assert len(report.issues) == 0

    def test_metadata_none_aceita(self, validator: Validator):
        validator.register_checker(MetadataAwareChecker())
        report = validator.validate(doc=None, metadata=None)
        # metadata=None, checker não gera issue
        assert len(report.issues) == 0

    def test_metadata_com_resumo_vazio_gera_erro(self, validator: Validator, sample_metadata: Metadata):
        sample_metadata.resumo = "   "
        validator.register_checker(MetadataAwareChecker())
        report = validator.validate(doc=None, metadata=sample_metadata)
        assert len(report.issues) == 1
        assert report.issues[0].severity == "error"
        assert report.issues[0].category == "word_count"


# ---------------------------------------------------------------------------
# Tests: Estatísticas do relatório
# ---------------------------------------------------------------------------


class TestReportStatistics:
    def test_tempo_de_processamento_registrado(self, validator: Validator):
        validator.register_checker(DummyChecker("fast"))
        report = validator.validate(doc=None)
        assert report.statistics.processing_time_seconds >= 0

    def test_report_metodos_de_conveniencia(self, validator: Validator):
        issues = [
            ValidationIssue(severity="error", category="a", message="E1"),
            ValidationIssue(severity="error", category="b", message="E2"),
            ValidationIssue(severity="warning", category="c", message="W1"),
        ]
        validator.register_checker(DummyChecker("mix", issues))
        report = validator.validate(doc=None)
        assert report.has_errors() is True
        assert len(report.critical_errors()) == 2
        assert len(report.warnings()) == 1

    def test_to_text_gera_string(self, validator: Validator):
        issues = [
            ValidationIssue(
                severity="error",
                category="word_count",
                message="Resumo excede limite",
                location="Resumo Geral",
                suggestion="Reduza o texto para no máximo 500 palavras",
            ),
        ]
        validator.register_checker(DummyChecker("wc", issues))
        report = validator.validate(doc=None)
        text = report.to_text()
        assert "RELATÓRIO DE VALIDAÇÃO" in text
        assert "Erros: 1" in text
        assert "Resumo excede limite" in text
