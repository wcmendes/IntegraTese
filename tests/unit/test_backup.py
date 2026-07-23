"""Testes unitários para o BackupManager.

Testa criação de backups com timestamp, cleanup de backups antigos,
e tratamento de erros para arquivos inexistentes.
"""

from __future__ import annotations

import re
import time
from pathlib import Path

import pytest

from integratese.services.backup import BackupManager


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def manager() -> BackupManager:
    """BackupManager com configuração padrão (max 5)."""
    return BackupManager()


@pytest.fixture
def sample_file(tmp_path: Path) -> Path:
    """Cria um arquivo .docx simulado para testes de backup."""
    file = tmp_path / "tese.docx"
    file.write_text("Conteúdo simulado da tese", encoding="utf-8")
    return file


# ---------------------------------------------------------------------------
# Testes: __init__
# ---------------------------------------------------------------------------


class TestBackupManagerInit:
    """Testes para inicialização do BackupManager."""

    def test_default_max_keep(self):
        bm = BackupManager()
        assert bm.max_keep == 5

    def test_custom_max_keep(self):
        bm = BackupManager(max_keep=3)
        assert bm.max_keep == 3

    def test_invalid_max_keep_zero(self):
        with pytest.raises(ValueError, match="max_keep deve ser pelo menos 1"):
            BackupManager(max_keep=0)

    def test_invalid_max_keep_negative(self):
        with pytest.raises(ValueError, match="max_keep deve ser pelo menos 1"):
            BackupManager(max_keep=-1)


# ---------------------------------------------------------------------------
# Testes: create_backup
# ---------------------------------------------------------------------------


class TestCreateBackup:
    """Testes para BackupManager.create_backup."""

    def test_creates_backup_file(self, manager: BackupManager, sample_file: Path):
        backup_path = manager.create_backup(sample_file)
        assert backup_path.exists()

    def test_backup_has_timestamp_suffix(self, manager: BackupManager, sample_file: Path):
        backup_path = manager.create_backup(sample_file)
        pattern = r"tese_backup_\d{8}_\d{6}\.docx$"
        assert re.search(pattern, backup_path.name)

    def test_backup_content_matches_original(self, manager: BackupManager, sample_file: Path):
        backup_path = manager.create_backup(sample_file)
        assert backup_path.read_text(encoding="utf-8") == sample_file.read_text(encoding="utf-8")

    def test_backup_in_same_directory_as_target(self, manager: BackupManager, sample_file: Path):
        backup_path = manager.create_backup(sample_file)
        assert backup_path.parent == sample_file.parent

    def test_raises_for_nonexistent_file(self, manager: BackupManager, tmp_path: Path):
        nonexistent = tmp_path / "inexistente.docx"
        with pytest.raises(FileNotFoundError, match="Arquivo alvo não encontrado"):
            manager.create_backup(nonexistent)

    def test_backup_preserves_extension(self, manager: BackupManager, tmp_path: Path):
        file = tmp_path / "documento.pdf"
        file.write_text("PDF simulado")
        backup_path = manager.create_backup(file)
        assert backup_path.suffix == ".pdf"

    def test_multiple_backups_have_different_names(self, manager: BackupManager, sample_file: Path):
        backup1 = manager.create_backup(sample_file)
        time.sleep(1)  # Garantir timestamp diferente
        backup2 = manager.create_backup(sample_file)
        assert backup1.name != backup2.name


# ---------------------------------------------------------------------------
# Testes: cleanup_old_backups
# ---------------------------------------------------------------------------


class TestCleanupOldBackups:
    """Testes para BackupManager.cleanup_old_backups."""

    def _create_fake_backups(self, directory: Path, count: int) -> list[Path]:
        """Cria backups fake com timestamps sequenciais."""
        backups = []
        for i in range(count):
            name = f"tese_backup_20250101_{100000 + i:06d}.docx"
            path = directory / name
            path.write_text(f"Backup {i}")
            backups.append(path)
        return backups

    def test_removes_oldest_when_over_limit(self, manager: BackupManager, tmp_path: Path):
        backups = self._create_fake_backups(tmp_path, 7)
        removed = manager.cleanup_old_backups(tmp_path)

        assert len(removed) == 2  # 7 - 5 = 2 removidos
        # Os mais antigos devem ter sido removidos
        assert backups[0] in removed
        assert backups[1] in removed
        # Os mais antigos não devem mais existir
        assert not backups[0].exists()
        assert not backups[1].exists()

    def test_no_removal_when_under_limit(self, manager: BackupManager, tmp_path: Path):
        self._create_fake_backups(tmp_path, 3)
        removed = manager.cleanup_old_backups(tmp_path)
        assert removed == []

    def test_no_removal_when_at_limit(self, manager: BackupManager, tmp_path: Path):
        self._create_fake_backups(tmp_path, 5)
        removed = manager.cleanup_old_backups(tmp_path)
        assert removed == []

    def test_respects_custom_max_keep(self, manager: BackupManager, tmp_path: Path):
        self._create_fake_backups(tmp_path, 5)
        removed = manager.cleanup_old_backups(tmp_path, max_keep=2)
        assert len(removed) == 3  # 5 - 2 = 3

    def test_empty_directory(self, manager: BackupManager, tmp_path: Path):
        removed = manager.cleanup_old_backups(tmp_path)
        assert removed == []

    def test_nonexistent_directory(self, manager: BackupManager, tmp_path: Path):
        nonexistent = tmp_path / "subdir_inexistente"
        removed = manager.cleanup_old_backups(nonexistent)
        assert removed == []

    def test_ignores_non_backup_files(self, manager: BackupManager, tmp_path: Path):
        # Criar arquivos que não são backups
        (tmp_path / "tese.docx").write_text("Original")
        (tmp_path / "notas.txt").write_text("Notas")
        # Criar backups
        self._create_fake_backups(tmp_path, 6)

        removed = manager.cleanup_old_backups(tmp_path)
        assert len(removed) == 1  # 6 - 5 = 1
        # Arquivos normais devem continuar existindo
        assert (tmp_path / "tese.docx").exists()
        assert (tmp_path / "notas.txt").exists()

    def test_keeps_most_recent_backups(self, manager: BackupManager, tmp_path: Path):
        backups = self._create_fake_backups(tmp_path, 8)
        manager.cleanup_old_backups(tmp_path)

        # Os 5 mais recentes devem existir
        for backup in backups[-5:]:
            assert backup.exists()
