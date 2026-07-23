"""Testes unitários para o verificador de integridade de campos Zotero.

Testa as funcionalidades de:
- Contagem de campos por documento fonte
- Contagem de campos no documento final
- Detecção de campos perdidos com identificação de documento afetado
- Registro de avisos para campos não preserváveis
- Geração de issues para o relatório de validação
"""

from __future__ import annotations

from pathlib import Path

import pytest

from integratese.models.document import ZoteroField
from integratese.models.validation import ValidationIssue, ValidationReport
from integratese.zotero.integrity_checker import (
    IntegrityReport,
    NonPreservableField,
    SourceFieldCount,
    ZoteroIntegrityChecker,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def checker() -> ZoteroIntegrityChecker:
    """Instância do verificador de integridade."""
    return ZoteroIntegrityChecker()


def _make_zotero_field(
    source: str = "artigo1.docx",
    field_type: str = "citation",
    code: str = "ADDIN ZOTERO_ITEM CSL_CITATION {}",
    result: str = "(Silva, 2023)",
    paragraph_index: int = 0,
) -> ZoteroField:
    """Helper para criar campos Zotero de teste."""
    return ZoteroField(
        field_type=field_type,
        code=code,
        result=result,
        xml_element=None,
        paragraph_index=paragraph_index,
        source_document=Path(source),
    )


# ---------------------------------------------------------------------------
# Tests: SourceFieldCount
# ---------------------------------------------------------------------------


class TestSourceFieldCount:
    def test_total_with_citations_only(self):
        count = SourceFieldCount(
            source_path=Path("doc.docx"),
            citation_count=5,
            bibliography_count=0,
        )
        assert count.total == 5

    def test_total_with_bibliography_only(self):
        count = SourceFieldCount(
            source_path=Path("doc.docx"),
            citation_count=0,
            bibliography_count=1,
        )
        assert count.total == 1

    def test_total_combined(self):
        count = SourceFieldCount(
            source_path=Path("doc.docx"),
            citation_count=10,
            bibliography_count=2,
        )
        assert count.total == 12

    def test_total_zero(self):
        count = SourceFieldCount(source_path=Path("doc.docx"))
        assert count.total == 0


# ---------------------------------------------------------------------------
# Tests: IntegrityReport
# ---------------------------------------------------------------------------


class TestIntegrityReport:
    def test_no_lost_fields_when_counts_match(self):
        report = IntegrityReport(
            source_counts=[
                SourceFieldCount(source_path=Path("a.docx"), citation_count=3),
                SourceFieldCount(source_path=Path("b.docx"), citation_count=2),
            ],
            final_count=5,
        )
        assert report.total_source_count == 5
        assert report.lost_fields == 0
        assert report.has_lost_fields is False
        assert report.affected_sources == []

    def test_lost_fields_detected(self):
        report = IntegrityReport(
            source_counts=[
                SourceFieldCount(source_path=Path("a.docx"), citation_count=5),
                SourceFieldCount(source_path=Path("b.docx"), citation_count=3),
            ],
            final_count=6,
        )
        assert report.total_source_count == 8
        assert report.lost_fields == 2
        assert report.has_lost_fields is True

    def test_affected_sources_only_with_fields(self):
        report = IntegrityReport(
            source_counts=[
                SourceFieldCount(source_path=Path("a.docx"), citation_count=5),
                SourceFieldCount(source_path=Path("b.docx"), citation_count=0),
                SourceFieldCount(source_path=Path("c.docx"), citation_count=3),
            ],
            final_count=6,
        )
        affected = report.affected_sources
        assert Path("a.docx") in affected
        assert Path("c.docx") in affected
        assert Path("b.docx") not in affected

    def test_lost_fields_never_negative(self):
        """Final pode ter mais campos (ex: campos duplicados) — lost nunca é negativo."""
        report = IntegrityReport(
            source_counts=[
                SourceFieldCount(source_path=Path("a.docx"), citation_count=3),
            ],
            final_count=5,
        )
        assert report.lost_fields == 0
        assert report.has_lost_fields is False

    def test_empty_report(self):
        report = IntegrityReport()
        assert report.total_source_count == 0
        assert report.final_count == 0
        assert report.lost_fields == 0
        assert report.has_lost_fields is False
        assert report.affected_sources == []


# ---------------------------------------------------------------------------
# Tests: ZoteroIntegrityChecker.count_source_fields
# ---------------------------------------------------------------------------


class TestCountSourceFields:
    def test_single_source_multiple_citations(self, checker: ZoteroIntegrityChecker):
        fields = [
            _make_zotero_field(source="art1.docx", field_type="citation", paragraph_index=0),
            _make_zotero_field(source="art1.docx", field_type="citation", paragraph_index=5),
            _make_zotero_field(source="art1.docx", field_type="bibliography", paragraph_index=50),
        ]
        counts = checker.count_source_fields(fields)
        assert len(counts) == 1
        assert counts[0].source_path == Path("art1.docx")
        assert counts[0].citation_count == 2
        assert counts[0].bibliography_count == 1
        assert counts[0].total == 3

    def test_multiple_sources(self, checker: ZoteroIntegrityChecker):
        fields = [
            _make_zotero_field(source="art1.docx", field_type="citation"),
            _make_zotero_field(source="art1.docx", field_type="citation"),
            _make_zotero_field(source="art2.docx", field_type="citation"),
            _make_zotero_field(source="art2.docx", field_type="bibliography"),
            _make_zotero_field(source="art3.docx", field_type="citation"),
        ]
        counts = checker.count_source_fields(fields)
        assert len(counts) == 3

        counts_dict = {c.source_path: c for c in counts}
        assert counts_dict[Path("art1.docx")].citation_count == 2
        assert counts_dict[Path("art1.docx")].bibliography_count == 0
        assert counts_dict[Path("art2.docx")].citation_count == 1
        assert counts_dict[Path("art2.docx")].bibliography_count == 1
        assert counts_dict[Path("art3.docx")].citation_count == 1

    def test_empty_fields(self, checker: ZoteroIntegrityChecker):
        counts = checker.count_source_fields([])
        assert counts == []


# ---------------------------------------------------------------------------
# Tests: ZoteroIntegrityChecker.count_final_fields
# ---------------------------------------------------------------------------


class TestCountFinalFields:
    def test_counts_all_fields(self, checker: ZoteroIntegrityChecker):
        fields = [
            _make_zotero_field(field_type="citation"),
            _make_zotero_field(field_type="citation"),
            _make_zotero_field(field_type="bibliography"),
        ]
        assert checker.count_final_fields(fields) == 3

    def test_empty_returns_zero(self, checker: ZoteroIntegrityChecker):
        assert checker.count_final_fields([]) == 0


# ---------------------------------------------------------------------------
# Tests: ZoteroIntegrityChecker.check_integrity
# ---------------------------------------------------------------------------


class TestCheckIntegrity:
    def test_all_fields_preserved(self, checker: ZoteroIntegrityChecker):
        source = [
            _make_zotero_field(source="a.docx"),
            _make_zotero_field(source="a.docx"),
            _make_zotero_field(source="b.docx"),
        ]
        final = [
            _make_zotero_field(),
            _make_zotero_field(),
            _make_zotero_field(),
        ]
        report = checker.check_integrity(source, final)
        assert report.total_source_count == 3
        assert report.final_count == 3
        assert report.lost_fields == 0
        assert report.has_lost_fields is False
        assert report.warnings == []

    def test_fields_lost(self, checker: ZoteroIntegrityChecker):
        source = [
            _make_zotero_field(source="a.docx"),
            _make_zotero_field(source="a.docx"),
            _make_zotero_field(source="b.docx"),
        ]
        final = [
            _make_zotero_field(),
        ]
        report = checker.check_integrity(source, final)
        assert report.lost_fields == 2
        assert report.has_lost_fields is True

    def test_non_preservable_generates_warnings(self, checker: ZoteroIntegrityChecker):
        source = [_make_zotero_field(source="art1.docx")]
        final = []
        non_preservable = [
            NonPreservableField(
                source_document=Path("art1.docx"),
                field_type="citation",
                code="ADDIN ZOTERO_ITEM ...",
                result="(Silva, 2023)",
                reason="Estrutura XML corrompida",
                paragraph_index=10,
            )
        ]
        report = checker.check_integrity(source, final, non_preservable=non_preservable)
        assert len(report.warnings) == 1
        assert "art1.docx" in report.warnings[0]
        assert "Estrutura XML corrompida" in report.warnings[0]
        assert "(Silva, 2023)" in report.warnings[0]
        assert len(report.non_preservable_fields) == 1

    def test_multiple_non_preservable(self, checker: ZoteroIntegrityChecker):
        source = [
            _make_zotero_field(source="art1.docx"),
            _make_zotero_field(source="art2.docx"),
        ]
        final = []
        non_preservable = [
            NonPreservableField(
                source_document=Path("art1.docx"),
                field_type="citation",
                code="...",
                result="(Author A, 2020)",
                reason="Campo aninhado não suportado",
                paragraph_index=5,
            ),
            NonPreservableField(
                source_document=Path("art2.docx"),
                field_type="bibliography",
                code="...",
                result="References",
                reason="Relação rId inválida",
                paragraph_index=100,
            ),
        ]
        report = checker.check_integrity(source, final, non_preservable=non_preservable)
        assert len(report.warnings) == 2
        assert len(report.non_preservable_fields) == 2

    def test_no_source_fields_no_final_fields(self, checker: ZoteroIntegrityChecker):
        report = checker.check_integrity([], [])
        assert report.total_source_count == 0
        assert report.final_count == 0
        assert report.lost_fields == 0
        assert report.has_lost_fields is False


# ---------------------------------------------------------------------------
# Tests: ZoteroIntegrityChecker.generate_validation_issues
# ---------------------------------------------------------------------------


class TestGenerateValidationIssues:
    def test_no_loss_generates_summary_only(self, checker: ZoteroIntegrityChecker):
        report = IntegrityReport(
            source_counts=[
                SourceFieldCount(source_path=Path("a.docx"), citation_count=3),
            ],
            final_count=3,
        )
        issues = checker.generate_validation_issues(report)
        # Should have summary issue only
        assert len(issues) == 1
        assert issues[0].category == "zotero_count_summary"
        assert "Fonte: 3" in issues[0].message
        assert "Final: 3" in issues[0].message

    def test_lost_fields_generates_error(self, checker: ZoteroIntegrityChecker):
        report = IntegrityReport(
            source_counts=[
                SourceFieldCount(source_path=Path("a.docx"), citation_count=5),
                SourceFieldCount(source_path=Path("b.docx"), citation_count=3),
            ],
            final_count=6,
        )
        issues = checker.generate_validation_issues(report)
        error_issues = [i for i in issues if i.category == "zotero_integrity"]
        assert len(error_issues) == 1
        assert error_issues[0].severity == "error"
        assert "2 campo(s) Zotero perdido(s)" in error_issues[0].message
        assert "a.docx" in error_issues[0].message
        assert "b.docx" in error_issues[0].message
        assert "Fonte: 8" in error_issues[0].message
        assert "Final: 6" in error_issues[0].message

    def test_non_preservable_generates_warning(self, checker: ZoteroIntegrityChecker):
        report = IntegrityReport(
            source_counts=[
                SourceFieldCount(source_path=Path("a.docx"), citation_count=2),
            ],
            final_count=1,
            non_preservable_fields=[
                NonPreservableField(
                    source_document=Path("a.docx"),
                    field_type="citation",
                    code="ADDIN ZOTERO_ITEM ...",
                    result="(Souza, 2021)",
                    reason="Namespace XML ausente",
                    paragraph_index=15,
                )
            ],
        )
        issues = checker.generate_validation_issues(report)
        np_issues = [i for i in issues if i.category == "zotero_non_preservable"]
        assert len(np_issues) == 1
        assert np_issues[0].severity == "warning"
        assert "Namespace XML ausente" in np_issues[0].message
        assert "(Souza, 2021)" in np_issues[0].message
        assert "a.docx" in np_issues[0].location
        assert "parágrafo 15" in np_issues[0].location
        assert np_issues[0].suggestion is not None

    def test_summary_always_present(self, checker: ZoteroIntegrityChecker):
        report = IntegrityReport(
            source_counts=[
                SourceFieldCount(source_path=Path("x.docx"), citation_count=10),
            ],
            final_count=8,
        )
        issues = checker.generate_validation_issues(report)
        summary_issues = [i for i in issues if i.category == "zotero_count_summary"]
        assert len(summary_issues) == 1
        assert "Fonte: 10" in summary_issues[0].message
        assert "Final: 8" in summary_issues[0].message


# ---------------------------------------------------------------------------
# Tests: ZoteroIntegrityChecker.update_validation_report
# ---------------------------------------------------------------------------


class TestUpdateValidationReport:
    def test_adds_issues_to_existing_report(self, checker: ZoteroIntegrityChecker):
        existing_report = ValidationReport(
            issues=[
                ValidationIssue(
                    severity="warning",
                    category="other",
                    message="Some other issue",
                )
            ]
        )
        integrity_report = IntegrityReport(
            source_counts=[
                SourceFieldCount(source_path=Path("a.docx"), citation_count=5),
            ],
            final_count=5,
        )
        updated = checker.update_validation_report(existing_report, integrity_report)
        # Original issue preserved + new zotero summary
        assert len(updated.issues) >= 2
        categories = [i.category for i in updated.issues]
        assert "other" in categories
        assert "zotero_count_summary" in categories

    def test_updates_statistics(self, checker: ZoteroIntegrityChecker):
        report = ValidationReport()
        integrity_report = IntegrityReport(
            source_counts=[
                SourceFieldCount(source_path=Path("a.docx"), citation_count=7),
            ],
            final_count=7,
        )
        updated = checker.update_validation_report(report, integrity_report)
        assert updated.statistics.total_zotero_fields == 7

    def test_lost_fields_adds_error_to_report(self, checker: ZoteroIntegrityChecker):
        report = ValidationReport()
        integrity_report = IntegrityReport(
            source_counts=[
                SourceFieldCount(source_path=Path("a.docx"), citation_count=10),
            ],
            final_count=7,
        )
        updated = checker.update_validation_report(report, integrity_report)
        assert updated.has_errors()
        error_msgs = [i.message for i in updated.critical_errors()]
        assert any("3 campo(s) Zotero perdido(s)" in m for m in error_msgs)
