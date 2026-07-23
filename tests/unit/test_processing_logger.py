"""Testes unitários para o ProcessingLogger.

Testa logging de extrações por documento, alterações de estilo,
sumário final com duração e salvamento em arquivo com timestamp.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from integratese.services.logger import (
    ExtractionStats,
    ProcessingLogger,
    StyleChangeRecord,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def logger() -> ProcessingLogger:
    """ProcessingLogger limpo para testes."""
    return ProcessingLogger()


# ---------------------------------------------------------------------------
# Testes: ExtractionStats
# ---------------------------------------------------------------------------


class TestExtractionStats:
    """Testes para a dataclass ExtractionStats."""

    def test_default_values(self):
        stats = ExtractionStats()
        assert stats.paragraphs == 0
        assert stats.zotero_fields == 0
        assert stats.images == 0
        assert stats.tables == 0
        assert stats.equations == 0
        assert stats.footnotes == 0

    def test_custom_values(self):
        stats = ExtractionStats(
            paragraphs=50,
            zotero_fields=10,
            images=5,
            tables=3,
            equations=2,
            footnotes=7,
        )
        assert stats.paragraphs == 50
        assert stats.zotero_fields == 10
        assert stats.images == 5


# ---------------------------------------------------------------------------
# Testes: log_extraction
# ---------------------------------------------------------------------------


class TestLogExtraction:
    """Testes para ProcessingLogger.log_extraction."""

    def test_records_extraction_stats(self, logger: ProcessingLogger):
        stats = ExtractionStats(paragraphs=30, zotero_fields=5, images=2)
        logger.log_extraction("artigo1.docx", stats)

        assert "artigo1.docx" in logger.extractions
        assert logger.extractions["artigo1.docx"].paragraphs == 30
        assert logger.extractions["artigo1.docx"].zotero_fields == 5

    def test_adds_log_entry(self, logger: ProcessingLogger):
        stats = ExtractionStats(paragraphs=10)
        logger.log_extraction("doc.docx", stats)

        entries = logger.get_entries()
        assert len(entries) == 1
        assert "doc.docx" in entries[0]
        assert "10 parágrafos" in entries[0]

    def test_multiple_documents(self, logger: ProcessingLogger):
        logger.log_extraction("doc1.docx", ExtractionStats(paragraphs=10))
        logger.log_extraction("doc2.docx", ExtractionStats(paragraphs=20))

        assert len(logger.extractions) == 2
        assert logger.extractions["doc1.docx"].paragraphs == 10
        assert logger.extractions["doc2.docx"].paragraphs == 20

    def test_entry_contains_all_stats(self, logger: ProcessingLogger):
        stats = ExtractionStats(
            paragraphs=50,
            zotero_fields=10,
            images=5,
            tables=3,
            equations=2,
            footnotes=7,
        )
        logger.log_extraction("artigo.docx", stats)

        entry = logger.get_entries()[0]
        assert "50 parágrafos" in entry
        assert "10 campos Zotero" in entry
        assert "5 imagens" in entry
        assert "3 tabelas" in entry
        assert "2 equações" in entry
        assert "7 notas de rodapé" in entry


# ---------------------------------------------------------------------------
# Testes: log_style_change
# ---------------------------------------------------------------------------


class TestLogStyleChange:
    """Testes para ProcessingLogger.log_style_change."""

    def test_records_style_change(self, logger: ProcessingLogger):
        change = StyleChangeRecord(
            document="artigo1.docx",
            paragraph_index=5,
            property_name="font_name",
            original_value="Times New Roman",
            new_value="Arial",
        )
        logger.log_style_change(change)

        assert len(logger.style_changes) == 1
        assert logger.style_changes[0].document == "artigo1.docx"
        assert logger.style_changes[0].property_name == "font_name"

    def test_adds_log_entry(self, logger: ProcessingLogger):
        change = StyleChangeRecord(
            document="doc.docx",
            paragraph_index=3,
            property_name="font_size",
            original_value="10pt",
            new_value="12pt",
        )
        logger.log_style_change(change)

        entries = logger.get_entries()
        assert len(entries) == 1
        assert "doc.docx" in entries[0]
        assert "par[3]" in entries[0]
        assert "font_size" in entries[0]
        assert "10pt" in entries[0]
        assert "12pt" in entries[0]

    def test_multiple_changes(self, logger: ProcessingLogger):
        for i in range(3):
            change = StyleChangeRecord(
                document=f"doc{i}.docx",
                paragraph_index=i,
                property_name="font_name",
                original_value="Calibri",
                new_value="Arial",
            )
            logger.log_style_change(change)

        assert len(logger.style_changes) == 3
        assert len(logger.get_entries()) == 3


# ---------------------------------------------------------------------------
# Testes: log_summary
# ---------------------------------------------------------------------------


class TestLogSummary:
    """Testes para ProcessingLogger.log_summary."""

    def test_includes_duration(self, logger: ProcessingLogger):
        logger.log_summary(duration=15.5)

        entries = logger.get_entries()
        full_text = "\n".join(entries)
        assert "15.50 segundos" in full_text

    def test_includes_document_count(self, logger: ProcessingLogger):
        logger.log_extraction("doc1.docx", ExtractionStats(paragraphs=10))
        logger.log_extraction("doc2.docx", ExtractionStats(paragraphs=20))
        logger.log_summary(duration=10.0)

        full_text = "\n".join(logger.get_entries())
        assert "Documentos processados: 2" in full_text

    def test_includes_style_change_count(self, logger: ProcessingLogger):
        for i in range(5):
            logger.log_style_change(StyleChangeRecord(
                document="doc.docx", paragraph_index=i,
                property_name="font", original_value="A", new_value="B",
            ))
        logger.log_summary(duration=5.0)

        full_text = "\n".join(logger.get_entries())
        assert "Alterações de estilo: 5" in full_text

    def test_includes_operations(self, logger: ProcessingLogger):
        logger.log_summary(duration=10.0, operations={"zotero_transfer": 15, "numbering": 3})

        full_text = "\n".join(logger.get_entries())
        assert "zotero_transfer: 15" in full_text
        assert "numbering: 3" in full_text

    def test_includes_extraction_totals(self, logger: ProcessingLogger):
        logger.log_extraction("doc1.docx", ExtractionStats(paragraphs=10, images=2))
        logger.log_extraction("doc2.docx", ExtractionStats(paragraphs=20, images=3))
        logger.log_summary(duration=10.0)

        full_text = "\n".join(logger.get_entries())
        assert "Parágrafos: 30" in full_text
        assert "Imagens: 5" in full_text


# ---------------------------------------------------------------------------
# Testes: save
# ---------------------------------------------------------------------------


class TestSave:
    """Testes para ProcessingLogger.save."""

    def test_creates_log_file(self, logger: ProcessingLogger, tmp_path: Path):
        logger.log_extraction("doc.docx", ExtractionStats(paragraphs=10))
        log_path = logger.save(tmp_path)

        assert log_path.exists()
        assert log_path.parent == tmp_path

    def test_log_filename_has_timestamp(self, logger: ProcessingLogger, tmp_path: Path):
        logger.log_extraction("doc.docx", ExtractionStats())
        log_path = logger.save(tmp_path)

        pattern = r"processamento_\d{8}_\d{6}\.log$"
        assert re.search(pattern, log_path.name)

    def test_log_contains_entries(self, logger: ProcessingLogger, tmp_path: Path):
        logger.log_extraction("artigo1.docx", ExtractionStats(paragraphs=50))
        logger.log_style_change(StyleChangeRecord(
            document="artigo1.docx", paragraph_index=0,
            property_name="font_name", original_value="Calibri", new_value="Arial",
        ))
        log_path = logger.save(tmp_path)

        content = log_path.read_text(encoding="utf-8")
        assert "artigo1.docx" in content
        assert "50 parágrafos" in content
        assert "font_name" in content

    def test_creates_output_directory(self, logger: ProcessingLogger, tmp_path: Path):
        nested_dir = tmp_path / "subdir" / "logs"
        logger.log_extraction("doc.docx", ExtractionStats())
        log_path = logger.save(nested_dir)

        assert log_path.exists()
        assert nested_dir.exists()

    def test_returns_path_to_log_file(self, logger: ProcessingLogger, tmp_path: Path):
        logger.log_extraction("doc.docx", ExtractionStats())
        log_path = logger.save(tmp_path)

        assert isinstance(log_path, Path)
        assert log_path.suffix == ".log"


# ---------------------------------------------------------------------------
# Testes: start
# ---------------------------------------------------------------------------


class TestStart:
    """Testes para ProcessingLogger.start."""

    def test_records_start_time(self, logger: ProcessingLogger):
        logger.start()
        assert logger.start_time is not None

    def test_adds_entry_with_timestamp(self, logger: ProcessingLogger):
        logger.start()
        entries = logger.get_entries()
        assert len(entries) == 1
        assert "Processamento iniciado" in entries[0]


# ---------------------------------------------------------------------------
# Testes: get_entries
# ---------------------------------------------------------------------------


class TestGetEntries:
    """Testes para ProcessingLogger.get_entries."""

    def test_returns_empty_initially(self, logger: ProcessingLogger):
        assert logger.get_entries() == []

    def test_returns_copy(self, logger: ProcessingLogger):
        logger.log_extraction("doc.docx", ExtractionStats())
        entries = logger.get_entries()
        entries.clear()
        # Original não deve ser afetado
        assert len(logger.get_entries()) == 1
