"""Testes unitários para o exportador PDF via LibreOffice headless.

Testa a classe PDFExporter com subprocess mockado para simular
a conversão via LibreOffice em diferentes cenários.

Requirements: 29.1, 29.2, 29.3
"""

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from integratese.exceptions import ExportError
from integratese.exporter.pdf_exporter import (
    ExportResult,
    PDFExporter,
    _DEFAULT_TIMEOUT_SECONDS,
    _LIBREOFFICE_NAMES,
)


class TestExportResult:
    """Testes para a dataclass ExportResult."""

    def test_success_result(self):
        result = ExportResult(success=True, output_path=Path("/out/test.pdf"))
        assert result.success is True
        assert result.output_path == Path("/out/test.pdf")
        assert result.error_message is None

    def test_failure_result(self):
        result = ExportResult(success=False, error_message="Arquivo não encontrado")
        assert result.success is False
        assert result.output_path is None
        assert result.error_message == "Arquivo não encontrado"

    def test_defaults(self):
        result = ExportResult(success=True)
        assert result.output_path is None
        assert result.error_message is None


class TestPDFExporterInit:
    """Testes para inicialização do PDFExporter."""

    def test_default_timeout(self):
        exporter = PDFExporter()
        assert exporter.timeout == _DEFAULT_TIMEOUT_SECONDS

    def test_custom_timeout(self):
        exporter = PDFExporter(timeout=60)
        assert exporter.timeout == 60


class TestCheckLibreOfficeAvailable:
    """Testes para check_libreoffice_available().

    Requirement 29.3: Detectar LibreOffice headless no sistema.
    """

    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_libreoffice_found(self, mock_which):
        mock_which.side_effect = lambda name: (
            "/usr/bin/soffice" if name == "soffice" else None
        )
        exporter = PDFExporter()
        assert exporter.check_libreoffice_available() is True

    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_libreoffice_not_found(self, mock_which):
        mock_which.return_value = None
        exporter = PDFExporter()
        assert exporter.check_libreoffice_available() is False

    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_libreoffice_found_as_second_name(self, mock_which):
        def side_effect(name):
            if name == "libreoffice":
                return "/usr/bin/libreoffice"
            return None

        mock_which.side_effect = side_effect
        exporter = PDFExporter()
        assert exporter.check_libreoffice_available() is True

    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_libreoffice_windows_exe(self, mock_which):
        def side_effect(name):
            if name == "soffice.exe":
                return "C:\\Program Files\\LibreOffice\\program\\soffice.exe"
            return None

        mock_which.side_effect = side_effect
        exporter = PDFExporter()
        assert exporter.check_libreoffice_available() is True


class TestExport:
    """Testes para export(docx_path, output_path).

    Requirements: 29.1, 29.2
    """

    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_input_file_not_exists(self, mock_which, tmp_path):
        mock_which.return_value = "/usr/bin/soffice"
        exporter = PDFExporter()
        result = exporter.export(
            tmp_path / "inexistente.docx", tmp_path / "saida.pdf"
        )
        assert result.success is False
        assert "não encontrado" in result.error_message

    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_input_file_wrong_format(self, mock_which, tmp_path):
        mock_which.return_value = "/usr/bin/soffice"
        txt_file = tmp_path / "doc.txt"
        txt_file.write_text("conteúdo")
        exporter = PDFExporter()
        result = exporter.export(txt_file, tmp_path / "saida.pdf")
        assert result.success is False
        assert ".txt" in result.error_message
        assert ".docx" in result.error_message

    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_libreoffice_not_available_raises_export_error(self, mock_which, tmp_path):
        mock_which.return_value = None
        docx_file = tmp_path / "teste.docx"
        docx_file.write_bytes(b"PK\x03\x04fake")
        exporter = PDFExporter()
        with pytest.raises(ExportError) as exc_info:
            exporter.export(docx_file, tmp_path / "saida.pdf")
        assert "LibreOffice não encontrado" in str(exc_info.value)
        assert exc_info.value.suggestion is not None
        assert "libreoffice.org" in exc_info.value.suggestion

    @patch("integratese.exporter.pdf_exporter.subprocess.run")
    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_successful_conversion(self, mock_which, mock_run, tmp_path):
        mock_which.return_value = "/usr/bin/soffice"
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        docx_file = tmp_path / "tese.docx"
        docx_file.write_bytes(b"PK\x03\x04fake")
        output_pdf = tmp_path / "output" / "tese.pdf"

        # Simular que o LibreOffice gera o PDF no outdir
        def create_pdf(*args, **kwargs):
            output_pdf.parent.mkdir(parents=True, exist_ok=True)
            output_pdf.write_bytes(b"%PDF-1.4 fake")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_run.side_effect = create_pdf

        exporter = PDFExporter()
        result = exporter.export(docx_file, output_pdf)

        assert result.success is True
        assert result.output_path == output_pdf

    @patch("integratese.exporter.pdf_exporter.subprocess.run")
    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_successful_conversion_with_rename(self, mock_which, mock_run, tmp_path):
        mock_which.return_value = "/usr/bin/soffice"

        docx_file = tmp_path / "tese.docx"
        docx_file.write_bytes(b"PK\x03\x04fake")
        output_pdf = tmp_path / "saida_final.pdf"

        # LibreOffice gera 'tese.pdf' mas queremos 'saida_final.pdf'
        def create_pdf(*args, **kwargs):
            generated = tmp_path / "tese.pdf"
            generated.write_bytes(b"%PDF-1.4 fake")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_run.side_effect = create_pdf

        exporter = PDFExporter()
        result = exporter.export(docx_file, output_pdf)

        assert result.success is True
        assert result.output_path == output_pdf

    @patch("integratese.exporter.pdf_exporter.subprocess.run")
    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_conversion_returns_nonzero(self, mock_which, mock_run, tmp_path):
        mock_which.return_value = "/usr/bin/soffice"
        mock_run.return_value = MagicMock(
            returncode=1, stdout="", stderr="Error converting"
        )

        docx_file = tmp_path / "tese.docx"
        docx_file.write_bytes(b"PK\x03\x04fake")

        exporter = PDFExporter()
        result = exporter.export(docx_file, tmp_path / "saida.pdf")

        assert result.success is False
        assert "código 1" in result.error_message
        assert "Error converting" in result.error_message

    @patch("integratese.exporter.pdf_exporter.subprocess.run")
    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_conversion_timeout(self, mock_which, mock_run, tmp_path):
        mock_which.return_value = "/usr/bin/soffice"
        mock_run.side_effect = subprocess.TimeoutExpired(cmd="soffice", timeout=120)

        docx_file = tmp_path / "tese.docx"
        docx_file.write_bytes(b"PK\x03\x04fake")

        exporter = PDFExporter(timeout=120)
        result = exporter.export(docx_file, tmp_path / "saida.pdf")

        assert result.success is False
        assert "Timeout" in result.error_message

    @patch("integratese.exporter.pdf_exporter.subprocess.run")
    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_conversion_os_error(self, mock_which, mock_run, tmp_path):
        mock_which.return_value = "/usr/bin/soffice"
        mock_run.side_effect = OSError("Permission denied")

        docx_file = tmp_path / "tese.docx"
        docx_file.write_bytes(b"PK\x03\x04fake")

        exporter = PDFExporter()
        result = exporter.export(docx_file, tmp_path / "saida.pdf")

        assert result.success is False
        assert "Permission denied" in result.error_message

    @patch("integratese.exporter.pdf_exporter.subprocess.run")
    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_pdf_not_generated_after_success(self, mock_which, mock_run, tmp_path):
        """LibreOffice retorna 0 mas não gera o PDF."""
        mock_which.return_value = "/usr/bin/soffice"
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")

        docx_file = tmp_path / "tese.docx"
        docx_file.write_bytes(b"PK\x03\x04fake")

        exporter = PDFExporter()
        result = exporter.export(docx_file, tmp_path / "saida.pdf")

        assert result.success is False
        assert "não foi encontrado" in result.error_message

    @patch("integratese.exporter.pdf_exporter.subprocess.run")
    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_correct_subprocess_command(self, mock_which, mock_run, tmp_path):
        """Verifica que o comando subprocess é construído corretamente."""
        mock_which.return_value = "/usr/bin/soffice"

        docx_file = tmp_path / "tese.docx"
        docx_file.write_bytes(b"PK\x03\x04fake")
        output_pdf = tmp_path / "output" / "tese.pdf"

        def create_pdf(*args, **kwargs):
            (tmp_path / "output").mkdir(parents=True, exist_ok=True)
            output_pdf.write_bytes(b"%PDF-1.4 fake")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_run.side_effect = create_pdf

        exporter = PDFExporter(timeout=90)
        exporter.export(docx_file, output_pdf)

        mock_run.assert_called_once()
        call_args = mock_run.call_args
        cmd = call_args[0][0]

        assert cmd[0] == "/usr/bin/soffice"
        assert "--headless" in cmd
        assert "--convert-to" in cmd
        assert "pdf" in cmd
        assert "--outdir" in cmd
        assert str(tmp_path / "output") in cmd
        assert str(docx_file) in cmd
        assert call_args[1]["timeout"] == 90
        assert call_args[1]["capture_output"] is True
        assert call_args[1]["text"] is True

    @patch("integratese.exporter.pdf_exporter.subprocess.run")
    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_creates_output_directory(self, mock_which, mock_run, tmp_path):
        """Verifica que o diretório de saída é criado se não existir."""
        mock_which.return_value = "/usr/bin/soffice"

        docx_file = tmp_path / "tese.docx"
        docx_file.write_bytes(b"PK\x03\x04fake")
        output_dir = tmp_path / "nested" / "dir" / "output"
        output_pdf = output_dir / "tese.pdf"

        def create_pdf(*args, **kwargs):
            output_pdf.write_bytes(b"%PDF-1.4 fake")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_run.side_effect = create_pdf

        exporter = PDFExporter()
        result = exporter.export(docx_file, output_pdf)

        assert result.success is True
        assert output_dir.exists()


class TestLibreOfficeNames:
    """Testes para constantes de nomes do executável."""

    def test_includes_soffice(self):
        assert "soffice" in _LIBREOFFICE_NAMES

    def test_includes_libreoffice(self):
        assert "libreoffice" in _LIBREOFFICE_NAMES

    def test_includes_windows_exe(self):
        assert "soffice.exe" in _LIBREOFFICE_NAMES
        assert "libreoffice.exe" in _LIBREOFFICE_NAMES


class TestExportErrorHandling:
    """Testes para tratamento de erro quando LibreOffice ausente.

    Requirement 29.3: Sugerir instalação quando LibreOffice não disponível.
    """

    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_error_includes_installation_suggestion(self, mock_which, tmp_path):
        mock_which.return_value = None
        docx_file = tmp_path / "tese.docx"
        docx_file.write_bytes(b"PK\x03\x04fake")

        exporter = PDFExporter()
        with pytest.raises(ExportError) as exc_info:
            exporter.export(docx_file, tmp_path / "saida.pdf")

        error = exc_info.value
        assert error.severity == "error"
        assert error.suggestion is not None
        assert "libreoffice.org/download" in error.suggestion

    @patch("integratese.exporter.pdf_exporter.shutil.which")
    def test_error_message_is_descriptive(self, mock_which, tmp_path):
        mock_which.return_value = None
        docx_file = tmp_path / "tese.docx"
        docx_file.write_bytes(b"PK\x03\x04fake")

        exporter = PDFExporter()
        with pytest.raises(ExportError, match="LibreOffice não encontrado"):
            exporter.export(docx_file, tmp_path / "saida.pdf")
