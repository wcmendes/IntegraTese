"""Testes unitários para o HistoryTracker.

Testa registro de execuções, recuperação de histórico, limpeza
de entradas antigas e persistência em arquivo JSON.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from integratese.services.history import ExecutionRecord, HistoryTracker


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def tracker(tmp_path: Path) -> HistoryTracker:
    """HistoryTracker configurado para usar diretório temporário."""
    return HistoryTracker(directory=tmp_path)


@pytest.fixture
def sample_record() -> ExecutionRecord:
    """Registro de execução de exemplo."""
    return ExecutionRecord(
        timestamp="2025-01-15T14:30:22",
        mode="tese",
        sources=["artigo1.docx", "artigo2.docx"],
        metadata_path="metadados.yaml",
        output_path="tese_final.docx",
        config={"pdf": True, "dry_run": False},
        result="success",
        error_message=None,
        duration_seconds=12.5,
    )


def _make_record(index: int, mode: str = "tese", result: str = "success") -> ExecutionRecord:
    """Cria um registro de execução com valores sequenciais."""
    return ExecutionRecord(
        timestamp=f"2025-01-{index + 1:02d}T10:00:00",
        mode=mode,
        sources=[f"doc_{index}.docx"],
        metadata_path="meta.yaml",
        output_path=f"output_{index}.docx",
        config={"index": index},
        result=result,
        duration_seconds=float(index),
    )


# ---------------------------------------------------------------------------
# Testes: __init__
# ---------------------------------------------------------------------------


class TestHistoryTrackerInit:
    """Testes para inicialização do HistoryTracker."""

    def test_default_max_entries(self, tmp_path: Path):
        tracker = HistoryTracker(directory=tmp_path)
        assert tracker.max_entries == 50

    def test_custom_max_entries(self, tmp_path: Path):
        tracker = HistoryTracker(directory=tmp_path, max_entries=10)
        assert tracker.max_entries == 10

    def test_invalid_max_entries_zero(self, tmp_path: Path):
        with pytest.raises(ValueError, match="max_entries deve ser pelo menos 1"):
            HistoryTracker(directory=tmp_path, max_entries=0)

    def test_invalid_max_entries_negative(self, tmp_path: Path):
        with pytest.raises(ValueError, match="max_entries deve ser pelo menos 1"):
            HistoryTracker(directory=tmp_path, max_entries=-1)

    def test_history_file_path(self, tmp_path: Path):
        tracker = HistoryTracker(directory=tmp_path)
        assert tracker.history_file == tmp_path / ".integrador_historico.json"


# ---------------------------------------------------------------------------
# Testes: record_execution
# ---------------------------------------------------------------------------


class TestRecordExecution:
    """Testes para HistoryTracker.record_execution."""

    def test_creates_history_file(self, tracker: HistoryTracker, sample_record: ExecutionRecord):
        tracker.record_execution(sample_record)
        assert tracker.history_file.exists()

    def test_stores_record_in_json(self, tracker: HistoryTracker, sample_record: ExecutionRecord):
        tracker.record_execution(sample_record)
        data = json.loads(tracker.history_file.read_text(encoding="utf-8"))
        assert len(data) == 1
        assert data[0]["timestamp"] == "2025-01-15T14:30:22"
        assert data[0]["mode"] == "tese"
        assert data[0]["result"] == "success"

    def test_appends_to_existing_history(self, tracker: HistoryTracker):
        record1 = _make_record(1)
        record2 = _make_record(2)
        tracker.record_execution(record1)
        tracker.record_execution(record2)

        data = json.loads(tracker.history_file.read_text(encoding="utf-8"))
        assert len(data) == 2

    def test_enforces_max_entries(self, tmp_path: Path):
        tracker = HistoryTracker(directory=tmp_path, max_entries=3)
        for i in range(5):
            tracker.record_execution(_make_record(i))

        data = json.loads(tracker.history_file.read_text(encoding="utf-8"))
        assert len(data) == 3
        # Deve manter os 3 mais recentes (índices 2, 3, 4)
        assert data[0]["config"]["index"] == 2
        assert data[2]["config"]["index"] == 4

    def test_records_failure(self, tracker: HistoryTracker):
        record = ExecutionRecord(
            timestamp="2025-01-15T14:30:22",
            mode="artigo",
            sources=["doc.docx"],
            result="failure",
            error_message="Arquivo corrompido",
            duration_seconds=0.5,
        )
        tracker.record_execution(record)

        data = json.loads(tracker.history_file.read_text(encoding="utf-8"))
        assert data[0]["result"] == "failure"
        assert data[0]["error_message"] == "Arquivo corrompido"

    def test_stores_all_fields(self, tracker: HistoryTracker, sample_record: ExecutionRecord):
        tracker.record_execution(sample_record)
        data = json.loads(tracker.history_file.read_text(encoding="utf-8"))
        entry = data[0]

        assert entry["timestamp"] == "2025-01-15T14:30:22"
        assert entry["mode"] == "tese"
        assert entry["sources"] == ["artigo1.docx", "artigo2.docx"]
        assert entry["metadata_path"] == "metadados.yaml"
        assert entry["output_path"] == "tese_final.docx"
        assert entry["config"] == {"pdf": True, "dry_run": False}
        assert entry["result"] == "success"
        assert entry["error_message"] is None
        assert entry["duration_seconds"] == 12.5


# ---------------------------------------------------------------------------
# Testes: get_history
# ---------------------------------------------------------------------------


class TestGetHistory:
    """Testes para HistoryTracker.get_history."""

    def test_returns_empty_when_no_history(self, tracker: HistoryTracker):
        records = tracker.get_history()
        assert records == []

    def test_returns_records_most_recent_first(self, tracker: HistoryTracker):
        for i in range(3):
            tracker.record_execution(_make_record(i))

        records = tracker.get_history()
        assert len(records) == 3
        # Mais recente primeiro
        assert records[0].config["index"] == 2
        assert records[2].config["index"] == 0

    def test_respects_limit(self, tracker: HistoryTracker):
        for i in range(10):
            tracker.record_execution(_make_record(i))

        records = tracker.get_history(limit=3)
        assert len(records) == 3
        # Deve retornar os 3 mais recentes
        assert records[0].config["index"] == 9
        assert records[2].config["index"] == 7

    def test_returns_all_when_limit_exceeds_count(self, tracker: HistoryTracker):
        for i in range(3):
            tracker.record_execution(_make_record(i))

        records = tracker.get_history(limit=100)
        assert len(records) == 3

    def test_returns_execution_record_objects(self, tracker: HistoryTracker, sample_record: ExecutionRecord):
        tracker.record_execution(sample_record)
        records = tracker.get_history()

        assert len(records) == 1
        assert isinstance(records[0], ExecutionRecord)
        assert records[0].mode == "tese"
        assert records[0].sources == ["artigo1.docx", "artigo2.docx"]

    def test_handles_corrupted_file(self, tracker: HistoryTracker):
        tracker.history_file.write_text("not json", encoding="utf-8")
        records = tracker.get_history()
        assert records == []

    def test_handles_invalid_entries(self, tracker: HistoryTracker):
        # Escrever uma entrada inválida no JSON
        data = [{"invalid_field": "value"}]
        tracker.history_file.write_text(json.dumps(data), encoding="utf-8")
        records = tracker.get_history()
        assert records == []


# ---------------------------------------------------------------------------
# Testes: cleanup
# ---------------------------------------------------------------------------


class TestCleanup:
    """Testes para HistoryTracker.cleanup."""

    def test_removes_excess_entries(self, tmp_path: Path):
        tracker = HistoryTracker(directory=tmp_path, max_entries=50)
        for i in range(60):
            tracker.record_execution(_make_record(i))

        # Após inserção, o tracker mantém 50 (max_entries no record).
        # Cleanup para 10 remove 40 (50 -> 10).
        removed = tracker.cleanup(max_entries=10)
        assert removed == 40

    def test_no_removal_when_under_limit(self, tracker: HistoryTracker):
        for i in range(3):
            tracker.record_execution(_make_record(i))

        removed = tracker.cleanup(max_entries=10)
        assert removed == 0

    def test_uses_default_max_entries(self, tmp_path: Path):
        tracker = HistoryTracker(directory=tmp_path, max_entries=5)
        # Record will enforce max=5 on each insertion, so let's write directly
        data = [{"timestamp": f"t{i}", "mode": "tese", "sources": [], "result": "success", "duration_seconds": 0.0} for i in range(5)]
        tracker.history_file.write_text(json.dumps(data), encoding="utf-8")

        removed = tracker.cleanup()
        assert removed == 0  # 5 <= max_entries(5)

    def test_cleanup_on_empty_history(self, tracker: HistoryTracker):
        removed = tracker.cleanup()
        assert removed == 0

    def test_cleanup_preserves_most_recent(self, tmp_path: Path):
        tracker = HistoryTracker(directory=tmp_path, max_entries=50)
        for i in range(10):
            tracker.record_execution(_make_record(i))

        tracker.cleanup(max_entries=3)

        records = tracker.get_history()
        assert len(records) == 3
        # Mais recentes preservados
        assert records[0].config["index"] == 9
        assert records[2].config["index"] == 7
