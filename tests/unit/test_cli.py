"""Testes unitários para o CLI Layer do IntegraTese.

Testa parsing de argumentos, modos de operação (tese, artigo, dry-run, preview,
historico, template-meta) e validação de inputs usando Click's CliRunner.

Requirements: 30.1, 30.2, 30.3, 30.4, 45.1
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from integratese.cli.app import cli


@pytest.fixture
def runner() -> CliRunner:
    """Create a Click CLI test runner."""
    return CliRunner()


@pytest.fixture
def tmp_docx(tmp_path: Path) -> Path:
    """Create a minimal .docx file for testing."""
    # A minimal valid .docx is a ZIP file, but for CLI argument validation
    # we just need a file with .docx extension that exists
    docx_path = tmp_path / "test_doc.docx"
    docx_path.write_bytes(b"PK\x03\x04")  # ZIP magic bytes (minimal)
    return docx_path


@pytest.fixture
def tmp_docx_multiple(tmp_path: Path) -> list[Path]:
    """Create multiple .docx files for testing."""
    paths = []
    for i in range(3):
        p = tmp_path / f"artigo_{i + 1}.docx"
        p.write_bytes(b"PK\x03\x04")
        paths.append(p)
    return paths


@pytest.fixture
def tmp_metadata(tmp_path: Path) -> Path:
    """Create a minimal metadata YAML file for testing."""
    meta_path = tmp_path / "meta.yaml"
    meta_path.write_text(
        "autor: Test\n"
        "titulo: Test Thesis\n"
        "orientador: Prof Test\n"
        "programa: Test Program\n"
        "unidade: FUCAPE\n"
        "cidade: Vitoria\n"
        "ano: 2025\n"
        "banca: []\n"
        "resumo: Resumo test\n"
        "palavras_chave: [test]\n"
        "abstract: Abstract test\n"
        "keywords: [test]\n",
        encoding="utf-8",
    )
    return meta_path


class TestCliGroup:
    """Tests for the main CLI group."""

    def test_cli_help(self, runner: CliRunner) -> None:
        """CLI should display help text with --help."""
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "IntegraTese" in result.output
        assert "tese" in result.output
        assert "artigo" in result.output
        assert "preview" in result.output
        assert "dry-run" in result.output
        assert "historico" in result.output
        assert "template-meta" in result.output

    def test_cli_version(self, runner: CliRunner) -> None:
        """CLI should display version with --version."""
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_cli_no_command(self, runner: CliRunner) -> None:
        """CLI without command should show usage info."""
        result = runner.invoke(cli, [])
        # Click shows usage/help but exits with code 2 when no command is given
        assert "IntegraTese" in result.output or "Usage" in result.output


class TestTeseCommand:
    """Tests for the 'tese' command."""

    def test_tese_help(self, runner: CliRunner) -> None:
        """'tese' command should display help."""
        result = runner.invoke(cli, ["tese", "--help"])
        assert result.exit_code == 0
        assert "--sources" in result.output
        assert "--metadata" in result.output
        assert "--output" in result.output
        assert "--pdf" in result.output
        assert "--mode" in result.output
        assert "--dry-run" in result.output

    def test_tese_basic_execution(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path
    ) -> None:
        """'tese' should execute with valid sources and metadata."""
        result = runner.invoke(
            cli,
            ["tese", "--sources", str(tmp_docx), "--metadata", str(tmp_metadata)],
        )
        assert result.exit_code == 0
        assert "Processamento concluído" in result.output

    def test_tese_multiple_sources(
        self, runner: CliRunner, tmp_docx_multiple: list[Path], tmp_metadata: Path
    ) -> None:
        """'tese' should accept multiple source files."""
        args = ["tese"]
        for p in tmp_docx_multiple:
            args.extend(["--sources", str(p)])
        args.extend(["--metadata", str(tmp_metadata)])

        result = runner.invoke(cli, args)
        assert result.exit_code == 0
        assert f"Fontes: {len(tmp_docx_multiple)} documento(s)" in result.output

    def test_tese_with_output(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path, tmp_path: Path
    ) -> None:
        """'tese' should accept --output option."""
        output_path = tmp_path / "output.docx"
        result = runner.invoke(
            cli,
            [
                "tese",
                "--sources", str(tmp_docx),
                "--metadata", str(tmp_metadata),
                "--output", str(output_path),
            ],
        )
        assert result.exit_code == 0
        assert str(output_path) in result.output

    def test_tese_with_pdf_flag(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path
    ) -> None:
        """'tese' with --pdf flag should indicate PDF export."""
        result = runner.invoke(
            cli,
            [
                "tese",
                "--sources", str(tmp_docx),
                "--metadata", str(tmp_metadata),
                "--pdf",
            ],
        )
        assert result.exit_code == 0
        assert "Exportação PDF: habilitada" in result.output

    def test_tese_dry_run_flag(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path
    ) -> None:
        """'tese' with --dry-run should indicate no file generation."""
        result = runner.invoke(
            cli,
            [
                "tese",
                "--sources", str(tmp_docx),
                "--metadata", str(tmp_metadata),
                "--dry-run",
            ],
        )
        assert result.exit_code == 0
        assert "dry-run" in result.output.lower() or "dry_run" in result.output.lower()

    def test_tese_mode_batch(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path
    ) -> None:
        """'tese' should accept --mode batch."""
        result = runner.invoke(
            cli,
            [
                "tese",
                "--sources", str(tmp_docx),
                "--metadata", str(tmp_metadata),
                "--mode", "batch",
            ],
        )
        assert result.exit_code == 0

    def test_tese_mode_interativo(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path
    ) -> None:
        """'tese' should accept --mode interativo."""
        result = runner.invoke(
            cli,
            [
                "tese",
                "--sources", str(tmp_docx),
                "--metadata", str(tmp_metadata),
                "--mode", "interativo",
            ],
        )
        assert result.exit_code == 0

    def test_tese_missing_sources(self, runner: CliRunner, tmp_metadata: Path) -> None:
        """'tese' should fail when --sources is missing."""
        result = runner.invoke(cli, ["tese", "--metadata", str(tmp_metadata)])
        assert result.exit_code != 0

    def test_tese_missing_metadata(self, runner: CliRunner, tmp_docx: Path) -> None:
        """'tese' should fail when --metadata is missing."""
        result = runner.invoke(cli, ["tese", "--sources", str(tmp_docx)])
        assert result.exit_code != 0

    def test_tese_invalid_source_format(
        self, runner: CliRunner, tmp_path: Path, tmp_metadata: Path
    ) -> None:
        """'tese' should reject non-.docx source files."""
        pdf_file = tmp_path / "document.pdf"
        pdf_file.write_text("fake pdf")

        result = runner.invoke(
            cli,
            ["tese", "--sources", str(pdf_file), "--metadata", str(tmp_metadata)],
        )
        assert result.exit_code != 0
        assert "Formato inválido" in result.output or "docx" in result.output.lower()

    def test_tese_nonexistent_source(
        self, runner: CliRunner, tmp_metadata: Path
    ) -> None:
        """'tese' should reject non-existent source file."""
        result = runner.invoke(
            cli,
            [
                "tese",
                "--sources", "/nonexistent/file.docx",
                "--metadata", str(tmp_metadata),
            ],
        )
        assert result.exit_code != 0
        assert "não encontrado" in result.output or "not found" in result.output.lower()

    def test_tese_nonexistent_metadata(
        self, runner: CliRunner, tmp_docx: Path
    ) -> None:
        """'tese' should reject non-existent metadata file."""
        result = runner.invoke(
            cli,
            [
                "tese",
                "--sources", str(tmp_docx),
                "--metadata", "/nonexistent/meta.yaml",
            ],
        )
        assert result.exit_code != 0
        assert "não encontrado" in result.output or "not found" in result.output.lower()

    def test_tese_invalid_metadata_format(
        self, runner: CliRunner, tmp_docx: Path, tmp_path: Path
    ) -> None:
        """'tese' should reject metadata files with unsupported extension."""
        txt_meta = tmp_path / "meta.txt"
        txt_meta.write_text("invalid")

        result = runner.invoke(
            cli,
            ["tese", "--sources", str(tmp_docx), "--metadata", str(txt_meta)],
        )
        assert result.exit_code != 0
        assert "não suportado" in result.output or "suportado" in result.output.lower()

    def test_tese_too_many_sources(
        self, runner: CliRunner, tmp_path: Path, tmp_metadata: Path
    ) -> None:
        """'tese' should reject more than 10 source files."""
        args = ["tese"]
        for i in range(11):
            p = tmp_path / f"doc_{i}.docx"
            p.write_bytes(b"PK\x03\x04")
            args.extend(["--sources", str(p)])
        args.extend(["--metadata", str(tmp_metadata)])

        result = runner.invoke(cli, args)
        assert result.exit_code != 0
        assert "10" in result.output

    def test_tese_invalid_mode(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path
    ) -> None:
        """'tese' should reject invalid --mode value."""
        result = runner.invoke(
            cli,
            [
                "tese",
                "--sources", str(tmp_docx),
                "--metadata", str(tmp_metadata),
                "--mode", "invalid",
            ],
        )
        assert result.exit_code != 0


class TestArtigoCommand:
    """Tests for the 'artigo' command."""

    def test_artigo_help(self, runner: CliRunner) -> None:
        """'artigo' command should display help."""
        result = runner.invoke(cli, ["artigo", "--help"])
        assert result.exit_code == 0
        assert "--sources" in result.output
        assert "--metadata" in result.output

    def test_artigo_basic_execution(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path
    ) -> None:
        """'artigo' should execute with a single source."""
        result = runner.invoke(
            cli,
            ["artigo", "--sources", str(tmp_docx), "--metadata", str(tmp_metadata)],
        )
        assert result.exit_code == 0
        assert "artigo" in result.output.lower()

    def test_artigo_rejects_multiple_sources(
        self, runner: CliRunner, tmp_docx_multiple: list[Path], tmp_metadata: Path
    ) -> None:
        """'artigo' should reject more than 1 source file."""
        args = ["artigo"]
        for p in tmp_docx_multiple:
            args.extend(["--sources", str(p)])
        args.extend(["--metadata", str(tmp_metadata)])

        result = runner.invoke(cli, args)
        assert result.exit_code != 0
        assert "1 documento" in result.output or "exatamente 1" in result.output.lower()

    def test_artigo_with_output(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path, tmp_path: Path
    ) -> None:
        """'artigo' should accept --output option."""
        output_path = tmp_path / "artigo_out.docx"
        result = runner.invoke(
            cli,
            [
                "artigo",
                "--sources", str(tmp_docx),
                "--metadata", str(tmp_metadata),
                "--output", str(output_path),
            ],
        )
        assert result.exit_code == 0

    def test_artigo_with_pdf(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path
    ) -> None:
        """'artigo' with --pdf should indicate PDF export."""
        result = runner.invoke(
            cli,
            [
                "artigo",
                "--sources", str(tmp_docx),
                "--metadata", str(tmp_metadata),
                "--pdf",
            ],
        )
        assert result.exit_code == 0
        assert "PDF" in result.output


class TestPreviewCommand:
    """Tests for the 'preview' command."""

    def test_preview_help(self, runner: CliRunner) -> None:
        """'preview' command should display help."""
        result = runner.invoke(cli, ["preview", "--help"])
        assert result.exit_code == 0
        assert "--sources" in result.output
        assert "--metadata" in result.output

    def test_preview_basic_execution(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path
    ) -> None:
        """'preview' should execute and show structure."""
        result = runner.invoke(
            cli,
            ["preview", "--sources", str(tmp_docx), "--metadata", str(tmp_metadata)],
        )
        assert result.exit_code == 0
        assert "preview" in result.output.lower()

    def test_preview_missing_sources(
        self, runner: CliRunner, tmp_metadata: Path
    ) -> None:
        """'preview' should fail without --sources."""
        result = runner.invoke(cli, ["preview", "--metadata", str(tmp_metadata)])
        assert result.exit_code != 0


class TestDryRunCommand:
    """Tests for the 'dry-run' command."""

    def test_dry_run_help(self, runner: CliRunner) -> None:
        """'dry-run' command should display help."""
        result = runner.invoke(cli, ["dry-run", "--help"])
        assert result.exit_code == 0
        assert "--sources" in result.output
        assert "--metadata" in result.output

    def test_dry_run_basic_execution(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path
    ) -> None:
        """'dry-run' should execute without generating files."""
        result = runner.invoke(
            cli,
            ["dry-run", "--sources", str(tmp_docx), "--metadata", str(tmp_metadata)],
        )
        assert result.exit_code == 0
        assert "dry-run" in result.output.lower() or "dry_run" in result.output.lower()
        assert "Nenhum arquivo será gerado" in result.output

    def test_dry_run_missing_metadata(
        self, runner: CliRunner, tmp_docx: Path
    ) -> None:
        """'dry-run' should fail without --metadata."""
        result = runner.invoke(cli, ["dry-run", "--sources", str(tmp_docx)])
        assert result.exit_code != 0


class TestHistoricoCommand:
    """Tests for the 'historico' command."""

    def test_historico_help(self, runner: CliRunner) -> None:
        """'historico' command should display help."""
        result = runner.invoke(cli, ["historico", "--help"])
        assert result.exit_code == 0
        assert "--limit" in result.output

    def test_historico_default(self, runner: CliRunner) -> None:
        """'historico' should show history with default limit."""
        result = runner.invoke(cli, ["historico"])
        assert result.exit_code == 0
        assert "10" in result.output

    def test_historico_custom_limit(self, runner: CliRunner) -> None:
        """'historico' should accept custom --limit."""
        result = runner.invoke(cli, ["historico", "--limit", "5"])
        assert result.exit_code == 0
        assert "5" in result.output


class TestTemplateMetaCommand:
    """Tests for the 'template-meta' command."""

    def test_template_meta_help(self, runner: CliRunner) -> None:
        """'template-meta' command should display help."""
        result = runner.invoke(cli, ["template-meta", "--help"])
        assert result.exit_code == 0
        assert "--output" in result.output

    def test_template_meta_generates_file(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        """'template-meta' should generate a YAML template file."""
        output_path = tmp_path / "test_template.yaml"
        result = runner.invoke(cli, ["template-meta", "--output", str(output_path)])
        assert result.exit_code == 0
        assert output_path.exists()
        content = output_path.read_text(encoding="utf-8")
        assert "autor" in content
        assert "titulo" in content

    def test_template_meta_confirm_overwrite(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        """'template-meta' should ask before overwriting existing file."""
        output_path = tmp_path / "existing.yaml"
        output_path.write_text("existing content")

        # Simulate user answering 'n' to overwrite confirmation
        result = runner.invoke(
            cli, ["template-meta", "--output", str(output_path)], input="n\n"
        )
        assert result.exit_code == 0
        assert "cancelada" in result.output.lower() or "Operação cancelada" in result.output

    def test_template_meta_overwrite_confirmed(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        """'template-meta' should overwrite when user confirms."""
        output_path = tmp_path / "existing.yaml"
        output_path.write_text("existing content")

        result = runner.invoke(
            cli, ["template-meta", "--output", str(output_path)], input="y\n"
        )
        assert result.exit_code == 0
        content = output_path.read_text(encoding="utf-8")
        assert "autor" in content


class TestInputValidation:
    """Tests for input validation across commands."""

    def test_source_validation_nonexistent_file(
        self, runner: CliRunner, tmp_metadata: Path
    ) -> None:
        """Should reject source files that don't exist."""
        result = runner.invoke(
            cli,
            [
                "tese",
                "--sources", "nonexistent.docx",
                "--metadata", str(tmp_metadata),
            ],
        )
        assert result.exit_code != 0

    def test_source_validation_wrong_extension(
        self, runner: CliRunner, tmp_path: Path, tmp_metadata: Path
    ) -> None:
        """Should reject source files with wrong extension."""
        txt_file = tmp_path / "document.txt"
        txt_file.write_text("content")

        result = runner.invoke(
            cli,
            ["tese", "--sources", str(txt_file), "--metadata", str(tmp_metadata)],
        )
        assert result.exit_code != 0

    def test_metadata_validation_wrong_extension(
        self, runner: CliRunner, tmp_docx: Path, tmp_path: Path
    ) -> None:
        """Should reject metadata files with wrong extension."""
        xml_meta = tmp_path / "meta.xml"
        xml_meta.write_text("<meta/>")

        result = runner.invoke(
            cli,
            ["tese", "--sources", str(tmp_docx), "--metadata", str(xml_meta)],
        )
        assert result.exit_code != 0

    def test_metadata_accepts_json(
        self, runner: CliRunner, tmp_docx: Path, tmp_path: Path
    ) -> None:
        """Should accept metadata files in .json format."""
        json_meta = tmp_path / "meta.json"
        json_meta.write_text('{"autor": "Test", "titulo": "Test"}')

        result = runner.invoke(
            cli,
            ["tese", "--sources", str(tmp_docx), "--metadata", str(json_meta)],
        )
        assert result.exit_code == 0

    def test_metadata_accepts_yml(
        self, runner: CliRunner, tmp_docx: Path, tmp_path: Path
    ) -> None:
        """Should accept metadata files in .yml format."""
        yml_meta = tmp_path / "meta.yml"
        yml_meta.write_text("autor: Test\ntitulo: Test\n")

        result = runner.invoke(
            cli,
            ["tese", "--sources", str(tmp_docx), "--metadata", str(yml_meta)],
        )
        assert result.exit_code == 0

    def test_output_directory_path(
        self, runner: CliRunner, tmp_docx: Path, tmp_metadata: Path, tmp_path: Path
    ) -> None:
        """When --output is a directory, should append default filename."""
        result = runner.invoke(
            cli,
            [
                "tese",
                "--sources", str(tmp_docx),
                "--metadata", str(tmp_metadata),
                "--output", str(tmp_path),
            ],
        )
        assert result.exit_code == 0
        assert "tese_final.docx" in result.output
